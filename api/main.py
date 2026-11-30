import math
from datetime import date
import re
from collections import Counter
from typing import Any, Literal

from fastapi import FastAPI, Depends, HTTPException, Query, Response
from sqlalchemy import (
    Boolean,
    Column,
    ForeignKey,
    Integer,
    Interval,
    String,
    and_,
    asc,
    case,
    create_engine,
    desc,
    exists,
    func,
    or_,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql import Select
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.orm import sessionmaker, declarative_base, relationship, Session, aliased
import os
from sqlalchemy import select, text
from fastapi.responses import RedirectResponse

from monitoring import setup_request_logging, setup_sentry

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://tri_user:tri_password@localhost:5432/tri_results")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ----------------------
# Database Models
# ----------------------
class Race(Base):
    __tablename__ = "races"
    id = Column(Integer,  primary_key=True, index=True)
    name_epreuve = Column(String(255))
    # nom d'origine de l'épreuve dans la source (« Half Relais », « triathlon m clm »…)
    format_initial = Column(String(255))
    type_epreuve = Column(String(25))
    format_epreuve = Column(String(25))
    year_epreuve = Column(String(25))
    date_epreuve = Column(String(25))
    lieu_epreuve = Column(String(25))
    # Duathlon qui remplace probablement un triathlon dont la natation a été annulée (D14,
    # transform/natation_annulee.sql) : déduit des éditions voisines, la source ne le dit pas.
    natation_annulee = Column(Boolean)
    results = relationship("Result", back_populates="race")


class Athlete(Base):
    __tablename__ = "athletes"
    id = Column(Integer,  primary_key=True, index=True)
    unified_id = Column(Integer)
    nom = Column(String(100))
    club = Column(String(100))
    sexe = Column(String(10))
    nb_races = Column(Integer)
    # Nom en minuscules, sans accents, mots triés (transform/athletes.sql) : sert à la recherche.
    athlete_key = Column(String)
    # Nom retiré à la demande de l'athlète (transform/retraits.sql) : ni profil, ni recherche.
    anonyme = Column(Boolean)
    results = relationship("Result", back_populates="athlete")


class Result(Base):
    __tablename__ = "results"
    id = Column(Integer, primary_key=True, index=True)
    clt = Column(Integer)
    clt_f = Column(String(50))
    epreuve_id = Column(Integer, ForeignKey("races.id"))
    name_epreuve = Column(String(50))
    sexe = Column(String(50))
    # Résultat d'une équipe (bike&run, relais) : nom_athlete contient les équipiers et
    # athlete_id ne correspond pas à une personne (voir transform/results.sql).
    equipe = Column(Boolean)
    # Résultat d'un sous-classement (championnat publié à côté de sa course hôte, classement
    # « Open » dans le « Full »…) déjà compté dans une autre épreuve du même jour : visible sur
    # la page de l'épreuve, pas compté dans le profil (voir transform/sous_classements.sql).
    sous_classement = Column(Boolean)
    # Temps total classé anormalement court (moins de la moitié du temps médian de l'épreuve) :
    # probable erreur de la source, signalée et exclue des meilleurs temps (voir
    # transform/temps_totaux.sql).
    temps_suspect = Column(Boolean)
    # Temps intermédiaires publiés par la source mais incohérents, retirés dans transform/
    # (segments_prolivesport.sql : somme différente du total, transitions plus longues que le vélo)
    segments_retires = Column(Boolean)
    # Nom retiré à la demande de l'athlète ou de l'équipe (transform/retraits.sql) : la ligne
    # reste dans le classement sous « Athlète anonyme », sans lien vers un profil.
    anonyme = Column(Boolean)
    type_epreuve = Column(String(50))
    format_epreuve = Column(String(50))
    year_epreuve = Column(String(50))
    date_epreuve = Column(String(50))
    athlete_id = Column(Integer, ForeignKey("athletes.id"))
    nom_athlete = Column(String(50))
    cat = Column(String(50))
    clt_cat = Column(String(50))
    id_league = Column(String(50))
    league = Column(String(50))
    url = Column(String(50))
    rang_global = Column(String(50))
    rang_sexe = Column(String(50))
    rang_categorie = Column(String(50))
    categorie = Column(String(50))
    # catégorie d'âge FFTRI commune aux sources (S3, V1, JU ; SE / VE sans niveau), calculée dans
    # transform/ (categorie_fftri, Q5) ; categorie garde celle publiée par la source
    categorie_fftri = Column(String(10))
    indice_performance = Column(String(50))
    indice_performance_reference = Column(String(50))
    total_time = Column(String(50))
    swim_time = Column(String(50))
    rang_swim = Column(String(50))
    rang_course_swim = Column(String(50))
    indice_performance_swim = Column(String(50))
    t1_time = Column(String(50))
    rang_t1 = Column(String(50))
    rang_course_t1 = Column(String(50))
    indice_performance_t1 = Column(String(50))
    bike_time = Column(String(50))
    rang_bike = Column(String(50))
    rang_course_bike = Column(String(50))
    indice_performance_bike = Column(String(50))
    t2_time = Column(String(50))
    rang_t2 = Column(String(50))
    rang_course_t2 = Column(String(50))
    indice_performance_t2 = Column(String(50))
    run_time = Column(String(50))
    rang_run = Column(String(50))
    rang_course_run = Column(String(50))
    indice_performance_run = Column(String(50))
    source = Column(String(50))

    race = relationship("Race", back_populates="results")
    athlete = relationship("Athlete", back_populates="results")


# ----------------------
# FastAPI App
# ----------------------
# Sentry s'initialise avant l'app pour instrumenter FastAPI (inactif sans SENTRY_DSN).
setup_sentry()

app = FastAPI(
    title="Tri Results API",
    description="API publique pour les résultats de triathlon et duathlon",
    version="0.1.0",
)
setup_request_logging(app)


# ----------------------
# Dependencies
# ----------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------
# Endpoints
# ----------------------
@app.get("/health")
def health(response: Response) -> dict[str, str]:
    """Disponibilité de l'API et de la base, pour la surveillance (503 si la base ne répond pas)."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = 503
        return {"status": "error", "database": "unavailable"}
    return {"status": "ok", "database": "ok"}

@app.get("/", include_in_schema=False)
async def root():
    # Redirection vers /health (code 303 See Other ou 307 Temporary Redirect)
    return RedirectResponse(url="/health", status_code=303)

@app.get("/races")
def list_races(
    year_epreuve: str | None = Query(None),
    type_epreuve: str | None = Query(None),
    format_epreuve: str | None = Query(None),
    name_epreuve: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Race)
    if year_epreuve:
        query = query.filter(Race.date_epreuve.between(f"{year_epreuve}-01-01", f"{year_epreuve}-12-31"))
    if type_epreuve:
        query = query.filter(Race.type_epreuve == type_epreuve.lower())
    if format_epreuve:
        query = query.filter(Race.format_epreuve == format_epreuve.upper())
    if name_epreuve:
        query = query.filter(Race.name_epreuve.ilike(f"%{name_epreuve}%"))

    total = query.count()
    items = query.order_by(Race.date_epreuve.desc()).offset(offset).limit(limit).all()
    has_next = (offset + limit) < total

    return {
        "items": items,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_next": has_next
        }
    }

def clean_lieu(lieu: str | None) -> str | None:
    """Retire les "nan" (valeurs vides converties en texte au scraping) d'un lieu d'épreuve,
    ex. "nan Cabourg nan nan" → "Cabourg", "nan nan nan nan" → None."""
    if not lieu:
        return None
    return " ".join(part for part in lieu.split() if part.lower() != "nan") or None


@app.get("/races/{race_id}")
def get_race(race_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    race = db.query(Race).filter(Race.id == race_id).first()
    if not race:
        raise HTTPException(status_code=404, detail="Race not found")
    # nombre de temps signalés comme probablement faux (bandeau sur la page de l'épreuve)
    temps_suspects = (
        db.scalar(
            select(func.count(Result.id)).where(
                Result.epreuve_id == race.id, Result.temps_suspect.is_(True)
            )
        )
        or 0
    )
    temps_totaux = (
        db.scalar(
            select(func.count(Result.id)).where(
                Result.epreuve_id == race.id, valid_time_or_null(Result.total_time).isnot(None)
            )
        )
        or 0
    )
    return {
        column.name: getattr(race, column.name) for column in Race.__table__.columns
    } | {
        "lieu_epreuve": clean_lieu(race.lieu_epreuve),
        "sans_temps": race.id in races_without_time(db, [race.id]),
        "avec_segments": race_has_splits(db, race.id),
        "temps_suspects": temps_suspects,
        # Tous les temps totaux sont suspects : la source ne publie pas de temps total fiable
        # (temps de tour prolivesport, voir transform/temps_totaux.sql).
        "temps_non_fiables": temps_suspects > 0 and temps_suspects == temps_totaux,
        # Le classement publié suit un autre temps que le total (Q18) : la page le signale.
        "classement_hors_ordre": ranking_out_of_order(db, race.id),
        # Temps intermédiaires de la source retirés car incohérents (D12) : la page le signale.
        "segments_retires": bool(
            db.scalar(
                select(
                    exists().where(
                        Result.epreuve_id == race.id, Result.segments_retires.is_(True)
                    )
                )
            )
        ),
    }

RaceResultSortBy = Literal[
    "clt",
    "nom_athlete",
    "swim_time",
    "t1_time",
    "bike_time",
    "t2_time",
    "run_time",
    "total_time",
]

# Les temps sont stockés en texte "HH:MM:SS", mais certaines sources contiennent
# aussi "—", des valeurs négatives ou "00:00:00" (non classés) : seuls les temps au bon
# format et non nuls sont triés ou pris en compte dans les statistiques.
VALID_TIME_PATTERN = r"^[0-9]{2}:[0-9]{2}:[0-9]{2}$"
ZERO_TIME = "00:00:00"


def valid_time_or_null(column: ColumnElement) -> ColumnElement:
    """Expression SQL qui vaut le temps s'il est valide, NULL sinon."""
    return case((and_(column.op("~")(VALID_TIME_PATTERN), column != ZERO_TIME), column))


# prolivesport stocke les non-classés avec clt = 0 ou un code de statut entre 99991 et
# 99999 (signification non documentée : DNF, DNS, DSQ…). Ce ne sont pas des classements.
STATUS_RANK_MIN = 99990


def is_valid_rank(rank: int | None) -> bool:
    return rank is not None and 0 < rank < STATUS_RANK_MIN


def valid_rank_or_null(column: ColumnElement) -> ColumnElement:
    """Expression SQL qui vaut le classement s'il est valide (voir is_valid_rank), NULL sinon."""
    return case((and_(column > 0, column < STATUS_RANK_MIN), column))


# Ordre d'affichage des formats (du plus court au plus long) ;
# les autres suivent par ordre alphabétique.
FORMAT_DISPLAY_ORDER = ["XS", "S", "M", "L", "XL", "XXL"]

# Ordre d'affichage des disciplines : celui des cartes de la page d'accueil
# (triathlon-results/app/page.tsx). Les autres suivent par ordre alphabétique.
DISCIPLINE_DISPLAY_ORDER = [
    "triathlon",
    "cross triathlon",
    "duathlon",
    "cross duathlon",
    "aquathlon",
    "swimrun",
    "bike&run",
]


def races_without_time(db: Session, race_ids: list[int]) -> set[int]:
    """Épreuves dont aucun résultat n'a ni temps total ni classement valides : la source n'a
    publié ni temps ni classement (ex. Cross-Duathlon du Haricot 2018, chez prolivesport).
    Leurs segments ne sont pas assez fiables pour recalculer un temps (voir frontend.md,
    points connus) : l'épreuve est affichée « sans temps » plutôt qu'avec un classement
    inventé. Une épreuve classée sans temps total (Bayman 2024) garde son classement."""
    if not race_ids:
        return set()
    with_time_or_rank = db.scalars(
        select(Result.epreuve_id)
        .where(
            Result.epreuve_id.in_(race_ids),
            or_(
                valid_time_or_null(Result.total_time).isnot(None),
                valid_rank_or_null(Result.clt).isnot(None),
            ),
        )
        .distinct()
    )
    return set(race_ids) - set(with_time_or_rank)


# Classement publié sur un autre temps que le total (Q18 de l'audit qualité du 25/11/2026) :
# part des classés dont le total est plus court de plus de 30 secondes que celui du classé
# précédent. Même règle que transform/temps_totaux.sql, qui n'y marque pas les classés plus
# rapides que le vainqueur.
OUT_OF_ORDER_GAP_SECONDS = 30
OUT_OF_ORDER_SHARE = 0.05


def ranking_out_of_order(db: Session, race_id: int) -> bool:
    """Vrai si le classement publié ne suit pas l'ordre des temps totaux : plus de 5 % des
    classés (temps valide, non suspect) ont un total plus court de plus de 30 secondes que
    celui du classé précédent. La source classe alors sur un autre temps (départs par vagues,
    temps officiel, pénalités : Tours N Man 2024, Bayman 2024, Ventouxman 2026). Le classement
    de la source est gardé ; la page le signale."""
    total = func.cast(valid_time_or_null(Result.total_time), Interval)
    ordered = (
        select(
            total.label("total"),
            func.lag(total)
            .over(partition_by=Result.epreuve_id, order_by=(Result.clt, Result.id))
            .label("previous"),
        )
        .where(
            Result.epreuve_id == race_id,
            valid_rank_or_null(Result.clt).isnot(None),
            valid_time_or_null(Result.total_time).isnot(None),
            Result.temps_suspect.is_(False),
        )
        .subquery()
    )
    gap = func.make_interval(0, 0, 0, 0, 0, 0, OUT_OF_ORDER_GAP_SECONDS)
    row = db.execute(
        select(
            func.count().label("classes"),
            func.count().filter(ordered.c.total < ordered.c.previous - gap).label("inversions"),
        ).select_from(ordered)
    ).one()
    return row.classes > 0 and row.inversions > OUT_OF_ORDER_SHARE * row.classes


SPLIT_TIME_COLUMNS = ["swim_time", "t1_time", "bike_time", "t2_time", "run_time"]


def race_has_splits(db: Session, race_id: int) -> bool:
    """Vrai si au moins un résultat de l'épreuve a un temps intermédiaire (natation, T1, vélo,
    T2 ou course) : sinon la page de classement n'affiche que le temps total (Chantilly 2025
    XXL, environ 80 triathlons dont la source ne publie que le total)."""
    any_split = or_(
        *(valid_time_or_null(getattr(Result, column)).isnot(None) for column in SPLIT_TIME_COLUMNS)
    )
    return bool(
        db.scalar(select(select(Result.id).where(Result.epreuve_id == race_id, any_split).exists()))
    )


def get_result_sort_expression(sort_by: RaceResultSortBy) -> ColumnElement:
    """Retourne l'expression SQL de tri ; les valeurs invalides deviennent NULL."""
    column = getattr(Result, sort_by)
    if sort_by == "clt":
        return valid_rank_or_null(column)
    if sort_by.endswith("_time"):
        return valid_time_or_null(column)
    return column


def public_result(result: Result) -> dict[str, Any]:
    """Ligne de classement telle que publiée : sans lien vers le profil d'un athlète anonyme."""
    return result_to_dict(result) | ({"athlete_id": None} if result.anonyme else {})


@app.get("/races/{race_id}/results", response_model=None)
def get_race_results(
    race_id: int,
    s: str | None = Query(None, description="Sexe : M ou F"),
    categorie: str | None = Query(
        None, description="Catégorie d'âge FFTRI (ex: S3, V1, JU ; SE et VE sans niveau)"
    ),
    q: str | None = Query(None, min_length=2, description="Recherche dans le nom de l'athlète"),
    sort_by: RaceResultSortBy = Query("clt", description="Colonne à trier"),
    order: str = Query("asc", pattern="^(asc|desc)$", description="Ordre de tri : asc ou desc"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
) -> dict[str, Any]:
    query = db.query(Result).filter(Result.epreuve_id == race_id)
    if s:
        query = query.filter(Result.sexe == s.upper())
    if categorie:
        # ancien lien avec la catégorie de la source (« MS3 ») : filtre sur celle-ci
        column = Result.categorie_fftri if categorie in CATEGORY_ORDER else Result.categorie
        query = query.filter(column == categorie)
    if q:
        query = query.filter(Result.nom_athlete.ilike(f"%{q}%"))
    total = query.count()

    # Les valeurs vides (DNF, temps manquants) restent en fin de liste quel que soit
    # l'ordre ; l'id garantit une pagination stable en cas d'égalité.
    sort_expression = get_result_sort_expression(sort_by)
    if sort_by == "clt" and race_id in races_without_time(db, [race_id]):
        # Épreuve sans temps ni classement : participants par ordre alphabétique.
        sort_expression = Result.nom_athlete
    direction = desc if order == "desc" else asc
    query = query.order_by(direction(sort_expression).nulls_last(), Result.id.asc())

    items = [public_result(result) for result in query.offset(offset).limit(limit)]
    has_next = (offset + limit) < total

    return {
        "items": items,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_next": has_next
        }
    }

# Ordre des catégories d'âge FFTRI (categorie_fftri) : jeunes du plus jeune au plus âgé, seniors,
# puis masters ; « SE » et « VE » (sans niveau publié) après leurs niveaux.
CATEGORY_ORDER = [
    "MP", "PO", "PU", "BE", "MI", "CA", "JU",
    "S1", "S2", "S3", "S4", "SE",
    *(f"V{level}" for level in range(1, 11)), "VE",
]


def category_sort_key(category: str) -> tuple[int, str]:
    """Rang d'une catégorie dans CATEGORY_ORDER (inconnue : à la fin, par ordre alphabétique)."""
    if category in CATEGORY_ORDER:
        return (CATEGORY_ORDER.index(category), "")
    return (len(CATEGORY_ORDER), category)


@app.get("/races/{race_id}/categories")
def get_race_categories(race_id: int, db: Session = Depends(get_db)) -> list[str]:
    """Catégories d'âge FFTRI présentes dans les résultats d'une épreuve, dans l'ordre des âges."""
    rows = (
        db.query(Result.categorie_fftri)
        .filter(Result.epreuve_id == race_id, Result.categorie_fftri.isnot(None))
        .distinct()
        .all()
    )
    return sorted((row.categorie_fftri for row in rows), key=category_sort_key)


# ----------------------
# Repères de niveau d'une épreuve
# ----------------------
# Bloc « Repères » de la page classement : temps du vainqueur, du podium (3e), des top 10 %,
# 25 % et 50 %, du dernier classé, du 3e de chaque catégorie, et histogramme des temps ; pour le
# temps total et pour chaque segment. Calculé à la demande sur les classés avec un temps valide
# (ni non-classé, souvent arrêté à l'abandon, ni temps suspect).

# Disciplines dont le classement n'affiche que le temps total (même liste que le front,
# DISCIPLINES_WITHOUT_SPLITS dans triathlon-results/types/result.ts).
DISCIPLINES_WITHOUT_SPLITS = {"aquathlon", "bike&run", "swimrun"}

# Segments repris par discipline : (clé, libellé, colonne). En duathlon, la colonne natation
# contient la première course à pied (ex. 00:14:58 sur un duathlon S). Les transitions sont trop
# courtes pour servir de repère.
SEGMENTS_BY_DISCIPLINE = {
    "triathlon": [("swim", "Natation", "swim_time"), ("bike", "Vélo", "bike_time"),
                  ("run", "Course à pied", "run_time")],
    "duathlon": [("run1", "Course 1", "swim_time"), ("bike", "Vélo", "bike_time"),
                 ("run2", "Course 2", "run_time")],
}

MIN_FOR_HISTOGRAM = 20  # en dessous : pas d'histogramme
HISTOGRAM_MAX_BARS = 25
HISTOGRAM_WIDTHS_MINUTES = [1, 2, 5, 10, 15, 20, 30, 60]


def time_to_seconds(value: str) -> int:
    hours, minutes, seconds = (int(part) for part in value.split(":"))
    return hours * 3600 + minutes * 60 + seconds


def seconds_to_time(value: int) -> str:
    return f"{value // 3600:02d}:{value % 3600 // 60:02d}:{value % 60:02d}"


def percentile_beyond_podium(sorted_times: list[int], share: float) -> int | None:
    """Temps sous lequel se trouvent `share` des classés (comme percentile_disc en SQL), ou None
    quand ce rang tombe dans le podium : avec 15 classés, le « top 10 % » serait le 2e, plus
    rapide que le podium affiché à côté. Top 10 % à partir de 31 classés, top 25 % de 13."""
    rank = math.ceil(share * len(sorted_times))
    return sorted_times[rank - 1] if rank > 3 else None


def histogram(sorted_times: list[int]) -> dict[str, Any]:
    """Barres de largeur ronde (1, 2, 5, 10… minutes), au plus HISTOGRAM_MAX_BARS."""
    first, last = sorted_times[0], sorted_times[-1]
    width_minutes = next(
        (
            width
            for width in HISTOGRAM_WIDTHS_MINUTES
            if (last - first) // (width * 60) + 1 <= HISTOGRAM_MAX_BARS
        ),
        HISTOGRAM_WIDTHS_MINUTES[-1],
    )
    width = width_minutes * 60
    start = first // width * width
    counts = Counter((time - start) // width for time in sorted_times)
    bars = [
        {
            "debut": seconds_to_time(start + index * width),
            "fin": seconds_to_time(start + (index + 1) * width),
            "count": counts.get(index, 0),
        }
        for index in range((last - start) // width + 1)
    ]
    return {"largeur_minutes": width_minutes, "barres": bars}


def segment_stats(
    key: str, label: str, times_by_category: list[tuple[int, tuple[str, str | None] | None]]
) -> dict[str, Any] | None:
    """Repères d'un segment (ou du total) à partir de (temps en secondes, catégorie). La catégorie
    est un couple (catégorie FFTRI, sexe) : le sexe vaut None dans les repères d'un seul sexe."""
    times = sorted(time for time, _ in times_by_category)
    count = len(times)
    if count == 0:
        return None

    def as_time(value: int | None) -> str | None:
        return seconds_to_time(value) if value is not None else None

    by_category: dict[tuple[str, str | None], list[int]] = {}
    for time, category in times_by_category:
        if category:
            by_category.setdefault(category, []).append(time)

    return {
        "key": key,
        "label": label,
        "classes": count,
        "vainqueur": as_time(times[0]),
        "podium": as_time(times[2] if count >= 3 else None),
        "top10": as_time(percentile_beyond_podium(times, 0.10)),
        "top25": as_time(percentile_beyond_podium(times, 0.25)),
        "mediane": as_time(times[math.ceil(0.5 * count) - 1]),
        "dernier": as_time(times[-1]),
        "histogramme": histogram(times) if count >= MIN_FOR_HISTOGRAM else None,
        "categories": [
            {
                "categorie": category,
                "sexe": sexe,
                "classes": len(category_times),
                "troisieme": as_time(
                    sorted(category_times)[2] if len(category_times) >= 3 else None
                ),
            }
            for (category, sexe), category_times in sorted(
                by_category.items(),
                key=lambda item: (category_sort_key(item[0][0]), item[0][1] or ""),
            )
        ],
    }


@app.get("/races/{race_id}/stats")
def get_race_stats(race_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Repères de niveau d'une épreuve : temps total, puis chaque segment quand la page du
    classement l'affiche, pour tous les classés (`segments`) puis par sexe (`par_sexe`, M et F).
    Listes vides pour une épreuve sans temps."""
    race = db.get(Race, race_id)
    if race is None:
        raise HTTPException(status_code=404, detail="Race not found")
    return race_benchmarks(db, race)


def race_benchmarks(db: Session, race: Race) -> dict[str, Any]:
    """Calcul de GET /races/{id}/stats, réutilisé par les tendances (GET /races/{id}/trends)."""
    race_id = race.id
    discipline = (race.type_epreuve or "").removeprefix("cross ")
    columns: list[tuple[str, str, str]] = [("total", "Total", "total_time")]
    if discipline not in DISCIPLINES_WITHOUT_SPLITS and race_has_splits(db, race_id):
        columns += SEGMENTS_BY_DISCIPLINE.get(discipline, [])

    rows = db.execute(
        select(
            Result.categorie_fftri.label("categorie"),
            Result.sexe,
            *(valid_time_or_null(getattr(Result, column)).label(key) for key, _, column in columns),
        ).where(
            Result.epreuve_id == race_id,
            valid_rank_or_null(Result.clt).isnot(None),
            Result.temps_suspect.is_(False),
        )
    ).all()

    def segments_of(selected: list[Any], by_sex: bool) -> list[dict[str, Any]]:
        """by_sex : catégories séparées par sexe (repères de tous les classés : S3 hommes et S3
        femmes, comme les catégories « MS3 » et « FS3 » des sources)."""
        segments = []
        for key, label, _ in columns:
            values = [
                (
                    time_to_seconds(getattr(row, key)),
                    (row.categorie, row.sexe if by_sex and row.sexe in ("M", "F") else None)
                    if row.categorie
                    else None,
                )
                for row in selected
                if getattr(row, key) is not None
            ]
            stats = segment_stats(key, label, values)
            if stats is not None:
                segments.append(stats)
        return segments

    # Tous, puis hommes et femmes séparément : mélangés, le top 10 % et la médiane reflètent
    # surtout les hommes, souvent largement majoritaires.
    return {
        "id": race_id,
        "segments": segments_of(rows, by_sex=True),
        "par_sexe": {
            sexe: segments_of([row for row in rows if row.sexe == sexe], by_sex=False)
            for sexe in "MF"
        },
    }


@app.get("/races/{race_id}/times")
def get_race_times(race_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Temps des classés d'une épreuve, pour le simulateur « Et moi ? » de la page classement :
    le navigateur y place les temps saisis par l'utilisateur, à chaque frappe, sans nouvel appel.

    Mêmes classés que les repères (classés avec un temps, sans temps suspect). `segments` : les
    segments classés (natation, vélo, course à pied ; course 1, vélo, course 2 en duathlon) ;
    `transitions` : T1 et T2, saisissables pour calculer le total mais non classées. Temps en
    secondes (null si absent) ; catégorie d'âge FFTRI (categorie_fftri : S3, V1, JU…)."""
    race = db.get(Race, race_id)
    if race is None:
        raise HTTPException(status_code=404, detail="Race not found")

    discipline = (race.type_epreuve or "").removeprefix("cross ")
    shows_splits = discipline not in DISCIPLINES_WITHOUT_SPLITS and race_has_splits(db, race_id)
    segments = SEGMENTS_BY_DISCIPLINE.get(discipline, []) if shows_splits else []
    transitions = (
        [("t1", "T1", "t1_time"), ("t2", "T2", "t2_time")] if segments else []
    )
    columns = [("total", "Total", "total_time"), *segments, *transitions]

    rows = db.execute(
        select(
            Result.athlete_id,
            Result.nom_athlete,
            Result.equipe,
            Result.anonyme,
            Result.clt,
            Result.sexe,
            Result.categorie_fftri.label("categorie"),
            *(valid_time_or_null(getattr(Result, column)).label(key) for key, _, column in columns),
        )
        .where(
            Result.epreuve_id == race_id,
            valid_rank_or_null(Result.clt).isnot(None),
            Result.temps_suspect.is_(False),
        )
        .order_by(Result.clt, Result.id)
    ).all()

    def seconds(value: str | None) -> int | None:
        return time_to_seconds(value) if value else None

    # Transition que la source ne publie pour aucun classé (T1 à Sainte Aldegonde 2024-2026) :
    # elle est comprise dans un autre segment, le simulateur ne la demande pas (U20).
    published = [key for key, _, _ in transitions if any(getattr(row, key) for row in rows)]
    return {
        "id": race_id,
        "segments": [{"key": key, "label": label} for key, label, _ in segments],
        "transitions": [
            {"key": key, "label": label} for key, label, _ in transitions if key in published
        ],
        "transitions_non_publiees": [
            label for key, label, _ in transitions if key not in published
        ],
        "athletes": [
            {
                # une équipe ou un athlète anonyme n'a pas de profil : pas de lien
                "athlete_id": None if row.equipe or row.anonyme else row.athlete_id,
                "nom": " ".join((row.nom_athlete or "").split()),
                "clt": row.clt,
                "sexe": row.sexe if row.sexe in ("M", "F") else None,
                "categorie": row.categorie,
                **{key: seconds(getattr(row, key)) for key, _, _ in columns},
            }
            for row in rows
        ],
    }


# ----------------------
# Tendances d'une course entre éditions
# ----------------------
# Bloc « Tendances » de la page course : pour chaque discipline et format, médiane et top 10 %
# du temps total, médiane de chaque segment et part de classés, édition par édition. Mêmes
# calculs que les repères (race_benchmarks), sur une épreuve par année.

# Formats sans tendance : plusieurs courses d'âges ou d'équipes différents chaque année,
# dont les médianes ne sont pas comparables d'une édition à l'autre.
FORMATS_WITHOUT_TRENDS = {"JEUNES", "RELAIS"}


def edition_summary(segments: list[dict[str, Any]], participants: int) -> dict[str, Any]:
    """Résumé d'une édition pour un sexe (ou tous) : classés, part de classés, médiane et top
    10 % du temps total, médiane de chaque segment."""
    total = next((segment for segment in segments if segment["key"] == "total"), None)
    classes = total["classes"] if total else 0
    return {
        "participants": participants,
        "classes": classes,
        "taux_classes": round(classes / participants, 3) if participants else None,
        "mediane": total["mediane"] if total else None,
        "top10": total["top10"] if total else None,
        "segments": {
            segment["key"]: segment["mediane"] for segment in segments if segment["key"] != "total"
        },
    }


@app.get("/races/{race_id}/trends")
def get_race_trends(race_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Tendances de la course de l'épreuve `race_id` (même nom), par discipline et format, avec au
    moins deux éditions. Une épreuve par année : celle qui a le plus de résultats, hors
    sous-classement (282 cas avec plusieurs épreuves d'un même format la même année)."""
    race = db.get(Race, race_id)
    if race is None:
        raise HTTPException(status_code=404, detail="Race not found")

    candidates = db.execute(
        select(Race, func.count(Result.id).label("participants"))
        .join(Result, Result.epreuve_id == Race.id)
        .where(
            Race.name_epreuve == race.name_epreuve,
            Race.year_epreuve.isnot(None),
            Race.type_epreuve.isnot(None),
            Race.format_epreuve.isnot(None),
            Race.format_epreuve != "",
            Race.format_epreuve.notin_(FORMATS_WITHOUT_TRENDS),
        )
        .group_by(Race.id)
        .having(func.bool_and(Result.sous_classement.is_(False)))
    ).all()

    # une épreuve par (discipline, format, année) : la plus grande
    chosen: dict[tuple[str, str, str], tuple[Race, int]] = {}
    for candidate, participants in candidates:
        key = (candidate.type_epreuve, candidate.format_epreuve, candidate.year_epreuve)
        if key not in chosen or participants > chosen[key][1]:
            chosen[key] = (candidate, participants)

    series_editions: dict[tuple[str, str], list[tuple[Race, int]]] = {}
    for (discipline, race_format, _), edition in chosen.items():
        series_editions.setdefault((discipline, race_format), []).append(edition)

    series = []
    for (discipline, race_format), editions in series_editions.items():
        if len(editions) < 2:
            continue
        editions.sort(key=lambda edition: edition[0].year_epreuve)
        segment_labels: dict[str, str] = {}
        rows = []
        for edition, participants in editions:
            benchmarks = race_benchmarks(db, edition)
            participants_by_sex = dict(
                db.execute(
                    select(Result.sexe, func.count(Result.id))
                    .where(Result.epreuve_id == edition.id, Result.sexe.in_(["M", "F"]))
                    .group_by(Result.sexe)
                ).all()
            )
            for segment in benchmarks["segments"]:
                if segment["key"] != "total":
                    segment_labels.setdefault(segment["key"], segment["label"])
            rows.append(
                {
                    "year": edition.year_epreuve,
                    "race_id": edition.id,
                    "date": edition.date_epreuve,
                    "tous": edition_summary(benchmarks["segments"], participants),
                    **{
                        sexe: edition_summary(
                            benchmarks["par_sexe"][sexe], participants_by_sex.get(sexe, 0)
                        )
                        for sexe in "MF"
                    },
                }
            )
        # éditions sans aucun temps (liste de participants) : rien à comparer
        rows = [row for row in rows if row["tous"]["mediane"] is not None]
        if len(rows) < 2:
            continue
        series.append(
            {
                "type_epreuve": discipline,
                "format_epreuve": race_format,
                "sort_key": race_format_sort_key(editions[0][0]),
                "segments": [
                    {"key": key, "label": label} for key, label in segment_labels.items()
                ],
                "editions": rows,
            }
        )

    series.sort(key=lambda item: item.pop("sort_key"))
    return {"id": race_id, "name_epreuve": race.name_epreuve, "series": series}


# ----------------------
# Course (événement)
# ----------------------
# La base n'a pas de table « événement » : chaque ligne de `races` est un format. Les formats
# d'une même course sont ceux qui partagent le nom et l'année (ex. Deauville 2022 : XXL, L et M
# sur trois jours). Les épreuves sans résultat (anciennes sources, souvent sans date) sont
# ignorées.
def get_podium_leaders(
    db: Session, race_ids: list[int], women_only: bool = False
) -> dict[int, dict[str, Any]]:
    """Premier classé (ou première femme) de chaque épreuve : {race_id: {athlete_id, ...}}."""
    rank = valid_rank_or_null(Result.clt)
    query = (
        select(
            Result.epreuve_id,
            Result.athlete_id,
            Result.nom_athlete,
            Result.equipe,
            Result.anonyme,
            Result.total_time,
            Result.temps_suspect,
        )
        .where(Result.epreuve_id.in_(race_ids), rank.isnot(None))
        .distinct(Result.epreuve_id)
        .order_by(Result.epreuve_id, rank, Result.id)
    )
    if women_only:
        query = query.where(Result.sexe == "F")

    return {
        row.epreuve_id: {
            # athlète anonyme (transform/retraits.sql) : pas de lien vers un profil
            "athlete_id": None if row.anonyme else row.athlete_id,
            "nom_athlete": " ".join((row.nom_athlete or "").split()) or None,
            "equipe": row.equipe,
            "total_time": row.total_time if is_valid_time(row.total_time) else None,
            "temps_suspect": row.temps_suspect,
        }
        for row in db.execute(query)
    }


@app.get("/races/{race_id}/event")
def get_race_event(race_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Course à laquelle appartient l'épreuve `race_id` : ses formats et ses autres éditions."""
    race = db.get(Race, race_id)
    if race is None:
        raise HTTPException(status_code=404, detail="Race not found")

    same_name = Race.name_epreuve == race.name_epreuve
    # Sans année connue, impossible de retrouver les autres formats : l'épreuve reste seule.
    same_edition = (
        Race.year_epreuve == race.year_epreuve if race.year_epreuve else Race.id == race.id
    )
    has_results = select(Result.id).where(Result.epreuve_id == Race.id).exists()
    siblings = db.scalars(
        select(Race)
        .where(same_name, same_edition, has_results)
        .order_by(Race.date_epreuve, Race.id)
    ).all()
    sibling_ids = [sibling.id for sibling in siblings]

    # Nombre de participants et source de chaque épreuve.
    stats = {
        row.epreuve_id: row
        for row in db.execute(
            select(
                Result.epreuve_id,
                func.count(Result.id).label("participants"),
                func.min(Result.source).label("source"),
            )
            .where(Result.epreuve_id.in_(sibling_ids))
            .group_by(Result.epreuve_id)
        )
    }

    formats = sorted(siblings, key=race_format_sort_key)
    format_ids = [race_format.id for race_format in formats]
    without_time = races_without_time(db, format_ids)
    # Sous-classements (championnat, catégorie…) : résultats déjà comptés dans une autre épreuve.
    sub_rankings = set(
        db.scalars(
            select(Result.epreuve_id)
            .where(Result.epreuve_id.in_(format_ids), Result.sous_classement.is_(True))
            .distinct()
        )
    )
    winners = get_podium_leaders(db, format_ids)
    first_women = get_podium_leaders(db, format_ids, women_only=True)

    participants_total = (
        db.scalar(
            select(func.count(func.distinct(Result.athlete_id))).where(
                Result.epreuve_id.in_(format_ids)
            )
        )
        or 0
    )

    # Autres éditions : une épreuve par année (celle au plus petit id).
    editions = db.execute(
        select(Race.year_epreuve, func.min(Race.id).label("race_id"))
        .where(same_name, Race.year_epreuve.isnot(None), has_results)
        .group_by(Race.year_epreuve)
        .order_by(Race.year_epreuve.desc())
    ).all()

    dates = sorted(f.date_epreuve for f in formats if f.date_epreuve)

    return {
        "id": race.id,
        "name_epreuve": race.name_epreuve,
        "year_epreuve": race.year_epreuve,
        "lieu_epreuve": next(
            (clean_lieu(f.lieu_epreuve) for f in siblings if clean_lieu(f.lieu_epreuve)), None
        ),
        "date_start": dates[0] if dates else race.date_epreuve,
        "date_end": dates[-1] if dates else race.date_epreuve,
        "participants": participants_total,
        "formats": [
            {
                "id": race_format.id,
                "type_epreuve": race_format.type_epreuve,
                "format_epreuve": race_format.format_epreuve,
                "date_epreuve": race_format.date_epreuve,
                "participants": stats[race_format.id].participants,
                "winner": winners.get(race_format.id),
                "first_woman": first_women.get(race_format.id),
                "sans_temps": race_format.id in without_time,
                "sous_classement": race_format.id in sub_rankings,
                "natation_annulee": bool(race_format.natation_annulee),
            }
            for race_format in formats
        ],
        "editions": [
            {"year_epreuve": edition.year_epreuve, "race_id": edition.race_id}
            for edition in editions
        ],
    }


@app.get("/athletes")
def list_athletes(
    q: str | None = Query(None, min_length=2, max_length=100, description="Filtre sur le nom"),
    s: str | None = Query(None, description="Sexe : M ou F"),
    club: str | None = Query(
        None, min_length=2, max_length=100, description="Filtre sur le club actuel"
    ),
    club_exact: bool = Query(
        False, description="Club exactement égal à `club` (lien d'un club de /search)"
    ),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Athlètes (un par unified_id), les plus actifs d'abord, filtrables par nom (mêmes règles
    que /search), par sexe et par club : le club contient les mots saisis, ou avec club_exact
    est exactement `club` (un club trouvé par /search ou /suggest, qui annonce ce nombre
    d'athlètes). Les fonctions utilisées sont définies plus bas (Recherche)."""
    words = search_words(q) if q else []
    page = search_athletes_page(
        db,
        words,
        limit,
        offset,
        sexe=s.upper() if s else None,
        club_words=search_words(club) if club and not club_exact else None,
        exact_club=club if club_exact else None,
    )
    return {"items": page["items"], "pagination": pagination(page["total"], limit, offset)}

# ----------------------
# Athlètes
# ----------------------
def athlete_results(athlete_id: int) -> Select:
    """Résultats individuels d'un athlète (athlete_id = unified_id) ; les résultats d'équipe
    (bike&run, relais) ne sont rattachés à aucune personne, et ceux d'un sous-classement sont
    déjà comptés dans une autre épreuve du même jour. Un athlète anonyme (nom retiré à sa
    demande, transform/retraits.sql) n'en a aucun : pas de profil, de duel, de rivaux ni de
    courses à venir."""
    return select(Result).where(
        Result.athlete_id == athlete_id,
        Result.equipe.is_(False),
        Result.sous_classement.is_(False),
        Result.anonyme.is_(False),
    )


def result_to_dict(result: Result) -> dict[str, Any]:
    return {column.name: getattr(result, column.name) for column in Result.__table__.columns}


def most_common(values: list[str | None]) -> str | None:
    """Valeur non vide la plus fréquente (la première rencontrée en cas d'égalité)."""
    counter = Counter(value for value in values if value)
    return counter.most_common(1)[0][0] if counter else None


def is_valid_time(value: str | None) -> bool:
    """Équivalent Python de valid_time_or_null."""
    return (
        value is not None
        and re.fullmatch(VALID_TIME_PATTERN, value) is not None
        and value != ZERO_TIME
    )


def classes_count(db: Session, race_ids: list[int]) -> dict[int, int]:
    """Nombre de classés (rang valide) de chaque épreuve : dénominateur de la place."""
    if not race_ids:
        return {}
    rows = db.execute(
        select(Result.epreuve_id, func.count(valid_rank_or_null(Result.clt)))
        .where(Result.epreuve_id.in_(race_ids))
        .group_by(Result.epreuve_id)
    ).all()
    return {race_id: count for race_id, count in rows}


def get_best_times(results: list[Result], db: Session) -> list[dict[str, Any]]:
    """Meilleur temps total par discipline et format, parmi les résultats classés : le temps d'un
    non-classé est souvent celui de son abandon (00:32:50 sur un M à Bordeaux 2018). Un temps
    suspect (probable erreur de la source) n'est pas pris non plus. Même ordre que la progression :
    disciplines de la page d'accueil, puis formats du plus court au plus long (XS → XXL), puis
    Jeunes et Relais. Chaque record donne sa place sur le nombre de classés de l'épreuve, comme
    l'historique et la progression (U23)."""
    best: dict[tuple[str, str], Result] = {}
    for result in results:
        if not is_valid_time(result.total_time) or not is_valid_rank(result.clt):
            continue
        if result.temps_suspect:
            continue
        key = (result.type_epreuve or "", result.format_epreuve or "")
        if key not in best or result.total_time < best[key].total_time:
            best[key] = result

    classes_by_race = classes_count(db, [result.epreuve_id for result in best.values()])

    return [
        {
            "type_epreuve": result.type_epreuve,
            "format_epreuve": result.format_epreuve,
            "total_time": result.total_time,
            "epreuve_id": result.epreuve_id,
            "name_epreuve": result.name_epreuve,
            "date_epreuve": result.date_epreuve,
            "clt": result.clt,
            "classes": classes_by_race.get(result.epreuve_id, 0),
            # record de duathlon couru à la place d'un triathlon (natation annulée, D14)
            "natation_annulee": bool(result.race and result.race.natation_annulee),
        }
        for result in sorted(
            best.values(),
            key=lambda result: (
                discipline_sort_key(result.type_epreuve),
                format_sort_key(result.format_epreuve),
            ),
        )
    ]


@app.get("/athletes/{athlete_id}")
def get_athlete(athlete_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Profil consolidé d'un athlète (athlete_id = unified_id), calculé sur ses résultats."""
    results = list(db.scalars(athlete_results(athlete_id)).all())
    # Le club est le même sur toutes les lignes de l'athlète : celui de sa course la plus récente
    # (transform/athletes_club.sql). Même ordre que la liste des athlètes, pour que les rares
    # égalités restantes (athlète sans résultat qui donne un club) soient tranchées pareil.
    athlete_rows = (
        db.query(Athlete.nom, Athlete.club)
        .filter(Athlete.unified_id == athlete_id)
        .order_by(Athlete.id)
        .all()
    )
    if not results:  # aucun résultat individuel (ex. équipe de bike&run)
        raise HTTPException(status_code=404, detail="Athlete not found")

    names = [result.nom_athlete for result in results] or [row.nom for row in athlete_rows]
    name = most_common(names)
    ranks = [result.clt for result in results if is_valid_rank(result.clt)]
    years = sorted({result.year_epreuve for result in results if result.year_epreuve})
    disciplines = Counter(result.type_epreuve for result in results if result.type_epreuve)

    return {
        "id": athlete_id,
        # Certaines sources contiennent des espaces doubles dans les noms.
        "nom": " ".join(name.split()) if name else None,
        "club": most_common([row.club for row in athlete_rows]),
        # La colonne sexe n'est fiable que pour M/F (voir frontend.md, points connus).
        "sexe": most_common([r.sexe for r in results if r.sexe in ("M", "F")]),
        "nb_races": len(results),
        "nb_podiums": sum(1 for rank in ranks if rank <= 3),
        "nb_top10": sum(1 for rank in ranks if rank <= 10),
        "best_rank": min(ranks, default=None),
        "seasons": list(reversed(years)),
        "disciplines": [
            {"type_epreuve": type_epreuve, "count": count}
            for type_epreuve, count in disciplines.most_common()
        ],
        "best_times": get_best_times(results, db),
    }


AthleteResultSortBy = Literal["date_epreuve", "clt", "total_time"]


# ----------------------
# Progression d'un athlète
# ----------------------
# Bloc « Progression » du profil : pour chaque discipline et format couru au moins deux fois,
# une ligne par course classée (temps total et segments, place, classement en %, médiane de
# l'épreuve et écart à cette médiane), dans l'ordre chronologique. Le front en tire les
# graphiques par segment et la comparaison des éditions d'une même course.


@app.get("/athletes/{athlete_id}/progression")
def get_athlete_progression(athlete_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Courses classées de l'athlète par discipline et format (au moins deux), sans résultats
    d'équipe, sous-classements, temps suspects, ni formats Jeunes et Relais."""
    if not db.scalar(select(athlete_results(athlete_id).exists())):
        raise HTTPException(status_code=404, detail="Athlete not found")

    rows = db.execute(
        select(
            Result.epreuve_id,
            Result.name_epreuve,
            Result.date_epreuve,
            Result.year_epreuve,
            Result.type_epreuve,
            Result.format_epreuve,
            Result.clt,
            Result.segments_retires,
            valid_time_or_null(Result.total_time).label("total"),
            *(
                valid_time_or_null(getattr(Result, column)).label(column)
                for column in ("swim_time", "bike_time", "run_time")
            ),
        ).where(
            Result.athlete_id == athlete_id,
            Result.equipe.is_(False),
            Result.sous_classement.is_(False),
            Result.temps_suspect.is_(False),
            valid_rank_or_null(Result.clt).isnot(None),
            Result.type_epreuve.isnot(None),
            Result.format_epreuve.isnot(None),
            Result.format_epreuve != "",
            Result.format_epreuve.notin_(FORMATS_WITHOUT_TRENDS),
        )
    ).all()
    race_ids = {row.epreuve_id for row in rows}

    # Par épreuve : nombre de classés et médiane du temps total (mêmes règles que les
    # repères : classés avec un temps valide, sans temps suspect).
    benchmark_time = case(
        (
            and_(
                valid_rank_or_null(Result.clt).isnot(None),
                Result.temps_suspect.is_(False),
            ),
            valid_time_or_null(Result.total_time),
        )
    )
    race_stats = {
        row.epreuve_id: row
        for row in db.execute(
            select(
                Result.epreuve_id,
                func.count(valid_rank_or_null(Result.clt)).label("classes"),
                func.percentile_disc(0.5).within_group(benchmark_time).label("mediane"),
            )
            .where(Result.epreuve_id.in_(race_ids))
            .group_by(Result.epreuve_id)
        )
    }
    # épreuves dont le classement affiche les segments (comme race_has_splits)
    any_split = or_(
        *(valid_time_or_null(getattr(Result, column)).isnot(None) for column in SPLIT_TIME_COLUMNS)
    )
    races_with_splits = set(
        db.scalars(
            select(Result.epreuve_id).where(Result.epreuve_id.in_(race_ids), any_split).distinct()
        )
    )

    series: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        discipline = row.type_epreuve.removeprefix("cross ")
        shows_splits = (
            row.epreuve_id in races_with_splits and discipline not in DISCIPLINES_WITHOUT_SPLITS
        )
        segment_columns = SEGMENTS_BY_DISCIPLINE.get(discipline, []) if shows_splits else []
        stats = race_stats[row.epreuve_id]
        gap = (
            time_to_seconds(row.total) - time_to_seconds(stats.mediane)
            if row.total and stats.mediane
            else None
        )
        item = series.setdefault(
            (row.type_epreuve, row.format_epreuve),
            {
                "type_epreuve": row.type_epreuve,
                "format_epreuve": row.format_epreuve,
                "segments": {},
                "courses": [],
            },
        )
        for key, label, _ in segment_columns:
            item["segments"].setdefault(key, label)
        item["courses"].append(
            {
                "race_id": row.epreuve_id,
                "name_epreuve": row.name_epreuve,
                "date": row.date_epreuve,
                "year": row.year_epreuve,
                "total": row.total,
                "segments": {
                    key: getattr(row, column)
                    for key, _, column in segment_columns
                    if getattr(row, column) is not None
                },
                # temps intermédiaires de la source retirés car incohérents (D12)
                "segments_retires": bool(row.segments_retires),
                "clt": row.clt,
                "classes": stats.classes,
                "pourcentage": round(row.clt / stats.classes, 4) if stats.classes else None,
                "mediane": stats.mediane,
                "ecart_mediane": gap,
            }
        )

    result = []
    for item in series.values():
        if len(item["courses"]) < 2:
            continue
        item["courses"].sort(key=lambda course: (course["date"] or course["year"] or ""))
        # courses faites au moins deux fois (années différentes) : comparaison « même course »
        years_by_name: dict[str, set[str]] = {}
        for course in item["courses"]:
            years_by_name.setdefault(course["name_epreuve"], set()).add(course["year"])
        item["memes_courses"] = sorted(
            (
                {"name_epreuve": name, "editions": len(years)}
                for name, years in years_by_name.items()
                if len(years) >= 2
            ),
            key=lambda repeated: (-repeated["editions"], repeated["name_epreuve"]),
        )
        item["segments"] = [{"key": key, "label": label} for key, label in item["segments"].items()]
        result.append(item)

    # même ordre sur tous les profils : disciplines de la page d'accueil, puis formats du plus
    # court au plus long (XS, S, M, L, XL, XXL) ; le front affiche d'abord le plus couru
    result.sort(
        key=lambda item: (
            discipline_sort_key(item["type_epreuve"]),
            format_sort_key(item["format_epreuve"]),
        )
    )
    return {"id": athlete_id, "series": result}


@app.get("/athletes/{athlete_id}/results")
def get_athlete_results(
    athlete_id: int,
    year_epreuve: str | None = Query(None),
    type_epreuve: str | None = Query(None),
    format_epreuve: str | None = Query(None),
    sort_by: AthleteResultSortBy = Query("date_epreuve", description="Colonne à trier"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Ordre de tri : asc ou desc"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
) -> dict[str, Any]:
    """Historique d'un athlète, avec le nombre de participants et de classés de chaque
    épreuve."""
    athlete_result = aliased(Result, athlete_results(athlete_id).subquery())

    filters = []
    if year_epreuve:
        filters.append(athlete_result.year_epreuve == year_epreuve)
    if type_epreuve:
        filters.append(athlete_result.type_epreuve == type_epreuve.lower())
    if format_epreuve:
        filters.append(athlete_result.format_epreuve == format_epreuve.upper())

    total = db.scalar(select(func.count()).select_from(athlete_result).where(*filters)) or 0

    field = aliased(Result)
    participants = (
        select(func.count(field.id))
        .where(field.epreuve_id == athlete_result.epreuve_id)
        .correlate_except(field)
        .scalar_subquery()
    )
    # classés (rang valide) : dénominateur de la place, comme la progression (« 140 / 445 » et
    # non « 140 / 465 » avec les non-classés, U22)
    classes = (
        select(func.count(valid_rank_or_null(field.clt)))
        .where(field.epreuve_id == athlete_result.epreuve_id)
        .correlate_except(field)
        .scalar_subquery()
    )

    sort_column = getattr(athlete_result, sort_by)
    if sort_by == "clt":
        sort_column = valid_rank_or_null(sort_column)
    elif sort_by == "total_time":
        sort_column = valid_time_or_null(sort_column)
    direction = desc if order == "desc" else asc

    rows = db.execute(
        select(
            athlete_result,
            participants,
            classes,
            # natation probablement annulée (D14) : l'historique le dit à côté du format
            select(Race.natation_annulee)
            .where(Race.id == athlete_result.epreuve_id)
            .scalar_subquery(),
        )
        .where(*filters)
        .order_by(direction(sort_column).nulls_last(), athlete_result.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return {
        "items": [
            {
                **result_to_dict(result),
                "participants": count,
                "classes": ranked,
                "natation_annulee": bool(swim_cancelled),
            }
            for result, count, ranked, swim_cancelled in rows
        ],
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_next": (offset + limit) < total,
        },
    }

@app.get("/athletes/{athlete_id}/races")
def get_athlete_races(
    athlete_id: int,
    year_epreuve: str | None = Query(None),
    type_epreuve: str | None = Query(None),
    format_epreuve: str | None = Query(None),
    sort_by: str | None = Query(None, description="Colonne à trier (ex: date_epreuve)"),
    order: str = Query("desc", regex="^(asc|desc)$", description="Ordre de tri : asc ou desc"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    filters = [Result.athlete_id == athlete_id, Result.anonyme.is_(False)]

    if year_epreuve:
        filters.append(Result.year_epreuve == year_epreuve)
    if type_epreuve:
        filters.append(Result.type_epreuve == type_epreuve.lower())
    if format_epreuve:
        filters.append(Result.format_epreuve == format_epreuve.upper())

    count_stmt = select(func.count()).select_from(Result).where(*filters)
    total = db.scalar(count_stmt) or 0

    order_func = desc if order.lower() == "desc" else asc

    # Application du tri selon sort_by
    if sort_by == "date_epreuve":
        order_criteria = order_func(Result.date_epreuve)
    else:
        # Tri par défaut si aucun sort_by reconnu n'est spécifié
        order_criteria = order_func(Result.id)

    stmt = (
        select(Result.name_epreuve)
        .where(*filters)
        .order_by(order_criteria, order_func(Result.year_epreuve))
        .offset(offset)
        .limit(limit)
    )
    items = db.scalars(stmt).all()
    has_next = (offset + limit) < total

    return {
        "items": items,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_next": has_next
        }
    }

# ----------------------
# Recherche globale
# ----------------------
SearchType = Literal["all", "athletes", "races", "clubs"]
MAX_SEARCH_WORDS = 6


def search_words(q: str) -> list[str]:
    """Mots de la recherche, en minuscules (les accents sont retirés côté SQL). Tirets,
    apostrophes et virgules séparent les mots, comme dans la clé des athlètes
    (transform/athletes.sql) : « jean-marc » cherche « jean » et « marc »."""
    words = re.split(r"[-‐‑‒–—−'‘’_,\s]+", q.lower())
    return [word for word in words if word][:MAX_SEARCH_WORDS]


def contains_word(column: ColumnElement, word: str) -> ColumnElement:
    """`column` contient `word` (sans tenir compte des accents ; % et _ pris littéralement)."""
    escaped = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.like("%" + func.unaccent(escaped) + "%", escape="\\")


MIN_CLUB_ATHLETES = 3


def club_key() -> ColumnElement:
    """Club d'un athlète comparé aux mots cherchés, comme la clé des athlètes : minuscules, sans
    accents, tirets et apostrophes comme des espaces (« d'hazebrouck » trouve « D`HAZEBROUCK »)."""
    return func.regexp_replace(
        func.lower(func.unaccent(Athlete.club)), "[-‐‑‒–—−'‘’`_,[:space:]]+", " ", "g"
    )


def search_clubs(
    db: Session, words: list[str], limit: int, offset: int = 0, with_total: bool = True
) -> dict[str, Any]:
    """Clubs dont le nom contient tous les mots, ceux qui ont le plus d'athlètes d'abord. Un club
    compte les athlètes dont c'est le club actuel (transform/athletes_club.sql), comme le filtre
    `club` de /athletes vers lequel mène chaque club. Utilisé par /search et /suggest."""
    clubs = (
        select(Athlete.club, func.count().label("nb_athletes"))
        .where(
            Athlete.id == Athlete.unified_id,  # une ligne par athlète
            Athlete.nb_races.isnot(None),  # athlètes avec des résultats, comme /athletes
            Athlete.club.isnot(None),
            *(contains_word(club_key(), word) for word in words),
        )
        .group_by(Athlete.club)
        # moins de 3 athlètes : surtout des fautes de frappe ou des noms d'équipiers écrits dans
        # la case club (« BASGURBOGA Rose / MARTIN Marie christine / »)
        .having(func.count() >= MIN_CLUB_ATHLETES)
        .subquery()
    )
    total = (db.scalar(select(func.count()).select_from(clubs)) or 0) if with_total else None
    rows = db.execute(
        select(clubs)
        .order_by(clubs.c.nb_athletes.desc(), clubs.c.club)
        .offset(offset)
        .limit(limit)
    ).all()
    items = [{"club": row.club, "nb_athletes": row.nb_athletes} for row in rows]
    return {"items": items, "total": total}


def search_athletes_page(
    db: Session,
    words: list[str],
    limit: int,
    offset: int,
    sexe: str | None = None,
    with_total: bool = True,
    club_words: list[str] | None = None,
    exact_club: str | None = None,
) -> dict[str, Any]:
    """Athlètes (un par unified_id) dont le nom contient tous les mots — tous les athlètes si
    `words` est vide —, les plus actifs d'abord. Utilisé par /search, /athletes et /suggest
    (sans `total`, `with_total=False`, pour éviter la requête de comptage).

    `club_words` : le club contient aussi tous ces mots (« vendome tri » trouve « VENDOME
    TRIATHLON »). C'est le club actuel, celui affiché dans la liste et sur le profil :
    transform/athletes_club.sql l'écrit sur toutes les lignes de l'athlète. Il est lu sur la
    ligne de référence de l'athlète (id = unified_id), comme dans search_clubs.

    `exact_club` : le club est exactement celui-ci. Un club trouvé par search_clubs mène à
    cette liste, qui compte le même nombre d'athlètes (« LILLE TRIATHLON » : 469 ; avec
    `club_words`, 475, car « US LILLE TRIATHLON »… contiennent aussi les mots)."""
    # nb_races n'est renseigné que pour les athlètes ayant des résultats
    # (transform/nb_races.sql) : on écarte les autres (souvent des équipes de relais).
    # athlète anonyme (nom retiré à sa demande, transform/retraits.sql) : jamais listé
    athlete_filter = [Athlete.anonyme.is_(False), *([Athlete.sexe == sexe] if sexe else [])]
    club_conditions = [contains_word(club_key(), word) for word in club_words or []]
    if exact_club is not None:
        club_conditions.append(Athlete.club == exact_club)
    club_filter = (
        [
            Athlete.unified_id.in_(
                select(Athlete.id).where(Athlete.id == Athlete.unified_id, *club_conditions)
            )
        ]
        if club_conditions
        else []
    )
    if words or club_filter:
        # Un même athlète a plusieurs lignes (variantes du nom) : on cherche dans toutes.
        matching = (
            select(Athlete.unified_id, func.max(Athlete.nb_races).label("nb_races"))
            .where(
                *athlete_filter,
                *club_filter,
                *(contains_word(Athlete.athlete_key, word) for word in words),
            )
            .group_by(Athlete.unified_id)
            .having(func.max(Athlete.nb_races).isnot(None))
            .subquery()
        )
    else:
        # Sans recherche, la ligne de référence (id = unified_id) suffit : beaucoup plus rapide.
        matching = (
            select(Athlete.unified_id, Athlete.nb_races)
            .where(Athlete.id == Athlete.unified_id, Athlete.nb_races.isnot(None), *athlete_filter)
            .subquery()
        )
    total = (db.scalar(select(func.count()).select_from(matching)) or 0) if with_total else None
    ids = db.scalars(
        select(matching.c.unified_id)
        .order_by(matching.c.nb_races.desc().nulls_last(), matching.c.unified_id)
        .offset(offset)
        .limit(limit)
    ).all()

    # Nom et club : lignes `athletes` du même athlète ; nombre de courses et dernière saison :
    # résultats, comme sur le profil.
    identities: dict[int, list[Any]] = {athlete_id: [] for athlete_id in ids}
    for row in db.execute(
        select(Athlete.unified_id, Athlete.nom, Athlete.club)
        .where(Athlete.unified_id.in_(ids))
        .order_by(Athlete.id)  # même ordre que le profil (get_athlete)
    ):
        identities[row.unified_id].append(row)

    activity = {
        row.athlete_id: row
        for row in db.execute(
            select(
                Result.athlete_id,
                func.count(Result.id).label("nb_races"),
                func.max(Result.year_epreuve).label("last_season"),
            )
            .where(
                Result.athlete_id.in_(ids),
                Result.equipe.is_(False),
                Result.sous_classement.is_(False),
            )
            .group_by(Result.athlete_id)
        )
    }

    items = []
    for athlete_id in ids:
        name = most_common([row.nom for row in identities[athlete_id]])
        stats = activity.get(athlete_id)
        items.append(
            {
                "id": athlete_id,
                "nom": " ".join(name.split()) if name else None,
                "club": most_common([row.club for row in identities[athlete_id]]),
                "nb_races": stats.nb_races if stats else 0,
                "last_season": stats.last_season if stats else None,
            }
        )
    return {"items": items, "total": total}


def format_sort_key(format_epreuve: str | None) -> tuple[int, str]:
    """Clé de tri des formats : XS, S, M, L, XL, XXL, puis les autres par ordre alphabétique
    (JEUNES, RELAIS), puis les formats inconnus."""
    if format_epreuve in FORMAT_DISPLAY_ORDER:
        return FORMAT_DISPLAY_ORDER.index(format_epreuve), ""
    if format_epreuve is None:
        return len(FORMAT_DISPLAY_ORDER) + 1, ""
    return len(FORMAT_DISPLAY_ORDER), format_epreuve


def discipline_sort_key(type_epreuve: str | None) -> tuple[int, str]:
    """Clé de tri des disciplines : ordre de la page d'accueil, puis les autres par ordre
    alphabétique, puis les disciplines inconnues."""
    if type_epreuve in DISCIPLINE_DISPLAY_ORDER:
        return DISCIPLINE_DISPLAY_ORDER.index(type_epreuve), ""
    if type_epreuve is None:
        return len(DISCIPLINE_DISPLAY_ORDER) + 1, ""
    return len(DISCIPLINE_DISPLAY_ORDER), type_epreuve


def race_format_sort_key(race: "Race") -> tuple[Any, ...]:
    """Ordre des formats sur la page d'une course, identique d'une édition à l'autre :
    discipline (ordre de la page d'accueil), format (XS → XXL, JEUNES, RELAIS), puis date et
    nom d'origine de l'épreuve pour départager deux épreuves de même discipline et format
    (l'id change à chaque reconstruction de la base : il ne sert qu'en dernier recours)."""
    return (
        discipline_sort_key(race.type_epreuve),
        format_sort_key(race.format_epreuve),
        race.date_epreuve or "",
        race.format_initial or "",
        race.id,
    )


def race_filters(
    words: list[str],
    year: str | None = None,
    type_epreuve: str | None = None,
    format_epreuve: str | None = None,
) -> list[ColumnElement[bool]]:
    """Conditions sur une épreuve communes à /search, /events et /courses : chaque mot dans le
    nom ou le lieu (sans accents ni casse), année, discipline et format exacts."""
    normalized_name = func.unaccent(func.lower(Race.name_epreuve))
    normalized_place = func.unaccent(func.lower(func.coalesce(Race.lieu_epreuve, "")))
    filters: list[ColumnElement[bool]] = [
        or_(contains_word(normalized_name, word), contains_word(normalized_place, word))
        for word in words
    ]
    if year:
        filters.append(Race.year_epreuve == year)
    if type_epreuve:
        filters.append(Race.type_epreuve == type_epreuve)
    if format_epreuve:
        filters.append(Race.format_epreuve == format_epreuve)
    return filters


def search_races_page(
    db: Session,
    words: list[str],
    limit: int,
    offset: int,
    year: str | None = None,
    type_epreuve: str | None = None,
    format_epreuve: str | None = None,
) -> dict[str, Any]:
    """Courses (nom + année, comme /races/{id}/event) dont chaque mot se trouve dans le nom
    ou dans le lieu (« carcassonne », « triathlon ardres », un code postal « 62610 ») — toutes
    si `words` est vide —, les plus récentes d'abord. Les épreuves sans résultat sont ignorées.
    Utilisé par /search et /events."""
    has_results = select(Result.id).where(Result.epreuve_id == Race.id).exists()
    filters = [has_results, *race_filters(words, year, type_epreuve, format_epreuve)]
    events = (
        select(
            Race.name_epreuve,
            Race.year_epreuve,
            func.min(Race.date_epreuve).label("date_start"),
            func.max(Race.date_epreuve).label("date_end"),
            func.max(Race.lieu_epreuve).label("lieu_epreuve"),
            func.array_agg(func.distinct(Race.type_epreuve)).label("types"),
            # Même règle que les éditions de /races/{id}/event : l'épreuve au plus petit id.
            func.min(Race.id).label("race_id"),
        )
        .where(*filters)
        .group_by(Race.name_epreuve, Race.year_epreuve)
        .subquery()
    )
    total = db.scalar(select(func.count()).select_from(events)) or 0
    rows = db.execute(
        select(events)
        .order_by(events.c.date_end.desc().nulls_last(), events.c.race_id)
        .offset(offset)
        .limit(limit)
    ).all()

    items = [
        {
            "id": row.race_id,
            "name_epreuve": row.name_epreuve,
            "year_epreuve": row.year_epreuve,
            "date_start": row.date_start,
            "date_end": row.date_end,
            "lieu_epreuve": clean_lieu(row.lieu_epreuve),
            "types": sorted(t for t in row.types if t),
        }
        for row in rows
    ]
    return {"items": items, "total": total}


@app.get("/search")
def search(
    q: str = Query(..., min_length=2, max_length=100, description="Texte recherché"),
    type: SearchType = Query("all", description="all, athletes, races ou clubs"),
    limit: int = Query(6, ge=1, le=50),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Recherche d'athlètes et de courses par nom : tous les mots doivent apparaître, dans
    n'importe quel ordre, sans tenir compte des majuscules ni des accents. Aussi les clubs dont
    le nom contient les mots (type=all ou clubs), ceux qui ont le plus d'athlètes d'abord."""
    words = search_words(q)
    if not words:
        raise HTTPException(status_code=422, detail="Recherche vide")

    response: dict[str, Any] = {"q": q, "type": type, "limit": limit, "offset": offset}
    if type in ("all", "athletes"):
        response["athletes"] = search_athletes_page(db, words, limit, offset)
    if type in ("all", "races"):
        response["races"] = search_races_page(db, words, limit, offset)
    if type in ("all", "clubs"):
        response["clubs"] = search_clubs(db, words, limit, offset)
    return response


# ----------------------
# Listes (pages Courses et Athlètes)
# ----------------------
def pagination(total: int, limit: int, offset: int) -> dict[str, Any]:
    return {"total": total, "limit": limit, "offset": offset, "has_next": (offset + limit) < total}


@app.get("/events")
def list_events(
    q: str | None = Query(
        None, min_length=2, max_length=100, description="Filtre sur le nom ou la ville"
    ),
    year: str | None = Query(None, pattern=r"^\d{4}$", description="Année (ex: 2024)"),
    type_epreuve: str | None = Query(None, description="Discipline (ex: triathlon)"),
    format_epreuve: str | None = Query(None, description="Format (ex: M), colonne format_epreuve"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Liste des courses (nom + année), les plus récentes d'abord, filtrables par nom ou ville
    (mêmes règles que /search : chaque mot dans le nom ou le lieu, sans accents ni casse), avec
    les années, disciplines et formats disponibles pour les filtres."""
    page = search_races_page(
        db,
        search_words(q) if q else [],
        limit,
        offset,
        year=year,
        type_epreuve=type_epreuve,
        format_epreuve=format_epreuve,
    )

    return {
        "items": page["items"],
        "pagination": pagination(page["total"], limit, offset),
        "filters": race_filter_options(db),
    }


def race_filter_options(db: Session) -> dict[str, list[str]]:
    """Années, disciplines et formats proposés par les filtres de la liste des courses
    (épreuves avec au moins un résultat)."""
    has_results = select(Result.id).where(Result.epreuve_id == Race.id).exists()
    years = db.scalars(
        select(Race.year_epreuve)
        .where(has_results, Race.year_epreuve.isnot(None))
        .distinct()
        .order_by(Race.year_epreuve.desc())
    ).all()
    types = db.scalars(
        select(Race.type_epreuve)
        .where(has_results, Race.type_epreuve.isnot(None), Race.type_epreuve != "")
        .distinct()
        .order_by(Race.type_epreuve)
    ).all()
    formats = db.scalars(
        select(Race.format_epreuve)
        .where(has_results, Race.format_epreuve.isnot(None), Race.format_epreuve != "")
        .distinct()
    ).all()

    return {
        "years": list(years),
        "types": list(types),
        "formats": sorted(formats, key=format_sort_key),
    }


def courses_page(
    db: Session,
    words: list[str],
    limit: int,
    offset: int,
    year: str | None = None,
    type_epreuve: str | None = None,
    format_epreuve: str | None = None,
    with_total: bool = True,
) -> dict[str, Any]:
    """Courses (une ligne par nom) dont une épreuve répond aux filtres, avec toutes leurs
    éditions : voir /courses. Utilisé par /courses et /suggest (sans `total`)."""
    has_results = select(Result.id).where(Result.epreuve_id == Race.id).exists()
    filters = race_filters(words, year, type_epreuve, format_epreuve)
    # éditions qui répondent aux filtres
    matching = (
        select(
            Race.name_epreuve,
            Race.year_epreuve,
            func.min(Race.date_epreuve).label("date_start"),
            func.max(Race.date_epreuve).label("date_end"),
            func.max(Race.lieu_epreuve).label("lieu_epreuve"),
            func.min(Race.id).label("race_id"),
        )
        .where(has_results, *filters)
        .group_by(Race.name_epreuve, Race.year_epreuve)
        .subquery()
    )
    # par course, l'édition qui répond la plus récente
    latest = (
        select(matching)
        .distinct(matching.c.name_epreuve)
        .order_by(
            matching.c.name_epreuve,
            matching.c.date_end.desc().nulls_last(),
            matching.c.year_epreuve.desc(),
        )
        .subquery()
    )
    total = (db.scalar(select(func.count()).select_from(latest)) or 0) if with_total else None
    rows = db.execute(
        select(latest)
        .order_by(latest.c.date_end.desc().nulls_last(), latest.c.name_epreuve)
        .offset(offset)
        .limit(limit)
    ).all()

    # toutes les éditions et disciplines des courses de la page
    names = [row.name_epreuve for row in rows]
    editions: dict[str, list[dict[str, Any]]] = {name: [] for name in names}
    types: dict[str, set[str]] = {name: set() for name in names}
    if names:
        edition_rows = db.execute(
            select(
                Race.name_epreuve,
                Race.year_epreuve,
                func.max(Race.date_epreuve).label("date_end"),
                func.min(Race.id).label("race_id"),
                func.array_agg(func.distinct(Race.type_epreuve)).label("types"),
            )
            .where(has_results, Race.name_epreuve.in_(names))
            .group_by(Race.name_epreuve, Race.year_epreuve)
            .order_by(
                Race.name_epreuve,
                func.max(Race.date_epreuve).desc().nulls_last(),
                Race.year_epreuve.desc(),
            )
        ).all()
        for edition in edition_rows:
            editions[edition.name_epreuve].append(
                {"id": edition.race_id, "year_epreuve": edition.year_epreuve}
            )
            types[edition.name_epreuve].update(t for t in edition.types if t)

    def edition_id(name: str, year: str, fallback: int) -> int:
        """Id de l'édition parmi toutes ses épreuves (pas seulement celles qui répondent)."""
        return next(
            (item["id"] for item in editions[name] if item["year_epreuve"] == year), fallback
        )

    items = [
        {
            "name_epreuve": row.name_epreuve,
            "lieu_epreuve": clean_lieu(row.lieu_epreuve),
            "types": sorted(types[row.name_epreuve], key=discipline_sort_key),
            "edition": {
                "id": edition_id(row.name_epreuve, row.year_epreuve, row.race_id),
                "year_epreuve": row.year_epreuve,
                "date_start": row.date_start,
                "date_end": row.date_end,
            },
            "editions": editions[row.name_epreuve],
        }
        for row in rows
    ]
    return {"items": items, "total": total}


@app.get("/courses")
def list_courses(
    q: str | None = Query(
        None, min_length=2, max_length=100, description="Filtre sur le nom ou la ville"
    ),
    year: str | None = Query(None, pattern=r"^\d{4}$", description="Année (ex: 2024)"),
    type_epreuve: str | None = Query(None, description="Discipline (ex: triathlon)"),
    format_epreuve: str | None = Query(None, description="Format (ex: M), colonne format_epreuve"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Liste des courses, une ligne par course (même nom) et non par édition (U13 du retour
    utilisateur du 23/11/2026 : « Triathlon de Beauvais » occupait 9 lignes).

    Mêmes filtres que /events, appliqués aux épreuves : une course apparaît si l'une de ses
    éditions a une épreuve qui y répond. `edition` est l'édition la plus récente qui répond aux
    filtres (lien principal, date, lieu) ; `editions` liste toutes les éditions de la course,
    de la plus récente à la plus ancienne, et `types` toutes ses disciplines. Courses triées
    par la date de `edition`, la plus récente d'abord. Une édition = nom + année, représentée
    par son épreuve au plus petit id, toutes épreuves confondues (l'id de la page course
    canonique, comme les éditions de /races/{id}/event)."""
    page = courses_page(
        db, search_words(q) if q else [], limit, offset, year, type_epreuve, format_epreuve
    )
    return {
        "items": page["items"],
        "pagination": pagination(page["total"], limit, offset),
        "filters": race_filter_options(db),
    }


SuggestType = Literal["all", "athletes", "courses", "clubs"]


@app.get("/suggest")
def suggest(
    q: str = Query(..., min_length=2, max_length=100, description="Texte saisi"),
    type: SuggestType = Query(
        "all",
        description="all, athletes (page Athlètes), courses (page Courses) ou clubs (champ "
        "Club de la page Athlètes)",
    ),
    s: Literal["M", "F"] | None = Query(None, description="Sexe des athlètes (page Athlètes)"),
    year: str | None = Query(None, pattern=r"^\d{4}$", description="Année (page Courses)"),
    type_epreuve: str | None = Query(None, description="Discipline (page Courses)"),
    format_epreuve: str | None = Query(None, description="Format (page Courses)"),
    limit: int = Query(5, ge=1, le=10),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Suggestions pendant la saisie dans le champ de recherche (U4 du retour utilisateur du
    23/11/2026) : les athlètes les plus actifs et les courses les plus récentes (une ligne par
    course, comme /courses) qui répondent à la recherche, mêmes règles que /search. Sans
    nombre total de résultats, pour répondre vite : la page /search les donne. `type` limite
    les suggestions aux athlètes ou aux courses (champs de filtre des listes) : l'autre liste
    est vide et sa requête n'est pas faite. Les autres filtres déjà appliqués sur la liste
    (sexe ; année, discipline, format) s'appliquent aussi aux suggestions, comme sur /athletes
    et /courses. Dans la recherche globale (type=all), aussi 3 clubs au plus (voir /search) ;
    type=clubs ne donne que des clubs (champ Club de la page Athlètes, tous sexes)."""
    words = search_words(q)
    if not words:
        raise HTTPException(status_code=422, detail="Recherche vide")
    # clubs : 3 au plus dans la recherche globale, `limit` pour le champ Club de la page Athlètes
    clubs = (
        search_clubs(db, words, min(limit, 3) if type == "all" else limit, with_total=False)[
            "items"
        ]
        if type in ("all", "clubs")
        else []
    )
    athletes = (
        search_athletes_page(db, words, limit, 0, sexe=s, with_total=False)["items"]
        if type in ("all", "athletes")
        else []
    )
    courses = (
        courses_page(
            db, words, limit, 0, year, type_epreuve, format_epreuve, with_total=False
        )["items"]
        if type in ("all", "courses")
        else []
    )
    return {"q": q, "athletes": athletes, "clubs": clubs, "courses": courses}


# ----------------------
# Redirections
# ----------------------
# Les id d'épreuve et d'athlète sont stables d'une reconstruction de la base à l'autre
# (transform/ids_stables.sql). Un id disparaît seulement quand deux athlètes ou deux épreuves
# sont réunis, ou qu'une épreuve en double est retirée : la table `redirections` donne alors
# l'id qui le remplace, pour que le site redirige les anciens liens.
class Redirection(Base):
    __tablename__ = "redirections"
    type = Column(String, primary_key=True)
    ancien_id = Column(Integer, primary_key=True)
    nouvel_id = Column(Integer)


REDIRECTION_TYPES = {"races": "epreuve", "athletes": "athlete"}


@app.get("/redirections/{kind}/{old_id}")
def get_redirection(
    kind: Literal["races", "athletes"], old_id: int, db: Session = Depends(get_db)
) -> dict[str, int]:
    """Id qui remplace un ancien id d'épreuve ou d'athlète ; 404 s'il n'y en a pas."""
    new_id = db.scalar(
        select(Redirection.nouvel_id).where(
            Redirection.type == REDIRECTION_TYPES[kind], Redirection.ancien_id == old_id
        )
    )
    if new_id is None:
        raise HTTPException(status_code=404, detail="No redirection")
    return {"id": new_id}


@app.get("/resolve/{kind}/{page_id}")
def resolve_page(
    kind: Literal["races", "athletes"], page_id: int, db: Session = Depends(get_db)
) -> dict[str, Any]:
    """Ce que doit faire le site pour /races/{id} ou /athletes/{id}, avant d'afficher la page
    (triathlon-results/proxy.ts) : {"id": id, "redirect": false} si la page existe,
    {"id": nouvel_id, "redirect": true} si l'id a été remplacé, 404 sinon. Le site répond
    ainsi par un vrai 308 ou une vraie 404 (sans cette étape, Next.js commence à envoyer la
    page en 200 avant de savoir qu'elle n'existe pas)."""
    if kind == "races":
        exists = db.get(Race, page_id) is not None
    else:
        # même condition que le profil (GET /athletes/{id}) : au moins un résultat individuel
        exists = bool(db.scalar(select(athlete_results(page_id).exists())))
    if exists:
        return {"id": page_id, "redirect": False}
    return {"id": get_redirection(kind, page_id, db)["id"], "redirect": True}


# ----------------------
# Sitemaps
# ----------------------
# Listes d'id pour les sitemaps du site (triathlon-results/app/sitemap.ts). Les id sont stables
# d'une reconstruction à l'autre (transform/ids_stables.sql) : les URL restent valables.
SITEMAP_SIZE = 50_000  # limite de Google par fichier sitemap


@app.get("/sitemap/races")
def sitemap_races(db: Session = Depends(get_db)) -> dict[str, list[dict[str, Any]]]:
    """Pages course (une par nom + année : l'épreuve au plus petit id, comme les listes et l'URL
    canonique) et pages classement (une par épreuve), avec leur date."""
    has_results = select(Result.id).where(Result.epreuve_id == Race.id).exists()
    events = db.execute(
        select(func.min(Race.id).label("id"), func.max(Race.date_epreuve).label("date"))
        .where(has_results)
        .group_by(Race.name_epreuve, Race.year_epreuve)
        .order_by(func.min(Race.id))
    ).all()
    rankings = db.execute(
        select(Race.id, Race.date_epreuve.label("date")).where(has_results).order_by(Race.id)
    ).all()
    return {
        "events": [{"id": row.id, "date": row.date} for row in events],
        "rankings": [{"id": row.id, "date": row.date} for row in rankings],
    }


def athletes_with_profile() -> Select:
    """Id des athlètes qui ont un profil (au moins un résultat individuel), par id croissant."""
    return (
        select(Result.athlete_id)
        .where(
            Result.equipe.is_(False),
            Result.sous_classement.is_(False),
            Result.anonyme.is_(False),
        )
        .distinct()
        .order_by(Result.athlete_id)
    )


@app.get("/sitemap/athletes/count")
def sitemap_athletes_count(db: Session = Depends(get_db)) -> dict[str, int]:
    """Nombre d'athlètes avec un profil et nombre de fichiers sitemap nécessaires."""
    total = db.scalar(select(func.count()).select_from(athletes_with_profile().subquery())) or 0
    return {"total": total, "pages": -(-total // SITEMAP_SIZE), "page_size": SITEMAP_SIZE}


@app.get("/sitemap/athletes/{page}")
def sitemap_athletes(page: int, db: Session = Depends(get_db)) -> list[int]:
    """Id des athlètes avec un profil, par tranche de SITEMAP_SIZE (page 0, 1, 2…)."""
    if page < 0:
        raise HTTPException(status_code=404, detail="Page not found")
    query = athletes_with_profile().offset(page * SITEMAP_SIZE).limit(SITEMAP_SIZE)
    return list(db.scalars(query))


# ----------------------
# Duel entre deux athlètes (F12 du retour utilisateur du 25/11/2026)
# ----------------------
# Deux profils côte à côte sur les épreuves courues ensemble (même epreuve_id), résultats
# individuels seulement : qui a gagné, de combien, et sur quel segment.

# Segments comparés, transitions comprises : (clé, libellé, colonne). En duathlon, la colonne
# natation contient la première course à pied (voir SEGMENTS_BY_DISCIPLINE).
DUEL_SEGMENTS_BY_DISCIPLINE = {
    "triathlon": [
        ("swim", "Natation", "swim_time"),
        ("t1", "T1", "t1_time"),
        ("bike", "Vélo", "bike_time"),
        ("t2", "T2", "t2_time"),
        ("run", "Course à pied", "run_time"),
    ],
    "duathlon": [
        ("run1", "Course 1", "swim_time"),
        ("t1", "T1", "t1_time"),
        ("bike", "Vélo", "bike_time"),
        ("t2", "T2", "t2_time"),
        ("run2", "Course 2", "run_time"),
    ],
}
# Ordre du bilan par segment, toutes disciplines confondues.
DUEL_SEGMENT_ORDER = ["swim", "run1", "t1", "bike", "t2", "run", "run2"]
DUEL_SEGMENT_LABELS = {
    key: label for segments in DUEL_SEGMENTS_BY_DISCIPLINE.values() for key, label, _ in segments
}
MIN_RIVAL_RACES = 2  # courses communes minimum pour être un rival habituel


def duel_athlete(db: Session, athlete_id: int) -> dict[str, Any]:
    """Nom, club et sexe d'un athlète du duel (404 s'il n'a aucun résultat individuel)."""
    if not db.scalar(select(athlete_results(athlete_id).exists())):
        raise HTTPException(status_code=404, detail="Athlete not found")
    row = db.execute(
        select(Athlete.nom, Athlete.club, Athlete.sexe)
        .where(Athlete.unified_id == athlete_id)
        .order_by(Athlete.id)
        .limit(1)
    ).first()
    return {
        "id": athlete_id,
        "nom": " ".join(row.nom.split()) if row and row.nom else None,
        "club": row.club if row else None,
        "sexe": row.sexe if row and row.sexe in ("M", "F") else None,
    }


def duel_winner(result_a: Result, result_b: Result) -> Literal["a", "b"] | None:
    """Vainqueur d'une course commune : la meilleure place officielle ; un classé bat un
    non-classé ; deux non-classés ou deux places égales (deux classements dans l'épreuve) :
    pas de vainqueur."""
    rank_a = result_a.clt if is_valid_rank(result_a.clt) else None
    rank_b = result_b.clt if is_valid_rank(result_b.clt) else None
    if rank_a is None and rank_b is None:
        return None
    if rank_b is None or (rank_a is not None and rank_a < rank_b):
        return "a"
    if rank_a is None or rank_b < rank_a:
        return "b"
    return None


def duel_time(result: Result, column: str) -> str | None:
    """Temps valide d'une colonne, None sinon (format, 00:00:00, segments retirés)."""
    if column != "total_time" and result.segments_retires:
        return None
    value = getattr(result, column)
    return value if is_valid_time(value) else None


def duel_gap(time_a: str | None, time_b: str | None) -> int | None:
    """Écart en secondes, temps de A moins temps de B (négatif : A plus rapide)."""
    if time_a is None or time_b is None:
        return None
    return time_to_seconds(time_a) - time_to_seconds(time_b)


def duel_side(result: Result, segment_columns: list[tuple[str, str, str]]) -> dict[str, Any]:
    """Place, temps total et segments d'un des deux athlètes sur une course commune."""
    return {
        "clt": result.clt if is_valid_rank(result.clt) else None,
        "total": duel_time(result, "total_time"),
        "temps_suspect": bool(result.temps_suspect),
        "segments": {
            key: time
            for key, _, column in segment_columns
            if (time := duel_time(result, column)) is not None
        },
    }


def duel_course(
    result_a: Result, result_b: Result, classes: int, swim_cancelled: bool
) -> dict[str, Any]:
    """Une course commune : places, vainqueur, écart au total et par segment."""
    discipline = (result_a.type_epreuve or "").removeprefix("cross ")
    segment_columns = DUEL_SEGMENTS_BY_DISCIPLINE.get(discipline, [])
    side_a = duel_side(result_a, segment_columns)
    side_b = duel_side(result_b, segment_columns)
    # Un temps suspect (probable erreur de la source) ne donne pas d'écart.
    suspect = side_a["temps_suspect"] or side_b["temps_suspect"]
    segments = []
    for key, label, _ in segment_columns:
        gap = duel_gap(side_a["segments"].get(key), side_b["segments"].get(key))
        if gap is not None and not suspect:
            segments.append({"key": key, "label": label, "ecart": gap})
    # segment où l'écart est le plus grand (transitions comprises)
    decisive = max(segments, key=lambda segment: abs(segment["ecart"]), default=None)
    return {
        "race_id": result_a.epreuve_id,
        "name_epreuve": result_a.name_epreuve,
        "date": result_a.date_epreuve,
        "year": result_a.year_epreuve,
        "type_epreuve": result_a.type_epreuve,
        "format_epreuve": result_a.format_epreuve,
        "natation_annulee": swim_cancelled,
        "classes": classes,
        "a": side_a,
        "b": side_b,
        "vainqueur": duel_winner(result_a, result_b),
        "ecart": None if suspect else duel_gap(side_a["total"], side_b["total"]),
        "segments": segments,
        "segment_decisif": decisive["key"] if decisive and decisive["ecart"] != 0 else None,
    }


def median_seconds(values: list[int]) -> int | None:
    """Médiane (valeur du milieu, moyenne des deux du milieu arrondie), None si vide."""
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return round((ordered[middle - 1] + ordered[middle]) / 2)


def duel_summary(courses: list[dict[str, Any]]) -> dict[str, Any]:
    """Bilan du duel : victoires de chacun et écart médian au total."""
    gaps = [course["ecart"] for course in courses if course["ecart"] is not None]
    return {
        "courses": len(courses),
        "victoires_a": sum(1 for course in courses if course["vainqueur"] == "a"),
        "victoires_b": sum(1 for course in courses if course["vainqueur"] == "b"),
        "sans_vainqueur": sum(1 for course in courses if course["vainqueur"] is None),
        "ecart_median": median_seconds(gaps),
        "courses_avec_ecart": len(gaps),
    }


def duel_segment_summary(courses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Par segment : combien de fois chacun a été plus rapide, et l'écart médian (A − B)."""
    gaps_by_key: dict[str, list[int]] = {}
    for course in courses:
        for segment in course["segments"]:
            gaps_by_key.setdefault(segment["key"], []).append(segment["ecart"])
    return [
        {
            "key": key,
            "label": DUEL_SEGMENT_LABELS[key],
            "courses": len(gaps_by_key[key]),
            "plus_rapide_a": sum(1 for gap in gaps_by_key[key] if gap < 0),
            "plus_rapide_b": sum(1 for gap in gaps_by_key[key] if gap > 0),
            "ecart_median": median_seconds(gaps_by_key[key]),
        }
        for key in DUEL_SEGMENT_ORDER
        if key in gaps_by_key
    ]


@app.get("/athletes/{athlete_id}/duel/{other_id}")
def get_duel(athlete_id: int, other_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Duel entre deux athlètes (A = athlete_id, B = other_id) sur leurs épreuves communes,
    la plus récente d'abord. Écarts en secondes, temps de A moins temps de B."""
    if athlete_id == other_id:
        raise HTTPException(status_code=422, detail="Choose two different athletes")
    athlete_a = duel_athlete(db, athlete_id)
    athlete_b = duel_athlete(db, other_id)

    result_a = aliased(Result, athlete_results(athlete_id).subquery())
    result_b = aliased(Result, athlete_results(other_id).subquery())
    rows = db.execute(
        select(result_a, result_b)
        .join(result_b, result_b.epreuve_id == result_a.epreuve_id)
        .order_by(
            result_a.date_epreuve.desc().nulls_last(),
            result_a.year_epreuve.desc(),
            result_a.epreuve_id,
            # un athlète n'a qu'une ligne par épreuve ; par sécurité, la mieux classée d'abord
            valid_rank_or_null(result_a.clt).nulls_last(),
            valid_rank_or_null(result_b.clt).nulls_last(),
        )
    ).all()

    pairs: dict[int, tuple[Result, Result]] = {}
    for row_a, row_b in rows:
        pairs.setdefault(row_a.epreuve_id, (row_a, row_b))
    race_ids = list(pairs)
    classes_by_race = classes_count(db, race_ids)
    swim_cancelled = set(
        db.scalars(select(Race.id).where(Race.id.in_(race_ids), Race.natation_annulee.is_(True)))
    )

    courses = [
        duel_course(row_a, row_b, classes_by_race.get(race_id, 0), race_id in swim_cancelled)
        for race_id, (row_a, row_b) in pairs.items()
    ]
    return {
        "a": athlete_a,
        "b": athlete_b,
        "bilan": duel_summary(courses),
        "segments": duel_segment_summary(courses),
        "courses": courses,
    }


@app.get("/athletes/{athlete_id}/rivaux")
def get_rivals(
    athlete_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Athlètes croisés le plus souvent (au moins MIN_RIVAL_RACES épreuves communes, résultats
    individuels), avec le bilan des places : point d'entrée du duel. Les plus souvent croisés
    d'abord, puis les plus récemment croisés."""
    if not db.scalar(select(athlete_results(athlete_id).exists())):
        raise HTTPException(status_code=404, detail="Athlete not found")

    mine = athlete_results(athlete_id).subquery()
    other = aliased(Result)
    my_rank = valid_rank_or_null(mine.c.clt)
    other_rank = valid_rank_or_null(other.clt)
    races = func.count(func.distinct(other.epreuve_id))
    # une victoire : mieux classé, ou classé face à un non-classé (comme duel_winner)
    i_win = and_(my_rank.isnot(None), or_(other_rank.is_(None), my_rank < other_rank))
    i_lose = and_(other_rank.isnot(None), or_(my_rank.is_(None), other_rank < my_rank))
    rows = db.execute(
        select(
            other.athlete_id,
            races.label("courses"),
            func.count(case((i_win, 1))).label("victoires"),
            func.count(case((i_lose, 1))).label("defaites"),
            func.max(mine.c.date_epreuve).label("derniere_date"),
        )
        .join(mine, mine.c.epreuve_id == other.epreuve_id)
        .where(
            other.athlete_id != athlete_id,
            other.equipe.is_(False),
            other.sous_classement.is_(False),
            other.anonyme.is_(False),
        )
        .group_by(other.athlete_id)
        .having(races >= MIN_RIVAL_RACES)
        .order_by(races.desc(), func.max(mine.c.date_epreuve).desc().nulls_last(), other.athlete_id)
        .limit(limit)
    ).all()

    # nom et club : ligne de référence de chaque athlète (id = unified_id)
    names = {
        row.unified_id: row
        for row in db.execute(
            select(Athlete.unified_id, Athlete.nom, Athlete.club).where(
                Athlete.id.in_([row.athlete_id for row in rows]),
                Athlete.id == Athlete.unified_id,
            )
        )
    }
    return {
        "id": athlete_id,
        "items": [
            {
                "id": row.athlete_id,
                "nom": " ".join(names[row.athlete_id].nom.split())
                if row.athlete_id in names and names[row.athlete_id].nom
                else None,
                "club": names[row.athlete_id].club if row.athlete_id in names else None,
                "courses": row.courses,
                "victoires": row.victoires,
                "defaites": row.defaites,
                "derniere_date": row.derniere_date,
            }
            for row in rows
        ],
    }


# ----------------------
# Courses à venir d'un athlète (page « Mon suivi » du site)
# ----------------------
# Aucune source ne publie de calendrier : les courses à venir sont soit déclarées par
# l'utilisateur (épreuves passées dont il compte courir la prochaine édition, gardées dans un
# cookie du site), soit estimées (courses que l'athlète fait régulièrement, prochaine édition
# supposée un an après la dernière). Une estimation n'est pas une date confirmée.

MAX_PLANNED_RACES = 30
RECENT_SEASONS = 3  # courses estimées : courues lors des 3 dernières saisons de la course


def current_race_ids(db: Session, race_ids: list[int]) -> dict[int, int]:
    """Id actuel de chaque épreuve demandée : elle-même si elle existe, sinon l'id qui la
    remplace (table redirections : épreuve en double retirée, voir transform/ids_stables.sql).
    Les épreuves inconnues sans redirection sont absentes du résultat."""
    existing = set(db.scalars(select(Race.id).where(Race.id.in_(race_ids))))
    current = {race_id: race_id for race_id in race_ids if race_id in existing}
    missing = [race_id for race_id in race_ids if race_id not in existing]
    if missing:
        for old_id, new_id in db.execute(
            select(Redirection.ancien_id, Redirection.nouvel_id).where(
                Redirection.type == REDIRECTION_TYPES["races"],
                Redirection.ancien_id.in_(missing),
            )
        ):
            current[old_id] = new_id
    return current


def course_editions(db: Session, race_ids: list[int]) -> dict[int, Race]:
    """Pour chaque épreuve demandée, l'édition la plus récente de la même course (même nom,
    discipline et format). Une épreuve remplacée (redirection) mène à la course de la nouvelle.
    Les clés du résultat sont les ids demandés."""
    if not race_ids:
        return {}
    current = current_race_ids(db, race_ids)
    rows_by_id = {
        row.id: row
        for row in db.execute(
            select(Race.id, Race.name_epreuve, Race.type_epreuve, Race.format_epreuve).where(
                Race.id.in_(set(current.values()))
            )
        )
    }
    latest: dict[int, Race] = {}
    for requested_id, current_id in current.items():
        row = rows_by_id.get(current_id)
        if row is None:
            continue
        race = db.scalars(
            select(Race)
            .where(
                Race.name_epreuve == row.name_epreuve,
                Race.type_epreuve == row.type_epreuve,
                Race.format_epreuve == row.format_epreuve,
            )
            .order_by(Race.date_epreuve.desc().nulls_last(), Race.id.desc())
            .limit(1)
        ).first()
        if race is not None:
            latest[requested_id] = race
    return latest


def edition_benchmarks(db: Session, race_ids: list[int]) -> dict[int, Any]:
    """Classés, temps du vainqueur et médiane du temps total de chaque épreuve (classés avec
    un temps valide et non suspect, comme les repères)."""
    if not race_ids:
        return {}
    benchmark_time = case(
        (
            and_(valid_rank_or_null(Result.clt).isnot(None), Result.temps_suspect.is_(False)),
            valid_time_or_null(Result.total_time),
        )
    )
    return {
        row.epreuve_id: row
        for row in db.execute(
            select(
                Result.epreuve_id,
                func.count(valid_rank_or_null(Result.clt)).label("classes"),
                func.min(benchmark_time).label("meilleur"),
                func.percentile_disc(0.5).within_group(benchmark_time).label("mediane"),
            )
            .where(Result.epreuve_id.in_(race_ids))
            .group_by(Result.epreuve_id)
        )
    }


def last_result_on(
    results: list[Result], type_epreuve: str | None, format_epreuve: str | None
) -> Result | None:
    """Dernier résultat classé avec un temps valide et non suspect de l'athlète sur une
    discipline et un format. `results` est trié du plus récent au plus ancien."""
    for result in results:
        if (
            result.type_epreuve == type_epreuve
            and result.format_epreuve == format_epreuve
            and is_valid_rank(result.clt)
            and is_valid_time(result.total_time)
            and not result.temps_suspect
        ):
            return result
    return None


def upcoming_course(
    race: Race,
    benchmarks: Any,
    results: list[Result],
    classes_by_race: dict[int, int],
) -> dict[str, Any]:
    """Une course à venir : sa dernière édition (repères) et le dernier temps de l'athlète."""

    def athlete_result(result: Result | None) -> dict[str, Any] | None:
        if result is None:
            return None
        return {
            "race_id": result.epreuve_id,
            "name_epreuve": result.name_epreuve,
            "date": result.date_epreuve,
            "year": result.year_epreuve,
            "clt": result.clt if is_valid_rank(result.clt) else None,
            "classes": classes_by_race.get(result.epreuve_id, 0),
            "total": result.total_time if is_valid_time(result.total_time) else None,
        }

    # dernier résultat de l'athlète sur cette course, même s'il n'a pas de temps (abandon) :
    # le front s'en sert pour voir si la course déclarée a été courue
    last_here = next(
        (
            result
            for result in results
            if result.name_epreuve == race.name_epreuve
            and result.type_epreuve == race.type_epreuve
            and result.format_epreuve == race.format_epreuve
        ),
        None,
    )
    return {
        "race_id": race.id,
        "name_epreuve": race.name_epreuve,
        "type_epreuve": race.type_epreuve,
        "format_epreuve": race.format_epreuve,
        "date": race.date_epreuve,
        "year": race.year_epreuve,
        "lieu": clean_lieu(race.lieu_epreuve),
        "classes": benchmarks.classes if benchmarks else 0,
        "meilleur": benchmarks.meilleur if benchmarks else None,
        "mediane": benchmarks.mediane if benchmarks else None,
        "mon_dernier_ici": athlete_result(last_here),
        # dernier temps sur ce format, toutes courses : pré-remplit « Et moi ? »
        "mon_dernier_format": athlete_result(
            last_result_on(results, race.type_epreuve, race.format_epreuve)
        ),
    }


def next_edition_month(last_date: str, today: date) -> str | None:
    """Mois probable de la prochaine édition (« 2027-06 ») : un an après la dernière, si ce mois
    n'est pas encore passé ; None sinon (course qui n'a probablement plus lieu)."""
    try:
        last = date.fromisoformat(last_date)
    except ValueError:
        return None
    next_month = f"{last.year + 1}-{last.month:02d}"
    return next_month if next_month >= f"{today.year}-{today.month:02d}" else None


def estimated_courses(
    db: Session, results: list[Result], excluded_race_ids: set[int], today: date
) -> list[tuple[Race, str]]:
    """Courses de l'athlète (même nom, discipline et format) qui ont eu au moins deux éditions,
    qu'il a courues lors d'une des RECENT_SEASONS dernières saisons de la course, et dont la
    prochaine édition probable n'est pas passée : (dernière édition, mois estimé)."""
    years_by_course: dict[tuple[str, str, str], set[str]] = {}
    for result in results:
        if result.name_epreuve and result.type_epreuve and result.format_epreuve:
            key = (result.name_epreuve, result.type_epreuve, result.format_epreuve)
            years_by_course.setdefault(key, set()).add(result.year_epreuve or "")
    if not years_by_course:
        return []

    last_editions = db.execute(
        select(
            Race.name_epreuve,
            Race.type_epreuve,
            Race.format_epreuve,
            func.max(Race.date_epreuve).label("derniere"),
            func.count(func.distinct(Race.year_epreuve)).label("editions"),
        )
        .where(Race.name_epreuve.in_({key[0] for key in years_by_course}))
        .group_by(Race.name_epreuve, Race.type_epreuve, Race.format_epreuve)
    ).all()

    estimated: list[tuple[Race, str]] = []
    for row in last_editions:
        key = (row.name_epreuve, row.type_epreuve, row.format_epreuve)
        if key not in years_by_course or row.editions < 2 or not row.derniere:
            continue
        month = next_edition_month(row.derniere, today)
        if month is None:
            continue
        # courue par l'athlète lors d'une des RECENT_SEASONS dernières saisons de la course
        last_year = int(row.derniere[:4])
        if not any(
            year.isdigit() and int(year) > last_year - RECENT_SEASONS
            for year in years_by_course[key]
        ):
            continue
        race = db.scalars(
            select(Race)
            .where(
                Race.name_epreuve == row.name_epreuve,
                Race.type_epreuve == row.type_epreuve,
                Race.format_epreuve == row.format_epreuve,
                Race.date_epreuve == row.derniere,
            )
            .order_by(Race.id)
            .limit(1)
        ).first()
        if race is not None and race.id not in excluded_race_ids:
            estimated.append((race, month))
    estimated.sort(key=lambda item: (item[1], item[0].name_epreuve or ""))
    return estimated


@app.get("/athletes/{athlete_id}/a-venir")
def get_upcoming(
    athlete_id: int,
    prevues: list[int] = Query(
        [], description="Épreuves passées dont l'athlète compte courir la prochaine édition"
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Courses à venir de l'athlète : déclarées (`prevues`, dans l'ordre demandé ; une épreuve
    remplacée suit sa redirection ; une épreuve inconnue est listée dans `inconnues`) et
    estimées (`estimees`, mois probable de la prochaine édition). Chacune est décrite par sa
    dernière édition (même nom, discipline et format) avec ses repères, et par les derniers
    résultats de l'athlète."""
    if len(prevues) > MAX_PLANNED_RACES:
        raise HTTPException(status_code=422, detail="Too many planned races")
    results = list(
        db.scalars(
            athlete_results(athlete_id).order_by(
                Result.date_epreuve.desc().nulls_last(), Result.year_epreuve.desc(), Result.id
            )
        )
    )
    if not results:
        raise HTTPException(status_code=404, detail="Athlete not found")

    planned = course_editions(db, list(dict.fromkeys(prevues)))
    estimated = estimated_courses(
        db, results, {race.id for race in planned.values()}, date.today()
    )
    editions = [*planned.values(), *(race for race, _ in estimated)]
    benchmarks = edition_benchmarks(db, [race.id for race in editions])
    classes_by_race = classes_count(db, list({result.epreuve_id for result in results}))

    return {
        "id": athlete_id,
        "prevues": [
            {
                "prevue_id": race_id,
                **upcoming_course(race, benchmarks.get(race.id), results, classes_by_race),
            }
            for race_id in dict.fromkeys(prevues)
            if (race := planned.get(race_id)) is not None
        ],
        "inconnues": [race_id for race_id in dict.fromkeys(prevues) if race_id not in planned],
        "estimees": [
            {
                "mois_estime": month,
                **upcoming_course(race, benchmarks.get(race.id), results, classes_by_race),
            }
            for race, month in estimated
        ],
    }
