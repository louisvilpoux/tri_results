"""Tests du duel (/athletes/{id}/duel/{autre_id}), des rivaux (/athletes/{id}/rivaux) et des
courses à venir (/athletes/{id}/a-venir).

Comme test_athletes.py, ils s'exécutent contre la base PostgreSQL locale et vérifient des
propriétés plutôt que des valeurs précises. Lancement : `cd api && pytest`.
"""

from datetime import date
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from main import (
    MIN_RIVAL_RACES,
    app,
    duel_winner,
    engine,
    is_valid_rank,
    median_seconds,
    next_edition_month,
    time_to_seconds,
)
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

client = TestClient(app)


def query_row(sql: str) -> Any:
    try:
        with engine.connect() as connection:
            row = connection.execute(text(sql)).first()
    except OperationalError:
        pytest.skip("Base PostgreSQL indisponible")
    if row is None:
        pytest.skip("Aucune donnée adaptée dans la base")
    return row


@pytest.fixture(scope="module")
def rivals_pair() -> tuple[int, int]:
    """Deux athlètes qui ont couru au moins trois épreuves ensemble (résultats individuels)."""
    row = query_row(
        """
        WITH individuels AS (
            SELECT athlete_id, epreuve_id FROM results
            WHERE equipe IS FALSE AND sous_classement IS FALSE
              AND type_epreuve IN ('triathlon', 'duathlon')
        )
        SELECT a.athlete_id AS a, b.athlete_id AS b
        FROM individuels a
        JOIN individuels b ON b.epreuve_id = a.epreuve_id AND b.athlete_id > a.athlete_id
        WHERE a.athlete_id IN (
            SELECT athlete_id FROM results GROUP BY athlete_id HAVING COUNT(*) BETWEEN 10 AND 30
            ORDER BY athlete_id LIMIT 200
        )
        GROUP BY a.athlete_id, b.athlete_id
        HAVING COUNT(DISTINCT a.epreuve_id) >= 3
        ORDER BY a.athlete_id, b.athlete_id
        LIMIT 1
        """
    )
    return int(row.a), int(row.b)


def get_duel(athlete_id: int, other_id: int) -> dict[str, Any]:
    response = client.get(f"/athletes/{athlete_id}/duel/{other_id}")
    assert response.status_code == 200, response.text
    return response.json()


# ----------------------
# Fonctions pures
# ----------------------
def test_duel_winner_uses_official_place() -> None:
    def result(clt: int | None) -> Any:
        return SimpleNamespace(clt=clt)

    assert duel_winner(result(3), result(10)) == "a"
    assert duel_winner(result(10), result(3)) == "b"
    # un classé bat un non-classé (0 ou code de statut prolivesport)
    assert duel_winner(result(50), result(99995)) == "a"
    assert duel_winner(result(0), result(50)) == "b"
    assert duel_winner(result(None), result(0)) is None
    # même place (deux classements dans l'épreuve) : pas de vainqueur
    assert duel_winner(result(4), result(4)) is None


def test_median_seconds() -> None:
    assert median_seconds([]) is None
    assert median_seconds([5, -3, 10]) == 5
    assert median_seconds([1, 2, 3, 10]) == 2  # (2 + 3) / 2 arrondi au pair


def test_next_edition_month() -> None:
    today = date(2026, 11, 28)
    assert next_edition_month("2026-03-29", today) == "2027-03"
    assert next_edition_month("2025-11-02", today) == "2026-11"  # mois en cours : pas encore passé
    assert next_edition_month("2025-09-28", today) is None  # prochaine édition déjà passée
    assert next_edition_month("pas une date", today) is None


# ----------------------
# Duel
# ----------------------
def test_duel_same_athlete_is_rejected(rivals_pair: tuple[int, int]) -> None:
    athlete_id, _ = rivals_pair
    assert client.get(f"/athletes/{athlete_id}/duel/{athlete_id}").status_code == 422


