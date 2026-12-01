"""Résultats Sporkrono : un CSV par épreuve dans ./sources/sporkrono/raw/.

Lit ./sources/sporkrono/url/urls.csv (écrit par sporkrono_links.py). Chaque événement est publié
sur RACE RESULT avec la mise en page de Sporkrono : deux listes communes à toutes les épreuves,
« En ligne|Live » et « En ligne|Final » (le classement : arrivés, puis abandons et non-partants).
Une liste commune ne se lit pas épreuve par épreuve avec le paramètre `contest` (404 « list not
found ») : on la filtre comme le site, avec `f` = « épreuve \\f sexe \\f intermédiaire »
(« FORMAT M\\f<Ignore>\\f<Ignore> »), et on garde les lignes du groupe de l'épreuve
(« #4_FORMAT M »).
Seul le temps total est publié dans le classement (pas de temps par discipline). Les événements
plus anciens ont une liste par épreuve (« Classements|Classement général ») : ils sont lus comme
ceux de timingzone (voir lignes_epreuve), avec leurs temps par discipline quand ils sont publiés.

Les épreuves d'un autre sport publiées avec un triathlon (cyclo-cross « CX U15 HOMME » du Brumath
Cross Day, courses à pied « 5KM », « PADDLE RUN ») ne sont pas lues (AUTRE_SPORT).

Colonnes : celles de la liste, sous leur libellé publié, qui varie d'un événement à l'autre
(« Pos. » ou « Rank », « Nom Prénom » ou « Name », « Club », « Club/Equipe » ou « Team »,
« Temps », « Arrivée » ou « Time »…), plus « Dossard », « Groupe » et « Sexe » (F quand la ligne
est colorée pour une femme, voir SEXE_FEMME), puis name_epreuve, format_epreuve, date_epreuve
(JJ/MM/AAAA), lieu_epreuve, url_epreuve, year_epreuve, type_evenement, comme timingzone.

Une épreuve dont le CSV existe déjà n'est pas retéléchargée, ni un événement dont une épreuve a
déjà son CSV ; une épreuve sans résultat n'est pas écrite. RACE RESULT renvoie des 404 passagers
(voir timingzone.get_json) : relancer le script reprend les événements restés en erreur.

Lancement depuis la racine du projet : `python sources/sporkrono.py`.
"""
import os
import re
from typing import Any

import pandas as pd
import requests

import timingzone
from timingzone import RACERESULT, colonnes_evenement, get_json, lignes_groupes, sans_accents

URLS_CSV = "./sources/sporkrono/url/urls.csv"
OUTPUT_DIR = "./sources/sporkrono/raw/"
LISTE_CLASSEMENT = "En ligne|Final"
# Expression de couleur de ligne : « C(#C71585) » pour une femme, vide sinon.
SEXE_FEMME = 'if([SEX]="f"; "C(#C71585)"; "")'
AUTRE_SPORT = re.compile(r"^cx\b|cyclo|paddle|trail|marche|^\d+ ?km$")


def colonnes_liste(data: dict[str, Any]) -> list[tuple[str, int]]:
    """(libellé, position dans la ligne) des colonnes affichées, libellés rendus uniques."""
    champs = data["DataFields"]
    colonnes: list[tuple[str, int]] = []
    for champ in data["list"]["Fields"]:
        libelle = (champ.get("Label") or "").strip() or champ["Expression"]
        nom, n = libelle, 2
        while nom in [c for c, _ in colonnes] or nom in ("Dossard", "Groupe", "Sexe"):
            nom, n = f"{libelle} {n}", n + 1
        colonnes.append((nom, champs.index(champ["Expression"])))
    return colonnes


def resultats_contest(rr_id: int, config: dict[str, Any], nom: str) -> list[dict[str, Any]]:
    """Lignes du classement de l'épreuve `nom`, colonnes sous leur libellé publié."""
    data = get_json(
        f"https://{config.get('server') or 'my.raceresult.com'}/{rr_id}/results/list",
        {"key": config["key"], "listname": LISTE_CLASSEMENT, "page": "results", "contest": "0",
         "r": "all", "l": 0, "f": f"{nom}\f<Ignore>\f<Ignore>"},
    )
    champs = data["DataFields"]
    colonnes = colonnes_liste(data)
    sexe = champs.index(SEXE_FEMME) if SEXE_FEMME in champs else None
    lignes = []
    for groupe, valeurs in lignes_groupes(data["data"]):
        # premier niveau du groupe : l'épreuve (« FORMAT M », ou « FORMAT M / Femmes »)
        if groupe is None or groupe.split(" / ")[0].strip() != nom.strip():
            continue
        ligne: dict[str, Any] = {"Dossard": valeurs[champs.index("BIB")]}
        ligne.update({libelle: valeurs[i] for libelle, i in colonnes})
        ligne["Groupe"] = groupe
        ligne["Sexe"] = "F" if sexe is not None and valeurs[sexe] else None
        lignes.append(ligne)
    return lignes


