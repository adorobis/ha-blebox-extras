# BleBox Extras for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/adorobis/ha-blebox-extras/actions/workflows/validate.yml/badge.svg)](https://github.com/adorobis/ha-blebox-extras/actions/workflows/validate.yml)

A companion to the core [BleBox integration](https://www.home-assistant.io/integrations/blebox/).
It adds the **device settings**, **diagnostics** and **actions** (button → relay / URL
call rules) that the core integration does not expose.

Control stays with the core integration. BleBox Extras does not replace it, creates no
devices of its own, and does not touch your existing entities, history or automations.
Its entities attach to the device the core integration already created.

> Status: **0.2.1**. Runs on Home Assistant 2026.12 with a wLightBoxS and a Simon GO
> shutter (shutterBox); Simon GO switches (switchBox, switchBoxD) are covered by tests
> with data recorded from real devices. The settings write format (partial patches,
> including per-relay settings) has been confirmed on all four device types. Action
> writes follow the device's own web UI and are tested against recorded data only.

## What you get

Entities only appear when the device reports the setting, and the allowed values come
from the device's own `fieldsPreferences`, so other BleBox models get what they support.

| Device | Settings (config entities) | Diagnostics |
| --- | --- | --- |
| All | Cloud connection, cloud event log, status LED, Wi-Fi access point | Wi-Fi network / status / channel / AP MAC, cloud status, last restart, API level, Wi-Fi and cloud lag |
| switchBox, switchBoxD (Simon GO switches) | State after power loss (per relay), output mode (independent / only one at a time), overload threshold, power measuring, button backlight, button LED reaction, on-for-time default (per relay) | Overload protection tripped, power measuring calibrated, configured actions |
| shutterBox (Simon GO shutter) | Control type, swap direction, swap inputs, move timeout, end-stop detection threshold, button LED and backlight colours, soft start / reverse move / slow mode / tilt angles (when the device has them) | Calibrated, full opening and closing times, tilt times, motor start delay |
| wLightBox, wLightBoxS | Button mode, output signal, PWM frequency, colour mode (when the device allows changing it) | |

Only the most used entities are enabled when a device is added: state after power loss,
button LED reaction and colour, button backlight and its colour, status LED and the
configured actions sensor. The rest is created disabled; enable what you need on the
device page.

Firmware updates are not included: the core integration already has an update entity.

### Actions

Devices with the actions engine (switchBox family: Simon GO switches, buttonBox,
actionBox) keep up to 30 rules such as *button 2 long click → call this URL*. BleBox
Extras gives you:

- a read-only **Configured actions** sensor with the list of rules in its attributes
  (webhook ids hidden; the list is not recorded),
- actions to read, create, change and delete rules:

| Action | What it does |
| --- | --- |
| `blebox_extras.get_actions` | Returns every rule (URLs included), the number of inputs and of slots. |
| `blebox_extras.set_action` | Creates a rule in the first free slot, or changes `slot`. Fields left out keep their value. |
| `blebox_extras.delete_action` | Clears a slot. |
| `blebox_extras.patch_settings` | Sends a raw partial settings object, for settings without an entity. |

```yaml
action: blebox_extras.set_action
data:
  device_id: 0123456789abcdef
  name: Button 2 long → HA
  input: 2                 # counted from 1
  trigger: long_click      # short_click, long_click, falling_edge, rising_edge, any_edge,
                           # periodic, power_above, power_below
  action: http_get         # switch_on, switch_off, toggle, direct, invert,
                           # switch_on_for_time, http_get, http_get_mdns, notification
  url: http://192.168.1.10:8123/api/webhook/button-2-long
```

The rule is checked against what the device advertises (inputs, which triggers an input
takes, which actions a trigger allows) before anything is written. Each slot is written
back with every field it already had, since the firmware rejects slots with missing
fields.

## Installation

### HACS

1. HACS → ⋮ → **Custom repositories** → `https://github.com/adorobis/ha-blebox-extras`,
   type **Integration**.
2. Install **BleBox Extras** and restart Home Assistant.

### Manual

Copy `custom_components/blebox_extras` into your `config/custom_components` and restart.

## Setup

**Settings → Devices & services → Add integration → BleBox Extras**, then pick a device
of the BleBox integration. Once the first device is added, the others are offered as
*Discovered*. Connection details (host, port, login) are taken from the BleBox
integration's entry, so a changed IP there is followed automatically.

The device is polled once a minute (the core integration keeps its own 5-second poll for
control).

## Notes and limits

- BleBox documents only part of its API. Settings and actions writes use partial
  `POST /api/settings/set` and one-slot `POST /api/actions/set`, as the device's own web
  UI does. The enum labels come from the official OpenAPI documentation
  (technical.blebox.eu) and from the device's web UI. Values the documentation does not
  name (some shutter control types, wLightBox button modes 11 and 12) appear as their
  number. The button LED reaction modes are not documented either; their names come from
  testing: no reaction, brighter while pressed, brighter while the output is on (or the
  cover moves).
- Shutter tilt times and motor start delay are shown read-only: they live in
  `calibrationParameters`, where a write can also start or clear the calibration.
- wLightBox fade times are not included: the API only takes them together with a colour.
- The `{s_state.0}` URL placeholder of switchBox firmware is reported to always send
  "on" (see [blebox-advanced](https://github.com/sdebasek/blebox-advanced/blob/main/docs/device-api.md)),
  so do not rely on it for relay state.

## Related projects

- [sdebasek/blebox-advanced](https://github.com/sdebasek/blebox-advanced) replaces the
  core integration for Simon GO / switchBox devices, with push button events. Use it if
  you want button events and do not need the core integration's device coverage.
- [andrzejchm/blebox_shutterbox_tilt](https://github.com/andrzejchm/blebox_shutterbox_tilt)
  adds tilt to shutterBox covers.

## Development

```bash
uv venv -p 3.14 && uv pip install -r requirements_test.txt \
  -c .venv/lib/python3.14/site-packages/homeassistant/package_constraints.txt
.venv/bin/python -m pytest
```

Translations are generated from one source: `python scripts/gen_strings.py
custom_components/blebox_extras` writes `strings.json`, `translations/en.json` and
`translations/pl.json`.
