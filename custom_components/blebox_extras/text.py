"""Text entities: LED colours and the URLs of HTTP actions."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.text import TextEntity, TextEntityDescription, TextMode
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import URL_ACTION_TYPES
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

ACTION_URL = TextEntityDescription(
    key="action_url",
    translation_key="action_url",
    entity_category=EntityCategory.CONFIG,
    mode=TextMode.TEXT,
    native_max=255,
)


def _url_slots(coordinator: BleBoxExtrasCoordinator) -> dict[int, dict]:
    return {
        slot["id"]: slot
        for slot in coordinator.data.action_slots
        if slot.get("actionType") in URL_ACTION_TYPES and isinstance(slot.get("id"), int)
    }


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

    known: set[int] = set()

    @callback
    def _add_new_action_urls() -> None:
        new = [
            ActionUrlText(coordinator, slot_id, slot)
            for slot_id, slot in _url_slots(coordinator).items()
            if slot_id not in known
        ]
        known.update(e.slot_id for e in new)
        if new:
            async_add_entities(new)

    _add_new_action_urls()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_action_urls))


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


class ActionUrlText(BleBoxExtrasEntity, TextEntity):
    """URL called by an HTTP action slot. Other slot fields are left as they are."""

    def __init__(self, coordinator: BleBoxExtrasCoordinator, slot_id: int, slot: dict) -> None:
        name = slot.get("name") or f"#{slot_id}"
        super().__init__(
            coordinator,
            ACTION_URL,
            unique_suffix=f"_{slot_id}",
            placeholders={"name": name},
        )
        self.slot_id = slot_id

    def _slot(self) -> dict | None:
        return _url_slots(self.coordinator).get(self.slot_id)

    @property
    def available(self) -> bool:
        return super().available and self._slot() is not None

    @property
    def native_value(self) -> str | None:
        slot = self._slot()
        return None if slot is None else str(slot.get("param", ""))

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        slot = self._slot() or {}
        return {"slot": self.slot_id, "action_name": slot.get("name", "")}

    async def async_set_value(self, value: str) -> None:
        slot = self._slot()
        if slot is None:
            return
        await self.coordinator.async_write_action({**slot, "param": value})
