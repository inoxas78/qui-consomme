"""Links the engine with Home Assistant: reading, asking, correcting."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.history import get_significant_states
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EVENT_HOMEASSISTANT_STOP, STATE_HOME, STATE_UNAVAILABLE, STATE_UNKNOWN, UnitOfEnergy, UnitOfPower, UnitOfTemperature, UnitOfVolumeFlowRate,
)
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import EnergyConverter, PowerConverter, TemperatureConverter, VolumeFlowRateConverter

from .const import (
    APPLIANCES, CATEGORIES, CONF_AC_METERS, CONF_BATTERY, CONF_CLIMATES, CONF_CUSTOM, CONF_FIXED_PRICE, CONF_FROM, CONF_IMPORT,
    CONF_KITCHEN, CONF_MAX, CONF_NOTIFY, CONF_OVEN, CONF_PERSON, CONF_POWER, CONF_PRICE, CONF_TO, CONF_WATER, DOMAIN, MEASURED,
    NOT_KNOWN, STEP, UNKNOWN,
)
from .engine import Engine
from .newcomers import Newcomers

_LOGGER = logging.getLogger(__name__)
ACTION = "mobile_app_notification_action"
SAVE_EVERY = timedelta(minutes=5)
MIN_BETWEEN_QUESTIONS = 1200
REVIEW = 1                          # raise it to read the past again after an update
INSIDE = (                          # the only units used past this file
    (PowerConverter, UnitOfPower.WATT), (EnergyConverter, UnitOfEnergy.KILO_WATT_HOUR),
    (VolumeFlowRateConverter, UnitOfVolumeFlowRate.LITERS_PER_MINUTE), (TemperatureConverter, UnitOfTemperature.CELSIUS),
)
REVIEW_DELAY = 180                  # s: leave Home Assistant time to start


def number(state: State | None) -> float | None:
    """State as a number, in W, kWh, L/min, °C or currency per kWh."""
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
        return None
    try:
        x = float(state.state)
    except ValueError:
        return None
    if x != x:
        return None
    unit = str(state.attributes.get("unit_of_measurement") or "")
    for converter, inside in INSIDE:
        if unit in converter.VALID_UNITS:
            return converter.convert(x, unit, inside)
    factor = 1.0
    if unit[:1] in ("c", "¢") and "/" in unit:
        factor = 0.01
    if unit.endswith("/MWh"):
        factor = 0.001
    elif unit.endswith("/Wh"):
        factor = 1000.0
    return x * factor


class Hub:
    """One per configured home."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass, self.entry = hass, entry
        self.conf = {**entry.data, **entry.options}
        self.store: Store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.engine = Engine()
        self.signal = f"{DOMAIN}_{entry.entry_id}"
        self.asking = True
        self.question: dict | None = None
        self.names: dict[str, str] = {}
        self.appliances: dict[str, str | None] = {}
        self._asked = ["", 0, 0.0]
        self._swing: list[float] = []
        self._unsub: list = []
        self.moves: list[dict] = []         # corrections of the statistics still to be written
        self._waiting: list = []
        self._seen = self._count = 0
        self._reviewed = REVIEW
        self.live_change = False
        self.new = Newcomers(self)

    # -- life ---------------------------------------------------------------
    async def async_load(self) -> None:
        data = await self.store.async_load() or {}
        self.engine = Engine(data.get("engine"))
        self.asking = data.get("asking", True)
        self._reviewed = data.get("reviewed", 0) if data else REVIEW
        self.new.load(data.get("new"))
        self.moves = list(data.get("moves", []))
        self._seen = self.engine.closed
        t = await async_get_translations(self.hass, self.hass.config.language, "selector", {DOMAIN})
        self.appliances = {k: v[0] for k, v in APPLIANCES.items()} | NOT_KNOWN
        for k in [*self.appliances, *CATEGORIES]:
            self.names[k] = t.get(f"component.{DOMAIN}.selector.names.options.{k}", k.replace("_", " ").capitalize())
        for line in self.conf.get(CONF_CUSTOM) or []:
            name, _, cat = line.partition("=")
            if name.strip():
                self.appliances[name.strip()] = cat.strip() if cat.strip() in CATEGORIES else "other"
                self.names[name.strip()] = name.strip()

    @callback
    def start(self) -> None:
        self._unsub = [
            async_track_time_interval(self.hass, self._tick, timedelta(seconds=STEP)),
            async_track_time_interval(self.hass, self._save, SAVE_EVERY),
            async_track_state_change_event(self.hass, [self.conf[CONF_POWER]], self._fast),
            self.hass.bus.async_listen(ACTION, self._pressed),
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._save),
        ]
        for off in self.new.start():
            self._unsub.insert(0, off)
        for change in self.moves:           # answers given just before a restart
            self._plan(change, 60)
        if self._reviewed < REVIEW:
            async def later(_now) -> None:
                await self.async_review()

            self._unsub.insert(0, async_call_later(self.hass, REVIEW_DELAY, later))

    async def async_stop(self) -> None:
        for off in self._waiting:
            off()
        self._waiting.clear()
        for off in self._unsub[:-1]:
            off()
        if self._unsub and not self.hass.is_stopping:
            self._unsub[-1]()
        await self._save()

    async def _save(self, *_) -> None:
        await self.store.async_save({"engine": self.engine.state(), "asking": self.asking, "reviewed": self._reviewed, "new": self.new.state(), "moves": self.moves})

    @callback
    def refresh(self, totals: bool = True) -> None:
        """Live power on every step; totals once a minute, to spare the database."""
        async_dispatcher_send(self.hass, self.signal)
        if totals:
            async_dispatcher_send(self.hass, f"{self.signal}_totals")

    # -- reading ------------------------------------------------------------
    @callback
    def _fast(self, event: Event) -> None:
        if (x := number(event.data["new_state"])) is not None:
            self._swing.append(x)

    def read(self) -> dict:
        """Everything the engine needs, right now."""
        get, c = self.hass.states.get, self.conf
        measured, plugs, sensors = {}, [], {}
        for cat in MEASURED:
            for e in c.get(cat) or []:
                x = max(0.0, number(get(e)) or 0.0)
                if number(get(e)) is not None:
                    sensors[e] = (cat, x)
                measured[cat] = measured.get(cat, 0.0) + x
                plugs.append(x)
        v = {"total": number(get(c[CONF_POWER])), "measured": measured, "plugs": plugs, "sensors": sensors,
             "swing": max(self._swing) - min(self._swing) if self._swing else 0.0}
        del self._swing[:-1]
        if c.get(CONF_AC_METERS):
            v["ac_meters"] = {e: number(get(e)) for e in c[CONF_AC_METERS]}
        if c.get(CONF_CLIMATES):
            v["climate"] = any(
                (s := get(e)) and s.state not in ("off", STATE_UNKNOWN, STATE_UNAVAILABLE)
                and s.attributes.get("hvac_action") not in ("idle", "off") for e in c[CONF_CLIMATES]
            )
        if c.get(CONF_KITCHEN) and (s := get(c[CONF_KITCHEN])) and s.state in ("on", "off"):
            v["kitchen"] = s.state == "on"
        people = [s.state for s in self.hass.states.async_all("person") if s.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE)]
        v["empty"] = bool(people) and STATE_HOME not in people
        for key, conf in (("water", CONF_WATER), ("oven", CONF_OVEN), ("battery", CONF_BATTERY)):
            if c.get(conf):
                v[key] = number(get(c[conf]))
        v["price"] = number(get(c[CONF_PRICE])) if c.get(CONF_PRICE) else c.get(CONF_FIXED_PRICE)
        if c.get(CONF_IMPORT):
            v["imported"] = number(get(c[CONF_IMPORT]))
        return v

    async def _tick(self, now: datetime) -> None:
        local = dt_util.as_local(now)
        self.engine.tick(now.timestamp(), local.hour + local.minute / 60, self.read(), STEP)
        if self.engine.should_ask():
            await self._maybe_ask(local)
        self._count += 1
        closed = self.engine.closed != self._seen
        if closed:
            self._seen = self.engine.closed
            await self._save()
        self.refresh(closed or self._count % 6 == 0)

    # -- asking -------------------------------------------------------------
    async def _maybe_ask(self, now: datetime) -> None:
        day, ts, c = now.strftime("%Y-%m-%d"), now.timestamp(), self.conf
        if self._asked[0] != day:
            self._asked[:2] = [day, 0]
        person = self.hass.states.get(c[CONF_PERSON]) if c.get(CONF_PERSON) else None
        if (
            not self.asking or not c.get(CONF_NOTIFY) or (person is not None and person.state != STATE_HOME)
            or not c.get(CONF_FROM, 7) <= now.hour < c.get(CONF_TO, 23)
            or self._asked[1] >= c.get(CONF_MAX, 5) or ts - self._asked[2] < MIN_BETWEEN_QUESTIONS
        ):
            return
        self._asked[1:] = [self._asked[1] + 1, ts]
        ev = self.engine.event
        j = self.engine.judge(ev, partial=True)
        await self._ask(int(ev["start"]), j["shape"]["median"], j)

    def _likely(self, j: dict) -> list[str]:
        """Appliances to show first: past answers, then the guessed category."""
        count: dict[str, float] = {}
        for s in self.engine.learner.samples:
            if s["src"] == "user" and s["label"] in self.appliances:
                count[s["label"]] = count.get(s["label"], 0) + 1
        order = sorted(
            (k for k in self.appliances if k not in NOT_KNOWN),
            key=lambda k: (k != j.get("guess"), self.appliances[k] != j["category"], -count.get(k, 0)),
        )
        return order[:8]

    async def _ask(self, ident: int, watts: int, j: dict, test: bool = False) -> None:
        self.question = {"id": ident, "watts": watts, "guess": j.get("guess") or j["category"], "test": test, "answer": None,
                         "since": dt_util.utc_from_timestamp(ident).isoformat()}
        t = await async_get_translations(self.hass, self.hass.config.language, "exceptions", {DOMAIN})

        def text(key: str, **kw) -> str:
            return t.get(f"component.{DOMAIN}.exceptions.{key}.message", key).format(**kw)

        actions = [
            {"action": f"QC|{ident}|{k}", "title": self.names[k],
             **({"icon": f"sfsymbols:{APPLIANCES[k][1]}"} if k in APPLIANCES else {})}
            for k in self._likely(j)
        ]
        # Android shows three buttons at most: the two likeliest and "I don't know"
        actions.insert(2, {"action": f"QC|{ident}|{UNKNOWN}", "title": self.names[UNKNOWN], "icon": "sfsymbols:questionmark"})
        start = dt_util.as_local(dt_util.utc_from_timestamp(ident)).strftime("%H:%M")
        entity = er.async_get(self.hass).async_get_entity_id("select", DOMAIN, f"{self.entry.entry_id}_answer")
        data = {"actions": actions, "tag": DOMAIN, "group": DOMAIN}
        if entity:
            data |= {"url": f"entityId:{entity}", "clickAction": f"entityId:{entity}"}
        for service in self.conf.get(CONF_NOTIFY) or []:
            try:
                await self.hass.services.async_call("notify", service.removeprefix("notify."), {
                    "title": text("question_test" if test else "question_title"),
                    "message": text("question_body", watts=round(watts, -1), time=start, guess=self.names.get(self.question["guess"], "?")),
                    "data": data,
                })
            except HomeAssistantError as err:
                _LOGGER.warning("Question could not be sent through notify.%s: %s", service, err)
        self.refresh()

    async def async_test_question(self) -> None:
        if not self.conf.get(CONF_NOTIFY):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_notify")
        await self._ask(int(dt_util.utcnow().timestamp()) - 120, 2000, {"category": "cooking"}, test=True)

    async def _pressed(self, event: Event) -> None:
        if await self.new.async_pressed(str(event.data.get("action") or "")):
            return
        parts = str(event.data.get("action") or "").split("|", 2)
        if len(parts) == 3 and parts[0] == "QC" and parts[1].isdigit() and parts[2] in self.appliances:
            await self.async_answer(int(parts[1]), parts[2])

    # -- answers ------------------------------------------------------------
    async def async_answer(self, ident: int, appliance: str) -> None:
        if appliance not in self.appliances:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="unknown_appliance", translation_placeholders={"appliance": appliance})
        q = self.question if self.question and self.question["id"] == ident else None
        if q:
            q["answer"] = appliance
        if not (q and q["test"]):
            self._move(self.engine.answer(ident, appliance, self.appliances[appliance]))
            await self._save()
        self.refresh()

    async def async_clear(self, ident: int) -> None:
        self._move(self.engine.clear(ident))
        await self._save()
        self.refresh()

    # -- the past -----------------------------------------------------------
    async def async_review(self) -> dict:
        """Read the past draws again: some were heaters whose sensor spoke too late."""
        names = {e: cat for cat in MEASURED for e in self.conf.get(cat) or []}
        house, eng, now = self.conf[CONF_POWER], self.engine, dt_util.utcnow().timestamp()
        # a real answer, or a proof, is never questioned
        todo = [c for c in eng.calls if c["answer"] in (None, UNKNOWN) and not c["proof"] and c.get("shape") and now - c["end"] < 10 * 86400]
        seen: dict[int, dict] = {}
        moved: list[dict] = []

        def fetch(call: dict) -> dict:
            a, b = (dt_util.utc_from_timestamp(x) for x in (call["id"] - 120, call["end"] + 120))
            found = get_significant_states(self.hass, a, b, [house, *names], None, True, False, False, False)
            return {e: [(s.last_updated.timestamp(), x) for s in q if (x := number(s)) is not None] for e, q in found.items()}

        def settle(call: dict, cat: str, proof: str | None) -> None:
            old = call["category"]
            if change := eng.settle(call, cat, proof):
                moved.append(change)
            _LOGGER.debug("Draw of %s: %s -> %s", call["id"], old, cat)

        left = []
        for call in todo if names else ():
            q = seen[call["id"]] = await get_instance(self.hass).async_add_executor_job(fetch, call)
            if cat := eng.review(call, {e: (names[e], p) for e, p in q.items() if e in names}, q.get(house, [])):
                settle(call, cat, "late")
            else:
                left.append(call)
        # the shortest ones stopped before the sensor could speak
        for call in left:
            at = {e: p[0][1] for e, p in seen[call["id"]].items() if e in names and p}
            if call["answer"] is None and (cat := eng.expected(call["median"], call["seconds"], at)):
                settle(call, cat, None)
        for change in moved:
            self._move(change)
        self._reviewed = REVIEW
        await self._save()
        self.refresh()
        kwh = round(sum(m["call"]["wh"] for m in moved) / 1000.0, 2)
        _LOGGER.info("%s past draws read again, %s corrected (%s kWh)", len(todo), len(moved), kwh)
        return {"read": len(todo), "corrected": len(moved), "kwh": kwh}

    @callback
    def _move(self, change: dict | None) -> None:
        """The draw was already counted elsewhere: correct the statistics of that hour."""
        if not change or change["call"]["wh"] <= 0:
            return
        change = {"old": change["old"], "new": change["new"], "call": {k: change["call"][k] for k in ("end", "wh", "cost")}}
        self.moves.append(change)
        self._plan(change)

    @callback
    def _plan(self, change: dict, least: float = 0.0) -> None:
        # short-term statistics are written every five minutes: leave them time to exist
        wait = max(least, change["call"]["end"] + 420 - dt_util.utcnow().timestamp())

        async def later(_now) -> None:
            self._waiting.remove(off)
            self.moves.remove(change)
            await self._correct(change)
            await self._save()

        off = async_call_later(self.hass, wait, later)
        self._waiting.append(off)

    async def _correct(self, change: dict) -> None:
        reg, rec = er.async_get(self.hass), get_instance(self.hass)
        ids = {(c, k): reg.async_get_entity_id("sensor", DOMAIN, f"{self.entry.entry_id}_{c}_{k}")
               for c in (change["old"], change["new"]) for k in ("energy", "cost")}
        start = dt_util.utc_from_timestamp(change["call"]["end"] // 3600 * 3600)
        src = {k: ids[change["old"], k] for k in ("energy", "cost")}
        if not src["energy"]:
            return
        stats = await rec.async_add_executor_job(
            statistics_during_period, self.hass, start, start + timedelta(hours=1), {i for i in src.values() if i}, "5minute", None, {"change"})

        def written(entity) -> float:
            return sum(max(0.0, q.get("change") or 0.0) for q in stats.get(entity, []))

        have = written(src["energy"])
        kwh = min(change["call"]["wh"] / 1000.0, have)      # never more than what was recorded
        if kwh <= 0:
            return
        cost = min(change["call"]["cost"], written(src["cost"])) if src["cost"] else 0.0
        for cat, sign in ((change["old"], -1), (change["new"], 1)):
            if ids[cat, "energy"]:
                rec.async_adjust_statistics(ids[cat, "energy"], start, sign * kwh, UnitOfEnergy.KILO_WATT_HOUR)
            if ids[cat, "cost"] and cost:
                rec.async_adjust_statistics(ids[cat, "cost"], start, sign * cost, self.hass.config.currency)

    async def async_fill_costs(self) -> dict:
        """Hours counted in kWh but never priced: price them with the fixed price of the settings."""
        price = self.conf.get(CONF_FIXED_PRICE)
        if price is None or self.conf.get(CONF_PRICE):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_fixed_price")
        reg, rec, now = er.async_get(self.hass), get_instance(self.hass), dt_util.utcnow()
        ids = {c: [reg.async_get_entity_id("sensor", DOMAIN, f"{self.entry.entry_id}_{c}_{k}") for k in ("energy", "cost")] for c in CATEGORIES}
        end = now.replace(minute=0, second=0, microsecond=0)
        stats = await rec.async_add_executor_job(
            statistics_during_period, self.hass, end - timedelta(days=31), end, {i for q in ids.values() for i in q if i}, "hour", None, {"change"})
        paid = {q["start"] for c in ids for q in stats.get(ids[c][1], []) if abs(q.get("change") or 0) > 1e-6}
        hours, total = set(), 0.0
        for energy, cost in ids.values():
            rows = {q["start"] for q in stats.get(cost, [])}
            for q in stats.get(energy, []):
                kwh = q.get("change") or 0
                if kwh > 0 and q["start"] in rows and q["start"] not in paid:
                    rec.async_adjust_statistics(cost, dt_util.utc_from_timestamp(q["start"]), kwh * price, self.hass.config.currency)
                    hours.add(q["start"])
                    total += kwh * price
        return {"hours": len(hours), "cost": round(total, 2)}

    def inputs(self) -> list[dict]:
        """Every entity the analysis reads, and what for: the network card draws exactly this."""
        c, out = self.conf, []
        for key, use in ((CONF_POWER, "total"), (CONF_IMPORT, "total"), (CONF_BATTERY, "total"), (CONF_PRICE, "total"),
                         *((cat, cat) for cat in MEASURED), (CONF_AC_METERS, "heating"), (CONF_CLIMATES, "heating"),
                         (CONF_KITCHEN, "cooking"), (CONF_OVEN, "cooking"), (CONF_WATER, "laundry")):
            found = c.get(key) or []
            out += [{"e": e, "k": key if key not in MEASURED else "measured", "u": use} for e in ([found] if isinstance(found, str) else found)]
        return out

    # -- showing ------------------------------------------------------------
    def calls(self) -> list[dict]:
        out = [
            {"id": c["id"], "min": round(c["seconds"] / 60), "wh": round(c["wh"]), "w": c["median"], "cat": c["category"], "guess": c["guess"],
             "first": c["first"], "conf": c["confidence"], "proof": c["proof"], "rule": c["rule"], "answer": c["answer"]}
            for c in list(self.engine.calls) if c["wh"] >= 50 and c["seconds"] >= 120
        ]
        return out[-50:][::-1]
