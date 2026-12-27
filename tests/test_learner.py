"""The learner must follow the answers, and stay honest about its score."""

import random

from custom_components.qui_consomme.learner import Learner


def make(kind: str, rnd: random.Random) -> dict:
    p, s, k, step, toggles, hour = {
        "kettle": (2000, 150, 0.9, 1900, 1, 8), "hair_dryer": (1950, 500, 0.0, 1900, 3, 8),
        "hob": (1700, 1200, 0.8, 1500, 40, 19), "kiln": (3000, 5000, 0.0, 2900, 0, 14),
    }[kind]
    p *= rnd.uniform(0.93, 1.07)
    return {"median": p, "p80": p * 1.05, "peak": p * 1.2, "seconds": s * rnd.uniform(0.7, 1.4), "duty": 0.9, "step": step,
            "toggles": toggles, "kitchen": k, "hour": hour + rnd.uniform(-2, 2), "climate": 0}


CAT = {"kettle": "cooking", "hair_dryer": "other", "hob": "cooking", "kiln": "other"}


def test_learns_from_answers():
    rnd, m = random.Random(1), Learner()
    for i in range(60):
        kind = rnd.choice(list(CAT))
        m.learn(i, make(kind, rnd), kind, CAT[kind], "none", "cooking")
    right = sum(m.predict(make(k, rnd), "none", "cooking")["label"] == k for k in CAT for _ in range(20))
    assert right >= 72
    assert m.report()["accuracy"] >= 85
    assert not m.worth_asking(make("kiln", rnd), "none", "cooking")


def test_asks_when_it_does_not_know():
    assert Learner().worth_asking(make("kiln", random.Random(2)), "none", "cooking")


def test_stops_asking_what_nobody_knows():
    rnd, m = random.Random(3), Learner()
    for i in range(3):
        m.learn(i, make("kiln", rnd), "unknown", None)
    assert not m.worth_asking(make("kiln", rnd), "none", "other")
    assert m.report()["answers"] == 0


def test_contradicted_rule_loses_trust_and_forget_restores_it():
    rnd, m = random.Random(4), Learner()
    before = m.rule_trust("daytime")
    m.learn(1, make("hair_dryer", rnd), "hair_dryer", "other", "daytime", "cooking")
    assert m.rule_trust("daytime") < before
    m.forget(1)
    assert m.rule_trust("daytime") == before and not m.samples and not m.score


def test_changing_an_answer_does_not_count_twice():
    rnd, m = random.Random(5), Learner()
    e = make("kettle", rnd)
    m.learn(1, e, "hob", "cooking")
    m.learn(1, e, "kettle", "cooking")
    assert len(m.samples) == 1 and len(m.score) == 1


def test_state_round_trip():
    rnd, m = random.Random(6), Learner()
    for i in range(5):
        m.learn(i, make("hob", rnd), "hob", "cooking", "pulse", "cooking")
    m.observe("x", make("kettle", rnd), "kettle", "cooking")
    n = Learner(m.state())
    e = make("hob", rnd)
    assert n.predict(e) == m.predict(e) and n.report() == m.report()
