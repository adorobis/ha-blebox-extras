"""Action slots: URL text entities and the get/set/delete services."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.blebox_extras.const import DOMAIN

from .conftest import setup_device

WEBHOOK = "http://192.168.1.10:8123/api/webhook/test-webhook-id"


async def test_url_text_edits_only_param(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, device, _ = await setup_device(hass, aioclient_mock, "switchboxd")
    entity_id = er.async_get(hass).async_get_entity_id(
        "text", DOMAIN, f"{device.device_id}_action_url_9"
    )
    state = hass.states.get(entity_id)
    assert state.state == WEBHOOK
    assert "Cover open long" in state.attributes["friendly_name"]

    await hass.services.async_call(
        "text",
        "set_value",
        {"entity_id": entity_id, "value": "http://192.168.1.11:8123/api/webhook/new"},
        blocking=True,
    )
    kind, body = device.writes[-1]
    assert kind == "action"
    assert body == {
        "action": {
            "id": 9,
            "name": "Cover open long",
            "input": 0,
            "triggerType": 4,
            "actionType": 50,
            "triggerParam": 0,
            "intervalS": 0,
            "throttleS": 0,
            "param": "http://192.168.1.11:8123/api/webhook/new",
        }
    }


async def test_get_actions(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    await setup_device(hass, aioclient_mock, "switchbox")
    dev_id = next(iter(hass.config_entries.async_entries(DOMAIN))).runtime_data.device_entry.id
    result = await hass.services.async_call(
        DOMAIN, "get_actions", {"device_id": dev_id}, blocking=True, return_response=True
    )
    assert result["inputs"] == 5
    assert result["slots_total"] == 30
    assert len(result["actions"]) == 6
    assert result["actions"][5] == {
        "slot": 5,
        "name": "In1Long-robocze off",
        "input": 0,
        "trigger": "long_click",
        "action": "http_get",
        "url": WEBHOOK,
    }
    assert result["actions"][0]["trigger"] == "falling_edge"
    assert result["actions"][0]["relay"] == 0


async def test_set_new_and_delete(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, device, _ = await setup_device(hass, aioclient_mock, "switchbox")
    dev_id = next(iter(hass.config_entries.async_entries(DOMAIN))).runtime_data.device_entry.id

    result = await hass.services.async_call(
        DOMAIN,
        "set_action",
        {
            "device_id": dev_id,
            "name": "In2 long",
            "input": 2,
            "trigger": "long_click",
            "action": "http_get",
            "url": "http://192.168.1.10:8123/api/webhook/x",
        },
        blocking=True,
        return_response=True,
    )
    # First free slot, with the field shape of the configured URL slot.
    assert device.writes[-1][1]["action"] == {
        "id": 6,
        "name": "In2 long",
        "input": 1,
        "triggerType": 2,
        "actionType": 50,
        "triggerParam": 0,
        "intervalS": 0,
        "throttleS": 0,
        "param": "http://192.168.1.10:8123/api/webhook/x",
    }
    assert result["action"]["slot"] == 6
    # The new slot gets a URL text entity.
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get_entity_id(
        "text", DOMAIN, f"{device.device_id}_action_url_6"
    )

    # A relay action copies the relay family's shape (relay/forTime/ns).
    await hass.services.async_call(
        DOMAIN,
        "set_action",
        {"device_id": dev_id, "input": 3, "trigger": "long_click", "action": "switch_off"},
        blocking=True,
    )
    written = device.writes[-1][1]["action"]
    assert written["id"] == 7
    assert {"relay", "forTime", "ns"} <= set(written)
    assert written["param"] == ""

    await hass.services.async_call(
        DOMAIN, "delete_action", {"device_id": dev_id, "slot": 6}, blocking=True
    )
    assert device.writes[-1][1] == {
        "action": {"id": 6, "name": "", "input": 0, "triggerType": 0, "actionType": 0, "param": ""}
    }


async def test_edit_keeps_other_fields(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    _, device, _ = await setup_device(hass, aioclient_mock, "switchboxd")
    dev_id = next(iter(hass.config_entries.async_entries(DOMAIN))).runtime_data.device_entry.id
    await hass.services.async_call(
        DOMAIN,
        "set_action",
        {"device_id": dev_id, "slot": 2, "action": "switch_off"},
        blocking=True,
    )
    written = device.writes[-1][1]["action"]
    assert written == {
        "id": 2,
        "name": "IN3 - OUT2 OFF",
        "input": 2,
        "triggerType": 1,
        "actionType": 2,
        "relay": 1,
        "forTime": 0,
        "triggerParam": 0,
        "intervalS": 0,
        "throttleS": 0,
        "ns": 0,
        "param": "",
    }


@pytest.mark.parametrize(
    ("data", "key"),
    [
        ({"trigger": "short_click"}, "trigger_and_action_required"),
        ({"trigger": "short_click", "action": "http_get"}, "url_required"),
        ({"trigger": "short_click", "action": "toggle", "input": 9}, "unknown_input"),
        # Power triggers on this switch allow only off/URL-type actions.
        ({"trigger": "power_above", "action": "switch_on"}, "action_not_supported"),
        ({"slot": 99, "action": "toggle"}, "unknown_slot"),
    ],
)
async def test_set_action_validation(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, data, key
):
    _, device, _ = await setup_device(hass, aioclient_mock, "switchbox")
    dev_id = next(iter(hass.config_entries.async_entries(DOMAIN))).runtime_data.device_entry.id
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, "set_action", {"device_id": dev_id, **data}, blocking=True
        )
    assert err.value.translation_key == key
    assert not [w for w in device.writes if w[0] == "action"]


async def test_no_actions_engine(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    await setup_device(hass, aioclient_mock, "shutterbox")
    dev_id = next(iter(hass.config_entries.async_entries(DOMAIN))).runtime_data.device_entry.id
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, "get_actions", {"device_id": dev_id}, blocking=True, return_response=True
        )
    assert err.value.translation_key == "no_actions"
