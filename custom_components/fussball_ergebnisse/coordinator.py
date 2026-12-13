"""Fetches the last and the next match of one team."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import EspnClient, EspnError, TeamMatches
from .const import CONF_TEAM_ID, DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type FussballConfigEntry = ConfigEntry[FussballCoordinator]


class FussballCoordinator(DataUpdateCoordinator[TeamMatches]):
    """One per team."""

    config_entry: FussballConfigEntry

    def __init__(self, hass: HomeAssistant, entry: FussballConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
        )
        self._client = EspnClient(async_get_clientsession(hass))
        self._team_id: str = entry.data[CONF_TEAM_ID]

    async def _async_update_data(self) -> TeamMatches:
        try:
            new = await self._client.matches(self._team_id)
        except EspnError as err:
            raise UpdateFailed(str(err)) from err
        # A list without results (seen at ESPN) must not wipe the last one.
        if new.last is None and self.data is not None and self.data.last is not None:
            return TeamMatches(last=self.data.last, next=new.next)
        return new
