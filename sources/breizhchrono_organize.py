"""Mise en forme des CSV Breizh Chrono : ./sources/breizhchrono/raw/ → breizhchrono_0/.

Mêmes colonnes que protiming_0 et timingzone_0, par la fonction organise de
timingzone_organize.py. Les colonnes de l'export Breizh Chrono sont d'abord ramenées aux libellés
qu'elle reconnaît :
- « Nom » et « Prénom » réunis en « Nom » (« GAULUPEAU Nathan ») ; duos et relais publiés
  « NOM1 PRÉNOM1/NOM2 PRÉNOM2 » avec « . » en prénom → « Equipiers » (organise en fait « A & B ») ;
- « Classement » → « Rang » ; sans classement, le « Statut » (ABANDON, DISQUALIFIE…) en tient lieu ;
- « Temps Officiel » → « Temps », « Catégorie » → « Cat », « Sexe » → « H/F » ;
- sans « Temps Officiel », le « Temps Réel » ;
- « Club » vidé quand c'est la ville du participant sans club (« LYON (69000) ») ;
- les temps des disciplines gardent leur libellé quand organise le connaît (« Natation », « Vélo »,
  « VELO », « Course », « CAP », « T1 », « T2 ») ; les autres sont renommés (SEGMENTS :
  « Chg Nat. », « Transition 1 » → T1, « Course à pied » → Course…). Colonnes cumulées ou par tour (« Natation +
  T1 », « Vélo Tour 1 ») ignorées, comme les rangs par discipline (« Classement Natation »).
Le lieu (« Versailles (78000) ») est celui de url/urls.csv, déjà écrit dans raw/. Un classement
publié sous deux fiches d'événement (mêmes dossards, noms et temps) n'est repris qu'une fois.

Lancement depuis la racine du projet : `python sources/breizhchrono_organize.py`.
"""
import os
import re
import shutil
import unicodedata
from pathlib import Path

import pandas as pd

from timingzone_organize import organise

RAW_DIR = Path("./sources/breizhchrono/raw")
OUTPUT_DIR = Path("./sources/breizhchrono/breizhchrono_0")
RENOMMAGES = {"Temps Officiel": "Temps", "Catégorie": "Cat", "Sexe": "H/F"}
# Segments sous un libellé qu'organise ne connaît pas (clé : libellé sans accents, ponctuation ni
# majuscules) → libellé connu. Les transitions s'appellent « Chg Nat. », « Transition 1 », « T Nat »
# (changement après la natation) ; en duathlon, « Course 1 » / « Course à pied 1 » est la première
# course à pied (rangée dans swim par organise, comme « Cap 1 »).
SEGMENTS = {
    "chgnat": "T1", "transition1": "T1", "tnat": "T1", "tnatation": "T1",
    "transitionnatationvelo": "T1", "transitionnagevelo": "T1",
    "chgvelo": "T2", "transition2": "T2", "tvelo": "T2", "transitionvelocap": "T2",
    "vtt": "Vélo",
    "courseapied": "Course", "courseapieds": "Course",
    "course1": "Cap 1", "courseapied1": "Cap 1", "course2": "Cap 2", "courseapied2": "Cap 2",
}


def cle(libelle: str) -> str:
    texte = unicodedata.normalize("NFKD", libelle).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", texte.lower())


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    renommages = {}
    for colonne in df.columns:
        cible = SEGMENTS.get(cle(colonne))
        if cible and cible not in df.columns and cible not in renommages.values():
            renommages[colonne] = cible
    # temps réel (sans pénalité ni décalage de vague) quand le temps officiel manque
    reel = next((c for c in df.columns if cle(c) == "tempsreel"), None)
    if "Temps Officiel" not in df.columns and reel:
        renommages[reel] = "Temps Officiel"
    df = df.rename(columns=renommages)
    if "Prénom" in df.columns:
        # duos : « PONCET ANTOINE/JASLET EMMANUEL » dans Nom, « . » dans Prénom
        prenom = df["Prénom"].fillna("").where(df["Prénom"].fillna("").str.contains(r"\w"), "")
        df["Nom"] = (df["Nom"].fillna("") + " " + prenom).str.strip()
        df = df.drop(columns="Prénom")
    if "Club" in df.columns:
        # sans club, l'export donne la ville du participant (« LYON (69000) ») : pas un club
        df["Club"] = df["Club"].where(~df["Club"].fillna("").str.match(r"^.+\(\d{5}\)$"))
    noms = df["Nom"].replace("", None).dropna()
    if not noms.empty and noms.str.contains("/").mean() > 0.5:
        df = df.rename(columns={"Nom": "Equipiers"})    # organise en fait « A & B »
    if "Classement" in df.columns:
        rang = df["Classement"]
        if "Statut" in df.columns:
            rang = rang.fillna(df["Statut"].where(df["Statut"] != "FINISHER"))
        df = df.drop(columns="Classement").assign(Rang=rang)
    # organise lit le sexe dans le groupe de la liste (RACE RESULT) ; l'export n'en a pas
    return df.rename(columns=RENOMMAGES).assign(Groupe=None)


def main() -> None:
    shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
    os.mkdir(OUTPUT_DIR)
    fichiers = sorted(RAW_DIR.glob("*.csv"))
    vus: set[tuple] = set()
    doublons = 0
    for chemin in fichiers:
        df = pd.read_csv(chemin, dtype=str)
        # Classement publié sous deux événements (« Versailles Triathlon Festival 2024 » et
        # « Versailles Triathlon Festival Swimrun 2024 », « … horaires 2026 ») : gardé une fois.
        empreinte = tuple(sorted(map(tuple, df.reindex(
            columns=["Dossard", "Nom", "Prénom", "Temps Officiel"]).fillna("").values)))
        if empreinte in vus:
            doublons += 1
            continue
        vus.add(empreinte)
        organise(prepare(df), {}).to_csv(OUTPUT_DIR / chemin.name, index=False)
    print(f"{len(fichiers) - doublons} fichiers écrits dans {OUTPUT_DIR} ; "
          f"{doublons} classement(s) en double non repris")


if __name__ == "__main__":
    main()
