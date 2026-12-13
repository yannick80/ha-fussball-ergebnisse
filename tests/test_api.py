"""Tests of the parser with real data."""

from __future__ import annotations

import copy
from zoneinfo import ZoneInfo

import pytest

from custom_components.fussball_ergebnisse.api import (
    DRAW,
    LOST,
    WON,
    competition_name,
    last_match,
    next_match,
    parse_match,
)

CITY = "382"
BERLIN = ZoneInfo("Europe/Berlin")


def _find(schedule: dict, date: str) -> dict:
    return next(e for e in schedule["events"] if e["date"].startswith(date))


def test_last_and_next(schedule: dict, team: dict) -> None:
    last = last_match(schedule["events"], CITY)
    assert (last.home, last.home_goals, last.away_goals, last.away) == (
        "Manchester City",
        3,
        3,
        "Chelsea",
    )
    assert last.result == DRAW and last.opponent == "Chelsea" and last.at_home
    assert last.display(BERLIN) == "2026-12-12 18:30|Premier League|Manchester City|Chelsea|3|3||D"
    upcoming = next_match(team["team"]["nextEvent"], CITY)
    assert upcoming.result is None
    assert upcoming.display(BERLIN) == "2026-12-15 21:00|Carabao Cup|Manchester City|Bradford City"


def test_every_real_match_parses(schedule: dict) -> None:
    finished = [
        e for e in schedule["events"] if e["competitions"][0]["status"]["type"]["completed"]
    ]
    assert len(finished) > 20
    for event in finished:
        match = parse_match(event, CITY, True)
        assert match is not None and match.result in (WON, DRAW, LOST)
        # the display reads a fixed number of fields; a state allows 255 characters
        assert match.display(BERLIN).count("|") == 7
        assert len(match.display(BERLIN)) < 200


def test_points_of_view(schedule: dict) -> None:
    away_loss = parse_match(_find(schedule, "2026-12-08"), CITY, True)
    assert (away_loss.home, away_loss.at_home, away_loss.result) == ("Barcelona", False, LOST)
    assert away_loss.opponent == "Barcelona"
    away_win = parse_match(_find(schedule, "2026-11-04"), CITY, True)
    assert (away_win.home_goals, away_win.away_goals, away_win.result) == (2, 3, WON)
    assert away_win.competition == "Champions League"


def test_penalties_and_extra_time(schedule: dict) -> None:
    event = _find(schedule, "2026-10-28")
    match = parse_match(event, CITY, True)
    assert (match.home_goals, match.away_goals, match.note) == (2, 2, "4:3 i. E.")
    assert match.result == WON
    event = copy.deepcopy(_find(schedule, "2026-12-08"))
    event["competitions"][0]["status"]["type"]["name"] = "STATUS_FINAL_AET"
    assert parse_match(event, CITY, True).note == "n. V."


def test_postponed_and_broken_matches_are_skipped(schedule: dict) -> None:
    events = copy.deepcopy(schedule["events"])
    latest = next(e for e in events if e["date"].startswith("2026-12-12"))
    latest["competitions"][0]["status"]["type"] = {"name": "STATUS_POSTPONED", "completed": False}
    assert last_match(events, CITY).away == "Manchester City"  # Barcelona, 8 December
    latest["competitions"][0]["status"]["type"] = {"name": "STATUS_FULL_TIME", "completed": True}
    for side in latest["competitions"][0]["competitors"]:
        side.pop("score")
    assert last_match(events, CITY).home == "Barcelona"
    for broken in ({}, {"competitions": []}, {"competitions": None}, {"date": "x"}):
        assert parse_match(broken, CITY, True) is None
    assert last_match([{}], CITY) is None and next_match([], CITY) is None


def test_separator_in_a_name_does_not_shift_the_fields(team: dict) -> None:
    event = team["team"]["nextEvent"][0]
    event["competitions"][0]["competitors"][0]["team"]["displayName"] = "A|B\nC"
    assert next_match([event], CITY).display(BERLIN).count("|") == 3


@pytest.mark.parametrize(
    ("espn", "expected"),
    [
        ("German Bundesliga", "Bundesliga"),
        ("German Cup", "DFB-Pokal"),
        ("Austrian Bundesliga", "Austrian Bundesliga"),
        ("UEFA Champions League", "Champions League"),
        ("English FA Cup", "FA Cup"),
    ],
)
def test_competition_names(espn: str, expected: str) -> None:
    assert competition_name(espn) == expected
