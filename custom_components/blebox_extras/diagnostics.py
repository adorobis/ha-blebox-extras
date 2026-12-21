"""Diagnostics download: everything the device reported, secrets removed."""

from __future__ import annotations

import copy
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import BleBoxExtrasConfigEntry
from .helpers import redact_url

TO_REDACT = {"apPasswd", "ssid", "bssid", "mac", "ip", "apSSID", "id", "username", "password"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BleBoxExtrasConfigEntry
) -> dict[str, Any]:
    data = entry.runtime_data.data
    actions = copy.deepcopy(data.actions)
    for slot in (actions or {}).get("actions", []):
        if isinstance(slot.get("param"), str):
            slot["param"] = redact_url(slot["param"])
    return {
        "entry": async_redact_data(entry.as_dict(), {"device_id"}),
        "info": async_redact_data(data.info, TO_REDACT),
        "settings": data.settings,
        "network": async_redact_data(data.network or {}, TO_REDACT),
        "uptime_s": data.uptime,
        "extended_state": data.extended,
        # Slot ids are kept: they are needed to read the action list.
        "actions": actions,
        "errors": data.errors,
    }