def test_duel_unknown_athlete_returns_404(rivals_pair: tuple[int, int]) -> None:
    athlete_id, _ = rivals_pair
    assert client.get(f"/athletes/{athlete_id}/duel/0").status_code == 404
    assert client.get(f"/athletes/0/duel/{athlete_id}").status_code == 404


def test_duel_lists_common_races(rivals_pair: tuple[int, int]) -> None:
    athlete_id, other_id = rivals_pair
    duel = get_duel(athlete_id, other_id)
    assert duel["a"]["id"] == athlete_id and duel["b"]["id"] == other_id
    courses = duel["courses"]
    assert len(courses) >= 3
    assert len({course["race_id"] for course in courses}) == len(courses)

    # la plus récente d'abord
    dates = [course["date"] for course in courses if course["date"]]
    assert dates == sorted(dates, reverse=True)

    # chaque course est bien dans l'historique des deux athlètes
    for athlete in (athlete_id, other_id):
        history = client.get(f"/athletes/{athlete}/results", params={"limit": 100}).json()
        race_ids = {item["epreuve_id"] for item in history["items"]}
        assert {course["race_id"] for course in courses} <= race_ids


def test_duel_winner_gap_and_segments_are_consistent(rivals_pair: tuple[int, int]) -> None:
    duel = get_duel(*rivals_pair)
    for course in duel["courses"]:
        side_a, side_b = course["a"], course["b"]
        if side_a["clt"] is not None and side_b["clt"] is not None:
            assert is_valid_rank(side_a["clt"]) and is_valid_rank(side_b["clt"])
            if side_a["clt"] != side_b["clt"]:
                expected = "a" if side_a["clt"] < side_b["clt"] else "b"
                assert course["vainqueur"] == expected
        if course["ecart"] is not None:
            gap = time_to_seconds(side_a["total"]) - time_to_seconds(side_b["total"])
            assert course["ecart"] == gap
        for segment in course["segments"]:
            key = segment["key"]
            gap = time_to_seconds(side_a["segments"][key]) - time_to_seconds(
                side_b["segments"][key]
            )
            assert segment["ecart"] == gap
        if course["segment_decisif"] is not None:
            biggest = max(abs(segment["ecart"]) for segment in course["segments"])
            decisive = next(s for s in course["segments"] if s["key"] == course["segment_decisif"])
            assert abs(decisive["ecart"]) == biggest


def test_duel_summary_counts(rivals_pair: tuple[int, int]) -> None:
    duel = get_duel(*rivals_pair)
    summary, courses = duel["bilan"], duel["courses"]
    assert summary["courses"] == len(courses)
    assert (
        summary["victoires_a"] + summary["victoires_b"] + summary["sans_vainqueur"] == len(courses)
    )
    assert summary["victoires_a"] == sum(1 for course in courses if course["vainqueur"] == "a")
    for segment in duel["segments"]:
        assert segment["plus_rapide_a"] + segment["plus_rapide_b"] <= segment["courses"]


def test_duel_is_symmetric(rivals_pair: tuple[int, int]) -> None:
    athlete_id, other_id = rivals_pair
    duel = get_duel(athlete_id, other_id)
    reverse = get_duel(other_id, athlete_id)
    assert duel["bilan"]["victoires_a"] == reverse["bilan"]["victoires_b"]
    assert duel["bilan"]["victoires_b"] == reverse["bilan"]["victoires_a"]
    if duel["bilan"]["ecart_median"] is not None:
        assert duel["bilan"]["ecart_median"] == -reverse["bilan"]["ecart_median"]


