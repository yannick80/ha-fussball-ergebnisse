"""Setup dialog, sensors and error handling in Home Assistant."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.fussball_ergebnisse.api import BASE_URL
from custom_components.fussball_ergebnisse.const import (
    CONF_LEAGUE,
    CONF_TEAM_ID,
    CONF_TEAM_NAME,
    DOMAIN,
)

LAST = "sensor.manchester_city_last_match"
NEXT = "sensor.manchester_city_next_match"
TEAM = f"{BASE_URL}/all/teams/382"
TEAMS = {
    "sports": [
        {
            "leagues": [
                {
                    "teams": [
                        {"team": {"id": "382", "displayName": "Manchester City"}},
                        {"team": {"id": "349", "displayName": "AFC Bournemouth"}},
                    ]
                }
            ]
        }
    ]
}


@pytest.fixture(autouse=True)
async def berlin(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")


def _entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Manchester City",
        unique_id="382",
        data={CONF_TEAM_ID: "382", CONF_TEAM_NAME: "Manchester City"},
    )


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = _entry()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_flow(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, schedule: dict, team: dict
) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["step_id"] == "user"

    # ESPN is down: the dialog says so and can be sent again
    aioclient_mock.get(f"{BASE_URL}/eng.1/teams", status=503)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LEAGUE: "eng.1"}
    )
    assert result["errors"] == {"base": "cannot_connect"}

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE_URL}/eng.1/teams", json=TEAMS)
    aioclient_mock.get(f"{TEAM}/schedule", json=schedule)
    aioclient_mock.get(TEAM, json=team)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LEAGUE: "eng.1"}
    )
    assert result["step_id"] == "team"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_TEAM_ID: "382"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Manchester City"
    assert hass.states.get(LAST).state == "Manchester City – Chelsea 3:3"

    # the same team again, e.g. found through another league
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LEAGUE: "eng.1"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_TEAM_ID: "382"}
    )
    assert result["reason"] == "already_configured"


async def test_sensors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, schedule: dict, team: dict
) -> None:
    aioclient_mock.get(f"{TEAM}/schedule", json=schedule)
    aioclient_mock.get(TEAM, json=team)
    entry = await _setup(hass)
    last = hass.states.get(LAST)
    assert last.state == "Manchester City – Chelsea 3:3"
    assert last.attributes["result"] == "draw"
    assert last.attributes["kickoff"] == "2026-12-12T18:30:00+01:00"
    assert (
        last.attributes["display"]
        == "2026-12-12 18:30|Premier League|Manchester City|Chelsea|3|3||D"
    )
    upcoming = hass.states.get(NEXT)
    assert upcoming.state == "2026-12-15T20:00:00+00:00"
    assert upcoming.attributes["opponent"] == "Bradford City"
    assert upcoming.attributes["display"].startswith("2026-12-15 21:00|Carabao Cup|")
    assert "result" not in upcoming.attributes

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_empty_schedule_is_asked_again_with_the_season(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, schedule: dict, team: dict
) -> None:
    """Seen with Bayern Munich: no matches unless the season is in the request."""
    aioclient_mock.get(f"{TEAM}/schedule", params={"season": "2026"}, json=schedule)
    aioclient_mock.get(f"{TEAM}/schedule", json={"season": {"year": 2026}, "events": []})
    aioclient_mock.get(TEAM, json=team)
    await _setup(hass)
    assert hass.states.get(LAST).state == "Manchester City – Chelsea 3:3"


async def test_outage_and_lost_results(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, schedule: dict, team: dict
) -> None:
    aioclient_mock.get(f"{TEAM}/schedule", json=schedule)
    aioclient_mock.get(TEAM, json=team)
    entry = await _setup(hass)

    # a list without any result keeps the last one
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{TEAM}/schedule", json={"events": []})
    aioclient_mock.get(TEAM, json={"team": {"nextEvent": []}})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(LAST).state == "Manchester City – Chelsea 3:3"
    assert hass.states.get(NEXT).state == "unknown"

    # ESPN down or changed: unavailable, and back again
    for broken in ({"status": 500}, {"json": {}}, {"text": "<html>"}, {"json": [1]}):
        aioclient_mock.clear_requests()
        aioclient_mock.get(f"{TEAM}/schedule", **broken)
        aioclient_mock.get(TEAM, **broken)
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(LAST).state == "unavailable", broken
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{TEAM}/schedule", json=schedule)
    aioclient_mock.get(TEAM, json=team)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(LAST).state == "Manchester City – Chelsea 3:3"


async def test_setup_is_retried(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(f"{TEAM}/schedule", status=503)
    aioclient_mock.get(TEAM, status=503)
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
