"""Notices the appliances set up after Qui Consomme, and offers to follow them.

Only what appears later counts: the sensors already there at installation are never brought up.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING

from homeassistant.components import persistent_notification
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import Event, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from .const import CONF_AC_METERS, CONF_BATTERY, CONF_FROM, CONF_NEW, CONF_NOTIFY, CONF_POWER, CONF_TO, DOMAIN, MEASURED, NEW_ASK, NEW_AUTO, NEW_OFF
from .suggest import Item, sort_new

if TYPE_CHECKING:
    from .hub import Hub

_LOGGER = logging.getLogger(__name__)
ACTION = "QCN"
SETTLE = 120            # s: an integration creates its entities one after the other
PATIENCE = 86400        # s: a sensor that stays without a value for a day is forgotten
AT_START = 180          # s: what was installed with a restart is looked for after this delay
UNITS = ("W", "kW", "MW")


class Newcomers:
    """`known` have been seen, `fresh` wait for a value, `pending` wait for the user."""

    def __init__(self, hub: Hub) -> None:
        self.hub, self.hass = hub, hub.hass
        self.known: set[str] | None = None
        self.fresh: dict[str, float] = {}
        self.pending: dict[str, dict] = {}
        self.told: set[str] = set()

    def load(self, data: dict | None) -> None:
        if data:
            self.known, self.pending, self.told = set(data["known"]), dict(data["pending"]), set(data["told"])

    def state(self) -> dict | None:
        return None if self.known is None else {"known": sorted(self.known), "pending": self.pending, "told": sorted(self.told)}

    @callback
    def start(self) -> list:
        """Returns what undoes it."""
        if self.known is None:
            # first run: whatever exists, or shows up while Home Assistant starts, is not new
            async def baseline(_now) -> None:
                self.known = self._meters()
                await self.hub._save()

            first = async_call_later(self.hass, AT_START, baseline)
        else:
            first = async_call_later(self.hass, AT_START, self._compare)
        return [
            first,
            self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._created),
            async_track_time_interval(self.hass, self.async_check, timedelta(seconds=60)),
        ]

    # -- finding ------------------------------------------------------------
    def _is_power(self, e: er.RegistryEntry) -> bool:
        if e.domain != "sensor" or e.platform == DOMAIN or e.disabled_by or e.hidden_by:
            return False
        kind = e.device_class or e.original_device_class
        if kind is None and (s := self.hass.states.get(e.entity_id)):
            kind = s.attributes.get("device_class")
        return kind == "power"

    def _meters(self) -> set[str]:
        return {e.entity_id for e in er.async_get(self.hass).entities.values() if self._is_power(e)}

    @callback
    def _compare(self, _now: datetime | None = None) -> None:
        for e in self._meters() - (self.known or set()) - set(self.pending):
            self.fresh.setdefault(e, dt_util.utcnow().timestamp())

    @callback
    def _created(self, event: Event) -> None:
        if self.known is not None and event.data["action"] == "create" and event.data["entity_id"].startswith("sensor."):
            self.fresh.setdefault(event.data["entity_id"], dt_util.utcnow().timestamp())
        elif event.data["action"] == "remove" and self.pending.pop(event.data["entity_id"], None):
            self._show()

    def _item(self, e: er.RegistryEntry) -> Item | None:
        from .hub import number

        s = self.hass.states.get(e.entity_id)
        if s is None or number(s) is None or s.attributes.get("unit_of_measurement") not in UNITS:
            return None
        d = dr.async_get(self.hass).async_get(e.device_id) if e.device_id else None
        area = ar.async_get(self.hass).async_get_area(a) if (a := e.area_id or (d and d.area_id)) else None
        members = s.attributes.get("entities") or s.attributes.get("entity_id")
        return Item(e.entity_id, s.name, "power", s.attributes.get("unit_of_measurement"), e.platform, area.name if area else None,
                    e.device_id, number(s), s.attributes.get("source_entity"), bool(members or s.attributes.get("is_group")))

    def _counted(self, item: Item) -> bool:
        """Already in the analysis under another name: following it too would count it twice."""
        reg, conf = er.async_get(self.hass), self.hub.conf
        followed = [e for c in MEASURED for e in conf.get(c) or []] + [*(conf.get(CONF_AC_METERS) or []), conf.get(CONF_POWER), conf.get(CONF_BATTERY)]
        for f in filter(None, followed):
            s, r = self.hass.states.get(f), reg.async_get(f)
            if f == item.entity_id or (item.platform == "powercalc" and item.device and r and r.device_id == item.device):
                return True
            a = s.attributes if s else {}
            if item.entity_id in (*(a.get("entities") or ()), *(a.get("entity_id") or ())):
                return True
            # Powercalc's own totals ("All light power") do not list their members
            if a.get("is_group") and item.source and r and r.platform == item.platform == "powercalc" \
                    and f.startswith(f"sensor.all_{item.source.split('.', 1)[0]}"):
                return True
        return False

    async def async_check(self, _now: datetime | None = None) -> None:
        """Sort the sensors that have had time to settle."""
        if self.known is None:
            return
        if not self.fresh:
            await self.async_announce_later()
            return
        now, reg, mode, ready = dt_util.utcnow().timestamp(), er.async_get(self.hass), self.hub.conf.get(CONF_NEW, NEW_ASK), []
        for e, since in list(self.fresh.items()):
            if now - since < SETTLE:
                continue
            entry = reg.async_get(e)
            item = self._item(entry) if entry and self._is_power(entry) else None
            late = now - since > PATIENCE
            s = self.hass.states.get(e)
            if item is None and not late and entry and (s is None or s.state in (STATE_UNAVAILABLE, "unknown")):
                continue                             # give it time to speak
            del self.fresh[e]
            if entry and self._is_power(entry):
                self.known.add(e)
            if item is not None and mode != NEW_OFF and not self._counted(item):
                ready.append(item)
        if not ready:
            return
        found, added = sort_new(ready), []
        for e, (cat, sure) in found.items():
            if mode == NEW_AUTO and cat and sure:
                added.append((e, cat))
            else:
                self.pending[e] = {"use": cat, "since": round(now)}
        if added:
            self._write({e: cat for e, cat in added})
            await self._tell("added", added)
        await self.hub._save()
        self._show()
        self.hub.refresh()
        await self.async_announce()

    async def async_find(self) -> int:
        """Asked by the user: bring up every meter that is not followed, even an old one."""
        reg = er.async_get(self.hass)
        self.known = (self.known or set()) | self._meters()
        items = [i for e in self._meters() if (i := self._item(reg.async_get(e))) and not self._counted(i)]
        now = round(dt_util.utcnow().timestamp())
        for e, (cat, _) in sort_new(items).items():
            self.pending.setdefault(e, {"use": cat, "since": now})
            self.told.add(e)
        await self.hub._save()
        self._show()
        self.hub.refresh()
        return len(self.pending)

    # -- deciding -----------------------------------------------------------
    def _write(self, uses: dict[str, str | None]) -> None:
        """Change the settings while the analysis runs: nothing restarts, no draw is lost."""
        options = {**self.hub.entry.options}
        for cat in MEASURED:
            kept = [e for e in options.get(cat) or [] if e not in uses] + [e for e, c in uses.items() if c == cat]
            if kept:
                options[cat] = kept
            else:
                options.pop(cat, None)
        self.hub.live_change = True
        if not self.hass.config_entries.async_update_entry(self.hub.entry, options=options):
            self.hub.live_change = False              # nothing changed: nobody will be told
        self.hub.conf = {**self.hub.entry.data, **options}

    async def async_add(self, entity: str, use: str | None = None) -> None:
        use = use or (self.pending.get(entity) or {}).get("use")
        if use not in MEASURED or self.hass.states.get(entity) is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="bad_new")
        self._write({entity: use})
        await self._done([entity])

    async def async_ignore(self, entity: str) -> None:
        await self._done([entity])

    async def _done(self, entities: list[str]) -> None:
        for e in entities:
            self.pending.pop(e, None)
            self.told.discard(e)
            if self.known is not None:
                self.known.add(e)
        await self.hub._save()
        self._show()
        self.hub.refresh()

    async def async_pressed(self, action: str) -> bool:
        """An answer given from the notification: QCN|entity|use, or QCN|*|add for all."""
        parts = action.split("|", 2)
        if len(parts) != 3 or parts[0] != ACTION:
            return False
        _, entity, what = parts
        if entity == "*":
            sure = {e: p["use"] for e, p in self.pending.items() if p["use"]}
            if what == "add" and sure:
                self._write(sure)
            await self._done(list(sure) if what == "add" else list(self.pending))
        elif what == "ignore":
            await self.async_ignore(entity)
        elif what == "undo":
            self._write({entity: None})
            await self._done([entity])
        elif what in MEASURED:
            await self.async_add(entity, what)
        return True

    # -- telling ------------------------------------------------------------
    def name(self, entity: str) -> str:
        s = self.hass.states.get(entity)
        return s.name if s else entity

    async def _texts(self):
        t = await async_get_translations(self.hass, self.hass.config.language, "exceptions", {DOMAIN})
        return lambda key, **kw: t.get(f"component.{DOMAIN}.exceptions.{key}.message", key).format(**kw)

    @callback
    def _show(self) -> None:
        if not self.pending:
            persistent_notification.async_dismiss(self.hass, f"{DOMAIN}_new")

    async def async_announce(self) -> None:
        """One message for all, and only at the hours chosen for the questions."""
        new = [e for e in self.pending if e not in self.told]
        if new:
            await self._tell("ask", [(e, self.pending[e]["use"]) for e in new])

    async def async_announce_later(self) -> None:
        """What was found during the night is told in the morning."""
        if self.pending.keys() - self.told and self.hub.conf.get(CONF_FROM, 7) <= dt_util.now().hour < self.hub.conf.get(CONF_TO, 23):
            await self.async_announce()

    async def _tell(self, kind: str, items: list[tuple[str, str | None]]) -> None:
        text, names, conf = await self._texts(), self.hub.names, self.hub.conf
        lines = "\n".join(f"- {self.name(e)}" + (f" → {names[c]}" if c else "") for e, c in items[:20])
        if kind == "ask":
            persistent_notification.async_create(self.hass, f"{lines}\n\n{text('new_where')}", text("new_title", count=len(items)), f"{DOMAIN}_new")
        else:
            persistent_notification.async_create(self.hass, lines, text("new_added"), f"{DOMAIN}_added")
        hour = dt_util.now().hour
        if not conf.get(CONF_FROM, 7) <= hour < conf.get(CONF_TO, 23):
            return                                    # `told` stays empty: asked again in the morning
        self.told.update(e for e, _ in items if kind == "ask")
        if len(items) == 1:
            e, cat = items[0]
            if kind == "added":
                actions = [{"action": f"{ACTION}|{e}|undo", "title": text("new_undo"), "destructive": True}]
            else:
                rest = [c for c in MEASURED if c != cat][: 7 if cat else 8]
                actions = [
                    *([{"action": f"{ACTION}|{e}|{cat}", "title": text("new_add", use=names[cat])}] if cat else []),
                    {"action": f"{ACTION}|{e}|ignore", "title": text("new_ignore")},
                    *({"action": f"{ACTION}|{e}|{c}", "title": names[c]} for c in rest),
                ]
        elif kind == "added":
            actions = []
        else:
            actions = [*([{"action": f"{ACTION}|*|add", "title": text("new_all")}] if any(c for _, c in items) else []),
                       {"action": f"{ACTION}|*|ignore", "title": text("new_none")}]
        for service in conf.get(CONF_NOTIFY) or []:
            try:
                await self.hass.services.async_call("notify", service.removeprefix("notify."), {
                    "title": text("new_title", count=len(items)) if kind == "ask" else text("new_added"), "message": lines,
                    "data": {"actions": actions, "tag": f"{DOMAIN}_{kind}", "group": DOMAIN},
                })
            except HomeAssistantError as err:
                _LOGGER.warning("New appliances could not be sent through notify.%s: %s", service, err)
