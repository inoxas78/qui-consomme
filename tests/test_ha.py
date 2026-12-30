"""Inside Home Assistant: setup, question, answer, options."""

from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, async_mock_service

from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.qui_consomme.const import DOMAIN
from custom_components.qui_consomme.hub import number

OPTIONS = {"house_power": "sensor.house", "kitchen_presence": "binary_sensor.kitchen", "notify": ["mobile_app_phone"],
           "person": "person.me", "ask_from": 0, "ask_to": 24, "ask_max": 5, "fixed_price": 0.2, "custom_appliances": ["Four à poterie=other"]}


@pytest.fixture
async def hub(recorder_mock, hass):
    hass.states.async_set("sensor.house", "300", {"unit_of_measurement": "W", "device_class": "power"})
    hass.states.async_set("binary_sensor.kitchen", "off")
    hass.states.async_set("person.me", "home")
    entry = MockConfigEntry(domain=DOMAIN, options=OPTIONS)
    entry.add_to_hass(hass)
    with patch("custom_components.qui_consomme.add_extra_js_url"):
        assert await async_setup_component(hass, "http", {})
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield entry.runtime_data
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def run(hass, freezer, seconds, watts):
    for i in range(seconds // 10):
        freezer.tick(10)
        hass.states.async_set("sensor.house", str(watts + i % 3), {"unit_of_measurement": "W"})
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()


async def test_question_answer_learning(hass, freezer, hub):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    await run(hass, freezer, 900, 300)
    assert int(hass.states.get("sensor.qui_consomme_right_now").state) == pytest.approx(300, abs=3)
    await run(hass, freezer, 200, 3300)
    assert len(sent) == 1
    actions = sent[0].data["data"]["actions"]
    assert len(actions) <= 10 and actions[2]["action"].endswith("|unknown")
    ident = hub.question["id"]
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"QC|{ident}|Four à poterie"})
    await hass.async_block_till_done()
    assert hass.states.get("select.qui_consomme_what_is_running").state == "Four à poterie"
    await run(hass, freezer, 400, 300)
    calls = hass.states.get("sensor.qui_consomme_draws_to_identify")
    assert calls.state == "0" and calls.attributes["calls"][0]["answer"] == "Four à poterie"
    assert calls.attributes["learning"]["answers"] == 1
    await hass.services.async_call(DOMAIN, "clear_answer", {"id": ident}, blocking=True)
    assert hub.engine.learner.report()["answers"] == 0


async def test_no_question_when_away_or_paused(hass, freezer, hub):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    hass.states.async_set("person.me", "not_home")
    await run(hass, freezer, 900, 300)
    await run(hass, freezer, 200, 3300)
    assert not sent


async def test_foreign_actions_and_unknown_appliances(hass, hub):
    for a in ("REPLY", "QC|abc|hob", "QC|1|<script>", None):
        hass.bus.async_fire("mobile_app_notification_action", {"action": a})
    await hass.async_block_till_done()
    with pytest.raises(Exception, match="nope"):
        await hass.services.async_call(DOMAIN, "answer", {"id": 1, "appliance": "nope"}, blocking=True)


async def test_test_question_is_not_learnt(hass, hub):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    await hass.services.async_call(DOMAIN, "test_question", {}, blocking=True)
    await hub.async_answer(hub.question["id"], "hob")
    assert sent and not hub.engine.learner.samples


def sensor(hass, entity, value, name, unit="W", cls="power"):
    hass.states.async_set(entity, value, {"unit_of_measurement": unit, "device_class": cls, "friendly_name": name})


def suggested(form, key):
    return next(k.description.get("suggested_value") for k in form["data_schema"].schema if k == key)


