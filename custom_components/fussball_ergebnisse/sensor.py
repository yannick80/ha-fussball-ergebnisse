"""Sensors: the last and the next match of a team."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import Match
from .const import DOMAIN
from .coordinator import FussballConfigEntry, FussballCoordinator

PARALLEL_UPDATES = 0


class _MatchSensor(CoordinatorEntity[FussballCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_attribution = "Daten: ESPN"
    _key: str

    def __init__(self, coordinator: FussballCoordinator) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_translation_key = self._key
        self._attr_unique_id = f"{entry.entry_id}_{self._key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def _match(self) -> Match | None:
        raise NotImplementedError

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the match in single fields, and `display` for ESPHome."""
        if (match := self._match) is None:
            return None
        attributes: dict[str, Any] = {
            "kickoff": dt_util.as_local(match.kickoff).isoformat(),
            "competition": match.competition,
            "home": match.home,
            "away": match.away,
            "opponent": match.opponent,
            "at_home": match.at_home,
            "venue": match.venue,
        }
        if match.result is not None:
            attributes |= {
                "home_goals": match.home_goals,
                "away_goals": match.away_goals,
                "note": match.note,
                "result": match.result,
            }
        attributes["display"] = match.display(dt_util.get_default_time_zone())
        return attributes


class LastMatchSensor(_MatchSensor):
    """The last finished match; state e.g. "Manchester City – Chelsea 3:3"."""

    _key = "last_match"

    @property
    def _match(self) -> Match | None:
        return self.coordinator.data.last

    @property
    def native_value(self) -> str | None:
        """Return teams and score."""
        if (m := self._match) is None:
            return None
        score = f"{m.home} – {m.away} {m.home_goals}:{m.away_goals}"
        return f"{score} ({m.note})" if m.note else score


class NextMatchSensor(_MatchSensor):
    """The next (or running) match; state = kick-off."""

    _key = "next_match"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def _match(self) -> Match | None:
        return self.coordinator.data.next

    @property
    def native_value(self) -> datetime | None:
        """Return the kick-off."""
        return self._match.kickoff if self._match else None


async def async_setup_entry(
    hass: HomeAssistant, entry: FussballConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the sensors of one team."""
    async_add_entities([LastMatchSensor(entry.runtime_data), NextMatchSensor(entry.runtime_data)])
