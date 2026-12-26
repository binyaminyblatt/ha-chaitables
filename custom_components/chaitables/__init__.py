"""Chai Tables Zmanim integration for Home Assistant."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import Any
from zoneinfo import ZoneInfo

from hdate import HDateInfo
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_COUNTRY,
    CONF_METRO_AREA,
    CONF_ROUND_SECOND,
    DEFAULT_COUNTRY,
    DEFAULT_METRO_AREA,
    DEFAULT_ROUND_SECOND,
    DOMAIN,
    SERVICE_GET_TIMES,
    STORAGE_KEY_PREFIX,
    STORAGE_VERSION,
)
from .scraper import async_fetch_year_table

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional("start_date"): cv.date,
        vol.Optional("days", default=14): vol.All(vol.Coerce(int), vol.Range(min=1, max=60)),
    }
)


class ChaiTablesDataManager:
    """Manages yearly cached Chai Tables data for a config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.country = entry.data.get(CONF_COUNTRY, DEFAULT_COUNTRY)
        self.metro_area = entry.data.get(CONF_METRO_AREA, DEFAULT_METRO_AREA)
        self.round_second = entry.data.get(CONF_ROUND_SECOND, DEFAULT_ROUND_SECOND)
        self._store = Store(hass, STORAGE_VERSION, f"{STORAGE_KEY_PREFIX}_{entry.entry_id}")
        self._cache: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load cached tables from HA storage."""
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self._cache = stored

    async def async_get_year(self, hebrew_year: int, cgi_type: str) -> dict[str, dict[str, str]]:
        """Return cached year table or fetch from chaitables.com."""
        key = f"{hebrew_year}:{cgi_type}"
        if key in self._cache and self._cache[key]:
            return self._cache[key]

        table = await async_fetch_year_table(
            self.hass,
            hebrew_year=hebrew_year,
            country=self.country,
            metro_area=self.metro_area,
            cgi_type=cgi_type,
            round_second=self.round_second,
        )
        if table:
            self._cache[key] = table
            await self._store.async_save(self._cache)
        return table

    async def async_get_day_times(self, target_date: date) -> dict[str, Any]:
        """Return visible sunrise & sunset for a Gregorian date."""
        hinfo = HDateInfo(target_date, diaspora=False)
        hd = hinfo.hdate
        hy = int(hd.year)
        month_key = hd.month.name
        day_str = str(int(hd.day))

        sunrise_table = await self.async_get_year(hy, "0")
        sunset_table = await self.async_get_year(hy, "1")

        sunrise_hms = sunrise_table.get(month_key, {}).get(day_str)
        sunset_hms = sunset_table.get(month_key, {}).get(day_str)

        tz = ZoneInfo(str(self.hass.config.time_zone))

        def _to_iso(hms: str | None) -> str | None:
            if not hms:
                return None
            hh, mm, ss = (int(x) for x in hms.split(":"))
            return datetime(target_date.year, target_date.month, target_date.day, hh, mm, ss, tzinfo=tz).isoformat()

        return {
            "date": target_date.isoformat(),
            "hebrew_date": str(hd),
            "visible_sunrise": _to_iso(sunrise_hms),
            "visible_sunrise_hms": sunrise_hms,
            "visible_sunset": _to_iso(sunset_hms),
            "visible_sunset_hms": sunset_hms,
        }


def _register_service(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_GET_TIMES):
        return

    async def handle_get_times(call: ServiceCall) -> ServiceResponse:
        managers: list[ChaiTablesDataManager] = list(hass.data.get(DOMAIN, {}).values())
        if not managers:
            return {"days": {}}
        mgr = managers[0]
        start: date = call.data.get("start_date") or dt_util.now().date()
        days_count: int = call.data["days"]

        days: dict[str, Any] = {}
        for offset in range(days_count):
            cur = start + timedelta(days=offset)
            days[cur.isoformat()] = await mgr.async_get_day_times(cur)
        return {"days": days}

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_TIMES,
        handle_get_times,
        schema=SERVICE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Chai Tables Zmanim from a config entry."""
    mgr = ChaiTablesDataManager(hass, entry)
    await mgr.async_load()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = mgr
    _register_service(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok
