"""Only the most used entities are enabled when a device is added."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from .conftest import setup_device


async def _enabled(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, fixture: str):
    _, _, dev = await setup_device(hass, aioclient_mock, fixture)
    entries = er.async_entries_for_device(
        er.async_get(hass), dev.id, include_disabled_entities=True
    )
    ours = [e for e in entries if e.platform == "blebox_extras"]
    assert ours
    return {e.unique_id.split("_", 1)[1] for e in ours if not e.disabled_by}


async def test_switchboxd_defaults(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    assert await _enabled(hass, aioclient_mock, "switchboxd") == {
        "state_after_restart_0",
        "state_after_restart_1",
        "buttons_led_reaction",
        "button_backlight",
        "actions",
    }


async def test_shutterbox_defaults(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    assert await _enabled(hass, aioclient_mock, "shutterbox") == {
        "buttons_led_reaction",
        "buttons_led_color",
        "button_backlight",
        "button_backlight_color",
    }


async def test_wlightbox_defaults(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    assert await _enabled(hass, aioclient_mock, "wlightboxs") == {"status_led"}


async def test_retired_url_texts_removed(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    entry, device, _ = await setup_device(hass, aioclient_mock, "switchboxd")
    reg = er.async_get(hass)
    old = reg.async_get_or_create(
        "text", "blebox_extras", f"{device.device_id}_action_url_9", config_entry=entry
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert reg.async_get(old.entity_id) is None
