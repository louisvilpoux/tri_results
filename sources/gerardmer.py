"""Résultats du Triathlon de Gérardmer : un CSV par épreuve dans ./sources/gerardmer/raw/.

La page https://triathlondegerardmer.com/resultats/ donne, par épreuve (une image par épreuve :
XL, DO, Decouverte, TriKids, Mini-Trikids), un lien par année vers les résultats :
- 2022 à 2026 : ACN Timing (`acn-timing.com/#/events/{id}/ctx/{contexte}/…`), qui lit l'API de
  ChronoRace. `results.chronorace.be/api/results/generic/uci/{contexte}/dh?key=cms` décrit les
  classements de l'édition (dossiers XL, Distance Olympique, Découverte, Tri Kids…, chacun avec un
  classement « Live » dont la clé est TRIXL1, TRIDO5…) ;
  `results.chronorace.be/api/results/table/search/{contexte}/{clé}?pageSize=5000` donne le
  classement entier (colonnes dans TableDefinition, temps des disciplines en millisecondes) ;
- 2019 et 2021 : ChronoRace (prod.chronorace.be), qui ne publie plus ces classements (« Pas de
  résultat », 01/12/2026) : non lus.

Épreuves gardées (EPREUVES) et format écrit dans format_epreuve : XL → L (1,9 / 90 / 21 km, le
format FFTRI sous lequel fftri_t2_area publie les éditions 2001 à 2018), Distance Olympique → M,
Découverte → S, TriKids (12-15 ans) → « TriKids (12-15 ans) », lu JEUNES par le SQL. Les
Mini-TriKids (8-11 ans) et SuperKids ne sont pas gardés.

Colonnes : celles du classement sous un libellé lisible (« Rang », « Dossard », « Nom », « Club »,
« Natation », « T1 », « Vélo », « T2 », « CAP », « Statut », « Temps », « Cat »… : LIBELLES), plus
name_epreuve (« Triathlon de Gerardmer », le nom fftri_t2_area), format_epreuve, date_epreuve
(JJ/MM/AAAA, lue dans le contexte « 20240907_gerardmer »), lieu_epreuve, url_epreuve, year_epreuve,
type_evenement.

Lancement depuis la racine du projet : `python sources/gerardmer.py`.
"""
import os
import re
from typing import Any

import pandas as pd
import requests
from bs4 import BeautifulSoup

PAGE_RESULTATS = "https://triathlondegerardmer.com/resultats/"
API = "https://results.chronorace.be/api/results"
OUTPUT_DIR = "./sources/gerardmer/raw/"
NOM = "Triathlon de Gerardmer"
LIEU = "Gérardmer (88400)"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}
# Épreuve de la page (nom de son image) → (dossier du classement dans l'arbre ChronoRace,
# format écrit dans format_epreuve).
EPREUVES = {
    "XL": (re.compile(r"^XL$", re.IGNORECASE), "L"),
    "DO": (re.compile(r"olymp|^DO$", re.IGNORECASE), "M"),
    "Decouverte": (re.compile(r"d[ée]couv", re.IGNORECASE), "S"),
    "TriKids": (re.compile(r"^tri ?kids", re.IGNORECASE), "TriKids (12-15 ans)"),
}
# Libellé d'une colonne ChronoRace (« groupe DisplayName ») → libellé écrit.
LIBELLES = {
    "Pos": "Rang", "#POS": "Rang", "#NR": "Dossard", "#NAME": "Nom", "#TEAM": "Club",
    "Swim #TIME": "Natation", "T1": "T1", "Bike #TIME": "Vélo", "T2": "T2",
    "Run #TIME": "CAP", "#LOCATION": "Statut", "#TIME": "Temps", "Categ Cat": "Cat",
    "Categ Rang": "Rang cat",
}


