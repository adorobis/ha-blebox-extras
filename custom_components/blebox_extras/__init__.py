"""BleBox Extras: settings, diagnostics and actions for devices of the core BleBox integration.

Each config entry extends one device that the core `blebox` integration already set
up. Connection details are taken from that entry, and the entities created here are
attached to the core device, so control stays with the core integration.
"""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY, ConfigEntryState
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_USERNAME,
    EVENT_HOMEASSISTANT_STARTED,
    Platform,
)
from homeassistant.core import CoreState, Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    discovery_flow,
    entity_registry as er,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import BleBoxApi
from .const import BLEBOX_DOMAIN, CONF_BLEBOX_ENTRY_ID, CONF_DEVICE_ID, DOMAIN
from .coordinator import BleBoxExtrasConfigEntry, BleBoxExtrasCoordinator
from .services import async_setup_services

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TEXT,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async_setup_services(hass)

    @callback
    def _discover(_: Event | None = None) -> None:
        async_discover_blebox_entries(hass)

    if hass.state is CoreState.running:
        _discover()
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _discover)
    return True


@callback
def async_discover_blebox_entries(hass: HomeAssistant) -> None:
    """Offer every core BleBox device that is not extended yet."""
    for entry in hass.config_entries.async_entries(BLEBOX_DOMAIN):
        if entry.disabled_by or entry.unique_id is None:
            continue
        if hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, entry.unique_id):
            continue
        discovery_flow.async_create_flow(
            hass,
            DOMAIN,
            context={"source": SOURCE_INTEGRATION_DISCOVERY},
            data={CONF_BLEBOX_ENTRY_ID: entry.entry_id},
        )


async def async_setup_entry(hass: HomeAssistant, entry: BleBoxExtrasConfigEntry) -> None:
    blebox_entry = hass.config_entries.async_get_entry(entry.data[CONF_BLEBOX_ENTRY_ID])
    if blebox_entry is None or blebox_entry.domain != BLEBOX_DOMAIN:
        raise ConfigEntryError(translation_domain=DOMAIN, translation_key="blebox_entry_missing")
    if blebox_entry.state is not ConfigEntryState.LOADED:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="blebox_entry_not_loaded"
        )

    api = BleBoxApi(
        async_get_clientsession(hass),
        blebox_entry.data[CONF_HOST],
        blebox_entry.data.get(CONF_PORT, 80),
        blebox_entry.data.get(CONF_USERNAME),
        blebox_entry.data.get(CONF_PASSWORD),
    )
    device_id = entry.data[CONF_DEVICE_ID]
    coordinator = BleBoxExtrasCoordinator(hass, entry, api, device_id)
    await coordinator.async_config_entry_first_refresh()

    reported = str(coordinator.data.info.get("id", ""))
    if reported and reported != device_id:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="device_mismatch",
            translation_placeholders={"host": api.host, "found": reported},
        )

    device = dr.async_get(hass).async_get_device_by_identifier(
        (BLEBOX_DOMAIN, device_id), blebox_entry.entry_id
    )
    if device is None:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="blebox_device_missing"
        )
    coordinator.device_entry = device

    entry.runtime_data = coordinator
    _remove_retired_entities(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # The core entry may move to another IP: follow it.
    async def _core_entry_updated(hass: HomeAssistant, _core: object) -> None:
        hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(blebox_entry.add_update_listener(_core_entry_updated))


def _remove_retired_entities(hass: HomeAssistant, entry: BleBoxExtrasConfigEntry) -> None:
    """Drop the URL text entities of 0.1.0 (removed in 0.2.0)."""
    reg = er.async_get(hass)
    for ent in er.async_entries_for_config_entry(reg, entry.entry_id):
        if ent.domain == "text" and "_action_url_" in ent.unique_id:
            reg.async_remove(ent.entity_id)


async def async_unload_entry(hass: HomeAssistant, entry: BleBoxExtrasConfigEntry) -> None:
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
