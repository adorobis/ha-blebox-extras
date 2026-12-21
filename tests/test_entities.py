"""Entities per device type, attached to the core BleBox device, and settings writes."""

from __future__ import annotations

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from .conftest import setup_device

pytestmark = pytest.mark.usefixtures("entity_registry_enabled_by_default")


def _entities(hass: HomeAssistant, device_id: str) -> dict[str, er.RegistryEntry]:
    reg = er.async_get(hass)
    return {
        e.unique_id.split("_", 1)[1]: e
        for e in er.async_entries_for_device(reg, device_id, include_disabled_entities=True)
        if e.platform == "blebox_extras"
    }


async def test_switchboxd_entities(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, _, dev = await setup_device(hass, aioclient_mock, "switchboxd")
    ents = _entities(hass, dev.id)
    for key in (
        "cloud_tunnel",
        "button_backlight",
        "power_measuring",
        "access_point",
        "output_mode",
        "buttons_led_reaction",
        "state_after_restart_0",
        "state_after_restart_1",
        "overload_threshold",
        "wifi_status",
        "cloud_status",
        "last_restart",
        "actions",
        "overload_protection",
        "power_measuring_calibrated",
    ):
        assert key in ents, key
    assert not any(k.startswith("action_url") for k in ents)
    # Attached to the core device, not a device of its own.
    assert all(e.device_id == dev.id for e in ents.values())

    restart_1 = hass.states.get(ents["state_after_restart_1"].entity_id)
    assert restart_1.state == "last_state"
    assert restart_1.attributes["friendly_name"].endswith("Reflektory state after power loss")
    assert hass.states.get(ents["wifi_status"].entity_id).state == "connected"
    assert hass.states.get(ents["cloud_status"].entity_id).state == "disabled"
    assert hass.states.get(ents["actions"].entity_id).state == "13"
    reaction = hass.states.get(ents["buttons_led_reaction"].entity_id)
    assert reaction.state == "while_pressed"
    assert reaction.attributes["options"] == ["none", "while_pressed", "while_active"]
    assert hass.states.get(ents["overload_protection"].entity_id).state == STATE_OFF
    overload = hass.states.get(ents["overload_threshold"].entity_id)
    assert float(overload.state) == 0
    assert overload.attributes["max"] == 2300


async def test_shutterbox_entities(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, _, dev = await setup_device(hass, aioclient_mock, "shutterbox")
    ents = _entities(hass, dev.id)
    for key in (
        "control_type",
        "swap_direction",
        "swap_inputs",
        "move_timeout",
        "limit_threshold",
        "buttons_led_color",
        "button_backlight_color",
        "max_move_time_up",
        "tilt_time_up",
        "shutter_calibrated",
    ):
        assert key in ents, key
    assert "actions" not in ents  # no actions engine on this firmware
    control = hass.states.get(ents["control_type"].entity_id)
    assert control.state == "tilt_shutter"
    # 16 and 17 are offered by the device but not documented: shown as numbers.
    assert {"16", "17", "segmented_shutter"} <= set(control.attributes["options"])
    assert float(hass.states.get(ents["move_timeout"].entity_id).state) == 120
    assert float(hass.states.get(ents["max_move_time_up"].entity_id).state) == 39.8


async def test_wlightbox_entities(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, _, dev = await setup_device(hass, aioclient_mock, "wlightboxs")
    ents = _entities(hass, dev.id)
    assert {"status_led", "button_mode", "led_output_mode", "pwm_frequency"} <= set(ents)
    assert "color_mode" not in ents  # disabled in fieldsPreferences
    pwm = hass.states.get(ents["pwm_frequency"].entity_id)
    assert pwm.state == "600"
    assert pwm.attributes["options"] == ["486", "600", "1200", "1250"]
    mode = hass.states.get(ents["button_mode"].entity_id)
    assert mode.state == "on_off_last_dimming"
    assert "11" in mode.attributes["options"]


async def test_setting_writes(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, device, dev = await setup_device(hass, aioclient_mock, "switchboxd")
    ents = _entities(hass, dev.id)

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": ents["button_backlight"].entity_id}, blocking=True
    )
    assert device.writes[-1] == ("settings", {"settings": {"buttonsBacklight": {"enabled": 1}}})
    assert hass.states.get(ents["button_backlight"].entity_id).state == STATE_ON

    # Relay settings round-trip the whole array, names and icons included.
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": ents["state_after_restart_1"].entity_id, "option": "off"},
        blocking=True,
    )
    relays = device.writes[-1][1]["settings"]["relays"]
    assert [r["stateAfterRestart"] for r in relays] == [2, 0]
    assert [r["name"] for r in relays] == ["Led", "Reflektory"]

    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": ents["overload_threshold"].entity_id, "value": 1500},
        blocking=True,
    )
    assert device.writes[-1][1] == {
        "settings": {"powerMeasuring": {"safetyValue": {"activePower": 1500}}}
    }
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": ents["overload_threshold"].entity_id, "value": 50},
            blocking=True,
        )


async def test_access_point_keeps_credentials(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
):
    _, device, dev = await setup_device(hass, aioclient_mock, "switchbox")
    ents = _entities(hass, dev.id)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": ents["access_point"].entity_id}, blocking=True
    )
    kind, body = device.writes[-1]
    assert kind == "device"
    assert body == {
        "network": {
            "apEnable": True,
            "apSSID": "SimonGOSwitch-aaaa00000002",
            "apPasswd": "secret-ap-pass",
        }
    }
    assert "ssid" not in body["network"]  # station Wi-Fi never touched


async def test_move_timeout_scaled(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, device, dev = await setup_device(hass, aioclient_mock, "shutterbox")
    ents = _entities(hass, dev.id)
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": ents["move_timeout"].entity_id, "value": 90},
        blocking=True,
    )
    assert device.writes[-1][1] == {"settings": {"shutter": {"moveTimeoutMs": 90000}}}
