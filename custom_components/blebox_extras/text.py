"""Text entities: button LED and backlight colours."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.text import TextEntity, TextEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BleBoxExtrasConfigEntry, BleBoxExtrasCoordinator
from .entity import BleBoxExtrasEntity
from .helpers import build_patch, get_path, has_path

PARALLEL_UPDATES = 1

HEX_COLOR = r"^[0-9a-fA-F]{6}$"


@dataclass(frozen=True, kw_only=True)
class SettingTextDescription(TextEntityDescription):
    path: tuple[str, ...]
    entity_category: EntityCategory | None = EntityCategory.CONFIG


COLOR_TEXTS: tuple[SettingTextDescription, ...] = (
    SettingTextDescription(
        key="buttons_led_color",
        path=("buttonsLed", "color"),
        pattern=HEX_COLOR,
        native_min=6,
        native_max=6,
    ),
    SettingTextDescription(
        key="button_backlight_color",
        path=("buttonsBacklight", "color"),
        pattern=HEX_COLOR,
        native_min=6,
        native_max=6,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BleBoxExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    data = coordinator.data
    async_add_entities(
        SettingText(coordinator, d) for d in COLOR_TEXTS if has_path(data.settings, d.path)
    )


class SettingText(BleBoxExtrasEntity, TextEntity):
    entity_description: SettingTextDescription

    def __init__(
        self, coordinator: BleBoxExtrasCoordinator, description: SettingTextDescription
    ) -> None:
        super().__init__(coordinator, description)
        self._attr_translation_key = description.key

    @property
    def native_value(self) -> str | None:
        value = get_path(self.data.settings, self.entity_description.path)
        return None if value is None else str(value)

    async def async_set_value(self, value: str) -> None:
        await self.coordinator.async_patch_settings(
            build_patch(self.entity_description.path, value.lower())
        )