async def test_setup_questionnaire(hass):
    sensor(hass, "sensor.house", "1500", "House consumption")
    sensor(hass, "sensor.a", "300", "Washing machine")
    sensor(hass, "sensor.b", "5", "Mystery plug")
    configure = hass.config_entries.flow.async_configure
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert suggested(r, "house_power") == "sensor.house"
    with patch("custom_components.qui_consomme.async_setup", return_value=True), patch("custom_components.qui_consomme.async_setup_entry", return_value=True):
        r = await configure(r["flow_id"], {"house_power": "sensor.gone"})
        assert r["errors"] == {"house_power": "no_value"}
        r = await configure(r["flow_id"], {"house_power": "sensor.house"})
        assert r["step_id"] == "measured" and suggested(r, "laundry") == ["sensor.a"] and r["description_placeholders"]["left"] == "Mystery plug"
        r = await configure(r["flow_id"], {"laundry": ["sensor.a"], "cooking": ["sensor.a"]})
        assert "same_sensor" in r["errors"].values()
        r = await configure(r["flow_id"], {"laundry": ["sensor.a", "sensor.house"]})
        assert r["errors"] == {"laundry": "same_sensor"}
        r = await configure(r["flow_id"], {"laundry": ["sensor.a"]})
        r = await configure(r["flow_id"], {"cold_water_flow": "sensor.gone"})
        assert r["errors"] == {"cold_water_flow": "no_value"}
        r = await configure(r["flow_id"], {})
        r = await configure(r["flow_id"], {"fixed_price": 0.2})
        r = await configure(r["flow_id"], {"ask_from": 22, "ask_to": 8, "ask_max": 3})
        assert r["errors"] == {"ask_to": "hours"}
        r = await configure(r["flow_id"], {"ask_from": 8, "ask_to": 22, "ask_max": 3})
        assert r["step_id"] == "check" and r["last_step"]
        summary = r["description_placeholders"]["summary"]
        assert "1500 W" in summary and "1 sensors, 300 W" in summary and "⚠️" not in summary
        r = await configure(r["flow_id"], {})
        assert r["type"] is FlowResultType.CREATE_ENTRY
        assert r["options"] == {"house_power": "sensor.house", "laundry": ["sensor.a"], "fixed_price": 0.2, "ask_from": 8, "ask_to": 22, "ask_max": 3, "new_sensors": "ask"}
        o = await hass.config_entries.options.async_init(r["result"].entry_id)
        assert o["step_id"] == "init" and suggested(o, "house_power") == "sensor.house"
        for data in ({"house_power": "sensor.house"}, {}, {}, {}, {"ask_from": 8, "ask_to": 22, "ask_max": 0}, {}):
            o = await hass.config_entries.options.async_configure(o["flow_id"], data)
        assert o["type"] is FlowResultType.CREATE_ENTRY and "fixed_price" not in o["data"]


async def test_check_warns_about_double_counting(hass):
    sensor(hass, "sensor.house", "200", "House consumption")
    sensor(hass, "sensor.a", "2000", "Oven")
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    for data in ({"house_power": "sensor.house"}, {"cooking": ["sensor.a"]}, {}, {}, {"ask_from": 7, "ask_to": 23, "ask_max": 5}):
        r = await hass.config_entries.flow.async_configure(r["flow_id"], data)
    assert "⚠️" in r["description_placeholders"]["summary"]


async def test_late_answer_corrects_the_right_hour(hass, freezer, hub):
    await run(hass, freezer, 900, 300)
    await run(hass, freezer, 600, 3300)
    await run(hass, freezer, 700, 300)
    call = hub.engine.calls[-1]
    assert call["category"] == "other"
    done = []
    old = "sensor.qui_consomme_other"
    with (
        patch("custom_components.qui_consomme.hub.statistics_during_period", return_value={old: [{"change": 0.2}, {"change": 0.1}]}),
        patch("homeassistant.components.recorder.Recorder.async_adjust_statistics", side_effect=lambda i, t, v, u: done.append((i, round(v, 3)))),
    ):
        change = hub.engine.answer(call["id"], "dryer", "laundry")
        await hub._correct(change)
    # only 0.3 kWh was recorded there: never move more
    assert done == [(old, -0.3), ("sensor.qui_consomme_laundry_dishes", 0.3)]
    assert call["category"] == "laundry"


def test_units(hass=None):
    from homeassistant.core import State

    def n(v, u):
        return number(State("sensor.x", v, {"unit_of_measurement": u}))

    assert n("1.5", "kW") == 1500 and n("250", "Wh") == 0.25 and n("16.5", "c€/kWh") == pytest.approx(0.165)
    assert n("0.2", "€/kWh") == 0.2 and n("0.12", "m³/h") == pytest.approx(2) and n("unavailable", "W") is None and n("nan", "W") is None


