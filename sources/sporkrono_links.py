"""Liste des résultats Sporkrono à scraper : écrit ./sources/sporkrono/url/urls.csv.

Sporkrono (chronométreur du Nord-Est : Alsace, Lorraine, Aisne…) publie ses résultats sur
my.raceresult.com. Son site (Next.js) lit ses données dans une API GraphQL
(`https://api.sporkrono.fr/graphql`) : la requête `editions` donne les éditions passées de chaque
course, avec le type de la course (TRIATHLON, TRAIL, RUNNING, CYCLING, OTHER) et l'id RACE RESULT
de l'édition (`idRaceResult`). Le type TRIATHLON regroupe triathlons, duathlons, aquathlons et
bike & run ; on garde aussi les courses d'un autre type dont le nom parle d'un de ces sports.

Une ligne par événement RACE RESULT (les éditions sans id n'ont pas de résultats publiés) :
slug, event_name, date (AAAA-MM-JJ), lieu (« Ville (code postal) »), raceresult_id,
type_evenement (swimrun, sinon triathlon_duathlon_aquathlon, comme timingzone), url.

Lancement depuis la racine du projet : `python sources/sporkrono_links.py`.
"""
import re
from typing import Any

import pandas as pd
import requests

API = "https://api.sporkrono.fr/graphql"
URLS_CSV = "./sources/sporkrono/url/urls.csv"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Content-Type": "application/json",
}
# Requête FilterEditions du site, réduite aux champs utiles et complétée de idRaceResult.
REQUETE = """
query Editions($itemsPerPage: Int, $page: Int) {
  editions(itemsPerPage: $itemsPerPage, page: $page, order: [{date: "DESC", name: "DESC"}],
           excludeFuture: true) {
    paginationInfo { lastPage totalCount }
    collection {
      date
      name
      idRaceResult
      race { urlIdSEO name type postalAddress { zipCode city } }
    }
  }
}
"""
SPORTS = re.compile(r"\btri|duathlon|aquathlon|swim ?run|bike (and|&|et) run", re.IGNORECASE)
SWIMRUN = re.compile(r"swim ?run", re.IGNORECASE)


def editions() -> list[dict[str, Any]]:
    """Toutes les éditions passées, toutes courses confondues."""
    resultat = []
    page = 1
    while True:
        resp = requests.post(
            API, json={"query": REQUETE, "variables": {"itemsPerPage": 100, "page": page}},
            headers=HEADERS, timeout=60,
        )
        resp.raise_for_status()
        donnees = resp.json()["data"]["editions"]
        resultat.extend(donnees["collection"])
        derniere = donnees["paginationInfo"]["lastPage"]
        print(f"API : page {page}/{derniere}")
        if page >= derniere:
            return resultat
        page += 1


def slug(texte: str) -> str:
    """« TRIATHLON DU CHEMIN DES DAMES » → « triathlon-du-chemin-des-dames »."""
    return re.sub(r"[^a-z0-9]+", "-", texte.lower()).strip("-")


def lieu(adresse: dict[str, Any] | None) -> str | None:
    """« Chamouille (02860) », comme fftri_t2_area."""
    if not adresse or not adresse.get("city"):
        return None
    code_postal = adresse.get("zipCode")
    return f"{adresse['city']} ({code_postal})" if code_postal else adresse["city"]


def main() -> None:
    lignes = []
    for edition in editions():
        course = edition["race"]
        if course["type"] != "TRIATHLON" and not SPORTS.search(course["name"]):
            continue
        if not edition["idRaceResult"]:
            continue
        date = edition["date"][:10]
        lignes.append({
            "slug": f"{slug(course['name'])}-{date[:4]}",
            "event_name": course["name"],
            "date": date,
            "lieu": lieu(course["postalAddress"]),
            "raceresult_id": int(edition["idRaceResult"]),
            "type_evenement": (
                "swimrun" if SWIMRUN.search(course["name"]) else "triathlon_duathlon_aquathlon"
            ),
            "url": f"https://www.sporkrono.fr/courses/{course['urlIdSEO']}/{slug(course['name'])}/",
        })
    # Une course publiée en plusieurs fiches (une par jour ou par format : Elsassman, Festrival)
    # partage un même événement RACE RESULT : il n'est gardé qu'une fois, à sa première date.
    urls = (pd.DataFrame(lignes).sort_values(["date", "slug"])
            .drop_duplicates("raceresult_id"))
    urls.to_csv(URLS_CSV, index=False)
    print(f"{len(urls)} éditions avec résultats écrites dans {URLS_CSV}")


if __name__ == "__main__":
    main()