# ----------------------
# Rivaux
# ----------------------
def test_rivals(rivals_pair: tuple[int, int]) -> None:
    athlete_id, _ = rivals_pair
    response = client.get(f"/athletes/{athlete_id}/rivaux", params={"limit": 50})
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert items and all(item["id"] != athlete_id for item in items)
    assert all(item["courses"] >= MIN_RIVAL_RACES for item in items)
    counts = [item["courses"] for item in items]
    assert counts == sorted(counts, reverse=True)

    # le bilan d'un rival est celui de son duel
    rival = items[0]
    duel = get_duel(athlete_id, rival["id"])
    assert rival["courses"] == duel["bilan"]["courses"]
    assert rival["victoires"] == duel["bilan"]["victoires_a"]
    assert rival["defaites"] == duel["bilan"]["victoires_b"]


def test_rivals_unknown_athlete_returns_404() -> None:
    assert client.get("/athletes/0/rivaux").status_code == 404


# ----------------------
# Courses à venir
# ----------------------
def test_upcoming_planned_race_points_to_latest_edition(rivals_pair: tuple[int, int]) -> None:
    athlete_id, _ = rivals_pair
    old_race = query_row(
        """
        SELECT r.id, r.name_epreuve, r.type_epreuve, r.format_epreuve,
               (SELECT MAX(x.date_epreuve) FROM races x
                WHERE x.name_epreuve = r.name_epreuve AND x.type_epreuve = r.type_epreuve
                  AND x.format_epreuve = r.format_epreuve) AS derniere
        FROM races r
        WHERE r.date_epreuve < (SELECT MAX(x.date_epreuve) FROM races x
                                WHERE x.name_epreuve = r.name_epreuve
                                  AND x.type_epreuve = r.type_epreuve
                                  AND x.format_epreuve = r.format_epreuve)
        ORDER BY r.id
        LIMIT 1
        """
    )
    response = client.get(
        f"/athletes/{athlete_id}/a-venir", params={"prevues": [old_race.id, 0]}
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["inconnues"] == [0]
    [planned] = data["prevues"]
    assert planned["prevue_id"] == old_race.id
    assert planned["name_epreuve"] == old_race.name_epreuve
    assert planned["format_epreuve"] == old_race.format_epreuve
    assert planned["date"] == old_race.derniere
    if planned["mediane"] and planned["meilleur"]:
        assert planned["meilleur"] <= planned["mediane"]


def test_upcoming_estimates_are_future_and_done_by_athlete(rivals_pair: tuple[int, int]) -> None:
    athlete_id, _ = rivals_pair
    response = client.get(f"/athletes/{athlete_id}/a-venir")
    assert response.status_code == 200, response.text
    today = date.today()
    for course in response.json()["estimees"]:
        assert course["mois_estime"] >= f"{today.year}-{today.month:02d}"
        assert course["mon_dernier_ici"] is not None  # course déjà faite par l'athlète


def test_upcoming_rejects_too_many_races(rivals_pair: tuple[int, int]) -> None:
    athlete_id, _ = rivals_pair
    response = client.get(f"/athletes/{athlete_id}/a-venir", params={"prevues": list(range(31))})
    assert response.status_code == 422


def test_upcoming_unknown_athlete_returns_404() -> None:
    assert client.get("/athletes/0/a-venir").status_code == 404


def test_upcoming_follows_race_redirections(rivals_pair: tuple[int, int]) -> None:
    """Une course prévue dont l'épreuve a été remplacée (doublon retiré) suit sa redirection."""
    athlete_id, _ = rivals_pair
    redirection = query_row(
        """
        SELECT ancien_id, nouvel_id FROM redirections
        WHERE type = 'epreuve' AND nouvel_id IN (SELECT id FROM races)
        ORDER BY ancien_id
        LIMIT 1
        """
    )
    target = client.get(
        f"/athletes/{athlete_id}/a-venir", params={"prevues": [redirection.nouvel_id]}
    )
    response = client.get(
        f"/athletes/{athlete_id}/a-venir", params={"prevues": [redirection.ancien_id]}
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["inconnues"] == []
    [planned] = data["prevues"]
    assert planned["prevue_id"] == redirection.ancien_id
    assert planned["race_id"] == target.json()["prevues"][0]["race_id"]
