"""Config flow for Chai Tables Zmanim."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import (
    CONF_ADD_CUSHION,
    CONF_CITY_GROUP,
    CONF_COUNTRY,
    CONF_DST,
    CONF_ELEVATION,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_METRO_AREA,
    CONF_MODE,
    CONF_NEIGHBORHOOD_ID,
    CONF_ROUND_SECOND,
    CONF_SEARCH_RADIUS,
    CONF_TABLE_TYPE,
    CONF_TIMEZONE_OFFSET,
    COUNTRIES,
    DEFAULT_ADD_CUSHION,
    DEFAULT_CITY_GROUP,
    DEFAULT_COUNTRY,
    DEFAULT_DST,
    DEFAULT_METRO_AREA,
    DEFAULT_MODE,
    DEFAULT_NEIGHBORHOOD_ID,
    DEFAULT_ROUND_SECOND,
    DEFAULT_SEARCH_RADIUS,
    DEFAULT_TABLE_TYPE,
    DOMAIN,
    MODE_COORDS,
    MODE_METRO,
)

ROUND_OPTIONS = {
    "-1": "Default (-1)",
    "1": "1 Second (Exact)",
    "5": "5 Seconds",
    "10": "10 Seconds",
    "15": "15 Seconds",
    "30": "30 Seconds",
    "60": "60 Seconds (1 Min)",
}

CUSHION_OPTIONS = {
    "0": "Default (0)",
    "1": "Print in Green (1)",
    "2": "Add Additional Cushion (2)",
}


def _default_std_utc_offset(tz_name: str) -> float:
    try:
        tz = ZoneInfo(tz_name)
        jan = datetime(2026, 1, 15, 12, 0, tzinfo=tz)
        off = jan.utcoffset()
        return round(off.total_seconds() / 3600, 2) if off else 0.0
    except Exception:
        return 0.0


class ChaiTablesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Chai Tables Zmanim."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Choose Metro Area vs Worldwide Coordinates."""
        if user_input is not None:
            if user_input[CONF_MODE] == MODE_COORDS:
                return await self.async_step_coords()
            return await self.async_step_metro()

        schema = vol.Schema(
            {
                vol.Required(CONF_MODE, default=DEFAULT_MODE): vol.In(
                    {
                        MODE_METRO: "Metro Area / Neighborhood (Visible & Astronomical Times)",
                        MODE_COORDS: "Worldwide Coordinates (Mishor & Astronomical Times)",
                    }
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_metro(self, user_input=None) -> ConfigFlowResult:
        """Configure a ChaiTables Metro Area or Neighborhood."""
        if user_input is not None:
            data = {CONF_MODE: MODE_METRO, **user_input}
            unique_id = (
                f"metro:{data[CONF_COUNTRY]}:{data[CONF_METRO_AREA]}:"
                f"{data.get(CONF_CITY_GROUP, DEFAULT_CITY_GROUP)}:{data.get(CONF_NEIGHBORHOOD_ID, DEFAULT_NEIGHBORHOOD_ID)}"
            )
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Chai Tables ({data[CONF_METRO_AREA]}, {data[CONF_COUNTRY]})",
                data=data,
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_COUNTRY, default=DEFAULT_COUNTRY): vol.In(COUNTRIES),
                vol.Required(CONF_METRO_AREA, default=DEFAULT_METRO_AREA): str,
                vol.Required(CONF_TABLE_TYPE, default=DEFAULT_TABLE_TYPE): vol.In(
                    {"BY": "BY (Bikurei Yosef / Standard)", "Chai": "Chai (Neighborhood / Full Table)"}
                ),
                vol.Optional(CONF_CITY_GROUP, default=DEFAULT_CITY_GROUP): str,
                vol.Optional(CONF_NEIGHBORHOOD_ID, default=DEFAULT_NEIGHBORHOOD_ID): str,
                vol.Optional(CONF_SEARCH_RADIUS, default=DEFAULT_SEARCH_RADIUS): str,
                vol.Required(CONF_ROUND_SECOND, default=DEFAULT_ROUND_SECOND): vol.In(ROUND_OPTIONS),
                vol.Required(CONF_ADD_CUSHION, default=DEFAULT_ADD_CUSHION): vol.In(CUSHION_OPTIONS),
                vol.Required(CONF_DST, default=DEFAULT_DST): bool,
            }
        )
        return self.async_show_form(step_id="metro", data_schema=schema)

    async def async_step_coords(self, user_input=None) -> ConfigFlowResult:
        """Configure worldwide coordinates (defaults to HA location)."""
        if user_input is not None:
            data = {CONF_MODE: MODE_COORDS, **user_input}
            unique_id = f"coords:{round(data[CONF_LATITUDE], 4)}:{round(data[CONF_LONGITUDE], 4)}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Chai Tables ({round(data[CONF_LATITUDE], 3)}, {round(data[CONF_LONGITUDE], 3)})",
                data=data,
            )

        default_tz = _default_std_utc_offset(str(self.hass.config.time_zone))
        schema = vol.Schema(
            {
                vol.Required(CONF_LATITUDE, default=self.hass.config.latitude): vol.Coerce(float),
                vol.Required(CONF_LONGITUDE, default=self.hass.config.longitude): vol.Coerce(float),
                vol.Required(CONF_ELEVATION, default=float(self.hass.config.elevation or 0)): vol.Coerce(float),
                vol.Required(CONF_TIMEZONE_OFFSET, default=default_tz): vol.Coerce(float),
                vol.Required(CONF_ROUND_SECOND, default=DEFAULT_ROUND_SECOND): vol.In(ROUND_OPTIONS),
                vol.Required(CONF_ADD_CUSHION, default=DEFAULT_ADD_CUSHION): vol.In(CUSHION_OPTIONS),
                vol.Required(CONF_DST, default=DEFAULT_DST): bool,
            }
        )
        return self.async_show_form(step_id="coords", data_schema=schema)
