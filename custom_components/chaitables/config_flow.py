"""Config flow for Chai Tables Zmanim."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import (
    CONF_COUNTRY,
    CONF_METRO_AREA,
    CONF_ROUND_SECOND,
    DEFAULT_COUNTRY,
    DEFAULT_METRO_AREA,
    DEFAULT_ROUND_SECOND,
    DOMAIN,
)


class ChaiTablesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Chai Tables Zmanim."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is not None:
            unique_id = f"{user_input[CONF_COUNTRY]}:{user_input[CONF_METRO_AREA]}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Chai Tables ({user_input[CONF_METRO_AREA]})",
                data=user_input,
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_COUNTRY, default=DEFAULT_COUNTRY): str,
                vol.Required(CONF_METRO_AREA, default=DEFAULT_METRO_AREA): str,
                vol.Required(CONF_ROUND_SECOND, default=DEFAULT_ROUND_SECOND): vol.In(
                    {"-1": "Exact Second (-1)", "5": "5 Seconds (5)", "0": "Nearest Minute (0)"}
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)
