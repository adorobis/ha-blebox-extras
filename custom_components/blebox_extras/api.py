"""Minimal client for the BleBox local HTTP API (settings, network, actions)."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT


class BleBoxApiError(Exception):
    """The device could not be reached or rejected the request."""


class BleBoxApi:
    """Talks to one BleBox device. Every request is plain JSON over HTTP."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int = 80,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        self._session = session
        self.host = host
        self.port = port
        self._auth = aiohttp.BasicAuth(username, password or "") if username else None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    async def _request(
        self, method: str, path: str, payload: dict[str, Any] | None = None, *, optional=False
    ) -> Any:
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.request(
                    method, self.base_url + path, json=payload, auth=self._auth
                )
                if optional and resp.status == 404:
                    return None
                if resp.status >= 400:
                    body = (await resp.text())[:200]
                    raise BleBoxApiError(f"{method} {path}: HTTP {resp.status} {body}".strip())
                text = await resp.text()
        except (TimeoutError, aiohttp.ClientError) as err:
            raise BleBoxApiError(f"{method} {path}: {err!r}") from err
        if not text.strip():
            return {} if not optional else None
        try:
            return json.loads(text)
        except ValueError as err:
            raise BleBoxApiError(f"{method} {path}: invalid JSON") from err

    # --- reads -----------------------------------------------------------------
    async def info(self) -> dict[str, Any]:
        data = await self._request("GET", "/info")
        return data.get("device", data)

    async def settings(self) -> dict[str, Any] | None:
        data = await self._request("GET", "/api/settings/state", optional=True)
        return None if data is None else data.get("settings", {})

    async def network(self) -> dict[str, Any] | None:
        return await self._request("GET", "/api/device/network", optional=True)

    async def uptime(self) -> int | None:
        data = await self._request("GET", "/api/device/uptime", optional=True)
        if not data:
            return None
        # The documentation says upTimeS, current firmware answers uptimeS.
        value = data.get("uptimeS", data.get("upTimeS"))
        return int(value) if value is not None else None

    async def extended_state(self) -> dict[str, Any] | None:
        return await self._request("GET", "/state/extended", optional=True)

    async def actions(self) -> dict[str, Any] | None:
        """Action slots. Devices without the actions engine answer 404 or nothing."""
        try:
            data = await self._request("GET", "/api/actions/state", optional=True)
        except BleBoxApiError:
            return None
        if not data or "actions" not in data:
            return None
        return data

    # --- writes ----------------------------------------------------------------
    async def set_settings(self, patch: dict[str, Any]) -> dict[str, Any] | None:
        """Partial settings patch. Returns the resulting settings, when the device sends them."""
        data = await self._request("POST", "/api/settings/set", {"settings": patch})
        if isinstance(data, dict) and isinstance(data.get("settings"), dict):
            return data["settings"]
        return None

    async def set_network(self, patch: dict[str, Any]) -> None:
        await self._request("POST", "/api/device/set", {"network": patch})

    async def set_action(self, action: dict[str, Any]) -> dict[str, Any] | None:
        """Write one action slot (the device takes one per request)."""
        data = await self._request("POST", "/api/actions/set", {"action": action})
        if isinstance(data, dict):
            return data.get("action", data) or None
        return None
