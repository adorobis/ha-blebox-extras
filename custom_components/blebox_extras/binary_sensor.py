"""Diagnostic binary sensors: protection trips, calibration, connection lag."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BleBoxExtrasConfigEntry, DeviceData
from .entity import BleBoxExtrasEntity
from .helpers import get_path, has_path

PARALLEL_UPDATES = 0

SAFETY_REASONS = {0: "none", 6: "overload"}


@dataclass(frozen=True, kw_only=True)
class ExtrasBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[DeviceData], bool | None]
    exists_fn: Callable[[DeviceData], bool]
    attrs_fn: Callable[[DeviceData], dict[str, Any]] | None = None
    entity_category: EntityCategory | None = EntityCategory.DIAGNOSTIC


def _safety(data: DeviceData) -> dict[str, Any] | None:
    for path in (("switch", "safety"), ("shutter", "safety")):
        safety = get_path(data.extended, path)
        if isinstance(safety, dict):
            return safety
    return None


def _safety_attrs(data: DeviceData) -> dict[str, Any]:
    safety = _safety(data) or {}
    reason = safety.get("eventReason")
    return {
        "last_stop_reason": SAFETY_REASONS.get(reason, reason),
        "active_triggers": [SAFETY_REASONS.get(t, t) for t in safety.get("triggered") or []],
    }


def _flag(value: Any) -> bool | None:
    return None if value is None else bool(value)


BINARY_SENSORS: tuple[ExtrasBinaryDescription, ...] = (
    ExtrasBinaryDescription(
        key="overload_protection",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: bool((_safety(d) or {}).get("triggered")),
        exists_fn=lambda d: _safety(d) is not None,
        attrs_fn=_safety_attrs,
    ),
    ExtrasBinaryDescription(
        key="power_measuring_calibrated",
        value_fn=lambda d: _flag(
            get_path(d.settings, ("powerMeasuring", "factoryCalibration", "isCalibrated"))
        ),
        exists_fn=lambda d: has_path(
            d.settings, ("powerMeasuring", "factoryCalibration", "isCalibrated")
        ),
    ),
    ExtrasBinaryDescription(
        key="shutter_calibrated",
        value_fn=lambda d: _flag(
            get_path(d.settings, ("shutter", "calibrationParameters", "isCalibrated"))
        ),
        exists_fn=lambda d: has_path(
            d.settings, ("shutter", "calibrationParameters", "isCalibrated")
        ),
    ),
    ExtrasBinaryDescription(
        key="wifi_lag",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: _flag((d.network or {}).get("station_lag_detected")),
        exists_fn=lambda d: "station_lag_detected" in (d.network or {}),
        entity_registry_enabled_default=False,
    ),
    ExtrasBinaryDescription(
        key="cloud_lag",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: _flag((d.network or {}).get("tunnel_lag_detected")),
        exists_fn=lambda d: "tunnel_lag_detected" in (d.network or {}),
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BleBoxExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        ExtrasBinarySensor(coordinator, d) for d in BINARY_SENSORS if d.exists_fn(coordinator.data)
    )


class ExtrasBinarySensor(BleBoxExtrasEntity, BinarySensorEntity):
    entity_description: ExtrasBinaryDescription

    def __init__(self, coordinator, description: ExtrasBinaryDescription) -> None:
        super().__init__(coordinator, description)
        self._attr_translation_key = description.key

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        return fn(self.data) if fn else None
