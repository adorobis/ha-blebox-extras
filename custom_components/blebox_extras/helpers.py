"""Pure helpers: nested paths, field preferences and action slot building."""

from __future__ import annotations

import copy
import re
from typing import Any

from .const import (
    ACTION_NAMES,
    DEVICE_TRIGGER_TYPES,
    RELAY_ACTION_TYPES,
    TRIGGER_NAMES,
    URL_ACTION_TYPES,
)

_MISSING = object()


def get_path(data: Any, path: tuple[str | int, ...], default: Any = None) -> Any:
    """Follow keys/indices; return default when any step is missing."""
    cur = data
    for key in path:
        if isinstance(key, int):
            if not isinstance(cur, list) or key >= len(cur):
                return default
            cur = cur[key]
        else:
            if not isinstance(cur, dict) or key not in cur:
                return default
            cur = cur[key]
    return cur


def has_path(data: Any, path: tuple[str | int, ...]) -> bool:
    return get_path(data, path, _MISSING) is not _MISSING


def build_patch(path: tuple[str, ...], value: Any) -> dict[str, Any]:
    """('a', 'b') + 1 -> {'a': {'b': 1}}."""
    patch: Any = value
    for key in reversed(path):
        patch = {key: patch}
    return patch


def field_pref(container: Any, name: str) -> dict[str, Any] | None:
    """The fieldsPreferences entry for `name` inside a settings object."""
    if not isinstance(container, dict):
        return None
    for pref in container.get("fieldsPreferences") or []:
        if isinstance(pref, dict) and pref.get("name") == name:
            return pref
    return None


# --- actions -----------------------------------------------------------------------

_WEBHOOK_RE = re.compile(r"(/api/webhook/)[^/?#\s]+")


def redact_url(url: str) -> str:
    """Hide Home Assistant webhook ids: they work as passwords."""
    return _WEBHOOK_RE.sub(r"\1**REDACTED**", url)


def is_empty_slot(action: dict[str, Any]) -> bool:
    return not action.get("triggerType") and not action.get("actionType")


def describe_action(action: dict[str, Any], *, redact: bool = True) -> dict[str, Any]:
    """Human-readable view of one slot, for attributes and service responses."""
    trigger = action.get("triggerType", 0)
    kind = action.get("actionType", 0)
    out: dict[str, Any] = {
        "slot": action.get("id"),
        "name": action.get("name", ""),
        "input": None if trigger in DEVICE_TRIGGER_TYPES else action.get("input"),
        "trigger": TRIGGER_NAMES.get(trigger, trigger),
        "action": ACTION_NAMES.get(kind, kind),
    }
    if kind in RELAY_ACTION_TYPES and "relay" in action:
        out["relay"] = action["relay"]
    if action.get("forTime"):
        out["for_time"] = action["forTime"]
    if trigger in DEVICE_TRIGGER_TYPES or action.get("triggerParam"):
        out["trigger_param"] = action.get("triggerParam", 0)
    for src, dst in (("intervalS", "interval"), ("throttleS", "throttle")):
        if action.get(src):
            out[dst] = action[src]
    if action.get("param"):
        out["url" if kind in URL_ACTION_TYPES else "param"] = (
            redact_url(action["param"]) if redact else action["param"]
        )
    elapsed = get_path(action, ("lastCall", "timeElapsedS"))
    if isinstance(elapsed, int) and elapsed >= 0:
        out["last_call_seconds_ago"] = elapsed
    return out


def allowed_triggers(actions_state: dict[str, Any], input_index: int | None) -> set[int] | None:
    """Trigger types allowed for an input (None input = device-level triggers)."""
    pref = field_pref(actions_state, "triggerType")
    if not pref:
        return None
    for constraint in pref.get("constraints") or []:
        if constraint.get("input") == input_index:
            return set(constraint.get("triggerType") or [])
    return set()


def allowed_actions(actions_state: dict[str, Any], trigger: int) -> set[int] | None:
    pref = field_pref(actions_state, "actionType")
    if not pref:
        return None
    for constraint in pref.get("constraints") or []:
        if constraint.get("triggerType") == trigger:
            return set(constraint.get("actionType") or [])
    return set()


def input_count(actions_state: dict[str, Any]) -> int:
    pref = field_pref(actions_state, "triggerType") or {}
    inputs = {c.get("input") for c in pref.get("constraints") or []}
    return len({i for i in inputs if isinstance(i, int)})


def slot_template(slots: list[dict[str, Any]], action_type: int) -> dict[str, Any]:
    """Field shape for a new slot of this kind.

    Firmware rejects slots that miss hardware-specific fields (relay, forTime, ns),
    and empty slots do not carry them, so the shape is copied from a configured slot
    of the same family (relay vs. non-relay action) when there is one.
    """
    relay_kind = action_type in RELAY_ACTION_TYPES
    for slot in slots:
        if is_empty_slot(slot):
            continue
        if (slot.get("actionType") in RELAY_ACTION_TYPES) == relay_kind:
            template = {k: v for k, v in copy.deepcopy(slot).items() if k != "lastCall"}
            for key, default in (
                ("relay", 0),
                ("forTime", 0),
                ("triggerParam", 0),
                ("intervalS", 0),
                ("throttleS", 0),
                ("ns", 0),
            ):
                if key in template:
                    template[key] = default
            template["param"] = ""
            template["name"] = ""
            return template
    # Shapes observed on switchBox firmware 0.15xx, API level 20220505.
    template = {
        "name": "",
        "input": 0,
        "triggerType": 0,
        "actionType": 0,
        "triggerParam": 0,
        "intervalS": 0,
        "throttleS": 0,
        "param": "",
    }
    if relay_kind:
        template.update({"relay": 0, "forTime": 0, "ns": 0})
    return template


def empty_slot(slot_id: int) -> dict[str, Any]:
    return {"id": slot_id, "name": "", "input": 0, "triggerType": 0, "actionType": 0, "param": ""}
