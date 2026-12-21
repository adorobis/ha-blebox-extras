"""Actions (services): read and edit the device's action slots, raw settings patch."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .const import (
    ACTION_TYPES,
    DEVICE_TRIGGER_TYPES,
    DOMAIN,
    RELAY_ACTION_TYPES,
    TRIGGER_TYPES,
    URL_ACTION_TYPES,
)
from .coordinator import BleBoxExtrasCoordinator
from .helpers import (
    allowed_actions,
    allowed_triggers,
    describe_action,
    empty_slot,
    input_count,
    is_empty_slot,
    slot_template,
)

ATTR_DEVICE_ID = "device_id"
ATTR_SLOT = "slot"

SERVICE_GET_ACTIONS = "get_actions"
SERVICE_SET_ACTION = "set_action"
SERVICE_DELETE_ACTION = "delete_action"
SERVICE_PATCH_SETTINGS = "patch_settings"

GET_ACTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Optional("include_empty", default=False): cv.boolean,
    }
)
SET_ACTION_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Optional(ATTR_SLOT): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional("name"): vol.All(cv.string, vol.Length(max=32)),
        vol.Optional("input"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("trigger"): vol.In(list(TRIGGER_TYPES)),
        vol.Optional("action"): vol.In(list(ACTION_TYPES)),
        vol.Optional("url"): vol.All(cv.string, vol.Length(max=255)),
        vol.Optional("relay"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("for_time"): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
        vol.Optional("trigger_param"): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional("interval"): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
        vol.Optional("throttle"): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
    }
)
DELETE_ACTION_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Required(ATTR_SLOT): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
PATCH_SETTINGS_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Required("settings"): dict,
    }
)


def _error(key: str, **placeholders: Any) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={k: str(v) for k, v in placeholders.items()},
    )


def _coordinator(hass: HomeAssistant, device_id: str) -> BleBoxExtrasCoordinator:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is not ConfigEntryState.LOADED:
            continue
        coordinator: BleBoxExtrasCoordinator = entry.runtime_data
        if coordinator.device_entry and coordinator.device_entry.id == device_id:
            return coordinator
    raise _error("device_not_extended", device_id=device_id)


def _actions_state(coordinator: BleBoxExtrasCoordinator) -> dict[str, Any]:
    state = coordinator.data.actions
    if state is None:
        raise _error("no_actions")
    return state


def build_action(  # noqa: PLR0915 - one linear merge-then-validate pass
    state: dict[str, Any], slots: list[dict[str, Any]], data: dict[str, Any]
) -> dict[str, Any]:
    """Merge service data into the slot it edits (or a fresh one) and validate it."""
    by_id = {s.get("id"): s for s in slots}
    slot_id = data.get(ATTR_SLOT)
    if slot_id is None:
        free = [s["id"] for s in slots if is_empty_slot(s)]
        if not free:
            raise _error("no_free_slot")
        slot_id = free[0]
    if slot_id not in by_id:
        raise _error("unknown_slot", slot=slot_id)

    current = by_id[slot_id]
    creating = is_empty_slot(current)
    if creating and ("trigger" not in data or "action" not in data):
        raise _error("trigger_and_action_required")

    action_type = ACTION_TYPES[data["action"]] if "action" in data else current["actionType"]
    trigger = TRIGGER_TYPES[data["trigger"]] if "trigger" in data else current["triggerType"]

    if creating or (current.get("actionType") in RELAY_ACTION_TYPES) != (
        action_type in RELAY_ACTION_TYPES
    ):
        # A new slot, or one changing family: take the field shape of that family.
        action = slot_template(slots, action_type)
        for key in ("name", "input", "triggerParam", "intervalS", "throttleS"):
            if key in current and not creating:
                action[key] = current[key]
    else:
        action = {k: v for k, v in current.items() if k != "lastCall"}
    action["id"] = slot_id
    action["triggerType"] = trigger
    action["actionType"] = action_type

    if "name" in data:
        action["name"] = data["name"]
    if trigger in DEVICE_TRIGGER_TYPES:
        action["input"] = 0
    elif "input" in data:
        action["input"] = data["input"] - 1
    if "url" in data:
        action["param"] = data["url"]
    elif action_type not in URL_ACTION_TYPES and action.get("param"):
        action["param"] = ""
    if "relay" in data:
        action["relay"] = data["relay"] - 1
    for src, dst in (
        ("for_time", "forTime"),
        ("trigger_param", "triggerParam"),
        ("interval", "intervalS"),
        ("throttle", "throttleS"),
    ):
        if src in data:
            action[dst] = data[src]

    # Validate against what the device advertises.
    if action_type in URL_ACTION_TYPES and not action.get("param"):
        raise _error("url_required")
    inputs = input_count(state)
    if trigger not in DEVICE_TRIGGER_TYPES and inputs and action.get("input", 0) >= inputs:
        raise _error("unknown_input", input=action.get("input", 0) + 1, count=inputs)
    triggers = allowed_triggers(state, None if trigger in DEVICE_TRIGGER_TYPES else action["input"])
    if triggers is not None and trigger not in triggers:
        raise _error("trigger_not_supported", trigger=data.get("trigger", trigger))
    actions = allowed_actions(state, trigger)
    if actions is not None and action_type not in actions:
        raise _error(
            "action_not_supported",
            action=data.get("action", action_type),
            trigger=data.get("trigger", trigger),
        )
    if not action.get("name"):
        action["name"] = f"{data.get('action', action_type)}"[:32]
    return action


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    async def get_actions(call: ServiceCall) -> ServiceResponse:
        coordinator = _coordinator(hass, call.data[ATTR_DEVICE_ID])
        state = _actions_state(coordinator)
        slots = state.get("actions", [])
        if not call.data["include_empty"]:
            slots = [s for s in slots if not is_empty_slot(s)]
        return {
            "inputs": input_count(state),
            "slots_total": state.get("itemsLimit", len(state.get("actions", []))),
            "actions": [describe_action(s, redact=False) for s in slots],
        }

    async def set_action(call: ServiceCall) -> ServiceResponse:
        coordinator = _coordinator(hass, call.data[ATTR_DEVICE_ID])
        await coordinator.async_refresh()
        state = _actions_state(coordinator)
        action = build_action(state, state.get("actions", []), dict(call.data))
        await coordinator.async_write_action(action)
        written = next(
            (s for s in coordinator.data.action_slots if s.get("id") == action["id"]), action
        )
        return {"action": describe_action(written, redact=False)}

    async def delete_action(call: ServiceCall) -> None:
        coordinator = _coordinator(hass, call.data[ATTR_DEVICE_ID])
        state = _actions_state(coordinator)
        slot_id = call.data[ATTR_SLOT]
        if slot_id not in {s.get("id") for s in state.get("actions", [])}:
            raise _error("unknown_slot", slot=slot_id)
        await coordinator.async_write_action(empty_slot(slot_id))

    async def patch_settings(call: ServiceCall) -> None:
        coordinator = _coordinator(hass, call.data[ATTR_DEVICE_ID])
        await coordinator.async_patch_settings(call.data["settings"])

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_ACTIONS,
        get_actions,
        schema=GET_ACTIONS_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_ACTION,
        set_action,
        schema=SET_ACTION_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_DELETE_ACTION, delete_action, schema=DELETE_ACTION_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_PATCH_SETTINGS, patch_settings, schema=PATCH_SETTINGS_SCHEMA
    )
