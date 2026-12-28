"""Simulated days: the sum must hold, and known traces must be recognised."""

import random

import pytest

from custom_components.qui_consomme.engine import Engine


class House:
    def __init__(self, engine=None):
        self.e, self.t, self.total, self.r = engine or Engine(), 1_700_000_000.0, 0.0, random.Random(1)

    def run(self, seconds, watts, hour=20, plugs=None, **clues):
        for i in range(int(seconds / 10)):
            w = (watts(i) if callable(watts) else watts) + 250 + self.r.uniform(-8, 8)
            p = plugs or {}
            w += sum(p.values())
            self.t += 10
            self.total += w / 360 / 1000
            v = {k: (x(i) if callable(x) else x) for k, x in clues.items()}
            self.e.tick(self.t, hour, {"total": w, "measured": p, "plugs": list(p.values()), "price": 0.2, **v}, 10)
        return self.e


def test_energy_is_conserved_and_priced():
    h = House()
    h.run(3600, 0)
    h.run(900, 2300, kitchen=True)
    h.run(3600, 0, plugs={"water_heating": 2000.0})
    e = h.run(1200, 0)
    assert sum(e.kwh.values()) == pytest.approx(h.total, rel=0.01)
    assert sum(e.cost.values()) == pytest.approx(h.total * 0.2, rel=0.01)
    assert e.kwh["water_heating"] == pytest.approx(2.0, rel=0.02)
    assert e.kwh["cooking"] == pytest.approx(0.575, rel=0.1)


def test_costs_follow_the_import_meter():
    h = House()
    m = {"x": 100.0}

    def imported(i):
        if i % 30 == 0:
            m["x"] += 0.01
        return round(m["x"], 3)

    e = h.run(3600, 0, imported=imported)
    assert sum(e.cost.values()) == pytest.approx((m["x"] - 100.01) * 0.2, rel=0.05)


def test_dishwasher_water_signature():
    h = House()
    h.run(1800, 0, water=0.0)
    h.run(50, 0, water=1.7)
    h.run(30, 0, water=0.0)
    h.run(40, 0, water=1.7)
    h.run(180, 0, water=0.0)
    h.run(900, 2000, water=0.0)
    e = h.run(900, 0, water=0.0)
    assert e.calls[-1]["guess"] == "dishwasher" and e.calls[-1]["proof"] == "water"
    assert e.kwh["laundry"] == pytest.approx(0.5, rel=0.12)
    assert e.kwh["cooking"] < 0.03


def test_same_heating_without_the_water_signature_is_not_a_dishwasher():
    h = House()
    h.run(1800, 0, water=0.0, kitchen=False)
    h.run(40, 0, water=8.0, kitchen=False)       # a toilet flush
    h.run(200, 0, water=0.0, kitchen=False)
    h.run(900, 2000, water=0.0, kitchen=False)
    e = h.run(900, 0, water=0.0, kitchen=False)
    assert e.kwh["laundry"] == 0
    assert e.calls[-1]["rule"] == "flat_2kw"


def test_smooth_start_with_climate_is_heating():
    h = House()
    h.run(1800, 0, kitchen=False, climate=True)
    h.run(1200, lambda i: min(1200, 60 * i), kitchen=False, climate=True)
    h.run(200, lambda i: max(0, 1200 - 60 * i), kitchen=False, climate=True)
    e = h.run(600, 0, kitchen=False, climate=True)
    assert e.calls[-1]["category"] == "heating" and e.calls[-1]["proof"] == "climate"


def test_ac_meter_steps_are_spread():
    h = House()
    m = {"kwh": 10.0}

    def meter(i):
        if i and i % 72 == 0:
            m["kwh"] += 0.1
        return {"ac": round(m["kwh"], 1)}

    e = h.run(7200, 500, ac_meters=meter)
    assert e.kwh["heating"] == pytest.approx(m["kwh"] - 10, abs=0.15)


def test_question_then_answer_teaches():
    h = House()
    e = h.run(1800, 0, kitchen=False)
    asked = 0
    for _ in range(20):
        h.run(10, 3000, kitchen=False)
        asked += e.should_ask()
    assert asked == 1
    ident = int(e.event["start"])
    e.answer(ident, "kiln", "other")
    e = h.run(600, 0, kitchen=False)
    assert e.calls[-1]["answer"] == "kiln" and e.learner.report()["answers"] == 1


def test_late_answer_moves_energy_and_can_be_cleared():
    h = House()
    h.run(1800, 0, kitchen=False)
    h.run(600, 3000, kitchen=False)
    e = h.run(600, 0, kitchen=False)
    c = e.calls[-1]
    move = e.answer(c["id"], "dryer", "laundry")
    assert move["new"] == "laundry" and move["old"] == "other"
    assert e.clear(c["id"])["new"] == "other" and e.learner.report()["answers"] == 0


def test_missing_total_changes_nothing_and_state_survives():
    h = House()
    e = h.run(3600, 0)
    k = dict(e.kwh)
    e.tick(h.t + 10, 20, {"total": None}, 10)
    assert e.kwh == k
    assert Engine(e.state()).kwh == k


def daily(start=500.0):
    """A supplier's web site: the day before, in one go."""
    return lambda i: start + 48.0 * (i // 8640)


def test_a_meter_updated_once_a_day_does_not_block_the_costs():
    h = House()
    e = h.run(3 * 86400, 1750, imported=daily())
    assert not e.meter_ok
    assert sum(e.cost.values()) == pytest.approx(h.total * 0.2, rel=0.05)


def test_a_live_meter_hidden_by_the_sun_is_waited_for():
    h = House()
    m = {"x": 100.0}

    def imported(i):
        if i < 720 and i % 36 == 0:
            m["x"] += 0.1
        return round(m["x"], 1)

    e = h.run(2 * 3600, 1000, imported=imported)
    before = sum(e.cost.values())
    assert e.meter_ok and before > 0
    e = h.run(10 * 3600, 1000, imported=lambda i: round(m["x"], 1))      # solar covers everything: nothing is bought
    assert sum(e.cost.values()) == pytest.approx(before, abs=0.03)
    assert Engine(e.state()).meter_ok


def test_a_meter_counting_whole_kwh_is_fine():
    h = House()
    m = {"kwh": 0.0}

    def imported(i):
        m["kwh"] += 1250 / 360000
        return 900 + int(m["kwh"])

    e = h.run(8 * 3600, 1000, imported=imported)
    assert e.meter_ok and sum(e.cost.values()) == pytest.approx(h.total * 0.2, abs=0.25)


def test_the_draw_going_on_can_be_named_without_a_question():
    h = House()
    e = h.run(1800, 0, kitchen=False)
    assert e.current() is None
    h.run(60, 2100, kitchen=False)
    now = e.current()
    assert now["id"] == int(e.event["start"]) and now["w"] == 2100 and now["answer"] is None
    e.answer(now["id"], "washing_machine", "laundry")
    e.clear(now["id"])                       # wrong press
    assert e.current()["answer"] is None
    e.answer(now["id"], "washing_machine", "laundry")
    assert e.current()["answer"] == "washing_machine"
    asked = 0
    for _ in range(30):
        h.run(10, 2100, kitchen=False)
        asked += e.should_ask()
    assert asked == 0 and e.watts["laundry"] > 1900      # nothing left to ask, already in the right use
    h.run(600, 0, kitchen=False)
    assert e.current() is None and e.calls[-1]["answer"] == "washing_machine" and e.calls[-1]["category"] == "laundry"
    assert e.learner.report()["answers"] == 1
