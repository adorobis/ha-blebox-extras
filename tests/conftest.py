"""Fixtures: a fake BleBox device served through aioclient_mock."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.blebox_extras.const import (
    BLEBOX_DOMAIN,
    CONF_BLEBOX_ENTRY_ID,
    CONF_DEVICE_ID,
    DOMAIN,
)

FIXTURES = Path(__file__).parent / "fixtures"
HOST = "192.168.1.50"
BASE = f"http://{HOST}:80"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


def load_fixture(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class FakeDevice:
    """Serves the fixture endpoints and records writes."""

    def __init__(self, fixture: dict[str, Any]) -> None:
        self.data = copy.deepcopy(fixture)
        self.writes: list[tuple[str, Any]] = []

    @property
    def device_id(self) -> str:
        return self.data["info"]["device"]["id"]

    def register(self, aioclient_mock: AiohttpClientMocker) -> None:
        aioclient_mock.clear_requests()
        for path, key in (
            ("/info", "info"),
            ("/api/settings/state", "settings"),
            ("/api/device/network", "network"),
            ("/api/device/uptime", "uptime"),
            ("/state/extended", "extended"),
            ("/api/actions/state", "actions"),
        ):
            aioclient_mock.get(BASE + path, side_effect=self._getter(key))
        aioclient_mock.post(BASE + "/api/settings/set", side_effect=self._settings_set)
        aioclient_mock.post(BASE + "/api/actions/set", side_effect=self._actions_set)
        aioclient_mock.post(BASE + "/api/device/set", side_effect=self._device_set)

    def _getter(self, key: str):
        async def _get(method, url, data):
            if self.data.get(key) is None:
                return AiohttpClientMockResponse(method, url, status=404)
            return AiohttpClientMockResponse(method, url, json=self.data[key])

        return _get

    async def _settings_set(self, method, url, data):
        self.writes.append(("settings", data))
        _merge(self.data["settings"]["settings"], data["settings"])
        return AiohttpClientMockResponse(method, url, json=self.data["settings"])

    async def _actions_set(self, method, url, data):
        self.writes.append(("action", data))
        action = data["action"]
        slots = self.data["actions"]["actions"]
        for i, slot in enumerate(slots):
            if slot["id"] == action["id"]:
                slots[i] = {**action, "lastCall": {"timeElapsedS": -1}}
        return AiohttpClientMockResponse(method, url, json={"action": action})

    async def _device_set(self, method, url, data):
        self.writes.append(("device", data))
        self.data["network"].update(data["network"])
        return AiohttpClientMockResponse(method, url, json={"network": self.data["network"]})


def _merge(target: dict, patch: dict) -> None:
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _merge(target[key], value)
        else:
            target[key] = value


async def setup_device(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, fixture: str
) -> tuple[MockConfigEntry, FakeDevice, dr.DeviceEntry]:
    """Core BleBox entry + device (mocked as loaded) and our entry, set up."""
    device = FakeDevice(load_fixture(fixture))
    device.register(aioclient_mock)

    core = MockConfigEntry(
        domain=BLEBOX_DOMAIN,
        title=device.data["info"]["device"]["deviceName"],
        unique_id=device.device_id,
        data={"host": HOST, "port": 80},
    )
    core.add_to_hass(hass)
    core.mock_state(hass, ConfigEntryState.LOADED)
    dev = dr.async_get(hass).async_get_or_create(
        config_entry_id=core.entry_id,
        identifiers={(BLEBOX_DOMAIN, device.device_id)},
        name=core.title,
    )

    entry = MockConfigEntry(
        domain=DOMAIN,
        title=core.title,
        unique_id=device.device_id,
        data={CONF_BLEBOX_ENTRY_ID: core.entry_id, CONF_DEVICE_ID: device.device_id},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, device, dev
