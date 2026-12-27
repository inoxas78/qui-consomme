"""Self-feeding appliance recogniser.

Pure Python, no Home Assistant import, no third-party dependency.

How it learns
-------------
* Every answer given by a person becomes a sample: the measured shape of the
  event (power, length, steps, on/off pace, hour, kitchen presence...) plus the
  appliance that was named.
* Events that a measurement proves (a smart plug, the water fingerprint of a
  dishwasher, the oven thermometer) are added as lighter samples, so the model
  keeps growing without asking anything.
* A new event is compared with all samples (kernel-weighted neighbours). The
  hand-written rules also vote, and the weight of each rule follows how often
  people agreed with it.
* The importance of each feature is adjusted after each answer: a feature that
  separates two appliances gains weight, one that confuses them loses some.
* Before learning from an answer, the model records whether it would have been
  right. That is the accuracy shown to the user: it is never measured on data
  the model has already seen.
"""

from __future__ import annotations

from math import cos, exp, log2, pi, sin

# feature name -> (typical spread, starting weight)
FEATURES = {
    "power": (0.30, 2.0),
    "high": (0.35, 1.0),
    "peak": (0.40, 0.7),
    "length": (0.90, 1.0),
    "duty": (0.20, 0.8),
    "step": (0.70, 0.8),
    "pace": (0.80, 1.0),
    "kitchen": (0.25, 2.5),
    "hour_x": (0.60, 0.5),
    "hour_y": (0.60, 0.5),
    "climate": (0.60, 0.4),
}
BANDWIDTH = 0.4
MAX_USER = 400
MAX_AUTO_PER_LABEL = 25
AUTO_WEIGHT = 0.35
UNKNOWN = "unknown"


def features(event: dict) -> dict:
    """Turn the raw measures of an event into comparable numbers.

    A measure that is missing is simply left out of the comparison.
    """
    out = {}

    def lg(name, value, floor=1.0):
        if value is not None:
            out[name] = log2(max(floor, float(value)))

    lg("power", event.get("median"), 50)
    lg("high", event.get("p80"), 50)
    lg("peak", event.get("peak"), 50)
    lg("length", event.get("seconds"), 10)
    if event.get("duty") is not None:
        out["duty"] = float(event["duty"])
    if event.get("step") is not None:
        out["step"] = log2(1 + max(0.0, float(event["step"])) / 200.0)
    if event.get("toggles") is not None and event.get("seconds"):
        out["pace"] = log2(1 + 60.0 * float(event["toggles"]) / max(60.0, float(event["seconds"])))
    if event.get("kitchen") is not None:
        out["kitchen"] = float(event["kitchen"])
    if event.get("hour") is not None:
        a = 2 * pi * float(event["hour"]) / 24.0
        out["hour_x"], out["hour_y"] = cos(a), sin(a)
    if event.get("climate") is not None:
        out["climate"] = float(event["climate"]) / 1000.0
    return out


