"""Constants for BleBox Extras."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "blebox_extras"
BLEBOX_DOMAIN: Final = "blebox"

CONF_BLEBOX_ENTRY_ID: Final = "blebox_entry_id"
CONF_DEVICE_ID: Final = "device_id"

SCAN_INTERVAL: Final = timedelta(seconds=60)
REQUEST_TIMEOUT: Final = 10

# --- Actions (/api/actions/state) ------------------------------------------------
# Labels come from the device's own wBox web UI (settings.js); trigger 19/42/43 from
# the device's fieldsPreferences and observation (periodic, power above/below).
TRIGGER_TYPES: Final[dict[str, int]] = {
    "short_click": 1,
    "long_click": 2,
    "falling_edge": 3,
    "rising_edge": 4,
    "any_edge": 5,
    "periodic": 19,
    "power_above": 42,
    "power_below": 43,
}
ACTION_TYPES: Final[dict[str, int]] = {
    "switch_on": 1,
    "switch_off": 2,
    "toggle": 3,
    "direct": 5,
    "invert": 6,
    "switch_on_for_time": 7,
    "http_get": 50,
    "http_get_mdns": 51,
    "notification": 52,
}
TRIGGER_NAMES: Final = {v: k for k, v in TRIGGER_TYPES.items()}
ACTION_NAMES: Final = {v: k for k, v in ACTION_TYPES.items()}

# Action types that drive a relay: their slots carry relay/forTime/ns.
RELAY_ACTION_TYPES: Final = frozenset({1, 2, 3, 5, 6, 7, 8, 9, 10})
# Action types whose `param` is a URL.
URL_ACTION_TYPES: Final = frozenset({50, 51})
# Triggers not bound to a physical input.
DEVICE_TRIGGER_TYPES: Final = frozenset({19, 42, 43})
# Server-managed fields that must not be written back.
ACTION_READONLY_FIELDS: Final = frozenset({"lastCall"})

# --- Enum labels from the official API documentation (technical.blebox.eu) ---------
STATE_AFTER_RESTART: Final = {0: "off", 1: "on", 2: "last_state", 3: "opposite_state"}
SWITCH_OUTPUT_MODE: Final = {0: "independent", 1: "push_pull"}
SHUTTER_CONTROL_TYPE: Final = {
    1: "segmented_shutter",
    2: "no_positioning",
    3: "tilt_shutter",
    4: "window_opener",
    5: "material_shutter",
    6: "awning",
    7: "screen",
    8: "curtain_no_positioning",
    9: "roof_segmented_shutter",
    10: "servomotor",
    11: "curtain_one_sided",
    12: "curtain_two_sided",
    13: "tilt_only",
    14: "pergola_roof",
    15: "pergola_roof_tilt_only",
}
RGBW_BUTTON_MODE: Final = {
    0: "none",
    1: "on_off_full",
    2: "on_off_last",
    3: "on_off_full_dimming",
    4: "on_off_last_dimming",
}
RGBW_OUTPUT_MODE: Final = {
    1: "linearized_pwm",
    2: "linearized_inverted_pwm",
    3: "linear_pwm",
    4: "linearized_cc_pwm",
}
RGBW_COLOR_MODE: Final = {1: "rgbw", 2: "rgb", 3: "mono", 4: "rgb_or_w", 5: "ct", 6: "ct_x2"}
STATION_STATUS: Final = {
    0: "not_configured",
    1: "connecting",
    2: "wrong_password",
    3: "network_not_found",
    4: "connection_failed",
    5: "connected",
}
TUNNEL_STATUS: Final = {
    0: "waiting_for_wifi",
    1: "connecting",
    2: "dns_failed",
    3: "server_not_found",
    4: "connection_broken",
    5: "connected",
    6: "disabled",
}

# buttonsLed.reaction: not in the API docs; meanings observed on Simon GO switches and shutter.
BUTTONS_LED_REACTION: Final = {
    0: "none",  # LED stays as it is
    1: "while_pressed",  # brighter while the button is held
    2: "while_active",  # brighter while the relay is on / the cover moves
}
