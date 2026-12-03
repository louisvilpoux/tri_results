"""Mise en forme des CSV Ultratiming : ./sources/ultratiming/raw/ → ultratiming_0/.

Mêmes colonnes que protiming_0 et timingzone_0, par la fonction organise de
timingzone_organize.py (« Rang », « Temps », « Nom », « Club », « Cat », « H/F » écrits par
ultratiming.py sont des libellés qu'elle connaît). Avant, les temps intermédiaires (« Inter
{point} ») sont ramenés aux segments qu'elle reconnaît, selon le nom du point (SEGMENTS) :
« Natation », « NAT », « 1.Natation » → Natation ; « Transition1 », « TR1 » → T1 ; « Vélo »,
« VTT » → Vélo ; « Transition2 », « TR2 » → T2 ;
« Course », « CAP » → CAP ; en duathlon « Course 1 » / « Course 2 » → Cap 1 / Cap 2. « T1 » et
« T2 » ne sont des transitions que si l'épreuve a aussi un point de natation ou de vélo : dans un
run & bike, « T1 » à « T8 » sont des tours. Les autres points (tours, pointages) sont ignorés.
Un nom d'équipiers « LEDENT ROMAIN/MARECHAL PIERRE » devient « Equipiers » (organise en fait
« A & B »).

Lancement depuis la racine du projet : `python sources/ultratiming_organize.py`.
"""
import os
import re
import shutil
import unicodedata
from pathlib import Path

import pandas as pd

from timingzone_organize import organise
from ultratiming import STATUTS

RAW_DIR = Path("./sources/ultratiming/raw")
OUTPUT_DIR = Path("./sources/ultratiming/ultratiming_0")
SEGMENTS = {
    "natation": "Natation", "nat": "Natation", "swim": "Natation", "nage": "Natation",
    "transition1": "T1", "trans1": "T1", "tr1": "T1",
    "velo": "Vélo", "vtt": "Vélo", "bike": "Vélo",
    "transition2": "T2", "trans2": "T2", "tr2": "T2",
    "course": "CAP", "courseapied": "CAP", "cap": "CAP", "run": "CAP",
    "course1": "Cap 1", "cap1": "Cap 1", "run1": "Cap 1",
    "course2": "Cap 2", "cap2": "Cap 2", "run2": "Cap 2",
}
TRANSITIONS_COURTES = {"t1": "T1", "t2": "T2"}


def cle(libelle: str) -> str:
    """« 1.Natation » → « natation », « TR1 » → « tr1 » (numéro d'ordre devant retiré)."""
    texte = unicodedata.normalize("NFKD", libelle).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"^\d+", "", re.sub(r"[^a-z0-9]", "", texte.lower()))


PAYS = re.compile(r"\s*(\((fr|lux|be)\)|,?\s*-?\s*(france|belgique|belgium|luxembourg))\s*$",
                  re.IGNORECASE)
CODE_POSTAL = re.compile(r"^(\d{4,5})\s+(.+?)(\s+\d+)?$")


def lieu(texte: object) -> str | None:
    """Lieu publié (texte libre) → « Ville (code postal) » ou « Ville », comme les autres sources.

    « 59190 Hazebrouck (Fr) » → « Hazebrouck (59190) » ; « Rue de la Bruyere - 1315 Incourt 56 »
    → « Incourt (1315) » (code postal belge à 4 chiffres) ; « 1170 - Watermael-Boitsfort » →
    « Watermael-Boitsfort (1170) » ; « Beernem - Belgique » → « Beernem ». Sans code postal, la
    dernière partie (« Rue des Carosses, Habay-La-Neuve » → « Habay-La-Neuve »)."""
    if not isinstance(texte, str) or not texte.strip():
        return None
    texte = PAYS.sub("", texte.strip())
    parties = [p.strip() for p in re.split(r",| - ", texte) if p.strip()]
    # « 69286 - Rillieux-la-Pape » : code postal seul suivi de la ville
    fusionnees: list[str] = []
    for partie in parties:
        if fusionnees and re.fullmatch(r"\d{4,5}", fusionnees[-1]):
            fusionnees[-1] = f"{fusionnees[-1]} {partie}"
        else:
            fusionnees.append(partie)
    for partie in reversed(fusionnees):
        m = CODE_POSTAL.match(PAYS.sub("", partie))
        if m:
            return f"{m.group(2).strip()} ({m.group(1)})"
    return PAYS.sub("", fusionnees[-1]) if fusionnees else None


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.assign(lieu_epreuve=df["lieu_epreuve"].map(lieu))
    # CSV écrits avant l'abréviation des statuts par ultratiming.py (02/12/2026) : « DID_NOT_START »
    rangs = df["Rang"].fillna("")
    statut = rangs.str.lower().map(STATUTS)
    df = df.assign(Rang=df["Rang"].where(rangs.str.match(r"^\d+$") | rangs.isin(
        ["DNS", "DNF", "DSQ"]), statut))
    inters = {c: cle(c.removeprefix("Inter ")) for c in df.columns if c.startswith("Inter ")}
    connus = dict(SEGMENTS)
    if any(SEGMENTS.get(k) in ("Natation", "Vélo") for k in inters.values()):
        connus |= TRANSITIONS_COURTES
    renommages: dict[str, str] = {}
    for colonne, k in inters.items():
        cible = connus.get(k)
        if cible and cible not in renommages.values():
            renommages[colonne] = cible
    df = df.drop(columns=[c for c in inters if c not in renommages]).rename(columns=renommages)
    noms = df["Nom"].dropna()
    if not noms.empty and noms.str.contains("/").mean() > 0.5:
        df = df.rename(columns={"Nom": "Equipiers"})
    return df.assign(Groupe=None)


def main() -> None:
    shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
    os.mkdir(OUTPUT_DIR)
    fichiers = sorted(RAW_DIR.glob("*.csv"))
    for chemin in fichiers:
        df = pd.read_csv(chemin, dtype=str)
        organise(prepare(df), {}).to_csv(OUTPUT_DIR / chemin.name, index=False)
    print(f"{len(fichiers)} fichiers écrits dans {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
