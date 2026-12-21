"""Config flow, discovery of core BleBox entries, diagnostics redaction."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.blebox_extras import async_discover_blebox_entries
from custom_components.blebox_extras.const import (
    BLEBOX_DOMAIN,
    CONF_BLEBOX_ENTRY_ID,
    CONF_DEVICE_ID,
    DOMAIN,
)
from custom_components.blebox_extras.diagnostics import async_get_config_entry_diagnostics

from .conftest import setup_device


async def test_user_flow(hass: HomeAssistant):
    core = MockConfigEntry(
        domain=BLEBOX_DOMAIN, title="Hall", unique_id="abc123", data={"host": "1.2.3.4", "port": 80}
    )
    core.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_BLEBOX_ENTRY_ID: core.entry_id}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_BLEBOX_ENTRY_ID: core.entry_id, CONF_DEVICE_ID: "abc123"}
    assert result["result"].unique_id == "abc123"

    # Nothing left to extend.
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices"


async def test_discovery_offers_unextended(hass: HomeAssistant):
    for uid in ("one", "two"):
        MockConfigEntry(
            domain=BLEBOX_DOMAIN, title=uid, unique_id=uid, data={"host": uid, "port": 80}
        ).add_to_hass(hass)
    MockConfigEntry(domain=DOMAIN, unique_id="one", data={}).add_to_hass(hass)
    async_discover_blebox_entries(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [f["context"]["unique_id"] for f in flows] == ["two"]
    result = await hass.config_entries.flow.async_configure(flows[0]["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_diagnostics_redacts(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    entry, _, _ = await setup_device(hass, aioclient_mock, "switchboxd")
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diag)
    assert "secret-ap-pass" not in text
    assert "test-webhook-id" not in text
    assert "test-wifi" not in text
    assert diag["settings"]["relays"][1]["name"] == "Reflektory"


async def test_missing_core_entry(hass: HomeAssistant):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="x", data={CONF_BLEBOX_ENTRY_ID: "gone", CONF_DEVICE_ID: "x"}
    )
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