def lignes_epreuve(rr_id: int, config: dict[str, Any], contest: str, nom: str,
                   liste_finale: bool) -> list[dict[str, Any]]:
    """Classement d'une épreuve : liste « En ligne|Final » filtrée (mise en page Sporkrono), sinon,
    pour les événements à une liste par épreuve (anciens : Duathlon de Betschdorf 2019, Champman
    2019…) ou quand la liste filtrée répond 404 (une partie des événements de 2024-2025, serveur
    my1), le classement scratch de l'épreuve comme pour timingzone."""
    if liste_finale:
        try:
            return resultats_contest(rr_id, config, nom)
        except requests.HTTPError:
            pass
    liste = timingzone.liste_classement(config, contest)
    if liste is None:
        return []
    lignes = timingzone.resultats_contest(rr_id, "results", config, liste, contest)
    for ligne in lignes:
        ligne.setdefault("Sexe", None)
    return lignes


def scrape_evenement(evenement: pd.Series, deja_faits: set[str]) -> None:
    """Écrit un CSV par épreuve de l'événement qui n'a pas encore le sien."""
    rr_id = int(evenement["raceresult_id"])
    prefixe = f"{evenement['slug']}_rr{rr_id}_"
    # Événement déjà téléchargé : pas de nouvelle requête (RACE RESULT refuse une partie des
    # requêtes quand on l'interroge trop).
    if any(f.startswith(prefixe) for f in deja_faits):
        return
    try:
        config = get_json(f"{RACERESULT}/{rr_id}/results/config", {"lang": "fr"})
    except requests.HTTPError:
        print(f"{evenement['slug']} : RACE RESULT {rr_id} introuvable, "
              "relancer le script plus tard")
        return
    liste_finale = any(liste["Name"] == LISTE_CLASSEMENT
                       for liste in config["TabConfig"].get("Lists") or [])
    infos = {**evenement, "sport": evenement["type_evenement"]}
    for contest, nom in config["contests"].items():
        fichier = f"{prefixe}{contest}.csv"
        format_epreuve = re.sub(r"\s+", " ", nom).strip()
        if AUTRE_SPORT.search(sans_accents(format_epreuve)):
            print(f"{evenement['slug']} : {format_epreuve} pas une épreuve multisport, ignorée")
            continue
        lignes = lignes_epreuve(rr_id, config, contest, nom, liste_finale)
        if not lignes:
            print(f"{evenement['slug']} : {format_epreuve} sans résultat, fichier non écrit")
            continue
        print(f"{evenement['slug']} : {format_epreuve} ({len(lignes)} lignes)")
        df = pd.DataFrame(lignes)
        url =f"{RACERESULT}/{rr_id}/results"
        for colonne, valeur in colonnes_evenement(pd.Series(infos), format_epreuve, url).items():
            df[colonne] = valeur
        df.to_csv(os.path.join(OUTPUT_DIR, fichier), index=False)
        deja_faits.add(fichier)


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    evenements = pd.read_csv(URLS_CSV)
    deja_faits = set(os.listdir(OUTPUT_DIR))
    erreurs = []
    for _, evenement in evenements.iterrows():
        try:
            scrape_evenement(evenement, deja_faits)
        except (requests.RequestException, KeyError, ValueError) as e:
            # Un événement en erreur n'arrête pas les autres ; relancer le script le reprend.
            print(f"{evenement['slug']} : erreur {e!r}")
            erreurs.append(evenement["slug"])
    print(f"{len(deja_faits)} CSV dans {OUTPUT_DIR} ; {len(erreurs)} événement(s) en erreur")
    for erreur in erreurs:
        print(f"    {erreur}")


if __name__ == "__main__":
    main()
