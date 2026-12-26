"""Sensors for Chai Tables Zmanim."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import ChaiTablesDataManager
from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Chai Tables sensors."""
    mgr: ChaiTablesDataManager = hass.data[DOMAIN][entry.entry_id]

    async def _async_update() -> dict[str, Any]:
        return await mgr.async_get_day_times(dt_util.now().date())

    coordinator = DataUpdateCoordinator(
        hass,
        logger=__import__("logging").getLogger(__name__),
        name=f"chaitables_{entry.entry_id}",
        update_method=_async_update,
        update_interval=timedelta(hours=1),
    )
    await coordinator.async_config_entry_first_refresh()

    async_add_entities(
        [
            ChaiTablesSensor(coordinator, entry, "visible_sunrise", "Visible Sunrise", "mdi:weather-sunset-up"),
            ChaiTablesSensor(coordinator, entry, "visible_sunset", "Visible Sunset", "mdi:weather-sunset-down"),
        ]
    )


class ChaiTablesSensor(CoordinatorEntity, SensorEntity):
    """Representation of a Chai Tables visible sunrise/sunset sensor."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        entry: ConfigEntry,
        key: str,
        name: str,
        icon: str,
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = f"Chai Tables {name}"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_icon = icon

    @property
    def native_value(self) -> datetime | None:
        iso = (self.coordinator.data or {}).get(self._key)
        if not iso:
            return None
        return datetime.fromisoformat(iso)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        return {
            "formatted_time": data.get(f"{self._key}_hms"),
            "hebrew_date": data.get("hebrew_date"),
        }
