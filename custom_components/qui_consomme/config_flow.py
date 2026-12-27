"""Guided setup: one required sensor, everything else is optional."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector as sel

from .const import (
    CONF_AC_METERS, CONF_BATTERY, CONF_CLIMATES, CONF_CUSTOM, CONF_FIXED_PRICE, CONF_FROM, CONF_IMPORT, CONF_KITCHEN, CONF_MAX,
    CONF_NOTIFY, CONF_OVEN, CONF_PERSON, CONF_POWER, CONF_PRICE, CONF_TO, CONF_WATER, DOMAIN, MEASURED,
)


def _entity(domain: str, device_class: str | list[str] | None = None, many: bool = False) -> sel.EntitySelector:
    f: dict[str, Any] = {"domain": domain}
    if device_class:
        f["device_class"] = device_class
    return sel.EntitySelector(sel.EntitySelectorConfig(filter=f, multiple=many))


def _n(low: int, high: int) -> sel.NumberSelector:
    return sel.NumberSelector(sel.NumberSelectorConfig(min=low, max=high, step=1, mode=sel.NumberSelectorMode.BOX))


def steps(hass: HomeAssistant, now: dict) -> dict[str, vol.Schema]:
    """The four screens, filled with the current values."""
    phones = sorted(s for s in hass.services.async_services().get("notify", {}) if s not in ("notify", "send_message", "persistent_notification"))

    def opt(key: str) -> vol.Optional:
        return vol.Optional(key, description={"suggested_value": now.get(key)})

    return {
        "user": vol.Schema({
            vol.Required(CONF_POWER, default=now.get(CONF_POWER, vol.UNDEFINED)): _entity("sensor", "power"),
            opt(CONF_BATTERY): _entity("sensor", "power"),
        }),
        "measured": vol.Schema({
            **{opt(c): _entity("sensor", "power", True) for c in MEASURED},
            opt(CONF_AC_METERS): _entity("sensor", "energy", True),
        }),
        "clues": vol.Schema({
            opt(CONF_KITCHEN): _entity("binary_sensor", ["motion", "occupancy", "presence"]),
            opt(CONF_CLIMATES): _entity("climate", many=True),
            opt(CONF_WATER): _entity("sensor", "volume_flow_rate"),
            opt(CONF_OVEN): _entity("sensor", "temperature"),
            opt(CONF_PRICE): _entity("sensor"),
            opt(CONF_FIXED_PRICE): sel.NumberSelector(sel.NumberSelectorConfig(min=0, max=5, step="any", mode=sel.NumberSelectorMode.BOX)),
            opt(CONF_IMPORT): _entity("sensor", "energy"),
        }),
        "questions": vol.Schema({
            opt(CONF_NOTIFY): sel.SelectSelector(sel.SelectSelectorConfig(options=phones, multiple=True, custom_value=True)),
            opt(CONF_PERSON): _entity("person"),
            vol.Required(CONF_FROM, default=now.get(CONF_FROM, 7)): _n(0, 23),
            vol.Required(CONF_TO, default=now.get(CONF_TO, 23)): _n(1, 24),
            vol.Required(CONF_MAX, default=now.get(CONF_MAX, 5)): _n(0, 20),
            opt(CONF_CUSTOM): sel.TextSelector(sel.TextSelectorConfig(multiple=True)),
        }),
    }


ORDER = ["user", "measured", "clues", "questions"]


class _Steps:
    """The same screens serve the first setup and later changes."""

    _now: dict
    _new: dict

    async def _screen(self, name: str, given: dict | None) -> ConfigFlowResult:
        if given is not None:
            for k in (CONF_FROM, CONF_TO, CONF_MAX):
                if k in given:
                    given[k] = int(given[k])
            self._new.update({k: v for k, v in given.items() if v not in (None, [], "")})
            i = ORDER.index(name) + 1
            if i == len(ORDER):
                return self._finish()
            name = ORDER[i]
        return self.async_show_form(step_id="init" if name == "user" and isinstance(self, OptionsFlow) else name,
                                    data_schema=steps(self.hass, self._now)[name], last_step=name == ORDER[-1])

    async def async_step_measured(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("measured", user_input)

    async def async_step_clues(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("clues", user_input)

    async def async_step_questions(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("questions", user_input)


class QuiConsommeFlow(_Steps, ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._now, self._new = {}, {}

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("user", user_input)

    def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(title="Qui Consomme", data={}, options=self._new)

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return QuiConsommeOptions(entry)


class QuiConsommeOptions(_Steps, OptionsFlow):
    def __init__(self, entry: ConfigEntry) -> None:
        self._now, self._new = dict(entry.options), {}

    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("user", user_input)

    def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(data=self._new)
