"""Mise en forme des CSV du Triathlon de Gérardmer : ./sources/gerardmer/raw/ → gerardmer_0/.

Mêmes colonnes que protiming_0 et timingzone_0, par la fonction organise de
timingzone_organize.py (rang, temps, nom, club, catégorie, segments reconnus à leur libellé :
« Rang », « Temps », « Nom », « Club », « Cat », « Natation », « T1 », « Vélo », « T2 », « CAP »).
Avant, deux règles propres à ChronoRace :
- sexe : dernière lettre de la catégorie (« S2H », « ELM », « CAG » pour cadet garçon → M ;
  « S2F », « ELF », « CAF » → F), écrit dans une colonne « H/F » ;
- non-classés (rang « DNF », « DSQ », « STRT ») : leur « Temps » est celui de leur dernier
  passage (« Bike - After 2 Laps »), pas un temps d'arrivée ; il est vidé.

Lancement depuis la racine du projet : `python sources/gerardmer_organize.py`.
"""
import os
import shutil
from pathlib import Path

import pandas as pd

from timingzone_organize import organise

RAW_DIR = Path("./sources/gerardmer/raw")
OUTPUT_DIR = Path("./sources/gerardmer/gerardmer_0")


def sexe(cat: object) -> str | None:
    if not isinstance(cat, str) or not cat:
        return None
    return {"F": "F", "H": "M", "G": "M", "M": "M"}.get(cat.strip().upper()[-1])


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["H/F"] = df["Cat"].map(sexe)
    classe = df["Rang"].fillna("").str.match(r"^\d+\.?$")
    df.loc[~classe, "Temps"] = None
    return df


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
