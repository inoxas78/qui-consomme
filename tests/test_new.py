"""Appliances set up after the installation: asked once, added live, never counted twice."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, async_mock_service

from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.qui_consomme.const import DOMAIN
from custom_components.qui_consomme.suggest import Item, sort_new


def test_sorting():
    def i(e, name, platform="shelly", **k):
        return Item(e, name, "power", "W", platform, None, k.pop("device", e), k.pop("value", 5.0), **k)

    out = sort_new([
        i("sensor.a", "Sèche-linge"), i("sensor.b", "Prise mystère"), i("sensor.c", "Solar inverter"), i("sensor.d", "Battery power"),
        i("sensor.e", "Lampadaire power", "powercalc", source="light.e"), i("sensor.f", "All light power", "powercalc", group=True),
        i("sensor.g", "Sum", "template"), i("sensor.h1", "Relay 1", device="two"), i("sensor.h2", "Relay 2", device="two"),
        i("sensor.k", "Lamp power", "powercalc", source="light.k", device="plug"), i("sensor.j", "TV plug", device="plug"),
    ])
    assert out == {"sensor.a": ("laundry", True), "sensor.b": (None, False), "sensor.e": ("lighting", True), "sensor.h1": (None, False),
                   "sensor.h2": (None, False), "sensor.j": ("multimedia", True)}


def power(hass, entity, watts, name, **attributes):
    hass.states.async_set(entity, str(watts), {"unit_of_measurement": "W", "device_class": "power", "friendly_name": name, **attributes})


def register(hass, unique, name, platform="shelly", watts=5, device=None, **attributes):
    e = er.async_get(hass).async_get_or_create("sensor", platform, unique, suggested_object_id=unique, original_device_class="power", device_id=device)
    if watts is not None:
        power(hass, e.entity_id, watts, name, **attributes)
    return e.entity_id


@pytest.fixture
def options():
    return {"house_power": "sensor.house", "notify": ["mobile_app_phone"], "ask_from": 0, "ask_to": 24, "ask_max": 5}


async def wait(hass, freezer, seconds):
    for _ in range(seconds // 30):
        freezer.tick(timedelta(seconds=30))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()


async def home(hass, freezer, options):
    power(hass, "sensor.house", 500, "House")
    register(hass, "old_plug", "Old TV plug")
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    with patch("custom_components.qui_consomme.add_extra_js_url"):
        assert await async_setup_component(hass, "http", {})
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await wait(hass, freezer, 240)
    return entry


async def close(hass, entry):
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_ask_then_add_from_the_phone(recorder_mock, hass, freezer, options):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await home(hass, freezer, options)
    hub = entry.runtime_data
    await wait(hass, freezer, 300)
    assert not sent and not hub.new.pending                  # what was already there is never brought up
    e = register(hass, "dryer", "Sèche-linge", watts=2100)
    await wait(hass, freezer, 60)
    assert not sent                                          # the integration may still be creating its entities
    await wait(hass, freezer, 180)
    assert len(sent) == 1 and hub.new.pending[e]["use"] == "laundry"
    assert sent[0].data["data"]["actions"][0]["action"] == f"QCN|{e}|laundry"
    live = hass.states.get("sensor.qui_consomme_right_now").attributes
    assert live["pending"] == [{"e": e, "use": "laundry"}]
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"QCN|{e}|laundry"})
    await hass.async_block_till_done()
    assert entry.options["laundry"] == [e] and not hub.new.pending
    assert entry.runtime_data is hub and not hub.live_change  # nothing was restarted
    await wait(hass, freezer, 60)
    live = hass.states.get("sensor.qui_consomme_right_now").attributes
    assert live["sources"]["laundry"] == [e] and live["watts"]["laundry"] > 0
    await wait(hass, freezer, 300)
    assert len(sent) == 1
    # the settings screen still reloads everything
    hass.config_entries.async_update_entry(entry, options={**entry.options, "ask_max": 1})
    await hass.async_block_till_done()
    assert entry.runtime_data is not hub
    await close(hass, entry)


async def test_several_at_once_make_one_message(recorder_mock, hass, freezer, options):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await home(hass, freezer, options)
    lamps = [register(hass, f"lamp_{i}", f"Lampe {i}", "powercalc", source_entity=f"light.lamp_{i}") for i in range(6)]
    register(hass, "all_light_power", "All light power", "powercalc", is_group=True)
    await wait(hass, freezer, 240)
    assert len(sent) == 1 and set(entry.runtime_data.new.pending) == set(lamps)
    hass.bus.async_fire("mobile_app_notification_action", {"action": "QCN|*|add"})
    await hass.async_block_till_done()
    assert set(entry.options["lighting"]) == set(lamps)
    await close(hass, entry)


async def test_automatic_only_when_sure(recorder_mock, hass, freezer, options):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await home(hass, freezer, {**options, "new_sensors": "auto"})
    lamp = register(hass, "floor_lamp", "Lampadaire", "powercalc", source_entity="light.floor")
    odd = register(hass, "odd", "Prise mystère")
    await wait(hass, freezer, 240)
    assert entry.options["lighting"] == [lamp] and list(entry.runtime_data.new.pending) == [odd]
    assert len(sent) == 2
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"QCN|{lamp}|undo"})
    await hass.async_block_till_done()
    assert "lighting" not in entry.options
    await hass.services.async_call(DOMAIN, "add_sensor", {"entity_id": odd, "use": "cooking"}, blocking=True)
    assert entry.options["cooking"] == [odd] and not entry.runtime_data.new.pending
    await close(hass, entry)


async def test_nothing_is_counted_twice(recorder_mock, hass, freezer, options):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    cfg = MockConfigEntry(domain="shelly")
    cfg.add_to_hass(hass)
    plug = dr.async_get(hass).async_get_or_create(config_entry_id=cfg.entry_id, identifiers={("shelly", "x")}).id
    tv = register(hass, "tv", "TV", device=plug)
    total = register(hass, "all_light_power", "All light power", "powercalc", is_group=True)
    entry = await home(hass, freezer, {**options, "multimedia": [tv], "lighting": [total]})
    register(hass, "tv_estimate", "TV", "powercalc", device=plug, source_entity="media_player.tv")
    register(hass, "lamp", "Lampe", "powercalc", source_entity="light.lamp")
    register(hass, "solar", "Solar inverter")
    await wait(hass, freezer, 240)
    assert not sent and not entry.runtime_data.new.pending
    await close(hass, entry)


async def test_after_a_restart_and_with_the_option_off(recorder_mock, hass, freezer, options):
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await home(hass, freezer, options)
    await hass.config_entries.async_unload(entry.entry_id)
    e = register(hass, "washer", "Washing machine", watts=None)      # installed while we were stopped, silent at first
    with patch("custom_components.qui_consomme.add_extra_js_url"):
        assert await hass.config_entries.async_setup(entry.entry_id)
    await wait(hass, freezer, 420)
    assert not sent
    power(hass, e, 3, "Washing machine")
    await wait(hass, freezer, 90)
    assert len(sent) == 1
    await hass.services.async_call(DOMAIN, "ignore_sensor", {"entity_id": e}, blocking=True)
    assert not entry.runtime_data.new.pending
    out = await hass.services.async_call(DOMAIN, "find_sensors", {}, blocking=True, return_response=True)
    assert out == {"found": 2} and len(sent) == 1            # asked by hand: old and ignored ones, on the card only
    hass.config_entries.async_update_entry(entry, options={**entry.options, "new_sensors": "off"})
    await hass.async_block_till_done()
    register(hass, "fridge", "Fridge")
    await wait(hass, freezer, 240)
    assert len(sent) == 1 and len(entry.runtime_data.new.pending) == 2
    await close(hass, entry)


def test_cards_leave_the_names_home_assistant_writes():
    """Home Assistant sets these properties on every card: a method of that name would vanish."""
    import re
    from pathlib import Path
    js = (Path(__file__).parent.parent / "custom_components/qui_consomme/frontend/cards.js").read_text()
    methods = set(re.findall(r"^  (\w+)\([^)]*\) \{", js, re.M))
    assert "arrange" in methods
    assert not methods & {"layout", "preview", "editMode", "isPanel", "lovelace", "narrow", "index", "config"}
