"""The copy of the cards that a page opened during the start can already load."""
from unittest.mock import patch

from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.qui_consomme.const import DOMAIN

OTHER = {"id": "a", "type": "module", "url": "/local/other-card.js?v=3"}


async def start(hass, hass_storage, items):
    hass_storage["lovelace_resources"] = {"version": 1, "key": "lovelace_resources", "data": {"items": items}}
    hass.states.async_set("sensor.house", "300", {"unit_of_measurement": "W", "device_class": "power"})
    entry = MockConfigEntry(domain=DOMAIN, options={"house_power": "sensor.house"})
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "http", {})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def urls(hass):
    return [r["url"] for r in hass.data[LOVELACE_DATA].resources.async_items()]


async def test_installed_then_removed_without_touching_the_others(hass, hass_storage, www):
    entry = await start(hass, hass_storage, [OTHER])
    file = www / DOMAIN / "cards.js"
    assert "qui-consomme-card" in file.read_text()
    assert urls(hass)[0] == OTHER["url"] and len(urls(hass)) == 2 and urls(hass)[1].startswith("/local/qui_consomme/cards.js?v=")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(urls(hass)) == 2                                             # not added twice
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert urls(hass) == [OTHER["url"]] and not file.parent.exists()


async def test_an_update_changes_the_address(hass, hass_storage, www):
    old = {"id": "b", "type": "module", "url": "/local/qui_consomme/cards.js?v=0.0.1"}
    (www / DOMAIN).mkdir()
    (www / DOMAIN / "cards.js").write_text("old")
    entry = await start(hass, hass_storage, [OTHER, old, {**old, "id": "c"}])
    assert len(urls(hass)) == 2 and not urls(hass)[1].endswith("=0.0.1")
    assert (www / DOMAIN / "cards.js").read_text() != "old"
    await hass.config_entries.async_unload(entry.entry_id)


async def test_no_www_folder_yet(hass, hass_storage, www):
    www.rmdir()
    entry = await start(hass, hass_storage, [])
    assert urls(hass) == [] and (www / DOMAIN / "cards.js").is_file()       # served and listed after the next start
    await hass.config_entries.async_unload(entry.entry_id)


async def test_a_read_only_folder_does_not_stop_the_integration(hass, hass_storage, www):
    with patch("custom_components.qui_consomme.cards._copy", side_effect=PermissionError("read only")):
        entry = await start(hass, hass_storage, [OTHER])
    assert entry.runtime_data and urls(hass) == [OTHER["url"]]
    await hass.config_entries.async_unload(entry.entry_id)