def get_json(url: str, params: dict[str, Any] | None = None) -> Any:
    resp = requests.get(url, params=params, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    return resp.json()


def liens_par_annee() -> dict[str, list[tuple[str, str]]]:
    """Contexte ChronoRace (« 20240907_gerardmer ») → [(épreuve, lien)], lu sur la page des
    résultats : chaque lien suit l'image de son épreuve."""
    soup = BeautifulSoup(requests.get(PAGE_RESULTATS, headers=HEADERS, timeout=60).text,
                         "html.parser")
    contextes: dict[str, list[tuple[str, str]]] = {}
    epreuve = None
    for element in soup.find_all(["img", "a"]):
        if element.name == "img":
            image = (element.get("src") or "").rsplit("/", 1)[-1]
            m = re.match(r"([A-Za-z-]+)-\d+x\d+\.", image)
            if m:
                epreuve = m.group(1) if m.group(1) in EPREUVES else None
            continue
        lien = element.get("href") or ""
        m = re.search(r"/ctx/(\d{8}_[a-z]+)/", lien)
        if epreuve and m and epreuve not in [e for e, _ in contextes.get(m.group(1), [])]:
            contextes.setdefault(m.group(1), []).append((epreuve, lien))
    return contextes


def classements(contexte: str) -> list[tuple[str, str]]:
    """(dossier, clé) des classements « Live » de l'édition : (« Distance Olympique », TRIDO5)."""
    arbre = get_json(f"{API}/generic/uci/{contexte}/dh", {"key": "cms"})
    resultat = []

    def parcours(noeud: dict[str, Any], dossier: str | None) -> None:
        for enfant in noeud.get("Childs") or []:
            if enfant.get("Type") == "result" and enfant.get("DisplayName") == "Live":
                cle = re.search(r'"key"\s*:\s*"([^"]+)"', enfant.get("Route") or "")
                if cle and dossier:
                    resultat.append((dossier, cle.group(1)))
            else:
                parcours(enfant, enfant.get("DisplayName"))

    parcours(arbre, None)
    return resultat


def temps(valeur: Any) -> Any:
    """Temps en millisecondes (1015680) → « 0:16:55 » ; 0 (pas de temps) → vide ; texte gardé."""
    if isinstance(valeur, (int, float)) and not isinstance(valeur, bool):
        if valeur <= 0:
            return None
        secondes = int(valeur) // 1000
        return f"{secondes // 3600}:{secondes % 3600 // 60:02d}:{secondes % 60:02d}"
    return valeur


def classement(contexte: str, cle: str) -> pd.DataFrame:
    """Classement entier, colonnes renommées (LIBELLES), temps en h:mm:ss."""
    data = get_json(f"{API}/table/search/{contexte}/{cle}", {"srch": "", "pageSize": 5000})
    colonnes = []
    for colonne in data["TableDefinition"]["Columns"]:
        if not colonne["Visible"] or colonne["Type"] == "Image":     # drapeaux, favoris
            colonnes.append(None)
            continue
        libelle = " ".join(p for p in (colonne["GroupDisplayName"], colonne["DisplayName"]) if p)
        libelle = LIBELLES.get(libelle, libelle)
        while libelle in colonnes:
            libelle += " bis"
        colonnes.append(libelle)
    lignes = []
    for groupe in data["Groups"]:
        for valeurs in groupe["SlaveRows"]:
            ligne = {c: temps(v) for c, v in zip(colonnes, valeurs) if c}
            ligne["Groupe"] = groupe.get("Name")
            lignes.append(ligne)
    return pd.DataFrame(lignes)


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for contexte, epreuves in sorted(liens_par_annee().items()):
        date = pd.Timestamp(contexte[:8])
        disponibles = classements(contexte)
        for epreuve, lien in epreuves:
            motif, format_epreuve = EPREUVES[epreuve]
            cles = [cle for dossier, cle in disponibles if motif.search(dossier)]
            if not cles:
                print(f"{contexte} : pas de classement pour {epreuve}")
                continue
            df = classement(contexte, cles[0])
            if df.empty:
                print(f"{contexte} : {epreuve} sans résultat")
                continue
            df["name_epreuve"] = NOM
            df["format_epreuve"] = format_epreuve
            df["date_epreuve"] = date.strftime("%d/%m/%Y")
            df["lieu_epreuve"] = LIEU
            df["url_epreuve"] = lien
            df["year_epreuve"] = date.year
            df["type_evenement"] = "triathlon_duathlon_aquathlon"
            fichier = f"{contexte}_{cles[0]}.csv"
            df.to_csv(os.path.join(OUTPUT_DIR, fichier), index=False)
            print(f"{fichier} : {epreuve} → {format_epreuve}, {len(df)} lignes")


if __name__ == "__main__":
    main()
