"""Tests du retrait d'un nom à la demande de l'athlète (transform/retraits.sql, page
/confidentialite du site).

Le script SQL est appliqué à la base locale dans une transaction annulée à la fin de chaque
test : l'API lit cette transaction (get_db remplacé), rien n'est modifié. Les listes CSV sont
remplacées par les tables temporaires que run_sql.py crée d'habitude. Comme les autres tests,
ils sont ignorés si la base est indisponible. Lancement : `cd api && pytest`.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.orm import Session

from main import SITEMAP_SIZE, app, engine, get_db

client = TestClient(app)

RETRAITS_SQL = (Path(__file__).parent.parent / "transform" / "retraits.sql").read_text("utf-8")
ANONYME = "Athlète anonyme"


def query_one(sql: str) -> Any:
    """Première ligne de `sql` ; test ignoré si la base est indisponible ou sans ligne adaptée."""
    try:
        with engine.connect() as connection:
            row = connection.execute(text(sql)).first()
    except (OperationalError, DBAPIError):
        pytest.skip("Base PostgreSQL indisponible ou pas encore reconstruite (colonne anonyme)")
    if row is None:
        pytest.skip("Aucune donnée adaptée dans la base")
    return row


@contextmanager
def retraits(
    athlete_ids: list[int], equipes: list[tuple[int, str]] | None = None
) -> Iterator[Connection]:
    """Applique retraits.sql avec ces demandes, dans une transaction annulée à la sortie."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    try:
        connection.execute(
            text("CREATE TEMPORARY TABLE retraits_athletes (athlete_id TEXT, date_demande TEXT, "
                 "note TEXT)")
        )
        connection.execute(
            text("CREATE TEMPORARY TABLE retraits_equipes (epreuve_id TEXT, nom_equipe TEXT, "
                 "date_demande TEXT, note TEXT)")
        )
        for athlete_id in athlete_ids:
            connection.execute(
                text("INSERT INTO retraits_athletes VALUES (:id, '2026-11-30', 'test')"),
                {"id": str(athlete_id)},
            )
        for epreuve_id, nom_equipe in equipes or []:
            connection.execute(
                text("INSERT INTO retraits_equipes VALUES (:id, :nom, '2026-11-30', 'test')"),
                {"id": str(epreuve_id), "nom": nom_equipe},
            )
        # curseur du pilote : le script contient des « % » (RAISE EXCEPTION)
        connection.connection.cursor().execute(RETRAITS_SQL)
        app.dependency_overrides[get_db] = lambda: session
        yield connection
    finally:
        app.dependency_overrides.pop(get_db, None)
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(scope="module")
def winner() -> Any:
    """Athlète seul vainqueur d'une épreuve, avec au moins 5 courses : (athlete_id, epreuve_id)."""
    return query_one(
        """
        SELECT x.athlete_id, x.epreuve_id
        FROM results x
        WHERE x.clt = 1 AND NOT x.equipe AND NOT x.sous_classement AND NOT x.anonyme
          AND (SELECT count(*) FROM results y WHERE y.epreuve_id = x.epreuve_id AND y.clt = 1) = 1
          AND (SELECT count(*) FROM results y
               WHERE y.athlete_id = x.athlete_id AND NOT y.equipe) >= 5
        ORDER BY x.athlete_id
        LIMIT 1
        """
    )


def test_profile_and_athlete_pages_disappear(winner: Any) -> None:
    athlete_id = winner.athlete_id
    assert client.get(f"/athletes/{athlete_id}").status_code == 200
    with retraits([athlete_id]):
        for path in ("", "/progression", "/rivaux", "/a-venir"):
            assert client.get(f"/athletes/{athlete_id}{path}").status_code == 404, path
        assert client.get(f"/athletes/{athlete_id}/results").json()["items"] == []
        assert client.get(f"/athletes/{athlete_id}/races").json()["items"] == []
        assert client.get(f"/resolve/athletes/{athlete_id}").status_code == 404


def test_name_no_longer_searchable(winner: Any) -> None:
    athlete_id = winner.athlete_id
    name = client.get(f"/athletes/{athlete_id}").json()["nom"]
    found = client.get("/athletes", params={"q": name, "limit": 100}).json()["items"]
    assert athlete_id in [athlete["id"] for athlete in found]
    with retraits([athlete_id]):
        found = client.get("/athletes", params={"q": name, "limit": 100}).json()["items"]
        assert athlete_id not in [athlete["id"] for athlete in found]
        search = client.get("/search", params={"q": name, "type": "athletes"}).json()
        assert athlete_id not in [athlete["id"] for athlete in search["athletes"]["items"]]
        suggest = client.get("/suggest", params={"q": name, "type": "athletes", "limit": 10})
        assert athlete_id not in [athlete["id"] for athlete in suggest.json()["athletes"]]
        # le nom n'est plus dans les classements : la recherche dans l'épreuve ne le trouve pas
        results = client.get(f"/races/{winner.epreuve_id}/results", params={"q": name}).json()
        assert all(result["athlete_id"] != athlete_id for result in results["items"])


