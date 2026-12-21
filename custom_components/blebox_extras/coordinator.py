"""Per-device polling of settings, network, uptime, extended state and actions."""

from __future__ import annotations

import asyncio
import copy
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import BleBoxApi, BleBoxApiError
from .const import ACTION_READONLY_FIELDS, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type BleBoxExtrasConfigEntry = ConfigEntry[BleBoxExtrasCoordinator]

# A restart is only reported when the computed boot time moves by more than this,
# so polling jitter does not rewrite the timestamp sensor every minute.
BOOT_TIME_TOLERANCE = timedelta(seconds=90)


@dataclass
class DeviceData:
    """Everything read from one device in one poll."""

    info: dict[str, Any]
    settings: dict[str, Any] | None = None
    network: dict[str, Any] | None = None
    uptime: int | None = None
    extended: dict[str, Any] | None = None
    actions: dict[str, Any] | None = None
    boot_time: datetime | None = None
    errors: dict[str, str] = field(default_factory=dict)

    @property
    def device_type(self) -> str:
        return str(self.info.get("type", ""))

    @property
    def action_slots(self) -> list[dict[str, Any]]:
        return list((self.actions or {}).get("actions", []))


class BleBoxExtrasCoordinator(DataUpdateCoordinator[DeviceData]):
    """Polls one BleBox device for everything the core integration does not."""

    config_entry: BleBoxExtrasConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: BleBoxExtrasConfigEntry,
        api: BleBoxApi,
        device_id: str,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {api.host}",
            update_interval=SCAN_INTERVAL,
        )
        self.api = api
        self.device_id = device_id
        self._write_lock = asyncio.Lock()
        # The core BleBox device the entities attach to (set during setup).
        self.device_entry: dr.DeviceEntry | None = None

    async def _async_update_data(self) -> DeviceData:
        try:
            info = await self.api.info()
        except BleBoxApiError as err:
            raise UpdateFailed(str(err)) from err
        data = DeviceData(info=info)
        # The optional parts are read independently: one failing endpoint must not
        # make every other entity unavailable.
        for name, call in (
            ("settings", self.api.settings),
            ("network", self.api.network),
            ("uptime", self.api.uptime),
            ("extended", self.api.extended_state),
            ("actions", self.api.actions),
        ):
            try:
                setattr(data, name, await call())
            except BleBoxApiError as err:
                data.errors[name] = str(err)
                old = self.data
                if old is not None:  # keep the last known value
                    setattr(data, name, getattr(old, name))
        data.boot_time = self._boot_time(data.uptime)
        return data

    def _boot_time(self, uptime: int | None) -> datetime | None:
        if uptime is None:
            return self.data.boot_time if self.data else None
        boot = (dt_util.utcnow() - timedelta(seconds=uptime)).replace(microsecond=0)
        previous = self.data.boot_time if self.data else None
        if previous is not None and abs(boot - previous) < BOOT_TIME_TOLERANCE:
            return previous
        return boot

    # --- writes ------------------------------------------------------------------
    async def async_patch_settings(self, patch: dict[str, Any]) -> None:
        """Send a partial settings patch and take over the device's answer."""
        async with self._write_lock:
            try:
                result = await self.api.set_settings(patch)
            except BleBoxApiError as err:
                raise HomeAssistantError(f"BleBox {self.api.host}: {err}") from err
        if result is not None and self.data is not None:
            self.data.settings = result
            self.async_set_updated_data(self.data)
        else:
            await self.async_refresh()

    async def async_set_relay_setting(self, relay: int, key: str, value: Any) -> None:
        """Relay settings live in an array: round-trip the whole array."""
        relays = copy.deepcopy((self.data.settings or {}).get("relays") or [])
        if relay >= len(relays):
            raise HomeAssistantError(f"Relay {relay} not reported by the device")
        relays[relay][key] = value
        await self.async_patch_settings({"relays": relays})

    async def async_set_access_point(self, enabled: bool) -> None:
        """Toggle the device's own Wi-Fi access point.

        SSID and password are sent back as read, so switching the AP on again later
        does not find them blank. Station (client) Wi-Fi keys are never sent.
        """
        net = self.data.network or {}
        patch: dict[str, Any] = {"apEnable": enabled}
        for key in ("apSSID", "apPasswd"):
            if key in net:
                patch[key] = net[key]
        async with self._write_lock:
            try:
                await self.api.set_network(patch)
            except BleBoxApiError as err:
                raise HomeAssistantError(f"BleBox {self.api.host}: {err}") from err
        await self.async_refresh()

    async def async_write_action(self, action: dict[str, Any]) -> None:
        """Write one action slot, without the server-managed fields."""
        clean = {k: v for k, v in action.items() if k not in ACTION_READONLY_FIELDS}
        async with self._write_lock:
            try:
                await self.api.set_action(clean)
            except BleBoxApiError as err:
                raise HomeAssistantError(f"BleBox {self.api.host}: {err}") from err
        await self.async_refresh()
