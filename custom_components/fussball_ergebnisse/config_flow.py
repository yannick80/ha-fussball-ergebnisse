"""Config flow: pick a league, then a team."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import EspnClient, EspnError
from .const import CONF_LEAGUE, CONF_TEAM_ID, CONF_TEAM_NAME, DOMAIN, LEAGUES

_LOGGER = logging.getLogger(__name__)


def _dropdown(options: dict[str, str]) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[SelectOptionDict(value=k, label=v) for k, v in options.items()],
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


class FussballConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a team."""

    VERSION = 1

    def __init__(self) -> None:
        self._teams: dict[str, str] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pick the league; it only serves to find the team."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client = EspnClient(async_get_clientsession(self.hass))
            try:
                self._teams = await client.teams(user_input[CONF_LEAGUE])
            except EspnError as err:
                _LOGGER.debug("Cannot load the teams: %s", err)
                errors["base"] = "cannot_connect"
            else:
                return await self.async_step_team()
        schema = vol.Schema({vol.Required(CONF_LEAGUE): _dropdown(LEAGUES)})
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_team(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pick the team."""
        if user_input is not None:
            team_id = user_input[CONF_TEAM_ID]
            await self.async_set_unique_id(team_id)
            self._abort_if_unique_id_configured()
            name = self._teams[team_id]
            return self.async_create_entry(
                title=name, data={CONF_TEAM_ID: team_id, CONF_TEAM_NAME: name}
            )
        return self.async_show_form(
            step_id="team",
            data_schema=vol.Schema({vol.Required(CONF_TEAM_ID): _dropdown(self._teams)}),
        )
