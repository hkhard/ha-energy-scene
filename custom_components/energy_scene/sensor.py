"""Sensors for the chosen country's power system and its cross-border flows."""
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

from . import countries
from .const import DOMAIN
from .grid import GridCoordinator

ENERGY_KEYS = ["production", "consumption", "hydro", "wind", "solar", "nuclear", "thermal", "fossil", "other"]
DEFAULT_KEYS = {
    countries.STATNETT: ["production", "consumption", "hydro", "wind", "nuclear", "thermal", "other"],
    countries.RTE: ["production", "consumption", "hydro", "wind", "solar", "nuclear", "fossil", "other"],
    countries.ENERGY_CHARTS: ["production", "consumption", "hydro", "wind", "solar", "fossil", "other"],
}
TOTAL_KEYS = ["import", "export", "net_export"]
SHARE_KEYS = ["wind_share", "fossil_free_share"]
FLOW_KEYS = set(TOTAL_KEYS)  # timestamped by the flow feed, the rest by the production feed
SOURCE_URLS = {
    countries.STATNETT: "https://www.svk.se/om-kraftsystemet/kontrollrummet/",
    countries.RTE: "https://www.rte-france.com/eco2mix",
    countries.ENERGY_CHARTS: "https://www.energy-charts.info/",
}
SOURCE_NAMES = {
    countries.STATNETT: "Statnett driftsdata / Svenska kraftnät",
    countries.RTE: "RTE eCO2mix",
    countries.ENERGY_CHARTS: "Energy-Charts (Fraunhofer ISE, ENTSO-E)",
}


def energy_keys(coordinator: GridCoordinator) -> list[str]:
    """Production types this source and country actually report (Germany has no nuclear...)."""
    data = coordinator.data or {}
    if data.get("production") is None:
        return DEFAULT_KEYS[coordinator.provider]
    return [k for k in ENERGY_KEYS if k in ("production", "consumption") or data.get(k) is not None]


def exchange_countries(coordinator: GridCoordinator) -> list[str]:
    known = list(countries.NEIGHBOURS.get(coordinator.country, ()))
    seen = ((coordinator.data or {}).get("countries") or {}).keys()
    return known + sorted(c for c in seen if c not in known)


def unique_prefix(entry: ConfigEntry, country: str) -> str:
    return f"{entry.entry_id}_{country.lower()}_"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    coordinator: GridCoordinator | None = hass.data[DOMAIN][entry.entry_id].get("grid")
    if coordinator is None:
        return
    lang = hass.config.language
    keys = energy_keys(coordinator) + TOTAL_KEYS + SHARE_KEYS
    entities: list[SensorEntity] = [GridSensor(coordinator, entry, k, lang) for k in keys]
    entities += [ExchangeSensor(coordinator, entry, c, lang) for c in exchange_countries(coordinator)]
    async_add_entities(entities)


class _Base(CoordinatorEntity[GridCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: GridCoordinator, entry, key, lang):
        super().__init__(coordinator)
        cc = coordinator.country
        self._key = key
        self._attr_unique_id = unique_prefix(entry, cc) + key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{cc.lower()}")},
            name=countries.system_name(cc, lang),
            manufacturer=SOURCE_NAMES[coordinator.provider],
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=SOURCE_URLS[coordinator.provider],
        )


class GridSensor(_Base):
    def __init__(self, coordinator, entry, key, lang):
        super().__init__(coordinator, entry, key, lang)
        self._attr_translation_key = key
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
        attrs = {"country": self.coordinator.country, "source": self.coordinator.provider}
        if self._key in FLOW_KEYS:
            return {**attrs, "links": data.get("links"), "measured_at": data.get("flow_measured_at")}
        return {**attrs, "measured_at": data.get("measured_at")}


class ExchangeSensor(_Base):
    """Net export to one neighbouring country (MW). Negative = importing from it."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.MEGA_WATT
    _attr_suggested_display_precision = 0
    _attr_translation_key = "exchange"

    def __init__(self, coordinator, entry, country, lang):
        super().__init__(coordinator, entry, f"exchange_{country.lower()}", lang)
        self._country = country
        self._attr_translation_placeholders = {"country": countries.name(country, lang)}

    @property
    def native_value(self):
        return ((self.coordinator.data or {}).get("countries") or {}).get(self._country)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        links = data.get("links") or {}
        return {"country": self._country,
                "links": {k: v for k, v in links.items()
                          if countries.ALIASES.get(k.split("-")[1][:2], k.split("-")[1][:2]) == self._country},
                "measured_at": data.get("flow_measured_at")}
