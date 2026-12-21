"""Config flow: pick a device of the core BleBox integration to extend."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
import voluptuous as vol

from .const import BLEBOX_DOMAIN, CONF_BLEBOX_ENTRY_ID, CONF_DEVICE_ID, DOMAIN


class BleBoxExtrasConfigFlow(ConfigFlow, domain=DOMAIN):
    """One entry per extended BleBox device."""

    VERSION = 1

    _blebox_entry: ConfigEntry | None = None

    def _candidates(self) -> list[ConfigEntry]:
        configured = {e.unique_id for e in self._async_current_entries(include_ignore=True)}
        return [
            entry
            for entry in self.hass.config_entries.async_entries(BLEBOX_DOMAIN)
            if entry.unique_id and entry.unique_id not in configured and not entry.disabled_by
        ]

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        candidates = self._candidates()
        if not candidates:
            return self.async_abort(reason="no_devices")
        if user_input is not None:
            entry = self.hass.config_entries.async_get_entry(user_input[CONF_BLEBOX_ENTRY_ID])
            if entry is None or entry.domain != BLEBOX_DOMAIN:
                return self.async_abort(reason="no_devices")
            return await self._async_create(entry)
        options = [
            SelectOptionDict(value=e.entry_id, label=f"{e.title} ({e.data.get('host', '?')})")
            for e in sorted(candidates, key=lambda e: e.title.casefold())
        ]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_BLEBOX_ENTRY_ID): SelectSelector(
                        SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
                    )
                }
            ),
        )

    async def async_step_integration_discovery(
        self, discovery_info: dict[str, Any]
    ) -> ConfigFlowResult:
        entry = self.hass.config_entries.async_get_entry(discovery_info[CONF_BLEBOX_ENTRY_ID])
        if entry is None or entry.domain != BLEBOX_DOMAIN or not entry.unique_id:
            return self.async_abort(reason="no_devices")
        await self.async_set_unique_id(entry.unique_id)
        self._abort_if_unique_id_configured()
        self._blebox_entry = entry
        self.context["title_placeholders"] = {"name": entry.title}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._blebox_entry is not None
        if user_input is not None:
            return await self._async_create(self._blebox_entry)
        self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={
                "name": self._blebox_entry.title,
                "host": str(self._blebox_entry.data.get("host", "?")),
            },
        )

    async def _async_create(self, entry: ConfigEntry) -> ConfigFlowResult:
        await self.async_set_unique_id(entry.unique_id, raise_on_progress=False)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=entry.title,
            data={CONF_BLEBOX_ENTRY_ID: entry.entry_id, CONF_DEVICE_ID: entry.unique_id},
        )
