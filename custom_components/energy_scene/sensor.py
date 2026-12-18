"""Sensors for Sweden's power system and cross-border flows."""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .statnett import NEIGHBOURS, SwedenGridCoordinator

POWER_KEYS = ["production", "consumption", "hydro", "wind", "nuclear", "thermal", "other",
              "import", "export", "net_export"]
SHARE_KEYS = ["wind_share", "fossil_free_share"]
FLOW_KEYS = {"import", "export", "net_export"}  # from the per-minute flow feed, the rest per 15 min


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    coordinator: SwedenGridCoordinator | None = hass.data[DOMAIN][entry.entry_id].get("grid")
    if coordinator is None:
        return
    entities: list[SensorEntity] = [GridSensor(coordinator, entry, k) for k in POWER_KEYS + SHARE_KEYS]
    entities += [ExchangeSensor(coordinator, entry, c) for c in NEIGHBOURS]
    async_add_entities(entities)


class _Base(CoordinatorEntity[SwedenGridCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry, key):
        super().__init__(coordinator)
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_se_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_se")},
            name="Sveriges elsystem",
            manufacturer="Svenska kraftnät / Statnett driftsdata",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.svk.se/om-kraftsystemet/kontrollrummet/",
        )


class GridSensor(_Base):
    def __init__(self, coordinator, entry, key):
        super().__init__(coordinator, entry, key)
        if key in SHARE_KEYS:
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_suggested_display_precision = 0
        else:
            self._attr_device_class = SensorDeviceClass.POWER
            self._attr_native_unit_of_measurement = UnitOfPower.MEGA_WATT
            self._attr_suggested_display_precision = 0

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get(self._key)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self._key in FLOW_KEYS:
            return {"links": data.get("links"), "measured_at": data.get("flow_measured_at")}
        return {"measured_at": data.get("measured_at")}


class ExchangeSensor(_Base):
    """Net export to one neighbouring country (MW). Negative = Sweden imports."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.MEGA_WATT
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator, entry, country):
        super().__init__(coordinator, entry, f"exchange_{country.lower()}")
        self._country = country

    @property
    def native_value(self):
        return ((self.coordinator.data or {}).get("countries") or {}).get(self._country)

    @property
    def extra_state_attributes(self):
        links = (self.coordinator.data or {}).get("links") or {}
        return {"country": self._country,
                "links": {k: v for k, v in links.items() if k.split("-")[1].startswith(self._country)},
                "measured_at": (self.coordinator.data or {}).get("flow_measured_at")}
