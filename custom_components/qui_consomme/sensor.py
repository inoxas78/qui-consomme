"""Energy and cost per use, plus what the cards need."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import QuiConsommeEntry
from .const import CATEGORIES, CONF_AC_METERS, CONF_NOTIFY, DOMAIN, MEASURED
from .entity import Base
from .hub import Hub

ICONS = {
    "heating": "mdi:heat-pump", "water_heating": "mdi:water-boiler", "cooking": "mdi:stove", "laundry": "mdi:washing-machine",
    "cooling": "mdi:fridge", "multimedia": "mdi:television", "lighting": "mdi:lightbulb", "standby": "mdi:power-sleep",
    "car": "mdi:car-electric", "other": "mdi:dots-horizontal",
}


async def async_setup_entry(hass: HomeAssistant, entry: QuiConsommeEntry, add: AddConfigEntryEntitiesCallback) -> None:
    hub = entry.runtime_data
    add([
        *(Energy(hub, c) for c in CATEGORIES), *(Cost(hub, c) for c in CATEGORIES),
        BatteryCost(hub), Live(hub), Calls(hub), Accuracy(hub),
    ])


class Energy(Base, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 2

    def __init__(self, hub: Hub, cat: str) -> None:
        super().__init__(hub, f"{cat}_energy")
        self._cat, self._attr_icon = cat, ICONS[cat]

    @property
    def native_value(self) -> float:
        return round(self.hub.engine.kwh[self._cat], 4)


class Cost(Base, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 2

    def __init__(self, hub: Hub, cat: str) -> None:
        super().__init__(hub, f"{cat}_cost")
        self._cat, self._attr_icon = cat, ICONS[cat]
        self._attr_native_unit_of_measurement = hub.hass.config.currency

    @property
    def native_value(self) -> float:
        return round(self.hub.engine.cost[self._cat], 4)


class BatteryCost(Base, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_icon = "mdi:battery-charging"

    def __init__(self, hub: Hub) -> None:
        super().__init__(hub, "battery_cost")
        self._attr_native_unit_of_measurement = hub.hass.config.currency

    @property
    def native_value(self) -> float:
        return round(self.hub.engine.battery_cost, 4)


class Live(Base, SensorEntity):
    """Power now, with the share of each use."""

    _live = True
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 0
    _unrecorded_attributes = frozenset({"watts", "names", "entities", "sources", "meters", "inputs", "slow", "phones", "asking", "answers", "pending", "uses", "integration", "currency"})

    def __init__(self, hub: Hub) -> None:
        super().__init__(hub, "live")

    @property
    def native_value(self) -> int | None:
        return None if self.hub.engine.silent else round(self.hub.engine.total)

    @property
    def extra_state_attributes(self) -> dict:
        reg, uid = er.async_get(self.hass), self.hub.entry.entry_id
        return {
            "integration": DOMAIN,
            "currency": self.hass.config.currency,
            "watts": {c: round(x) for c, x in self.hub.engine.watts.items()},
            "names": {c: self.hub.names[c] for c in CATEGORIES},
            "entities": {c: [reg.async_get_entity_id("sensor", DOMAIN, f"{uid}_{c}_{k}") for k in ("energy", "cost")] for c in CATEGORIES},
            # what the card opens on a click: the sensors chosen for each use
            "sources": {c: list(self.hub.conf[c]) for c in MEASURED if self.hub.conf.get(c)},
            "meters": list(self.hub.conf.get(CONF_AC_METERS) or []),
            # what the network card draws
            "inputs": self.hub.inputs(),
            "slow": {e: q["delay"] for e, q in self.hub.engine.slow.items() if q["n"] >= 2},
            "phones": [n.removeprefix("notify.") for n in self.hub.conf.get(CONF_NOTIFY) or []],
            "asking": self.hub.asking,
            "pending": [{"e": e, "use": p["use"]} for e, p in self.hub.new.pending.items()],
            "uses": MEASURED,
            "answers": self.hub.engine.learner.report()["answers"],
        }


class Calls(Base, SensorEntity):
    """Big draws waiting for an answer, with the latest ones as attributes."""

    _attr_icon = "mdi:format-list-checks"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"calls", "current", "choices", "names", "integration", "learning"})

    def __init__(self, hub: Hub) -> None:
        super().__init__(hub, "calls")

    @property
    def native_value(self) -> int:
        return len([c for c in self.hub.calls() if not c["answer"] and not c["proof"] and c["conf"] < 0.72])

    @property
    def extra_state_attributes(self) -> dict:
        hub = self.hub
        return {
            "integration": DOMAIN, "calls": hub.calls(), "current": hub.engine.current(), "names": hub.names, "learning": hub.engine.learner.report(),
            "choices": sorted((k for k in hub.appliances if k != "unknown"), key=lambda k: hub.names[k].casefold()) + ["unknown"],
        }


class Accuracy(Base, SensorEntity):
    """Share of right guesses, always judged before the answer was learnt."""

    _attr_icon = "mdi:school"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, hub: Hub) -> None:
        super().__init__(hub, "accuracy")

    @property
    def native_value(self) -> int | None:
        return self.hub.engine.learner.report()["accuracy"]

    @property
    def extra_state_attributes(self) -> dict:
        r = self.hub.engine.learner.report()
        return {k: r[k] for k in ("answers", "automatic", "judged_on")}
