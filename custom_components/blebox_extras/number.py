"""Numbers for numeric device settings."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfApparentPower,
    UnitOfPower,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import BleBoxExtrasConfigEntry, BleBoxExtrasCoordinator
from .entity import BleBoxExtrasEntity, relay_count, relay_label
from .helpers import build_patch, field_pref, get_path, has_path

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class SettingNumberDescription(NumberEntityDescription):
    """A numeric field of /api/settings/state.

    scale: device units per displayed unit (1000 shows milliseconds as seconds).
    off_value: a value outside min..max that the device accepts as "disabled".
    The device's fieldsPreferences minValue/maxValue override the defaults.
    """

    path: tuple[str, ...]
    scale: float = 1
    off_value: float | None = None
    entity_category: EntityCategory | None = EntityCategory.CONFIG
    mode: NumberMode = NumberMode.BOX


NUMBERS: tuple[SettingNumberDescription, ...] = (
    SettingNumberDescription(
        key="overload_threshold",
        path=("powerMeasuring", "safetyValue", "activePower"),
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=NumberDeviceClass.POWER,
        native_min_value=0,
        native_max_value=3680,
        off_value=0,
    ),
    SettingNumberDescription(
        key="move_timeout",
        path=("shutter", "moveTimeoutMs"),
        scale=1000,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=NumberDeviceClass.DURATION,
        native_min_value=0,
        native_max_value=600,
        native_step=1,
    ),
    SettingNumberDescription(
        key="limit_threshold",
        path=("shutter", "limitThresholdVA"),
        native_unit_of_measurement=UnitOfApparentPower.VOLT_AMPERE,
        device_class=NumberDeviceClass.APPARENT_POWER,
        native_min_value=0,
        native_max_value=500,
    ),
    SettingNumberDescription(
        key="soft_start",
        path=("shutter", "softStartMs"),
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=NumberDeviceClass.DURATION,
        native_min_value=0,
        native_max_value=5000,
        native_step=10,
    ),
    SettingNumberDescription(
        key="reverse_move",
        path=("shutter", "reverseMoveMs"),
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=NumberDeviceClass.DURATION,
        native_min_value=0,
        native_max_value=5000,
        native_step=10,
    ),
    SettingNumberDescription(
        key="slow_mode_power",
        path=("shutter", "slowModePower"),
        native_unit_of_measurement=PERCENTAGE,
        native_min_value=50,
        native_max_value=90,
    ),
    SettingNumberDescription(
        key="tilt_min_angle",
        path=("shutter", "tiltMinAngle"),
        native_unit_of_measurement="°",
        native_min_value=-180,
        native_max_value=180,
    ),
    SettingNumberDescription(
        key="tilt_max_angle",
        path=("shutter", "tiltMaxAngle"),
        native_unit_of_measurement="°",
        native_min_value=-180,
        native_max_value=180,
    ),
)

DEFAULT_FOR_TIME = SettingNumberDescription(
    key="default_for_time",
    path=("relays",),
    native_unit_of_measurement=UnitOfTime.SECONDS,
    device_class=NumberDeviceClass.DURATION,
    native_min_value=0,
    native_max_value=65535,
    entity_registry_enabled_default=False,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BleBoxExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    data = coordinator.data
    entities: list[NumberEntity] = [
        SettingNumber(coordinator, d) for d in NUMBERS if has_path(data.settings, d.path)
    ]
    count = relay_count(data)
    for index in range(count):
        if has_path(data.settings, ("relays", index, "defaultForTime")):
            entities.append(RelayForTimeNumber(coordinator, index, multi=count > 1))
    async_add_entities(entities)


class SettingNumber(BleBoxExtrasEntity, NumberEntity):
    entity_description: SettingNumberDescription

    def __init__(
        self, coordinator: BleBoxExtrasCoordinator, description: SettingNumberDescription
    ) -> None:
        super().__init__(coordinator, description)
        self._attr_translation_key = description.key
        container = get_path(coordinator.data.settings, description.path[:-1])
        pref = field_pref(container, description.path[-1]) or {}
        scale = description.scale
        self._device_min = pref.get("minValue")
        if isinstance(self._device_min, (int, float)):
            self._attr_native_min_value = (
                description.off_value
                if description.off_value is not None
                else self._device_min / scale
            )
        if isinstance(pref.get("maxValue"), (int, float)):
            self._attr_native_max_value = pref["maxValue"] / scale

    @property
    def native_value(self) -> float | None:
        value = get_path(self.data.settings, self.entity_description.path)
        if not isinstance(value, (int, float)):
            return None
        return value / self.entity_description.scale

    async def async_set_native_value(self, value: float) -> None:
        desc = self.entity_description
        raw = round(value * desc.scale)
        if (
            desc.off_value is not None
            and value != desc.off_value
            and isinstance(self._device_min, (int, float))
            and raw < self._device_min
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="below_minimum",
                translation_placeholders={
                    "minimum": str(self._device_min / desc.scale),
                    "off": str(desc.off_value),
                },
            )
        await self.coordinator.async_patch_settings(build_patch(desc.path, raw))


class RelayForTimeNumber(BleBoxExtrasEntity, NumberEntity):
    """Default duration of the wBox app's "turn on for time" button."""

    entity_description: SettingNumberDescription

    def __init__(self, coordinator: BleBoxExtrasCoordinator, index: int, *, multi: bool) -> None:
        super().__init__(
            coordinator,
            DEFAULT_FOR_TIME,
            unique_suffix=f"_{index}",
            placeholders={"relay": relay_label(coordinator.data, index)} if multi else None,
        )
        self._attr_translation_key = "default_for_time_relay" if multi else "default_for_time"
        self._index = index

    @property
    def native_value(self) -> float | None:
        value = get_path(self.data.settings, ("relays", self._index, "defaultForTime"))
        return value if isinstance(value, (int, float)) else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_relay_setting(self._index, "defaultForTime", int(value))
