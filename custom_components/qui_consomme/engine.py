"""Splits the house power between uses, and studies every big draw.

Pure Python: no Home Assistant import, so it can be tested and replayed alone.
"""

from __future__ import annotations

from collections import deque

from .const import CATEGORIES
from .learner import Learner

START = 900.0        # W above the background: a big draw begins
COOLING_MAX = 300.0  # W: fridges and dehumidifiers; more than that is not identified
BASE_MAX = 600.0     # W: the floor that never stops cannot be believed above this
DISH_POWER = 2000.0  # W: heating element of a dishwasher
QUESTION_DELAY = 120
SETTLE = 60          # s: time left to the meter and to a sensor to agree
SILENT = 120                 # s without a reading of the house: no longer live
LATE_JUMP = 100.0    # W: smaller moves of a sensor are not studied
WINDOW = 1500        # s: a reading older than that is not expected any more


def _mid(values):
    s = sorted(values)
    return s[len(s) // 2] if s else 0.0


class Engine:
    """Feed it with `tick` every few seconds."""

    def __init__(self, state: dict | None = None) -> None:
        e = state or {}
        self.kwh = {c: float(e.get("kwh", {}).get(c, 0)) for c in CATEGORIES}
        self.cost = {c: float(e.get("cost", {}).get(c, 0)) for c in CATEGORIES}
        self.battery_kwh = float(e.get("battery_kwh", 0))
        self.battery_cost = float(e.get("battery_cost", 0))
        self.base = float(e.get("base", 200.0))
        self.blocks = deque(e.get("blocks", []), maxlen=288)
        self.meters = dict(e.get("meters", {}))
        self.imported = e.get("imported")
        self.calls = deque(e.get("calls", []), maxlen=150)
        self.learner = Learner(e.get("learner"))
        self.watts = dict.fromkeys(CATEGORIES, 0.0)
        self.total = 0.0
        self.event = None
        self.silent = True                # no reading of the house for a while: nothing to show
        self.closed = 0
        self._t = 0.0
        self._price = 0.0
        self._share = {}                  # who consumed since the last step of the import meter
        self._owed = {}                   # energy already counted by an A/C meter, still to be spread
        self._pulse = {}                  # last two steps of each A/C meter
        self._advance = 0.0
        self._smooth = deque(maxlen=7)
        self._raw = deque(maxlen=5)
        self._rest = deque(maxlen=120)
        self._calm = []
        self._kitchen = deque(maxlen=18)
        self._plugs = deque(maxlen=12)
        self._dish = {"phase": 0, "n": 0, "gap": 0, "seen": 0.0, "since": 0.0, "wh": 0.0}
        self._dish_power = deque(maxlen=12)
        # sensors read through a cloud speak minutes after the meter: {name: {n, delay, peak, cat}}
        self.slow = {k: dict(x) for k, x in e.get("slow", {}).items()}
        self._read = {}                   # last value of each measured sensor
        self._jumps = []                  # moves of these sensors, waiting to be judged
        self._line = deque(maxlen=WINDOW // 10)
        # an import meter that never moves in time (a supplier's web site) cannot be waited for
        self.meter_ok = bool(e.get("meter_ok", sum(self.cost.values()) > 0))
        self._waited = [0.0, None]        # kWh used, and since when, without a usable step
        self._debt = {}                   # (from, to) -> kWh put in the wrong use, paid back on the next steps

    def state(self) -> dict:
        return {
            "kwh": self.kwh, "cost": self.cost, "battery_kwh": self.battery_kwh, "battery_cost": self.battery_cost,
            "base": self.base, "blocks": list(self.blocks), "meters": self.meters, "imported": self.imported,
            "calls": list(self.calls), "learner": self.learner.state(),
            "slow": self.slow, "meter_ok": self.meter_ok,
        }

    # -- one step -----------------------------------------------------------
    def tick(self, t: float, hour: float, v: dict, dt: float) -> None:
        """v: total, measured{category: W}, plugs[W], and optional clues.

        Clues: climate (bool), ac_meters{name: kWh}, kitchen (bool), water (L/min),
        oven (°C), empty (nobody home), sensors{name: (category, W)}, battery (W, positive when charging), swing (W), price, imported (kWh).
        """
        if v.get("total") is None:
            if t - self._t > SILENT and not self.silent:
                self._hush()
            return
        self._t, self.silent = t, False
        plugs = [float(p or 0) for p in v.get("plugs") or []]
        battery = float(v.get("battery") or 0)
        self._smooth.append(max(0.0, float(v["total"])))
        house = _mid(list(self._smooth)[-3 if abs(battery) < 100 else -7:])
        self.total = house
        if v.get("price") is not None:
            self._price = float(v["price"])
        grid = min(1.0, max(0.0, v["grid"]) / house) if v.get("grid") is not None and house > 1 else 1.0

        # 1. what is measured
        w = dict.fromkeys(CATEGORIES, 0.0)
        for c, x in (v.get("measured") or {}).items():
            w[c] += max(0.0, x or 0.0)
        known = sum(w.values())
        gap = house - known               # negative when a sensor still shows what has stopped
        if known > house > 0:
            w = {c: x * house / known for c, x in w.items()}
            known = house
        rest = max(0.0, house - known)

        # 2. the floor that never stops
        if self.event is None and abs(battery) < 100:
            self._calm.append(rest)
        if len(self._calm) >= 60:
            s, self._calm = sorted(self._calm), []
            self.blocks.append(round(s[6], 1))
            if len(self.blocks) >= 36:
                b = sorted(self.blocks)
                goal = min(BASE_MAX, max(30.0, b[int(len(b) * 0.08)]))
                self.base += 0.1 * (goal - self.base)
        x = min(rest, self.base)
        w["standby"] += x
        rest -= x
        line = {"t": t, "dt": dt, "gap": gap, "miss": self.base - x, "cooling": 0.0, "other": 0.0, "big": 0.0, "price": self._price * grid}
        self._line.append(line)

        # 3. air conditioners seen through their own energy meters
        for name, value in (v.get("ac_meters") or {}).items():
            if value is None:
                continue
            step = value - self.meters.get(name, value)
            if 0 < step < 3:
                self._pulse[name] = (t, self._pulse.get(name, (0.0, 0.0))[0], step)
                wh = step * 1000
                paid = min(wh, self._advance)
                self._advance -= paid
                self._owed[name] = min(2000.0, self._owed.get(name, 0.0) + wh - paid)
            self.meters[name] = value
            x = min(self._owed.get(name, 0.0) * 3.0, 2500.0, rest)
            if x > 0:
                self._owed[name] -= x * dt / 3600.0
                w["heating"] += x
                rest -= x

        # 4. dishwasher, recognised by the way it takes water
        if v.get("water") is not None:
            self._water(t, float(v["water"]))
            x = self._dishwasher(t, rest, house - known, dt)
            w["laundry"] += x
            rest -= x

        # 5. big draws
        self._plugs.append(plugs)
        self._study(t, hour, v, rest, house, plugs, battery, dt)
        ev = self.event
        big = 0.0
        if ev is not None:
            big = max(0.0, rest - ev["ground"])
            ev["wh"] += big * dt / 3600.0
            self._share["_event"] = self._share.get("_event", 0.0) + big * dt / 3.6e6 * grid
        else:
            self._rest.append(rest)
        small = rest - big
        cooling = min(small, COOLING_MAX)
        w["cooling"] += cooling
        w["other"] += small - cooling
        line.update(cooling=cooling, other=small - cooling, big=big)
        self._listen(t, v.get("sensors") or {})
        for c, k in self._repay({c: w[c] * dt / 3.6e6 for c in CATEGORIES}).items():
            self.kwh[c] += k
            self._share[c] = self._share.get(c, 0.0) + k * grid
        if battery > 50:
            self._share["_battery"] = self._share.get("_battery", 0.0) + battery * dt / 3.6e6 * grid
        self._bill(v.get("imported"), "imported" in v)
        if ev is not None:
            w[(ev["answer"] or (None, None))[1] or self.judge(ev)["category"]] += big
            if t - ev["last"] > 180 or t - ev["start"] > 5400:
                self._close()
        self.watts = w

    def _hush(self) -> None:
        """The meter stopped speaking: end the draw where it was last seen, and show nothing as live."""
        if self.event is not None:
            self._close()
        self.silent = True
        self.total, self.watts = 0.0, dict.fromkeys(CATEGORIES, 0.0)
        for past in (self._smooth, self._raw, self._plugs, self._jumps, self._read):
            past.clear()

    # -- late sensors -------------------------------------------------------
    def _listen(self, t: float, sensors: dict) -> None:
        """Notice the moves of the measured sensors, then judge them once everything has settled."""
        moves = []
        for name, (cat, x) in sensors.items():
            before = self._read.get(name)
            if before is not None and abs(x - before) >= LATE_JUMP:
                moves.append((name, cat, x - before))
            if name in self.slow:
                self.slow[name]["peak"] = max(self.slow[name]["peak"], x)
        # a sensor that comes back after a cut has not moved: it is simply forgotten meanwhile
        self._read = {name: x for name, (_, x) in sensors.items()}
        if moves:
            self._jumps.append((t, moves))
        while self._jumps and t - self._jumps[0][0] >= SETTLE:
            self._late(*self._jumps.pop(0))

    def _late(self, t: float, moves: list) -> None:
        """Did the unexplained power change because a sensor spoke, while the house did not move?"""
        before = _mid([q["gap"] for q in self._line if t - 70 <= q["t"] <= t - 20])
        after = _mid([q["gap"] for q in self._line if t + 30 <= q["t"] <= t + SETTLE])
        explained = before - after
        up = [m for m in moves if m[2] > 0]
        down = [m for m in moves if m[2] < 0]
        for side, sign in ((up, 1), (down, -1)):
            most = sum(abs(m[2]) for m in side)
            w = min(explained * sign, most * 1.1)
            if not side or w < LATE_JUMP or w < 0.5 * most:
                continue
            # how long had the house been ahead?
            past, found = [], False
            for q in reversed([q for q in self._line if q["t"] < t - 5]):
                if (q["gap"] - after) * sign < 0.5 * w:
                    found = True
                    break
                past.append(q)
            wait = t - past[-1]["t"] if past else 0
            if not found or wait < 70:
                continue                      # an ordinary delay, or a story that began before we looked
            for name, cat, x in side:
                q = self.slow.setdefault(name, {"n": 0, "delay": 0.0, "peak": 0.0, "cat": cat})
                q.update(n=q["n"] + 1, cat=cat, delay=round(max(q["delay"] * 0.98, wait)), peak=max(q["peak"], abs(x)))
            cat = max(side, key=lambda m: abs(m[2]))[1]
            if sign > 0:
                self._give(cat, w, past)
            else:                             # it had stopped long ago: what was kept too long belongs to the floor
                k = sum(min(w, q["miss"]) * q["dt"] for q in past) / 3.6e6
                self._debt[cat, "standby"] = self._debt.get((cat, "standby"), 0.0) + k

    def _give(self, cat: str, w: float, past: list) -> None:
        """Hand back to a late sensor the energy that looked unexplained."""
        ev = self.event
        for q in past:
            left = w
            if ev is not None and q["t"] >= ev["start"] and ev["wh"] > 0:
                x = min(left, q["big"])
                wh = min(ev["wh"], x * q["dt"] / 3600.0)
                cost = ev["cost"] * wh / ev["wh"]
                ev["wh"] -= wh
                ev["cost"] -= cost
                ev["late"][cat] = ev["late"].get(cat, 0.0) + wh
                ev["late_cost"] += cost
                self.kwh[cat] += wh / 1000.0
                self.cost[cat] += cost
                q["big"] -= x
                left -= x
            for c in ("other", "cooling"):
                x = min(left, q[c])
                if x > 0:
                    q[c] -= x
                    left -= x
                    self._debt[c, cat] = self._debt.get((c, cat), 0.0) + x * q["dt"] / 3.6e6

    def _repay(self, k: dict) -> dict:
        """Totals can only grow: what was misplaced is corrected on the next steps."""
        for (src, dst), owed in list(self._debt.items()):
            x = min(owed, k[src] * 0.8)
            k[src] -= x
            k[dst] += x
            if owed - x < 1e-6:
                del self._debt[src, dst]
            else:
                self._debt[src, dst] = min(1.0, owed - x)
        return k

    def expected(self, watts: float, age: float, readings: dict | None = None) -> str | None:
        """Could this draw be a heater whose sensor has not spoken yet? Returns its use."""
        readings = self._read if readings is None else readings
        idle = [q for name, q in self.slow.items() if q["n"] >= 2 and name in readings and readings[name] < 0.3 * q["peak"]]
        idle = [q for q in idle if age <= q["delay"] + 90]
        if not idle or watts > 1.15 * sum(q["peak"] for q in idle):
            return None
        return max(idle, key=lambda q: q["peak"])["cat"]

    # -- costs --------------------------------------------------------------
    def _bill(self, imported, has_meter: bool) -> None:
        if has_meter:
            if imported is None:
                return
            step = imported - self.imported if self.imported is not None else 0.0
            self.imported = imported
            used = sum(self._share.values())
            w = self._waited
            w[1] = w[1] or self._t
            waited = w[0] + used
            # a step must look like what was used meanwhile, whatever the resolution of the meter
            if 0 < step < 5 and (self.meter_ok or step <= 1.5 * waited + 0.2):
                self.meter_ok, self._waited = True, [0.0, self._t]
            else:
                if self.meter_ok and waited > 30 and self._t - w[1] > 2 * 86400:
                    self.meter_ok = False     # it has stopped working (two days: the sun can hide it for one)
                if self.meter_ok or waited < 2 or self._t - w[1] < 3600:
                    return
                w[0] += used                  # billed from the power, until the meter proves useful
                step = used
            amount = step * self._price
        else:
            step = sum(self._share.values())
            amount = step * self._price
        total = sum(self._share.values())
        if total <= 0:
            self.cost["other"] += amount
        for k, q in self._share.items() if total > 0 else ():
            part = amount * q / total
            if k == "_battery":
                self.battery_cost += part
                self.battery_kwh += step * q / total
            elif k == "_event":
                if self.event is not None:
                    self.event["cost"] += part
                else:
                    self.cost["other"] += part
            else:
                self.cost[k] += part
        self._share = {}

    # -- dishwasher ---------------------------------------------------------
    def _water(self, t: float, flow: float) -> None:
        """About 2 L/min for 50 s, a 35 s pause, then again: a dishwasher filling up."""
        q = self._dish
        on, off = 1.2 <= flow <= 2.7, flow < 0.3
        if q["phase"] == 0:
            if on:
                q["n"] += 1
            elif off and 4 <= q["n"] <= 7:
                q.update(phase=1, gap=1, n=0)
            elif off or flow > 2.7:
                q["n"] = 0
        elif off:
            q["gap"] += 1
            if q["gap"] > 6:
                q.update(phase=0, n=0)
        elif on or flow > 2.7:
            if on and 2 <= q["gap"] <= 5:
                q["seen"] = t
            q.update(phase=0, n=0)

    def _dishwasher(self, t: float, rest: float, load: float, dt: float) -> float:
        q = self._dish
        self._dish_power.append(load)
        p = list(self._dish_power)
        if len(p) < 12:
            return 0.0
        before, after = sorted(p[:6])[3], sorted(p[-4:])[2]
        if not q["since"]:
            if t - q["seen"] < 960 and 1250 < after - before < 2700:
                q.update(since=t, wh=0.0)
                ev = self.event
                if ev is not None and t - ev["start"] < 150:   # the draw that just began was this one
                    q["wh"] = ev["wh"]
                    self.kwh["laundry"] += ev["wh"] / 1000.0
                    self.cost["laundry"] += ev["cost"]
                    self._share["laundry"] = self._share.get("laundry", 0.0) + self._share.pop("_event", 0.0)
                    self.event = None
        elif before - after > 0.65 * DISH_POWER or load < 0.6 * DISH_POWER or t - q["since"] > 2700:
            s = t - q["since"]
            self._record({
                "id": int(q["since"]), "end": int(t), "seconds": int(s), "wh": round(q["wh"], 1), "median": int(DISH_POWER),
                "category": "laundry", "guess": "dishwasher", "proof": "water", "rule": "water", "confidence": 1.0,
                "answer": None, "shape": None, "cost": 0.0, "first": "laundry",
            })
            q.update(since=0.0, seen=max(q["seen"], t - 360))
            self._dish_power.clear()
        if q["since"]:
            x = min(rest, DISH_POWER)
            q["wh"] += x * dt / 3600.0
            return x
        return 0.0

    # -- big draws ----------------------------------------------------------
    def _climate_watts(self, t: float, v: dict) -> float:
        w = 300.0 if v.get("climate") else 0.0
        for last, previous, step in self._pulse.values():
            if t - last < 1500:
                gap = last - previous
                w += min(1500.0, step * 3.6e6 / gap) if 0 < gap < 2400 else 400.0
        return w

    def _study(self, t, hour, v, rest, house, plugs, battery, dt) -> None:
        ground = min(450.0, _mid(self._rest)) if self._rest else 150.0
        if self.event is None and rest - ground > START:
            seen = [k for k in self._kitchen if k is not None]
            self.event = {
                "start": t, "last": t, "dt": dt, "hour": hour, "ground": ground, "wh": 0.0, "cost": 0.0, "on": 0, "peak": 0.0,
                "run": 0.0, "longest": 0.0, "xs": [], "oven": 0.0, "n": 0, "climate": 0.0, "kitchen": sum(seen), "nk": len(seen),
                "step": 0.0, "toggles": 0, "noise": 0, "plug": None, "answer": None, "asked": False,
                "late": {}, "late_cost": 0.0, "empty": 0,
            }
        kitchen = v.get("kitchen")
        self._kitchen.append(None if kitchen is None else float(kitchen))
        self._raw.append((float(v["total"]) - sum(plugs), battery))
        ev = self.event
        if ev is None:
            return
        x = max(0.0, rest - ev["ground"])
        ev["n"] += 1
        ev["empty"] += bool(v.get("empty"))
        ev["climate"] += self._climate_watts(t, v)
        ev["oven"] = max(ev["oven"], float(v.get("oven") or 0))
        if kitchen is not None:
            ev["kitchen"] += float(kitchen)
            ev["nk"] += 1
        # a followed plug that moved lately: its delay would look like an unknown appliance
        moves = [max(q) - min(q) for q in zip(*self._plugs)] if len({len(p) for p in self._plugs}) == 1 else []
        settled = max(moves, default=0.0) < 800
        if not settled:
            ev["plug"] = moves.index(max(moves))
        y = [q[0] for q in self._raw]
        jump = abs(self._raw[-1][1] - self._raw[-2][1]) if len(self._raw) > 1 else 0.0
        if len(y) == 5 and settled:
            ev["step"] = max(ev["step"], min(y[3:]) - max(y[:2]), min(y[:2]) - max(y[3:]))
        if len(y) > 1 and settled and jump < 300 and (v.get("swing") or 0) > 700:
            ev["toggles"] += 1
        if jump > 600:
            ev["noise"] += 1
        ev["peak"] = max(ev["peak"], x)
        if x > 600:
            ev["last"] = t
            ev["on"] += 1
            ev["xs"].append(x)
            ev["run"] += dt
            ev["longest"] = max(ev["longest"], ev["run"])
        else:
            ev["run"] = 0.0

    def shape(self, ev: dict, partial: bool = False) -> dict:
        """The measures the learner compares."""
        xs = sorted(ev["xs"]) or [0.0]
        s = max(ev["dt"], ev["last"] - ev["start"] + ev["dt"])
        out = {
            "median": int(xs[len(xs) // 2]), "p80": int(xs[int(len(xs) * 0.8)]), "step": int(ev["step"]),
            "toggles": ev["toggles"], "seconds": int(s), "kitchen": round(ev["kitchen"] / ev["nk"], 2) if ev["nk"] else None,
            "climate": int(ev["climate"] / max(1, ev["n"])), "hour": round(ev["hour"], 1),
        }
        if not partial:
            out["peak"] = int(ev["peak"])
            out["duty"] = round(ev["on"] * ev["dt"] / s, 2)
        return out

    def judge(self, ev: dict, partial: bool = False) -> dict:
        """What is it? `proof` is set when the clues leave no real doubt."""
        m = self.shape(ev, partial)
        s, med, k = m["seconds"], m["median"], m["kitchen"]
        pace = ev["toggles"] * 60.0 / max(ev["dt"], ev["n"] * ev["dt"])
        pulsing = ev["toggles"] >= 6 and pace >= 0.4
        there, away = k is not None and k >= 0.25, k is None or k < 0.35
        rule, category, proof, guess = "none", "other", None, None
        nobody = ev["empty"] > ev["n"] / 2
        waiting = self.expected(med, s)
        late = sum(ev["late"].values())
        if ev["plug"] is not None and ev["longest"] <= 70:
            rule, proof = "plug_delay", "plug"
        elif ev["oven"] >= 60:
            rule, category, proof, guess = "oven", "cooking", "oven", "oven"
        elif late > ev["wh"]:
            rule, category, proof = "late", max(ev["late"], key=ev["late"].get), "late"
        elif pulsing and there:
            rule, category, proof = "pulse", "cooking", "kitchen"
        elif ev["step"] >= 1000 and k is not None and k >= 0.45:
            rule, category, proof = "kitchen", "cooking", "kitchen"
        elif not pulsing and m["climate"] >= 100 and med < 1600 and m["p80"] < 2000 and ev["peak"] < 2900 and ev["step"] < 900:
            rule, category, proof, guess = "climate", "heating", "climate", "climate"
        elif waiting:
            rule, category = "late_likely", waiting
        elif ev["step"] >= 1450 and 1600 < med < 2700 and ev["longest"] <= 1800 and k is not None and away and not pulsing:
            rule = "flat_2kw"
        elif pulsing and not nobody:
            rule, category = "pulse_away", "cooking"
        elif s >= 240 and m["climate"] >= 100 and med < 1300 and (k is None or k < 0.45):
            rule, category = "climate_likely", "heating"
        elif not nobody and ev["step"] >= 900 and 6 <= ev["hour"] < 23 and (k is None or k >= 0.2):
            rule, category = "daytime", "cooking"
        out = {"category": category, "proof": proof, "rule": rule, "guess": guess, "confidence": 1.0 if proof else 0.0, "shape": m, "first": category}
        g = self.learner.predict(m, rule, category)
        if not proof:
            out.update(category=g["category"] or category, guess=g["label"], confidence=g["confidence"])
        elif guess is None and g["category"] == category:
            out["guess"] = g["label"]
        return out

    def should_ask(self) -> bool:
        """Called on every step; true once per draw, when the answer would teach something."""
        ev = self.event
        if ev is None or ev["asked"] or ev["answer"] or self._t - ev["start"] < QUESTION_DELAY:
            return False
        xs = sorted(ev["xs"]) or [0.0]
        if self.expected(xs[len(xs) // 2], self._t - ev["start"]):
            return False                      # a heater may speak soon: wait for it
        ev["asked"] = True
        j = self.judge(ev, partial=True)
        blurred = ev["noise"] >= 2 and (j["shape"]["kitchen"] or 0) < 0.05
        if j["proof"] or ev["plug"] is not None or blurred or j["shape"]["median"] < 700 or ev["on"] < 8:
            return False
        return self.learner.worth_asking(j["shape"], j["rule"], j["first"])

    # -- the past -----------------------------------------------------------
    def review(self, call: dict, series: dict, house: list) -> str | None:
        """Judge a finished draw again, with what the sensors said afterwards.

        series: {name: (category, [(t, W), ...])}, house: [(t, W), ...]. Returns the use a late sensor proves.
        """
        start, last, found, waits = call["id"], call["id"] + call["seconds"], {}, []

        def level(a: float, b: float) -> float | None:
            inside = [w for t, w in house if a <= t <= b]
            if inside:
                return _mid(inside)
            before = [w for t, w in house if t < a]
            return before[-1] if before else None

        for name, (cat, points) in series.items():
            for (_, w0), (t, w1) in zip(points, points[1:]):
                x = w1 - w0
                if x < LATE_JUMP or not start + 70 <= t <= last + 120:
                    continue
                a, b = level(t - 70, t - 15), level(t + 15, t + 70)
                if a is None or b is None or b - a > 0.5 * x:
                    continue                  # the house moved with it: this sensor is on time
                found[cat] = found.get(cat, 0.0) + x * (min(t, last) - start) / 3600.0
                waits.append((name, cat, t - start, w1))
        if not found or sum(found.values()) < 0.5 * call["wh"]:
            return None
        for name, cat, wait, w in waits:
            q = self.slow.setdefault(name, {"n": 0, "delay": 0.0, "peak": 0.0, "cat": cat})
            q.update(n=q["n"] + 1, delay=round(max(q["delay"], min(wait, 900))), peak=max(q["peak"], w))
        return max(found, key=found.get)

    def settle(self, call: dict, category: str, proof: str | None) -> dict | None:
        """Write the new verdict on a past draw. An "I don't know" has found its answer."""
        self.learner.forget(call["id"])
        call.update(answer=None, guess=None, proof=proof, rule="late" if proof else "late_likely", confidence=1.0 if proof else 0.6)
        return self._move(call, category)

    def _record(self, call: dict) -> None:
        self.calls.append(call)
        self.closed += 1

    def _close(self) -> None:
        ev, j = self.event, self.judge(self.event)
        self.event = None
        ident, a = int(ev["start"]), ev["answer"]
        category = a[1] if a and a[1] else j["category"]
        s = j["shape"]["seconds"]
        late = sum(ev["late"].values())       # already counted in its use when the sensor spoke
        self._share[category] = self._share.get(category, 0.0) + self._share.pop("_event", 0.0)
        self.kwh[category] += ev["wh"] / 1000.0
        self.cost[category] += ev["cost"]
        if category == "heating" and self.meters:
            self._advance = min(900.0, self._advance + ev["wh"])
        if a:
            self.learner.learn(ident, j["shape"], a[0], a[1], j["rule"], j["first"])
        elif j["proof"] in ("oven", "climate") and s >= 180:
            self.learner.observe(ident, j["shape"], j["guess"], category)
        if j["proof"] == "late" and not a:
            ev["wh"] += late
            ev["cost"] += ev["late_cost"]
        if s >= 60 and ev["wh"] >= 20:
            self._record({
                "id": ident, "end": int(self._t), "seconds": s, "wh": round(ev["wh"], 1), "median": j["shape"]["median"],
                "category": category, "guess": j["guess"], "proof": j["proof"], "rule": j["rule"], "confidence": j["confidence"],
                "answer": a[0] if a else None, "shape": j["shape"], "cost": round(ev["cost"], 5), "first": j["first"],
            })

    # -- answers ------------------------------------------------------------
    def current(self) -> dict | None:
        """The big draw going on, to be named without waiting for a question. Rounded: it is read every minute."""
        ev = self.event
        if ev is None or not ev["xs"]:
            return None
        j = self.judge(ev, partial=True)
        return {"id": int(ev["start"]), "w": round(j["shape"]["median"], -2), "cat": j["category"], "guess": j["guess"],
                "answer": ev["answer"][0] if ev["answer"] else None}

    def answer(self, ident: int, label: str, category: str | None) -> dict | None:
        """Store an answer. Returns {call, old, new} when past energy must move."""
        if self.event is not None and int(self.event["start"]) == ident:
            self.event["answer"] = (label, category)
            return None
        for call in self.calls:
            if call["id"] == ident:
                if call["shape"]:
                    self.learner.learn(ident, call["shape"], label, category, call["rule"], call["first"])
                call["answer"] = label
                return self._move(call, category or call["first"])
        return None

    def clear(self, ident: int) -> dict | None:
        """Forget an answer given by mistake."""
        if self.event is not None and int(self.event["start"]) == ident:
            self.event["answer"] = None
            return None
        for call in self.calls:
            if call["id"] == ident and call["answer"]:
                self.learner.forget(ident)
                call["answer"] = None
                return self._move(call, call["first"])
        return None

    @staticmethod
    def _move(call: dict, category: str) -> dict | None:
        old, call["category"] = call["category"], category
        return {"call": call, "old": old, "new": category} if old != category else None
