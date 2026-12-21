"""Switches for on/off device settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BleBoxExtrasConfigEntry
from .entity import BleBoxExtrasEntity
from .helpers import build_patch, get_path, has_path

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class SettingSwitchDescription(SwitchEntityDescription):
    """A 0/1 field of /api/settings/state."""

    path: tuple[str, ...]
    entity_category: EntityCategory | None = EntityCategory.CONFIG


SWITCHES: tuple[SettingSwitchDescription, ...] = (
    SettingSwitchDescription(key="cloud_tunnel", path=("tunnel", "enabled")),
    SettingSwitchDescription(
        key="cloud_event_log",
        path=("tunnel", "logEnabled"),
        entity_registry_enabled_default=False,
    ),
    SettingSwitchDescription(key="status_led", path=("statusLed", "enabled")),
    SettingSwitchDescription(key="button_backlight", path=("buttonsBacklight", "enabled")),
    SettingSwitchDescription(key="power_measuring", path=("powerMeasuring", "enabled")),
    SettingSwitchDescription(key="swap_direction", path=("shutter", "moveDirectionSwap")),
    SettingSwitchDescription(key="swap_inputs", path=("shutter", "inputsSwap")),
)

ACCESS_POINT = SwitchEntityDescription(key="access_point", entity_category=EntityCategory.CONFIG)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BleBoxExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    data = coordinator.data
    entities: list[SwitchEntity] = [
        SettingSwitch(coordinator, d) for d in SWITCHES if has_path(data.settings, d.path)
    ]
    if data.network is not None and "apEnable" in data.network:
        entities.append(AccessPointSwitch(coordinator, ACCESS_POINT))
    async_add_entities(entities)


class SettingSwitch(BleBoxExtrasEntity, SwitchEntity):
    entity_description: SettingSwitchDescription

    @property
    def is_on(self) -> bool | None:
        value = get_path(self.data.settings, self.entity_description.path)
        return None if value is None else bool(value)

    async def _write(self, on: bool) -> None:
        await self.coordinator.async_patch_settings(
            build_patch(self.entity_description.path, 1 if on else 0)
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._write(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._write(False)


class AccessPointSwitch(BleBoxExtrasEntity, SwitchEntity):
    """The device's own Wi-Fi access point (setup network)."""

    @property
    def is_on(self) -> bool | None:
        value = (self.data.network or {}).get("apEnable")
        return None if value is None else bool(value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_access_point(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_access_point(False)