def test_ranking_rows_kept_without_name_or_link(winner: Any) -> None:
    race_id = winner.epreuve_id
    before = client.get(f"/races/{race_id}/results", params={"limit": 1}).json()
    assert before["items"][0]["athlete_id"] == winner.athlete_id
    with retraits([winner.athlete_id]):
        after = client.get(f"/races/{race_id}/results", params={"limit": 1}).json()
        first = after["items"][0]
        # même place, même temps, même nombre de lignes : seuls le nom et le lien changent
        assert after["pagination"]["total"] == before["pagination"]["total"]
        assert first["id"] == before["items"][0]["id"]
        assert first["total_time"] == before["items"][0]["total_time"]
        assert first["nom_athlete"] == ANONYME
        assert first["athlete_id"] is None
        assert first["anonyme"] is True
        assert first["url"] is None

        times = client.get(f"/races/{race_id}/times").json()["athletes"]
        assert winner.athlete_id not in [athlete["athlete_id"] for athlete in times]
        assert ANONYME in [athlete["nom"] for athlete in times]

        event = client.get(f"/races/{race_id}/event").json()
        race_format = next(f for f in event["formats"] if f["id"] == race_id)
        assert race_format["winner"]["athlete_id"] is None
        assert race_format["winner"]["nom_athlete"] == ANONYME


def test_rivals_duel_and_sitemap(winner: Any) -> None:
    athlete_id = winner.athlete_id
    rivals = client.get(f"/athletes/{athlete_id}/rivaux", params={"limit": 1}).json()["items"]
    if not rivals:
        pytest.skip("Athlète sans rival habituel")
    rival_id = rivals[0]["id"]
    rival_rivals = client.get(f"/athletes/{rival_id}/rivaux", params={"limit": 50}).json()
    if athlete_id not in [rival["id"] for rival in rival_rivals["items"]]:
        pytest.skip("L'athlète n'est pas parmi les 50 premiers rivaux de son rival")
    assert client.get(f"/athletes/{rival_id}/duel/{athlete_id}").status_code == 200

    with engine.connect() as connection:
        position = connection.execute(
            text(
                "SELECT count(DISTINCT athlete_id) FROM results "
                "WHERE NOT equipe AND NOT sous_classement AND athlete_id < :id"
            ),
            {"id": athlete_id},
        ).scalar_one()
    page = position // SITEMAP_SIZE
    assert athlete_id in client.get(f"/sitemap/athletes/{page}").json()

    with retraits([athlete_id]):
        rival_rivals = client.get(f"/athletes/{rival_id}/rivaux", params={"limit": 50}).json()
        assert athlete_id not in [rival["id"] for rival in rival_rivals["items"]]
        assert client.get(f"/athletes/{rival_id}/duel/{athlete_id}").status_code == 404
        assert client.get(f"/athletes/{athlete_id}/duel/{rival_id}").status_code == 404
        assert athlete_id not in client.get(f"/sitemap/athletes/{page}").json()


def test_old_id_follows_redirection() -> None:
    """Une demande faite avec un id réuni depuis à un autre retire l'athlète qui le remplace."""
    row = query_one(
        """
        SELECT r.ancien_id, r.nouvel_id
        FROM redirections r
        WHERE r.type = 'athlete'
          AND EXISTS (SELECT 1 FROM results x WHERE x.athlete_id = r.nouvel_id AND NOT x.equipe
                      AND NOT x.sous_classement)
        ORDER BY r.ancien_id
        LIMIT 1
        """
    )
    assert client.get(f"/athletes/{row.nouvel_id}").status_code == 200
    with retraits([row.ancien_id]):
        assert client.get(f"/athletes/{row.nouvel_id}").status_code == 404


def test_team_name_removed() -> None:
    row = query_one(
        """
        SELECT x.id, x.epreuve_id, x.nom_athlete
        FROM results x
        WHERE x.equipe AND x.nom_athlete ~ '[A-Za-z]{3}'
          AND (SELECT count(*) FROM results y
               WHERE y.epreuve_id = x.epreuve_id AND y.nom_athlete = x.nom_athlete) = 1
        ORDER BY x.id
        LIMIT 1
        """
    )
    # nom saisi à la main : casse et espaces différents de ceux du classement
    with retraits([], [(row.epreuve_id, f"  {row.nom_athlete.lower()} ")]) as connection:
        nom, anonyme = connection.execute(
            text("SELECT nom_athlete, anonyme FROM results WHERE id = :id"), {"id": row.id}
        ).one()
        assert (nom, anonyme) == ("Équipe anonyme", True)


def test_unknown_request_stops_the_rebuild() -> None:
    query_one("SELECT 1")  # base disponible
    max_id = query_one("SELECT max(id) AS id FROM ids_stables WHERE type = 'athlete'").id
    with pytest.raises(psycopg2.Error, match="id d'athlète inconnu"):
        with retraits([max_id + 1_000_000]):
            pass
    with pytest.raises(psycopg2.Error, match="introuvable"):
        with retraits([], [(1, "équipe qui n'existe pas")]):
            pass
