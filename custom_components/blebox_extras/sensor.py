"""Diagnostic sensors: Wi-Fi, cloud, restart time, calibration data and actions."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import STATION_STATUS, TUNNEL_STATUS
from .coordinator import BleBoxExtrasConfigEntry, DeviceData
from .entity import BleBoxExtrasEntity
from .helpers import describe_action, get_path, has_path, is_empty_slot

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ExtrasSensorDescription(SensorEntityDescription):
    value_fn: Callable[[DeviceData], Any]
    exists_fn: Callable[[DeviceData], bool]
    attrs_fn: Callable[[DeviceData], dict[str, Any]] | None = None
    entity_category: EntityCategory | None = EntityCategory.DIAGNOSTIC


def _enum(mapping: dict[int, str], value: Any) -> str | None:
    if not isinstance(value, int):
        return None
    return mapping.get(value, "unknown")


def _ms_to_s(value: Any) -> float | None:
    if not isinstance(value, (int, float)) or value < 0:
        return None
    return round(value / 1000, 1)


def _ms(value: Any) -> float | None:
    return value if isinstance(value, (int, float)) else None


def _configured(data: DeviceData) -> list[dict[str, Any]]:
    return [s for s in data.action_slots if not is_empty_slot(s)]


def _net(key: str) -> Callable[[DeviceData], bool]:
    return lambda d: d.network is not None and key in d.network


_CAL = ("shutter", "calibrationParameters")

SENSORS: tuple[ExtrasSensorDescription, ...] = (
    ExtrasSensorDescription(
        key="wifi_ssid",
        value_fn=lambda d: (d.network or {}).get("ssid") or None,
        exists_fn=_net("ssid"),
    ),
    ExtrasSensorDescription(
        key="wifi_bssid",
        value_fn=lambda d: (d.network or {}).get("bssid") or None,
        exists_fn=_net("bssid"),
        entity_registry_enabled_default=False,
    ),
    ExtrasSensorDescription(
        key="wifi_channel",
        value_fn=lambda d: (d.network or {}).get("channel"),
        exists_fn=_net("channel"),
        entity_registry_enabled_default=False,
    ),
    ExtrasSensorDescription(
        key="wifi_status",
        device_class=SensorDeviceClass.ENUM,
        options=[*STATION_STATUS.values(), "unknown"],
        value_fn=lambda d: _enum(STATION_STATUS, (d.network or {}).get("station_status")),
        exists_fn=_net("station_status"),
    ),
    ExtrasSensorDescription(
        key="cloud_status",
        device_class=SensorDeviceClass.ENUM,
        options=[*TUNNEL_STATUS.values(), "unknown"],
        value_fn=lambda d: _enum(TUNNEL_STATUS, (d.network or {}).get("tunnel_status")),
        exists_fn=_net("tunnel_status"),
    ),
    ExtrasSensorDescription(
        key="last_restart",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda d: d.boot_time,
        exists_fn=lambda d: d.boot_time is not None,
    ),
    ExtrasSensorDescription(
        key="api_level",
        value_fn=lambda d: d.info.get("apiLevel"),
        exists_fn=lambda d: "apiLevel" in d.info,
        entity_registry_enabled_default=False,
    ),
    ExtrasSensorDescription(
        key="max_move_time_up",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda d: _ms_to_s(get_path(d.extended, (*_CAL, "maxMoveTimeUpMs"))),
        exists_fn=lambda d: has_path(d.extended, (*_CAL, "maxMoveTimeUpMs")),
    ),
    ExtrasSensorDescription(
        key="max_move_time_down",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda d: _ms_to_s(get_path(d.extended, (*_CAL, "maxMoveTimeDownMs"))),
        exists_fn=lambda d: has_path(d.extended, (*_CAL, "maxMoveTimeDownMs")),
    ),
    ExtrasSensorDescription(
        key="tilt_time_up",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda d: _ms(get_path(d.settings, (*_CAL, "maxTiltTimeUpMs"))),
        exists_fn=lambda d: has_path(d.settings, (*_CAL, "maxTiltTimeUpMs")),
    ),
    ExtrasSensorDescription(
        key="tilt_time_down",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda d: _ms(get_path(d.settings, (*_CAL, "maxTiltTimeDownMs"))),
        exists_fn=lambda d: has_path(d.settings, (*_CAL, "maxTiltTimeDownMs")),
    ),
    ExtrasSensorDescription(
        key="motor_start_delay",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        value_fn=lambda d: _ms(get_path(d.settings, (*_CAL, "motorStartDelayMs"))),
        exists_fn=lambda d: has_path(d.settings, (*_CAL, "motorStartDelayMs")),
        entity_registry_enabled_default=False,
    ),
    ExtrasSensorDescription(
        key="actions",
        value_fn=lambda d: len(_configured(d)),
        exists_fn=lambda d: d.actions is not None,
        attrs_fn=lambda d: {
            "slots_total": (d.actions or {}).get("itemsLimit", len(d.action_slots)),
            "actions": [describe_action(s) for s in _configured(d)],
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BleBoxExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        ExtrasSensor(coordinator, d) for d in SENSORS if d.exists_fn(coordinator.data)
    )


class ExtrasSensor(BleBoxExtrasEntity, SensorEntity):
    entity_description: ExtrasSensorDescription
    # The action list is long and rarely changes: keep it out of the database.
    _unrecorded_attributes = frozenset({"actions", "slots_total"})

    def __init__(self, coordinator, description: ExtrasSensorDescription) -> None:
        super().__init__(coordinator, description)
        self._attr_translation_key = description.key

    @property
    def native_value(self) -> str | int | float | datetime | None:
        return self.entity_description.value_fn(self.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        return fn(self.data) if fn else None
