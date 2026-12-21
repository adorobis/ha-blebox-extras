"""Base entity: attached to the device of the core BleBox integration."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import BleBoxExtrasCoordinator, DeviceData
from .helpers import get_path

# Everything else is created disabled; users enable what they need.
ENABLED_BY_DEFAULT = frozenset(
    {
        "state_after_restart",
        "buttons_led_reaction",
        "buttons_led_color",
        "button_backlight",
        "button_backlight_color",
        "status_led",
        "actions",
    }
)


class BleBoxExtrasEntity(CoordinatorEntity[BleBoxExtrasCoordinator]):
    """An extra entity on an existing BleBox device."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BleBoxExtrasCoordinator,
        description: EntityDescription,
        *,
        unique_suffix: str = "",
        placeholders: dict[str, str] | None = None,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_translation_key = description.translation_key or description.key
        self._attr_unique_id = f"{coordinator.device_id}_{description.key}{unique_suffix}"
        # No device info of our own: link to the device the core integration owns.
        self.device_entry = coordinator.device_entry
        self._attr_entity_registry_enabled_default = description.key in ENABLED_BY_DEFAULT
        if placeholders:
            self._attr_translation_placeholders = placeholders

    @property
    def data(self) -> DeviceData:
        return self.coordinator.data


def relay_label(data: DeviceData, index: int) -> str:
    """Relay name as configured on the device, else 'Relay N'."""
    name = get_path(data.settings, ("relays", index, "name"))
    return str(name) if name else f"Relay {index + 1}"


def relay_count(data: DeviceData) -> int:
    relays = get_path(data.settings, ("relays",))
    return len(relays) if isinstance(relays, list) else 0


def source(data: DeviceData, name: str) -> Any:
    return getattr(data, name)