async def test_the_card_knows_the_chosen_sensors(recorder_mock, hass):
    sensor(hass, "sensor.house", "1500", "House")
    sensor(hass, "sensor.heater", "487", "Room heater")
    options = {"house_power": "sensor.house", "heating": ["sensor.heater"], "ac_energy_meters": ["sensor.ac_energy"], "ask_from": 7, "ask_to": 23, "ask_max": 5}
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    with patch("custom_components.qui_consomme.add_extra_js_url"):
        assert await async_setup_component(hass, "http", {})
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    a = hass.states.get("sensor.qui_consomme_right_now").attributes
    assert a["sources"] == {"heating": ["sensor.heater"]} and a["meters"] == ["sensor.ac_energy"]
    # the network card draws every entity the analysis reads, and nothing else
    assert [(x["e"], x["u"]) for x in a["inputs"]] == [("sensor.house", "total"), ("sensor.heater", "heating"), ("sensor.ac_energy", "heating")]
    assert a["phones"] == [] and a["slow"] == {} and a["answers"] == 0
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_the_past_is_read_again(recorder_mock, hass, freezer):
    from homeassistant.components.recorder import get_instance

    def heater(watts):
        hass.states.async_set("sensor.heater", str(watts), {"unit_of_measurement": "W", "device_class": "power"})

    hass.states.async_set("sensor.house", "300", {"unit_of_measurement": "W"})
    heater(0)
    hass.states.async_set("person.a", "not_home")
    entry = MockConfigEntry(domain=DOMAIN, options={"house_power": "sensor.house", "heating": ["sensor.heater"], "ask_from": 0, "ask_to": 24, "ask_max": 5})
    entry.add_to_hass(hass)
    with patch("custom_components.qui_consomme.add_extra_js_url"):
        assert await async_setup_component(hass, "http", {})
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hub = entry.runtime_data
    assert hub._reviewed == 1 and hub.read()["empty"] is True            # a new home has no past to read
    await run(hass, freezer, 900, 300)
    await run(hass, freezer, 400, 1500)
    heater(1200)
    await run(hass, freezer, 500, 1500)
    call = next(c for c in hub.engine.calls)
    assert call["proof"] == "late" and call["category"] == "heating"
    # what version 0.3.0 would have kept, with the "I don't know" of its owner
    call.update(category="cooking", proof=None, answer="unknown", rule="daytime")
    hub.engine.slow.clear()
    await get_instance(hass).async_block_till_done()
    out = await hass.services.async_call(DOMAIN, "review", {}, blocking=True, return_response=True)
    assert out["read"] == 1 and out["corrected"] == 1 and out["kwh"] > 0.1
    assert call["category"] == "heating" and call["proof"] == "late" and call["answer"] is None
    # a real answer is never touched
    call.update(category="cooking", proof=None, answer="hob")
    assert (await hub.async_review())["read"] == 0 and call["category"] == "cooking"
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_missing_costs_are_filled_once(hass, hub):
    from datetime import timedelta

    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.models import StatisticMeanType
    from homeassistant.components.recorder.statistics import async_import_statistics, statistics_during_period

    end = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    hours = [end - timedelta(hours=h) for h in (5, 4, 3, 2)]
    energy, cost = "sensor.qui_consomme_heating_cooling", "sensor.qui_consomme_heating_cooling_cost"
    assert hass.states.get(energy) and hass.states.get(cost)
    for entity, unit, unit_class, sums in ((energy, "kWh", "energy", (0, 2, 5, 6)), (cost, hass.config.currency, None, (0, 0, 0, 0.5))):
        meta = {"mean_type": StatisticMeanType.NONE, "has_sum": True, "name": None, "source": "recorder", "statistic_id": entity,
                "unit_of_measurement": unit, "unit_class": unit_class}
        async_import_statistics(hass, meta, [{"start": h, "state": s, "sum": s} for h, s in zip(hours, sums)])
    rec = get_instance(hass)
    await rec.async_block_till_done()
    out = await hass.services.async_call(DOMAIN, "fill_costs", {}, blocking=True, return_response=True)
    assert out == {"hours": 2, "cost": 1.0}                    # 2 + 3 kWh at 0.2; the last hour already had its cost
    await rec.async_block_till_done()
    q = await rec.async_add_executor_job(statistics_during_period, hass, hours[0], None, {cost}, "hour", None, {"sum"})
    assert [round(x["sum"], 2) for x in q[cost]] == [0, 0.4, 1.0, 1.5]
    assert (await hass.services.async_call(DOMAIN, "fill_costs", {}, blocking=True, return_response=True))["hours"] == 0


