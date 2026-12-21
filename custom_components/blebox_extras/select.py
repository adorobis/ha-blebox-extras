"""Selects for enumerated device settings."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    DOMAIN,
    RGBW_BUTTON_MODE,
    RGBW_COLOR_MODE,
    RGBW_OUTPUT_MODE,
    SHUTTER_CONTROL_TYPE,
    STATE_AFTER_RESTART,
    SWITCH_OUTPUT_MODE,
)
from .coordinator import BleBoxExtrasConfigEntry, BleBoxExtrasCoordinator, DeviceData
from .entity import BleBoxExtrasEntity, relay_count, relay_label
from .helpers import build_patch, field_pref, get_path, has_path

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class SettingSelectDescription(SelectEntityDescription):
    """An enumerated field of /api/settings/state.

    labels maps device values to option keys (translated); values the labels do not
    know show as their number. The allowed values come from the device's own
    fieldsPreferences when it sends them.
    """

    path: tuple[str, ...]
    labels: dict[int, str] | None = None
    entity_category: EntityCategory | None = EntityCategory.CONFIG


SELECTS: tuple[SettingSelectDescription, ...] = (
    SettingSelectDescription(
        key="output_mode", path=("switch", "outputMode"), labels=SWITCH_OUTPUT_MODE
    ),
    SettingSelectDescription(
        key="buttons_led_reaction",
        path=("buttonsLed", "reaction"),
        labels={0: "reaction_0", 1: "reaction_1", 2: "reaction_2"},
    ),
    SettingSelectDescription(
        key="control_type", path=("shutter", "controlType"), labels=SHUTTER_CONTROL_TYPE
    ),
    SettingSelectDescription(
        key="button_mode", path=("rgbw", "buttonMode"), labels=RGBW_BUTTON_MODE
    ),
    SettingSelectDescription(
        key="led_output_mode", path=("rgbw", "outputMode"), labels=RGBW_OUTPUT_MODE
    ),
    SettingSelectDescription(key="pwm_frequency", path=("rgbw", "pwmFreq")),
    SettingSelectDescription(key="color_mode", path=("rgbw", "colorMode"), labels=RGBW_COLOR_MODE),
)

STATE_AFTER_RESTART_DESC = SettingSelectDescription(
    key="state_after_restart",
    path=("relays",),
    labels=STATE_AFTER_RESTART,
)


def _allowed_values(desc: SettingSelectDescription, settings: dict | None) -> list[int] | None:
    pref = field_pref(get_path(settings, desc.path[:-1]), desc.path[-1])
    if pref is not None:
        if pref.get("disabled"):
            return None
        values = pref.get("values")
        if isinstance(values, list) and values:
            return [int(v) for v in values]
    if desc.labels:
        return list(desc.labels)
    current = get_path(settings, desc.path)
    return [int(current)] if isinstance(current, int) else None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BleBoxExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    data = coordinator.data
    entities: list[SelectEntity] = []
    for desc in SELECTS:
        if not has_path(data.settings, desc.path):
            continue
        values = _allowed_values(desc, data.settings)
        if values:
            entities.append(SettingSelect(coordinator, desc, values))
    count = relay_count(data)
    for index in range(count):
        if has_path(data.settings, ("relays", index, "stateAfterRestart")):
            entities.append(RelayRestartSelect(coordinator, index, multi=count > 1))
    async_add_entities(entities)


class _EnumSelect(BleBoxExtrasEntity, SelectEntity):
    entity_description: SettingSelectDescription
    _values: list[int]

    def _option(self, value: int) -> str:
        labels = self.entity_description.labels or {}
        return labels.get(value, str(value))

    def _value(self, option: str) -> int:
        for value in self._values:
            if self._option(value) == option:
                return value
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_option",
            translation_placeholders={"option": option},
        )

    def _current(self) -> int | None:
        raise NotImplementedError

    @property
    def options(self) -> list[str]:
        values = list(self._values)
        current = self._current()
        if current is not None and current not in values:
            values.append(current)
        return [self._option(v) for v in values]

    @property
    def current_option(self) -> str | None:
        current = self._current()
        return None if current is None else self._option(current)


class SettingSelect(_EnumSelect):
    def __init__(
        self,
        coordinator: BleBoxExtrasCoordinator,
        description: SettingSelectDescription,
        values: list[int],
    ) -> None:
        super().__init__(coordinator, description)
        self._attr_translation_key = description.key
        self._values = values

    def _current(self) -> int | None:
        value = get_path(self.data.settings, self.entity_description.path)
        return int(value) if isinstance(value, int) else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_patch_settings(
            build_patch(self.entity_description.path, self._value(option))
        )


class RelayRestartSelect(_EnumSelect):
    """What a relay does when power comes back."""

    def __init__(self, coordinator: BleBoxExtrasCoordinator, index: int, *, multi: bool) -> None:
        data: DeviceData = coordinator.data
        super().__init__(
            coordinator,
            STATE_AFTER_RESTART_DESC,
            unique_suffix=f"_{index}",
            placeholders={"relay": relay_label(data, index)} if multi else None,
        )
        self._attr_translation_key = "state_after_restart_relay" if multi else "state_after_restart"
        self._index = index
        self._values = list(STATE_AFTER_RESTART)

    def _current(self) -> int | None:
        value = get_path(self.data.settings, ("relays", self._index, "stateAfterRestart"))
        return int(value) if isinstance(value, int) else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_relay_setting(
            self._index, "stateAfterRestart", self._value(option)
        )
