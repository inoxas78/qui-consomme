"""Heaters read through a cloud: the meter sees them minutes before their own sensor does."""

import random

import pytest

from custom_components.qui_consomme.engine import Engine

ROOMS = {"laudya": 487, "chantal": 1061, "michel": 640, "noemie": 1259, "atelier": 1199, "maitre": 1500}


def simulate(hours=24, poll=360, cook=(), empty=None, seed=3, rooms=ROOMS, kitchen=None):
    """Rooms cycling on their own; `poll` seconds between two readings. Returns the engine and the true energy."""
    r, e, t0 = random.Random(seed), Engine(), 1_700_000_000.0
    on = {k: False for k in rooms}
    left = {k: r.randint(30, 200) for k in rooms}
    seen = dict.fromkeys(rooms, 0.0)
    offset = {k: (i % 2) * poll // 2 for i, k in enumerate(rooms)}      # two clouds, two rhythms
    truth, asked = {"heating": 0.0, "cooking": 0.0, "rest": 0.0}, []
    for i in range(int(hours * 360)):
        t, hour = t0 + i * 10, (i / 360) % 24
        for k in rooms:
            left[k] -= 1
            if left[k] <= 0:
                on[k] = not on[k]
                left[k] = r.randint(30, 90) if on[k] else r.randint(90, 240)
            if poll <= 10 or (i * 10 + offset[k]) % poll == 0:
                seen[k] = rooms[k] * 1.0 if on[k] else 0.0
        heat = sum(rooms[k] for k in rooms if on[k])
        hob = next((w for start, minutes, w in cook if start <= i / 6 < start + minutes), 0)
        total = heat + hob + 300 + r.uniform(-8, 8)
        truth["heating"] += heat / 360000
        truth["cooking"] += hob / 360000
        truth["rest"] += 300 / 360000
        v = {"total": total, "measured": {"heating": sum(seen.values())}, "plugs": list(seen.values()),
             "sensors": {k: ("heating", w) for k, w in seen.items()}, "price": 0.1}
        if empty is not None:
            v["empty"] = empty
        if kitchen is not None:
            v["kitchen"] = bool(hob) and kitchen
        e.tick(t, hour, v, 10)
        if e.should_ask():
            asked.append(hour)
    return e, truth, asked


def phantom(e):
    return [c for c in e.calls if c["category"] == "cooking" and c["seconds"] >= 120]


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6])
def test_late_heaters_are_not_cooking(seed):
    e, truth, asked = simulate(seed=seed)
    assert e.kwh["cooking"] < 0.5 and len(phantom(e)) <= 2 and len(asked) <= 4
    assert e.kwh["heating"] == pytest.approx(truth["heating"], rel=0.08)
    owed = e.event["wh"] / 1000 if e.event else 0
    assert sum(e.kwh.values()) + owed == pytest.approx(sum(truth.values()), rel=0.01)
    assert sum(e.cost.values()) == pytest.approx(sum(truth.values()) * 0.1, rel=0.03)


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_real_cooking_is_still_seen(seed):
    e, truth, _ = simulate(seed=seed, cook=((700, 40, 1800), (1140, 30, 2400)))
    assert e.kwh["cooking"] > 0.55 * truth["cooking"]


def test_on_time_plugs_change_nothing():
    e, truth, _ = simulate(poll=10, cook=((700, 40, 1800),))
    assert not e.slow
    assert e.kwh["cooking"] == pytest.approx(truth["cooking"], rel=0.15)


def test_nobody_home_nobody_cooks():
    e, _, _ = simulate(rooms={"a": 1500}, poll=100000, empty=True)      # a sensor that never speaks
    assert not phantom(e)


def test_what_was_learnt_survives_a_restart():
    e, _, _ = simulate(hours=8)
    assert e.slow and Engine(e.state()).slow == e.slow


def test_past_draw_is_explained_by_the_reading_that_came_later():
    e = Engine()
    call = {"id": 1000, "end": 1900, "seconds": 480, "wh": 130.0, "category": "cooking", "answer": "unknown", "proof": None}
    house = [(t, 300 if t < 1000 else 1300) for t in range(800, 1900, 5)]
    late = {"room": ("heating", [(880, 0.0), (1480, 1000.0)])}
    assert e.review(call, late, house) == "heating"
    # the same reading, but the house moved at that very moment: another appliance, on time
    moving = [(t, 300 if t < 1000 else 1300 if t < 1480 else 2300) for t in range(800, 1900, 5)]
    assert Engine().review(call, late, moving) is None
    assert Engine().review(call, {"room": ("heating", [(880, 0.0)])}, house) is None
