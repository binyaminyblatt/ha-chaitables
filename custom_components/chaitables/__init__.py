"""Chai Tables Zmanim integration for Home Assistant."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import Any

from hdate import HDateInfo
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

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
    SERVICE_CLEAR_CACHE,
    SERVICE_GET_TIMES,
    STORAGE_KEY_PREFIX,
    STORAGE_VERSION,
    ZMAN_TYPES_COORDS,
    ZMAN_TYPES_METRO,
)
from .scraper import async_fetch_year_table

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]
PREFETCH_LEAD_DAYS = 60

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
        d = entry.data
        self.mode = d.get(CONF_MODE, DEFAULT_MODE)
        self.country = d.get(CONF_COUNTRY, DEFAULT_COUNTRY)
        self.metro_area = d.get(CONF_METRO_AREA, DEFAULT_METRO_AREA)
        self.table_type = d.get(CONF_TABLE_TYPE, DEFAULT_TABLE_TYPE)
        self.city_group = str(d.get(CONF_CITY_GROUP, DEFAULT_CITY_GROUP))
        self.neighborhood_id = str(d.get(CONF_NEIGHBORHOOD_ID, DEFAULT_NEIGHBORHOOD_ID))
        self.search_radius = str(d.get(CONF_SEARCH_RADIUS, DEFAULT_SEARCH_RADIUS))
        self.latitude = float(d.get(CONF_LATITUDE, hass.config.latitude))
        self.longitude = float(d.get(CONF_LONGITUDE, hass.config.longitude))
        self.elevation = float(d.get(CONF_ELEVATION, hass.config.elevation or 0))
        self.timezone_offset = float(d.get(CONF_TIMEZONE_OFFSET, 0.0))
        self.round_second = d.get(CONF_ROUND_SECOND, DEFAULT_ROUND_SECOND)
        self.add_cushion = d.get(CONF_ADD_CUSHION, DEFAULT_ADD_CUSHION)
        self.dst = bool(d.get(CONF_DST, DEFAULT_DST))
        self.zman_types = ZMAN_TYPES_COORDS if self.mode == MODE_COORDS else ZMAN_TYPES_METRO
        self._store = Store(hass, STORAGE_VERSION, f"{STORAGE_KEY_PREFIX}_{entry.entry_id}")
        self._cache: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load cached tables from HA storage."""
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self._cache = stored

    async def async_clear_cache(self) -> None:
        """Clear in-memory and persistent cached tables."""
        self._cache.clear()
        await self._store.async_remove()

    async def _async_prune_old_years(self, min_year: int) -> None:
        """Drop cached tables older than min_year to keep storage compact."""
        stale = [k for k in self._cache if int(k.split(":", 1)[0]) < min_year]
        if stale:
            for k in stale:
                self._cache.pop(k, None)
            await self._store.async_save(self._cache)

    async def async_get_year(self, hebrew_year: int, cgi_type: str) -> dict[str, dict[str, str]]:
        """Return cached year table or fetch from chaitables.com."""
        key = f"{hebrew_year}:{cgi_type}"
        if key in self._cache and self._cache[key]:
            return self._cache[key]

        table = await async_fetch_year_table(
            self.hass,
            hebrew_year=hebrew_year,
            cgi_type=cgi_type,
            mode=self.mode,
            country=self.country,
            metro_area=self.metro_area,
            table_type=self.table_type,
            city_group=self.city_group,
            neighborhood_id=self.neighborhood_id,
            search_radius=self.search_radius,
            latitude=self.latitude,
            longitude=self.longitude,
            elevation=self.elevation,
            timezone_offset=self.timezone_offset,
            round_second=self.round_second,
            add_cushion=self.add_cushion,
            dst=self.dst,
        )
        if table:
            self._cache[key] = table
            await self._store.async_save(self._cache)
        return table

    async def async_prefetch_upcoming_year(self, today: date) -> None:
        """Prefetch next Hebrew year once within PREFETCH_LEAD_DAYS of Rosh Hashanah."""
        cur_hy = int(HDateInfo(today, diaspora=False).hdate.year)
        future_hy = int(HDateInfo(today + timedelta(days=PREFETCH_LEAD_DAYS), diaspora=False).hdate.year)
        if future_hy > cur_hy:
            for cgi_type, _label, _icon in self.zman_types.values():
                await self.async_get_year(future_hy, cgi_type)
        await self._async_prune_old_years(cur_hy - 1)

    async def async_get_day_times(self, target_date: date, *, prefetch: bool = False) -> dict[str, Any]:
        """Return all configured Chai Tables times for a Gregorian date."""
        hinfo = HDateInfo(target_date, diaspora=False)
        hd = hinfo.hdate
        hy = int(hd.year)
        month_key = hd.month.name
        day_str = str(int(hd.day))
        tz = dt_util.get_default_time_zone()

        out: dict[str, Any] = {
            "date": target_date.isoformat(),
            "hebrew_date": str(hd),
        }

        for z_key, (cgi_type, _label, _icon) in self.zman_types.items():
            table = await self.async_get_year(hy, cgi_type)
            hms = table.get(month_key, {}).get(day_str)
            out[f"{z_key}_hms"] = hms
            if hms:
                hh, mm, ss = (int(x) for x in hms.split(":"))
                out[z_key] = datetime(
                    target_date.year, target_date.month, target_date.day, hh, mm, ss, tzinfo=tz
                ).isoformat()
            else:
                out[z_key] = None

        if prefetch:
            await self.async_prefetch_upcoming_year(target_date)

        return out


def _register_service(hass: HomeAssistant) -> None:
    if not hass.services.has_service(DOMAIN, SERVICE_GET_TIMES):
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

    if not hass.services.has_service(DOMAIN, SERVICE_CLEAR_CACHE):
        async def handle_clear_cache(_call: ServiceCall) -> None:
            for mgr in list(hass.data.get(DOMAIN, {}).values()):
                await mgr.async_clear_cache()

        hass.services.async_register(
            DOMAIN,
            SERVICE_CLEAR_CACHE,
            handle_clear_cache,
            schema=vol.Schema({}),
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
