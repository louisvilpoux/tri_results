"""Liste des épreuves Ultratiming à scraper : écrit ./sources/ultratiming/url/urls.csv.

Ultratiming (chronométreur belge, aussi dans le nord et l'est de la France) publie ses résultats
sur https://www.ultratiming.live, un site Next.js qui lit l'API https://api.ultratiming.live
(API Platform, format JSON-LD). `/events/last_results` donne les événements passés, du plus récent
au plus ancien (2 632 le 02/12/2026, 2018 à 2026, tous sports), chacun avec ses épreuves
(`trials`) et le sport de chacune.

On garde les épreuves des sports multisport (SPORTS) : Triathlon, Duathlon, Aquathlon, SwimRun,
Run & Bike, Bike & Run. Les compétitions scolaires UNSS (classements d'établissements : « Collège
Saint-Ouen 1 ») ne sont pas gardées.

Colonnes : event_slug, event_name, date (AAAA-MM-JJ), lieu (ville publiée), trial_slug,
trial_name, sport, distance (km, quand elle est publiée), type_evenement (swimrun, sinon
triathlon_duathlon_aquathlon, comme timingzone).

Lancement depuis la racine du projet : `python sources/ultratiming_links.py`.
"""
import re
import time
from typing import Any

import pandas as pd
import requests

API = "https://api.ultratiming.live"
URLS_CSV = "./sources/ultratiming/url/urls.csv"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/ld+json",
}
SPORTS = {"Triathlon", "Duathlon", "Aquathlon", "SwimRun", "Swimrun", "Run & Bike", "Bike & Run"}
SCOLAIRE = re.compile(r"\bunss\b", re.IGNORECASE)


def get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    """GET JSON avec trois essais espacés : l'API répond parfois très lentement (délai dépassé
    à la 24e page de la liste le 02/12/2026)."""
    for essai in range(3):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=120)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            if essai == 2:
                raise
            time.sleep(10 * (essai + 1))
    raise AssertionError("inaccessible")


def evenements() -> list[dict[str, Any]]:
    """Tous les événements passés, page après page."""
    resultat = []
    page = 1
    while True:
        donnees = get_json(f"{API}/events/last_results", {"itemsPerPage": 100, "page": page})
        resultat.extend(donnees["hydra:member"])
        print(f"API : page {page}, {len(resultat)}/{donnees['hydra:totalItems']} événements")
        if "hydra:next" not in donnees.get("hydra:view", {}):
            return resultat
        page += 1


def main() -> None:
    lignes = []
    for evenement in evenements():
        if SCOLAIRE.search(evenement["name"]) or not evenement.get("beginDate"):
            continue
        for epreuve in evenement["trials"]:
            sport = (epreuve.get("sport") or {}).get("name")
            if sport not in SPORTS:
                continue
            lignes.append({
                "event_slug": evenement["slug"],
                "event_name": evenement["name"],
                "date": evenement["beginDate"][:10],
                "lieu": evenement.get("location"),
                "trial_slug": epreuve["slug"],
                "trial_name": epreuve["name"],
                "sport": sport,
                "distance": epreuve.get("distance") or None,
                "type_evenement": (
                    "swimrun" if sport.lower() == "swimrun" else "triathlon_duathlon_aquathlon"
                ),
            })
    urls = pd.DataFrame(lignes).sort_values(["date", "event_slug", "trial_slug"])
    urls.to_csv(URLS_CSV, index=False)
    print(f"{len(urls)} épreuves de {urls['event_slug'].nunique()} événements écrites "
          f"dans {URLS_CSV}")


if __name__ == "__main__":
    main()
