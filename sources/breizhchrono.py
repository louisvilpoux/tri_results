"""Résultats Breizh Chrono : un CSV par épreuve dans ./sources/breizhchrono/raw/.

Lit ./sources/breizhchrono/url/urls.csv (écrit par breizhchrono_links.py) et télécharge l'export
CSV de chaque épreuve (`/resultats-courses/{événement}/{épreuve}/export` : ISO-8859-1,
séparateur « ; », une colonne vide en fin de ligne). Colonnes publiées : « Statut » (FINISHER,
ABANDON…), « Classement », « Dossard », « Nom », « Prénom », « Sexe », « Club », « Catégorie »,
« Temps Officiel », puis pour chaque discipline son rang et son temps (« Natation », « VELO »,
« CAP », « T1 », « T2 »…).

Une épreuve retenue seulement par le nom de son événement (sport_dans_nom faux) n'est gardée que
si elle a des temps d'au moins deux disciplines différentes (DISCIPLINES) : la natation seule ou
la course à pied d'un festival de triathlon (« Défi du Dauphin », « Cross Trianon » du Versailles
Triathlon Festival) est écartée.

S'y ajoutent name_epreuve, format_epreuve, date_epreuve (JJ/MM/AAAA), lieu_epreuve, url_epreuve,
year_epreuve et type_evenement, comme timingzone. Une épreuve dont le CSV existe déjà n'est pas
retéléchargée ; une épreuve écartée ou sans résultat n'est pas écrite (elle est retéléchargée au
passage suivant, ce qui ne coûte qu'une requête).

Lancement depuis la racine du projet : `python sources/breizhchrono.py`.
"""
import io
import os
import re
import time
import unicodedata

import pandas as pd
import requests

URLS_CSV = "./sources/breizhchrono/url/urls.csv"
OUTPUT_DIR = "./sources/breizhchrono/raw/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}
PAUSE = 0.3  # secondes entre deux téléchargements
# Discipline d'une colonne de temps, par libellé sans accents ni ponctuation (« CAP 1 » → cap1).
DISCIPLINES = {
    "natation": "natation", "nat": "natation", "swim": "natation",
    "velo": "velo", "vtt": "velo", "bike": "velo",
    "cap": "cap", "cap1": "cap", "cap2": "cap", "course": "cap", "run": "cap",
}


def cle(libelle: str) -> str:
    texte = unicodedata.normalize("NFKD", libelle).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", texte.lower())


def lire_export(contenu: bytes) -> pd.DataFrame:
    """Export CSV → DataFrame en texte, sans la colonne vide de fin de ligne."""
    df = pd.read_csv(io.BytesIO(contenu), sep=";", encoding="latin-1", dtype=str)
    return df.loc[:, ~df.columns.str.startswith("Unnamed")]


def nb_disciplines(df: pd.DataFrame) -> int:
    """Nombre de disciplines différentes dont la colonne de temps a au moins une valeur."""
    return len({DISCIPLINES[cle(c)] for c in df.columns
                if cle(c) in DISCIPLINES and df[c].notna().any()})


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    epreuves = pd.read_csv(URLS_CSV, dtype=str)
    deja_faits = set(os.listdir(OUTPUT_DIR))
    ecrits, ecartes, erreurs = 0, 0, []
    for _, epreuve in epreuves.iterrows():
        fichier = f"{epreuve['event_slug']}_{epreuve['heat_slug']}.csv"
        if fichier in deja_faits:
            continue
        try:
            resp = requests.get(epreuve["url_export"], headers=HEADERS, timeout=60)
            resp.raise_for_status()
            time.sleep(PAUSE)
            df = lire_export(resp.content)
        except (requests.RequestException, ValueError, pd.errors.ParserError) as e:
            print(f"{fichier} : erreur {e!r}")
            erreurs.append(epreuve["url_export"])
            continue
        if df.empty:
            print(f"{fichier} : aucun résultat, fichier non écrit")
            continue
        if epreuve["sport_dans_nom"] != "True" and nb_disciplines(df) < 2:
            ecartes += 1
            print(f"{fichier} : pas plus d'une discipline, écartée")
            continue
        date = pd.Timestamp(epreuve["date"])
        df["name_epreuve"] = epreuve["event_name"]
        df["format_epreuve"] = epreuve["heat_name"]
        df["date_epreuve"] = date.strftime("%d/%m/%Y")
        df["lieu_epreuve"] = epreuve["lieu"]
        df["url_epreuve"] = epreuve["url_export"].removesuffix("/export")
        df["year_epreuve"] = date.year
        df["type_evenement"] = epreuve["type_evenement"]
        df.to_csv(os.path.join(OUTPUT_DIR, fichier), index=False)
        deja_faits.add(fichier)
        ecrits += 1
        print(f"{fichier} : {len(df)} lignes")
    print(f"{ecrits} CSV écrits ({len(deja_faits)} dans {OUTPUT_DIR}) ; {ecartes} épreuve(s) "
          f"écartée(s) ; {len(erreurs)} en erreur")
    for erreur in erreurs:
        print(f"    {erreur}")


if __name__ == "__main__":
    main()