# -- what the HACS review looks at ------------------------------------------
def test_units_are_converted():
    from homeassistant.core import State

    def read(value, unit):
        return round(number(State("sensor.x", str(value), {"unit_of_measurement": unit})), 3)

    assert read(70, "°F") == 21.111 and read(200, "°C") == 200          # a cold oven is not a hot one
    assert read(1, "gal/min") == 3.785 and read(1, "ft³/min") == 28.317
    assert read(3.6, "MJ") == 1 and read(2, "GWh") == 2e6 and read(1500, "mW") == 1.5


async def test_only_admins_change_the_settings_and_the_past(hass, hub, hass_read_only_user):
    from homeassistant.core import Context
    from homeassistant.exceptions import Unauthorized
    who = Context(user_id=hass_read_only_user.id)
    for service, data in (("add_sensor", {"entity_id": "sensor.a", "use": "laundry"}), ("ignore_sensor", {"entity_id": "sensor.a"}),
                          ("fill_costs", {}), ("review", {}), ("find_sensors", {})):
        with pytest.raises(Unauthorized):
            await hass.services.async_call(DOMAIN, service, data, blocking=True, context=who, return_response=service in ("fill_costs", "review", "find_sensors"))
    # answering stays open to the whole family
    await hass.services.async_call(DOMAIN, "answer", {"id": 1, "appliance": "hob"}, blocking=True, context=who)


async def test_a_silent_meter_is_not_shown_as_live(hass, freezer, hub):
    await run(hass, freezer, 900, 300)
    await run(hass, freezer, 200, 3300)
    assert hub.engine.event
    for i in range(30):
        freezer.tick(10)
        hass.states.async_set("sensor.house", "unavailable")
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    live = hass.states.get("sensor.qui_consomme_right_now")
    assert live.state == "unknown" and not any(live.attributes["watts"].values())
    assert live.attributes["integration"] == DOMAIN                       # the cards still find it
    assert hub.engine.event is None and hub.engine.calls[-1]["seconds"] < 260
    kwh = sum(hub.engine.kwh.values())
    await run(hass, freezer, 60, 300)
    assert int(hass.states.get("sensor.qui_consomme_right_now").state) == pytest.approx(300, abs=3)
    assert sum(hub.engine.kwh.values()) - kwh < 0.01


async def test_a_correction_survives_a_restart(hass, freezer, hub):
    call = {"id": 5, "end": int(dt_util.utcnow().timestamp()), "wh": 800.0, "cost": 0.1}
    hub._move({"call": call, "old": "cooking", "new": "laundry"})
    done = []

    async def correct(self, change):
        done.append((change["old"], change["new"], change["call"]["wh"]))

    with patch("custom_components.qui_consomme.hub.Hub._correct", correct):
        assert await hass.config_entries.async_reload(hub.entry.entry_id)
        await hass.async_block_till_done()
        new = hub.entry.runtime_data
        assert new is not hub and len(new.moves) == 1 and not done
        freezer.tick(500)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
        assert done == [("cooking", "laundry", 800.0)] and not new.moves
        assert await hass.config_entries.async_reload(hub.entry.entry_id)
        await hass.async_block_till_done()
        assert not hub.entry.runtime_data.moves                            # never applied twice


async def test_a_price_in_any_currency(hass, hub):
    """A kWh costs about 30 yen or 40 forints."""
    flow = hass.config_entries.options
    r = await flow.async_init(hub.entry.entry_id)
    field = None
    while field is None:
        if r["type"] is FlowResultType.MENU:
            r = await flow.async_configure(r["flow_id"], {"next_step_id": "costs"})
        fields = {str(k): v for k, v in r["data_schema"].schema.items()}
        field = fields.get("fixed_price")
        if field is None:
            r = await flow.async_configure(r["flow_id"], {str(k): k.description["suggested_value"] for k in r["data_schema"].schema if (k.description or {}).get("suggested_value") is not None})
    assert field(38.5) == 38.5
