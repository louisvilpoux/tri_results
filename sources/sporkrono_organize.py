"""Mise en forme des CSV Sporkrono : ./sources/sporkrono/raw/ → sporkrono_0/.

Mêmes colonnes que protiming_0 et timingzone_0, par la fonction organise de
timingzone_organize.py, qui reconnaît la plupart des libellés publiés (« Pos. » ou « Rank » :
rang ou statut DNF, DNS… ; « Cat. » : « SEM », sexe à la fin ; « Temps » ou « Time » ; segments
« T1 », « Vélo », « T2 », « Course »).

Les mises en page de Sporkrono varient d'un événement à l'autre ; avant organise, prepare ramène
leurs libellés à ceux qu'elle connaît :
- temps : « Arrivée » → « Temps » ; premier segment « Natation/Run » (natation, ou première course
  à pied d'un duathlon) → « Natation » ;
- personne : « Nom Prénom », « Nom Prénom/Relais », « Name » (« BREHANT maxime », « alice GORRY »)
  → « Nom Prénom » ;
- club : « Club », « Club/Equipe », « Club/Team », « Club/Relais », « Club/Equipiers »,
  « Equipe/Club », « Team », et « Equipe » à côté d'un nom de personne → « Club » ;
- équipiers : une colonne de nom ou de club dont les valeurs listent plusieurs personnes séparées
  par « / » (« GERARDIN Nathan / BONFILS Noé », « Noms/Prénoms » des bike & run, « Nom Prénom » des
  relais du Champman) → « Equipiers » ; organise en fait le nom de l'équipe (« A & B ») quand
  aucune colonne ne le donne. « Equipe » sans nom de personne (« ASPTT », Bike and Run du Grillen)
  reste le nom de l'équipe ;
- « Sexe » (F pour les femmes, vide sinon, voir sporkrono.py) → « H/F », lu comme une colonne de
  sexe ; le sexe des hommes vient de leur catégorie.
Le lieu (« Chamouille (02860) ») est celui de url/urls.csv, déjà écrit dans raw/.

Lancement depuis la racine du projet : `python sources/sporkrono_organize.py`.
"""
import os
import shutil
from pathlib import Path

import pandas as pd

from timingzone_organize import organise

RAW_DIR = Path("./sources/sporkrono/raw")
OUTPUT_DIR = Path("./sources/sporkrono/sporkrono_0")
RENOMMAGES = {"Arrivée": "Temps", "Natation/Run": "Natation", "Sexe": "H/F"}
COLONNES_NOM = ["Nom Prénom", "Nom Prénom/Relais", "Name", "Noms/Prénoms"]
COLONNES_CLUB = ["Club", "Club/Equipe", "Club/Team", "Club/Relais", "Club/Equipiers",
                 "Equipe/Club", "Team"]


def liste_equipiers(serie: pd.Series) -> bool:
    """Vrai si la plupart des valeurs remplies listent plusieurs personnes (« A / B »)."""
    valeurs = serie.dropna()
    return not valeurs.empty and valeurs.str.contains(" / ").mean() > 0.5


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=RENOMMAGES)
    renommages: dict[str, str] = {}
    nom = next((c for c in COLONNES_NOM if c in df.columns), None)
    club = next((c for c in COLONNES_CLUB if c in df.columns), None)
    if club is None and nom and "Equipe" in df.columns:
        club = "Equipe"             # « Equipe » à côté d'un nom de personne : le club
    a_retirer = [c for c in COLONNES_NOM + COLONNES_CLUB
                 if c in df.columns and c not in (nom, club)]
    for colonne, cible in ((nom, "Nom Prénom"), (club, "Club")):
        if colonne:
            renommages[colonne] = "Equipiers" if liste_equipiers(df[colonne]) else cible
    return df.drop(columns=a_retirer).rename(columns=renommages)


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
