"""Guided setup: one required sensor, everything else is optional."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er, selector as sel
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AC_METERS, CONF_BATTERY, CONF_CLIMATES, CONF_CUSTOM, CONF_FIXED_PRICE, CONF_FROM, CONF_IMPORT, CONF_KITCHEN, CONF_MAX,
    CONF_NOTIFY, CONF_OVEN, CONF_PERSON, CONF_POWER, CONF_PRICE, CONF_TO, CONF_NEW, CONF_WATER, DOMAIN, MEASURED, NEW_ASK, NEW_AUTO, NEW_OFF,
)
from .hub import number
from .suggest import Item, suggest


def _entity(domain: str, device_class: str | list[str] | None = None, many: bool = False) -> sel.EntitySelector:
    f: dict[str, Any] = {"domain": domain}
    if device_class:
        f["device_class"] = device_class
    return sel.EntitySelector(sel.EntitySelectorConfig(filter=f, multiple=many))


def _n(low: int, high: int) -> sel.NumberSelector:
    return sel.NumberSelector(sel.NumberSelectorConfig(min=low, max=high, step=1, mode=sel.NumberSelectorMode.BOX))


def _items(hass: HomeAssistant) -> list[Item]:
    ents, devs, areas = er.async_get(hass), dr.async_get(hass), ar.async_get(hass)
    out = []
    for s in hass.states.async_all(("sensor", "binary_sensor", "climate")):
        e = ents.async_get(s.entity_id)
        d = devs.async_get(e.device_id) if e and e.device_id else None
        area = areas.async_get_area(a) if (a := (e and e.area_id) or (d and d.area_id)) else None
        out.append(Item(s.entity_id, s.name, s.attributes.get("device_class"), s.attributes.get("unit_of_measurement"),
                        e.platform if e else None, area.name if area else None, d.id if d else None, number(s)))
    return out


def steps(hass: HomeAssistant, now: dict) -> dict[str, vol.Schema]:
    """The screens, filled with the current values or with what was found."""
    phones = sorted(s for s in hass.services.async_services().get("notify", {}) if s not in ("notify", "send_message", "persistent_notification"))

    def opt(key: str) -> vol.Optional:
        return vol.Optional(key, description={"suggested_value": now.get(key)})

    return {
        "user": vol.Schema({
            vol.Required(CONF_POWER, description={"suggested_value": now.get(CONF_POWER)}): _entity("sensor", "power"),
            opt(CONF_BATTERY): _entity("sensor", "power"),
        }),
        "measured": vol.Schema({
            **{opt(c): _entity("sensor", "power", True) for c in MEASURED},
            opt(CONF_AC_METERS): _entity("sensor", "energy", True),
        }),
        "clues": vol.Schema({
            opt(CONF_KITCHEN): _entity("binary_sensor", ["motion", "occupancy", "presence"]),
            opt(CONF_CLIMATES): _entity("climate", many=True),
            # many flow meters and ovens carry no device class: let every sensor be chosen, then check it
            opt(CONF_WATER): _entity("sensor"),
            opt(CONF_OVEN): _entity("sensor"),
        }),
        "costs": vol.Schema({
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
            vol.Required(CONF_NEW, default=now.get(CONF_NEW, NEW_ASK)): sel.SelectSelector(sel.SelectSelectorConfig(options=[NEW_ASK, NEW_AUTO, NEW_OFF], translation_key="new_sensors")),
            opt(CONF_CUSTOM): sel.TextSelector(sel.TextSelectorConfig(multiple=True)),
        }),
        "check": vol.Schema({}),
    }


ORDER = ["user", "measured", "clues", "costs", "questions", "check"]
POWER_UNITS = {"W", "kW", "MW"}


class _Steps:
    """The same screens serve the first setup and later changes."""

    _now: dict
    _new: dict
    _left: list[str]

    def _name(self, entity: str) -> str:
        s = self.hass.states.get(entity)
        return s.name if s else entity

    def _errors(self, name: str, given: dict) -> dict[str, str]:
        """What would silently give wrong figures."""
        get, bad = self.hass.states.get, {}
        if name == "user":
            s = get(given[CONF_POWER])
            if s is None or number(s) is None:
                bad[CONF_POWER] = "no_value"
            elif s.attributes.get("unit_of_measurement") not in POWER_UNITS:
                bad[CONF_POWER] = "not_power"
            if given.get(CONF_BATTERY) == given[CONF_POWER]:
                bad[CONF_BATTERY] = "same_sensor"
        elif name == "measured":
            used = {self._new[CONF_POWER]: CONF_POWER, self._new.get(CONF_BATTERY): CONF_BATTERY}
            for c in MEASURED:
                for e in given.get(c) or []:
                    if e in used:
                        bad[c] = "same_sensor"
                    used[e] = c
            reg = er.async_get(self.hass)

            def devices(key: str) -> set:
                return {x.device_id for e in given.get(key) or [] if (x := reg.async_get(e)) and x.device_id}

            if devices("heating") & devices(CONF_AC_METERS):
                bad[CONF_AC_METERS] = "same_ac"
        elif name == "clues":
            for key in (CONF_WATER, CONF_OVEN):
                if given.get(key) and number(get(given[key])) is None:
                    bad[key] = "no_value"
        elif name == "costs":
            if given.get(CONF_PRICE) and number(get(given[CONF_PRICE])) is None:
                bad[CONF_PRICE] = "no_value"
        elif name == "questions" and int(given[CONF_FROM]) >= int(given[CONF_TO]):
            bad[CONF_TO] = "hours"
        return bad

    async def _texts(self, name: str) -> dict[str, str]:
        if name == "measured":
            left = [self._name(e) for e in self._left if e != self._new.get(CONF_POWER)]
            return {"left": ", ".join(left[:15]) + ("…" if len(left) > 15 else "") or "–"}
        if name != "check":
            return {}
        n, get = self._new, self.hass.states.get
        t = await async_get_translations(self.hass, self.hass.config.language, "exceptions", {DOMAIN})

        def text(key: str, **kw) -> str:
            return t.get(f"component.{DOMAIN}.exceptions.{key}.message", key).format(**kw)

        def total(keys) -> float:
            return sum(number(get(e)) or 0 for c in keys for e in n.get(c) or [])

        house, plugs = number(get(n[CONF_POWER])) or 0, [e for c in MEASURED for e in n.get(c) or []]
        lines = [text("sum_house", name=self._name(n[CONF_POWER]), watts=round(house)),
                 text("sum_measured", count=len(plugs), watts=round(total(MEASURED)))]
        if total(MEASURED) > house * 1.1 + 50:
            lines.append(text("warn_more"))
        off = [self._name(e) for e in plugs if number(get(e)) is None]
        if off:
            lines.append(text("warn_off", names=", ".join(off[:8])))
        for key, good, miss in ((CONF_KITCHEN, "has_kitchen", "no_kitchen"), (CONF_WATER, "has_water", "no_water"),
                                (CONF_OVEN, "has_oven", "no_oven"), (CONF_NOTIFY, "has_notify", "no_notify_yet")):
            lines.append(text(good if n.get(key) else miss))
        if not n.get(CONF_CLIMATES) and not n.get(CONF_AC_METERS) and not n.get("heating"):
            lines.append(text("no_climate"))
        meter = get(n[CONF_IMPORT]) if n.get(CONF_IMPORT) else None
        if meter and (dt_util.utcnow() - meter.last_changed).total_seconds() > 3600:
            lines.append(text("meter_slow", name=meter.name))
        lines.append(text("has_price" if n.get(CONF_PRICE) or n.get(CONF_FIXED_PRICE) is not None else "no_price"))
        return {"summary": "\n".join(f"- {x}" for x in lines)}

    async def _screen(self, name: str, given: dict | None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if given is not None:
            errors = self._errors(name, given)
            if errors:
                self._now = {**self._now, **given}
            else:
                for k in (CONF_FROM, CONF_TO, CONF_MAX):
                    if k in given:
                        given[k] = int(given[k])
                self._new.update({k: v for k, v in given.items() if v not in (None, [], "")})
                i = ORDER.index(name) + 1
                if i == len(ORDER):
                    return self._finish()
                name = ORDER[i]
        return self.async_show_form(
            step_id="init" if name == "user" and isinstance(self, OptionsFlow) else name, data_schema=steps(self.hass, self._now)[name],
            errors=errors, description_placeholders=await self._texts(name), last_step=name == ORDER[-1])

    async def async_step_measured(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("measured", user_input)

    async def async_step_clues(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("clues", user_input)

    async def async_step_costs(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("costs", user_input)

    async def async_step_questions(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("questions", user_input)

    async def async_step_check(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._screen("check", user_input)


class QuiConsommeFlow(_Steps, ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._now, self._new, self._left = {}, {}, []

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        if not self._now:
            self._now = suggest(_items(self.hass))
            self._left = self._now.pop("left", [])
            phones = [p for p in self.hass.services.async_services().get("notify", {}) if p.startswith("mobile_app_")]
            if len(phones) == 1:
                self._now[CONF_NOTIFY] = phones
            me = [p.entity_id for p in self.hass.states.async_all("person") if p.attributes.get("user_id") == self.context.get("user_id")]
            if me and self.context.get("user_id"):
                self._now[CONF_PERSON] = me[0]
        return await self._screen("user", user_input)

    def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(title="Qui Consomme", data={}, options=self._new)

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return QuiConsommeOptions(entry)


class QuiConsommeOptions(_Steps, OptionsFlow):
    def __init__(self, entry: ConfigEntry) -> None:
        self._now, self._new, self._left = dict(entry.options), {}, []

    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        if user_input is None:
            found = suggest(_items(self.hass))
            used = {e for c in MEASURED for e in self._now.get(c) or []}
            self._left = [e for c in [*MEASURED, "left"] for e in found.get(c, []) if e not in used]
        return await self._screen("user", user_input)

    def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(data=self._new)
