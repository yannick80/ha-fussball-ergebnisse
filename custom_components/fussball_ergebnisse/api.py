"""Client and parser for ESPN's public football JSON.

Free of Home Assistant imports, so the parser is tested with plain data. The
interface is not documented by ESPN: everything read here is checked, and a
match that does not look as expected is skipped, not guessed.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, replace
from datetime import datetime, tzinfo
from typing import Any

import aiohttp

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer"
TIMEOUT = aiohttp.ClientTimeout(total=30)

WON, DRAW, LOST = "won", "draw", "lost"
_LETTER = {WON: "W", DRAW: "D", LOST: "L"}

# ESPN's English names, where dropping the country is not enough.
_COMPETITIONS = {
    "German Bundesliga": "Bundesliga",
    "German 2. Bundesliga": "2. Bundesliga",
    "German Cup": "DFB-Pokal",
    "Club Friendly": "Testspiel",
    "International Friendly": "Länderspiel",
    "Spanish LALIGA": "La Liga",
}
_PREFIXES = (
    "UEFA ",
    "FIFA ",
    "English ",
    "Spanish ",
    "Italian ",
    "French ",
    "Dutch ",
    "Portuguese ",
    "Turkish ",
)


class EspnError(Exception):
    """ESPN cannot be reached or answers with something unexpected."""


@dataclass(frozen=True)
class Match:
    """One match from the point of view of the followed team."""

    kickoff: datetime  # aware, UTC
    competition: str
    home: str
    away: str
    at_home: bool
    venue: str = ""
    # only for finished matches
    home_goals: int | None = None
    away_goals: int | None = None
    note: str = ""  # "4:3 i. E." (penalties) or "n. V." (extra time)
    result: str | None = None  # WON, DRAW, LOST

    @property
    def opponent(self) -> str:
        return self.away if self.at_home else self.home

    def display(self, tz: tzinfo) -> str:
        """Return the match as one line for displays.

        date time|competition|home|away[|goals home|goals away|note|W, D or L]
        """
        fields = [
            self.kickoff.astimezone(tz).strftime("%Y-%m-%d %H:%M"),
            self.competition,
            self.home,
            self.away,
        ]
        if self.result is not None:
            fields += [
                str(self.home_goals),
                str(self.away_goals),
                self.note,
                _LETTER[self.result],
            ]
        return "|".join(f.replace("|", "/").replace("\n", " ") for f in fields)


@dataclass(frozen=True)
class TeamMatches:
    """The last finished and the next match of a team."""

    last: Match | None
    next: Match | None


def competition_name(name: str) -> str:
    """Return the usual German short name of a competition."""
    if name in _COMPETITIONS:
        return _COMPETITIONS[name]
    for prefix in _PREFIXES:
        if name.startswith(prefix):
            return name[len(prefix) :]
    return name


def is_finished(event: dict[str, Any]) -> bool:
    """Return True for a played match (not for postponed or cancelled ones)."""
    try:
        return bool(event["competitions"][0]["status"]["type"]["completed"])
    except (KeyError, IndexError, TypeError):
        return False


def parse_match(event: dict[str, Any], team_id: str, finished: bool) -> Match | None:
    """Turn one ESPN event into a Match, or None if it is incomplete."""
    try:
        competition = event["competitions"][0]
        sides = {c["homeAway"]: c for c in competition["competitors"]}
        home, away = sides["home"], sides["away"]
        ids = (str(home["id"]), str(away["id"]))
        if team_id not in ids:
            return None
        at_home = ids[0] == team_id
        match = Match(
            kickoff=datetime.fromisoformat(event["date"].replace("Z", "+00:00")),
            competition=competition_name(event["league"]["name"]),
            home=home["team"]["displayName"],
            away=away["team"]["displayName"],
            at_home=at_home,
            venue=(competition.get("venue") or {}).get("fullName") or "",
        )
        if match.kickoff.tzinfo is None:
            return None
        if not finished:
            return match

        goals = [int(float(side["score"]["displayValue"])) for side in (home, away)]
        shootout = [side["score"].get("shootoutScore") for side in (home, away)]
        note = ""
        if None not in shootout:
            note = f"{int(shootout[0])}:{int(shootout[1])} i. E."
        elif "AET" in competition["status"]["type"]["name"]:
            note = "n. V."
        own, other = (home, away) if at_home else (away, home)
        result = WON if own.get("winner") else LOST if other.get("winner") else DRAW
        return replace(match, home_goals=goals[0], away_goals=goals[1], note=note, result=result)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        return None


def last_match(events: list[dict[str, Any]], team_id: str) -> Match | None:
    """Return the latest finished match."""
    matches = [parse_match(e, team_id, True) for e in events if is_finished(e)]
    return max((m for m in matches if m), key=lambda m: m.kickoff, default=None)


def next_match(events: list[dict[str, Any]], team_id: str) -> Match | None:
    """Return the earliest match that is not finished (also a running one)."""
    matches = [parse_match(e, team_id, False) for e in events if not is_finished(e)]
    return min((m for m in matches if m), key=lambda m: m.kickoff, default=None)


class EspnClient:
    """Reads teams and matches."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _get(self, path: str, **params: str) -> dict[str, Any]:
        try:
            async with self._session.get(
                f"{BASE_URL}/{path}", params=params, timeout=TIMEOUT
            ) as response:
                response.raise_for_status()
                data = await response.json(content_type=None)
        except (TimeoutError, aiohttp.ClientError, ValueError) as err:
            raise EspnError(f"{path}: {err or type(err).__name__}") from err
        if not isinstance(data, dict):
            raise EspnError(f"{path}: unexpected answer")
        return data

    async def teams(self, league: str) -> dict[str, str]:
        """Return the teams of a league as {id: name}, sorted by name."""
        data = await self._get(f"{league}/teams", limit="200")
        try:
            teams = [t["team"] for t in data["sports"][0]["leagues"][0]["teams"]]
            found = {str(t["id"]): str(t["displayName"]) for t in teams}
        except (KeyError, IndexError, TypeError) as err:
            raise EspnError(f"{league}/teams: unexpected answer") from err
        if not found:
            raise EspnError(f"{league}/teams: no teams")
        return dict(sorted(found.items(), key=lambda item: item[1].casefold()))

    async def matches(self, team_id: str) -> TeamMatches:
        """Return the last and the next match over all competitions."""
        path = f"all/teams/{team_id}"
        schedule, team = await asyncio.gather(self._get(f"{path}/schedule"), self._get(path))
        events = schedule.get("events")
        if not events:
            # For some teams the list is empty unless the season is given.
            year = (schedule.get("season") or {}).get("year")
            if year:
                schedule = await self._get(f"{path}/schedule", season=str(year))
                events = schedule.get("events")
        upcoming = (team.get("team") or {}).get("nextEvent")
        if events is None and upcoming is None:
            raise EspnError(f"{path}: neither schedule nor next match")
        return TeamMatches(
            last=last_match(events or [], team_id), next=next_match(upcoming or [], team_id)
        )
