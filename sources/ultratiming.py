"""Résultats Ultratiming : un CSV par épreuve dans ./sources/ultratiming/raw/.

Lit ./sources/ultratiming/url/urls.csv (écrit par ultratiming_links.py). Pour chaque épreuve,
`https://api.ultratiming.live/events/{événement}/trials/{épreuve}/results` donne le classement,
page par page (PAR_PAGE lignes). Chaque participation a : `user` (firstName, lastName ; un relais
a ses équipiers dans lastName, « LEDENT ROMAIN/MARECHAL PIERRE », et un firstName vide), `gender`
(M, F, EQ pour une équipe), `category` (« M24 », « EQM »), `club`, `status` (« 1_ranked »,
abandon…), `rank`, `raceNumber`, `finalTime` (secondes) et `intermediateResults` : des temps en
secondes nommés par leur point (`intermediatePointName` : « Natation », « Transition1 », « Vélo »,
« Transition2 », « Course »…).

Colonnes écrites : « Rang » (rang, sinon le statut abrégé : DNS, DNF, DSQ), « Dossard »,
« Nom » (« RASKIN Louis »), « Club », « Cat », « H/F », « Temps » (h:mm:ss), puis un temps par
point intermédiaire sous le libellé « Inter {point} » (ultratiming_organize.py reconnaît les
segments), plus name_epreuve, format_epreuve,
date_epreuve (JJ/MM/AAAA), lieu_epreuve, url_epreuve, year_epreuve, type_evenement, comme
timingzone.

Une épreuve dont le CSV existe déjà n'est pas retéléchargée ; une épreuve sans résultat n'est pas
écrite. Lancement depuis la racine du projet : `python sources/ultratiming.py`.
"""
import os
import time
from typing import Any

import pandas as pd
import requests

from ultratiming_links import API, get_json

SITE = "https://www.ultratiming.live"
URLS_CSV = "./sources/ultratiming/url/urls.csv"
OUTPUT_DIR = "./sources/ultratiming/raw/"
# Statut d'une participation sans rang (« 3_did_not_finish ») → abréviation des autres sources ;
# un statut absent d'ici (classé sans rang, en course) laisse le rang vide.
STATUTS = {
    "did_not_start": "DNS", "did_not_take_race_number": "DNS",
    "did_not_finish": "DNF", "out_of_race": "DNF", "disqualified": "DSQ",
}
PAR_PAGE = 500
PAUSE = 0.2  # secondes entre deux requêtes


def hhmmss(secondes: Any) -> str | None:
    """3716 → « 1:01:56 » ; vide ou nul → None."""
    if not isinstance(secondes, (int, float)) or secondes <= 0:
        return None
    secondes = int(secondes)
    return f"{secondes // 3600}:{secondes % 3600 // 60:02d}:{secondes % 60:02d}"


def participations(event_slug: str, trial_slug: str) -> list[dict[str, Any]]:
    """Toutes les participations classées ou non de l'épreuve, toutes pages confondues."""
    resultat: list[dict[str, Any]] = []
    page = 1
    while True:
        donnees = get_json(f"{API}/events/{event_slug}/trials/{trial_slug}/results",
                           {"itemsPerPage": PAR_PAGE, "page": page})
        time.sleep(PAUSE)
        resultat.extend(donnees["hydra:member"])
        if "hydra:next" not in donnees.get("hydra:view", {}):
            return resultat
        page += 1


def ligne(participation: dict[str, Any]) -> dict[str, Any]:
    """Une participation → une ligne aux libellés lisibles."""
    personne = participation.get("user") or {}
    prenom = (personne.get("firstName") or "").strip()
    nom = (personne.get("lastName") or "").strip()
    statut = (participation.get("status") or "").split("_", 1)[-1].lower()  # « 1_ranked »
    rang = participation.get("rank")
    if statut != "ranked" or rang is None:
        rang = STATUTS.get(statut)
    sexe = participation.get("gender")
    resultat: dict[str, Any] = {
        "Rang": rang,
        "Dossard": participation.get("raceNumber"),
        "Nom": f"{nom} {prenom}".strip() or None,
        "Club": participation.get("club") or None,
        "Cat": participation.get("category") or None,
        "H/F": sexe if sexe in ("M", "F") else None,
        "Temps": hhmmss(participation.get("finalTime")),
    }
    for inter in participation.get("intermediateResults") or []:
        if inter.get("type") == "time":
            resultat.setdefault(f"Inter {inter.get('intermediatePointName')}",
                                hhmmss(inter.get("value")))
    return resultat


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    epreuves = pd.read_csv(URLS_CSV, dtype=str)
    deja_faits = set(os.listdir(OUTPUT_DIR))
    ecrits, erreurs = 0, []
    for _, epreuve in epreuves.iterrows():
        fichier = f"{epreuve['event_slug']}_{epreuve['trial_slug']}.csv"
        if fichier in deja_faits:
            continue
        try:
            lignes = [ligne(p) for p in participations(epreuve["event_slug"],
                                                        epreuve["trial_slug"])]
        except (requests.RequestException, ValueError, KeyError) as e:
            print(f"{fichier} : erreur {e!r}")
            erreurs.append(fichier)
            continue
        if not any(l["Temps"] for l in lignes):
            print(f"{fichier} : aucun résultat, fichier non écrit")
            continue
        date = pd.Timestamp(epreuve["date"])
        df = pd.DataFrame(lignes)
        df["name_epreuve"] = epreuve["event_name"]
        df["format_epreuve"] = epreuve["trial_name"]
        df["date_epreuve"] = date.strftime("%d/%m/%Y")
        df["lieu_epreuve"] = epreuve["lieu"]
        df["url_epreuve"] = (f"{SITE}/evenement/{epreuve['event_slug']}"
                             f"/epreuve/{epreuve['trial_slug']}")
        df["year_epreuve"] = date.year
        df["type_evenement"] = epreuve["type_evenement"]
        df.to_csv(os.path.join(OUTPUT_DIR, fichier), index=False)
        deja_faits.add(fichier)
        ecrits += 1
        print(f"{fichier} : {len(df)} lignes")
    print(f"{ecrits} CSV écrits ({len(deja_faits)} dans {OUTPUT_DIR}) ; {len(erreurs)} en erreur")
    for erreur in erreurs:
        print(f"    {erreur}")


if __name__ == "__main__":
    main()
