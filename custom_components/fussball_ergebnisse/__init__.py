"""Fußball-Ergebnisse: last and next match of a team as sensors.

One entry per team. The data comes from ESPN's public JSON and covers every
competition of the team (league, cups, European competitions).
"""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import FussballConfigEntry, FussballCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: FussballConfigEntry) -> bool:
    """Set up one team."""
    coordinator = FussballCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FussballConfigEntry) -> bool:
    """Unload one team."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