class Learner:
    """Recognises appliances from past answers."""

    def __init__(self, state: dict | None = None) -> None:
        state = state or {}
        self.samples: list[dict] = list(state.get("samples", []))
        self.weights: dict = {k: v[1] for k, v in FEATURES.items()}
        self.weights.update({k: v for k, v in state.get("weights", {}).items() if k in FEATURES})
        # rule key -> [times confirmed, times contradicted]
        self.rules: dict = {k: list(v) for k, v in state.get("rules", {}).items()}
        # last verdicts given before learning: [id, right?]
        self.score: list = list(state.get("score", []))

    def state(self) -> dict:
        return {"samples": self.samples, "weights": self.weights, "rules": self.rules, "score": self.score[-200:]}

    # -- comparing ----------------------------------------------------------
    def distance(self, a: dict, b: dict) -> float:
        total = weight = 0.0
        for name, (spread, _) in FEATURES.items():
            if name in a and name in b:
                w = self.weights[name]
                total += w * min(9.0, ((a[name] - b[name]) / spread) ** 2)
                weight += w
        return total / weight if weight else 9.0

    def rule_trust(self, rule: str | None) -> float:
        """How much a hand-written rule deserves to be believed, from 0 to 1."""
        good, bad = self.rules.get(rule, (0, 0)) if rule else (0, 0)
        return (good + 2.0) / (good + bad + 3.0)

    def predict(self, event: dict, rule: str | None = None, rule_category: str | None = None, skip=None) -> dict:
        """Best guess: label, category, confidence and how many answers back it."""
        x = features(event)
        labels: dict = {}
        cats: dict = {}
        near_user = 0.0
        for s in self.samples:
            if s["id"] == skip:
                continue
            k = s["w"] * exp(-self.distance(x, s["x"]) / BANDWIDTH)
            if k < 0.01:
                continue
            labels[s["label"]] = labels.get(s["label"], 0.0) + k
            if s.get("category"):
                cats[s["category"]] = cats.get(s["category"], 0.0) + k
            if s["src"] == "user":
                near_user += k
        if rule_category:
            cats[rule_category] = cats.get(rule_category, 0.0) + 0.6 * self.rule_trust(rule)
        if not cats:
            return {"label": None, "category": rule_category, "confidence": 0.0, "support": 0.0}
        category = max(cats, key=cats.get)
        mass = sum(cats.values())
        own = {s["label"]: s.get("category") for s in self.samples}
        same = {k: v for k, v in labels.items() if own.get(k) == category and k != UNKNOWN}
        label = max(same, key=same.get) if same else None
        if label and same[label] < 0.45 * sum(same.values()):
            label = None
        confidence = cats[category] / mass * (1 - exp(-1.6 * mass))
        return {"label": label, "category": category, "confidence": round(confidence, 2), "support": round(near_user, 2)}

    def worth_asking(self, event: dict, rule: str | None = None, rule_category: str | None = None) -> bool:
        """Ask only when the answer would teach something."""
        x = features(event)
        doubt = sum(exp(-self.distance(x, s["x"]) / BANDWIDTH) for s in self.samples if s["label"] == UNKNOWN)
        if doubt > 1.2:
            return False  # already asked about this kind of event, nobody knew
        return self.predict(event, rule, rule_category)["confidence"] < 0.72

    # -- learning -----------------------------------------------------------
    def learn(self, ident, event: dict, label: str, category: str | None, rule: str | None = None,
              rule_category: str | None = None) -> bool | None:
        """Learn from an answer. Returns whether the guess made beforehand was right."""
        self.forget(ident)
        x = features(event)
        right = None
        if category:
            guess = self.predict(event, rule, rule_category)
            right = guess["category"] == category
            self.score.append([ident, bool(right)])
            if rule and rule_category:
                tally = self.rules.setdefault(rule, [0, 0])
                tally[0 if rule_category == category else 1] += 1
            self._tune(x, label)
        self.samples.append({"id": ident, "x": x, "label": label if category else UNKNOWN, "category": category,
                             "w": 1.0, "src": "user", "rule": [rule, rule_category]})
        users = [s for s in self.samples if s["src"] == "user"]
        if len(users) > MAX_USER:
            self.samples.remove(users[0])
        return right

    def observe(self, ident, event: dict, label: str, category: str) -> None:
        """Learn quietly from an event that a measurement already proves."""
        if any(s["id"] == ident for s in self.samples):
            return
        same = [s for s in self.samples if s["src"] == "auto" and s["label"] == label]
        if len(same) >= MAX_AUTO_PER_LABEL:
            self.samples.remove(same[0])
        self.samples.append({"id": ident, "x": features(event), "label": label, "category": category,
                             "w": AUTO_WEIGHT, "src": "auto"})

    def forget(self, ident) -> None:
        """Undo an answer, including what it changed in the trust given to rules."""
        for s in [s for s in self.samples if s["id"] == ident]:
            rule, cat = s.get("rule") or (None, None)
            if s["src"] == "user" and rule in self.rules and s.get("category"):
                i = 0 if cat == s["category"] else 1
                self.rules[rule][i] = max(0, self.rules[rule][i] - 1)
            self.samples.remove(s)
        self.score = [q for q in self.score if q[0] != ident]

    def _tune(self, x: dict, label: str) -> None:
        """Relief-style update: compare the nearest same-label and other-label samples."""
        near = {True: None, False: None}
        for s in self.samples:
            if s["label"] == UNKNOWN:
                continue
            d = self.distance(x, s["x"])
            side = s["label"] == label
            if near[side] is None or d < near[side][0]:
                near[side] = (d, s["x"])
        if near[True] is None or near[False] is None:
            return
        for name, (spread, start) in FEATURES.items():
            if name in x and name in near[True][1] and name in near[False][1]:
                hit = min(2.0, abs(x[name] - near[True][1][name]) / spread)
                miss = min(2.0, abs(x[name] - near[False][1][name]) / spread)
                w = self.weights[name] * (1 + 0.06 * (miss - hit))
                self.weights[name] = round(max(0.4 * start, min(2.5 * start, w)), 4)

    # -- reporting ----------------------------------------------------------
    def report(self) -> dict:
        last = [r for _, r in self.score[-30:]]
        return {
            "answers": len([s for s in self.samples if s["src"] == "user" and s.get("category")]),
            "automatic": len([s for s in self.samples if s["src"] == "auto"]),
            "accuracy": round(100.0 * sum(last) / len(last)) if last else None,
            "judged_on": len(last),
        }
