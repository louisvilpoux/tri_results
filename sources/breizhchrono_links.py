"""Liste des épreuves Breizh Chrono à scraper : écrit ./sources/breizhchrono/url/urls.csv.

Breizh Chrono (chronométreur breton, aussi en Île-de-France et en Gironde : Frenchman, Versailles
Triathlon Festival) publie ses résultats sur https://resultats.breizhchrono.com, de 2017 à
aujourd'hui, tous sports confondus :
1. la liste des événements, 20 par page (`?nom=&mois=&annee=&departement=&page=n`) : nom, date
   (« Le 29/11/2026 » ou « Du 14/11/2026 au 15/11/2026 »), département, adresse de la page de
   l'événement (`/resultats-courses/{événement}`) ;
2. la page de chaque événement : ses épreuves (`/resultats-courses/{événement}/{épreuve}`, chacune
   avec un export CSV `.../export`) et, dans les titres, le lieu (« … - 78000 - Versailles »).

Le site ne dit pas le sport d'un événement. On garde les épreuves dont le nom, ou celui de leur
événement, parle de triathlon, duathlon, aquathlon, swimrun ou bike & run (SPORTS) ; celles qui
ne sont retenues que par le nom de l'événement (« Défi du Dauphin 1km » du Versailles Triathlon
Festival, une épreuve de natation) sont triées par breizhchrono.py selon leurs colonnes.

Colonnes : event_slug, event_name, date (AAAA-MM-JJ), lieu (« Versailles (78000) »),
departement, heat_slug, heat_name, sport_dans_nom (l'épreuve elle-même nomme le sport),
type_evenement (swimrun, sinon triathlon_duathlon_aquathlon, comme timingzone), url_export.

Lancement depuis la racine du projet : `python sources/breizhchrono_links.py`.
"""
import re
import time
import warnings
from typing import Any

import pandas as pd
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

# Les pages d'événement commencent par une déclaration XML : sans effet sur la lecture en HTML.
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

SITE = "https://resultats.breizhchrono.com"
URLS_CSV = "./sources/breizhchrono/url/urls.csv"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}
SPORTS = re.compile(
    r"\btri|duathlon|aquathlon|swim ?run|bike ?(and|&|et|n)? ?run|run ?(and|&|et) ?bike",
    re.IGNORECASE)
SWIMRUN = re.compile(r"swim ?run", re.IGNORECASE)
AUTRE_MULTISPORT = re.compile(r"\btri|duathlon|aquathlon", re.IGNORECASE)
PAUSE = 0.3  # secondes entre deux pages, pour ménager le site


def get(url: str, params: dict[str, Any] | None = None) -> str:
    resp = requests.get(url, params=params, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    time.sleep(PAUSE)
    return resp.text


def evenements() -> list[dict[str, Any]]:
    """Tous les événements de la liste, page après page jusqu'à une page vide."""
    resultat = []
    page = 0
    while True:
        soup = BeautifulSoup(
            get(SITE, {"nom": "", "mois": "", "annee": "", "departement": "", "page": page}),
            "html.parser")
        lignes = soup.select("tr[onclick*='/resultats-courses/']")
        if not lignes:
            return resultat
        for ligne in lignes:
            adresse = re.search(r"'(/resultats-courses/[^']+)'", ligne["onclick"]).group(1)
            cellules = [td.get_text(" ", strip=True) for td in ligne.find_all("td")]
            date = re.search(r"(\d{2})/(\d{2})/(\d{4})", cellules[1])
            resultat.append({
                "event_slug": adresse.rsplit("/", 1)[-1],
                "event_name": cellules[0],
                "date": f"{date.group(3)}-{date.group(2)}-{date.group(1)}" if date else None,
                "departement": cellules[2],
            })
        print(f"liste : page {page + 1}, {len(resultat)} événements")
        page += 1


def lieu(soup: BeautifulSoup) -> str | None:
    """« Résultats … - Versailles Triathlon Festival 2025 - 78000 - Versailles » →
    « Versailles (78000) »."""
    titre = soup.find("title")
    m = re.search(r" - (\d{5}) - (.+)$", titre.get_text(strip=True)) if titre else None
    return f"{m.group(2).strip()} ({m.group(1)})" if m else None


def epreuves(evenement: dict[str, Any]) -> list[dict[str, Any]]:
    """Épreuves retenues d'un événement (voir SPORTS)."""
    adresse = f"/resultats-courses/{evenement['event_slug']}"
    soup = BeautifulSoup(get(SITE + adresse), "html.parser")
    resultat = []
    vues = set()
    for lien in soup.select(f"a[href^='{adresse}/']"):
        heat_slug = lien["href"].removeprefix(adresse + "/")
        if "/" in heat_slug or heat_slug in vues:
            continue        # lien d'export (…/export) ou épreuve déjà vue
        vues.add(heat_slug)
        heat_name = lien.get_text(" ", strip=True)
        sport_dans_nom = bool(SPORTS.search(heat_name))
        if not sport_dans_nom and not SPORTS.search(evenement["event_name"]):
            continue
        swimrun = SWIMRUN.search(heat_name) or (
            SWIMRUN.search(evenement["event_name"]) and not AUTRE_MULTISPORT.search(heat_name))
        resultat.append({
            **evenement,
            "lieu": lieu(soup),
            "heat_slug": heat_slug,
            "heat_name": heat_name,
            "sport_dans_nom": sport_dans_nom,
            "type_evenement": "swimrun" if swimrun else "triathlon_duathlon_aquathlon",
            "url_export": f"{SITE}{adresse}/{heat_slug}/export",
        })
    return resultat


def main() -> None:
    lignes = []
    liste = evenements()
    for i, evenement in enumerate(liste, 1):
        try:
            trouvees = epreuves(evenement)
        except requests.RequestException as e:
            print(f"{evenement['event_slug']} : erreur {e!r}")
            continue
        lignes.extend(trouvees)
        if trouvees:
            print(f"[{i}/{len(liste)}] {evenement['event_name']} : {len(trouvees)} épreuve(s)")
    colonnes = ["event_slug", "event_name", "date", "lieu", "departement", "heat_slug",
                "heat_name", "sport_dans_nom", "type_evenement", "url_export"]
    urls = pd.DataFrame(lignes, columns=colonnes).sort_values(["date", "event_slug", "heat_slug"])
    urls.to_csv(URLS_CSV, index=False)
    print(f"{len(urls)} épreuves de {urls['event_slug'].nunique()} événements écrites "
          f"dans {URLS_CSV}")


if __name__ == "__main__":
    main()
