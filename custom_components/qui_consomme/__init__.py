"""Qui Consomme: who is using the electricity right now?"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .cards import SOURCE, async_install, async_uninstall
from .const import DOMAIN, MEASURED
from .hub import Hub

PLATFORMS = [Platform.SENSOR, Platform.SELECT, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_URL = f"/{DOMAIN}/cards.js"

type QuiConsommeEntry = ConfigEntry[Hub]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the cards and register the services."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(SOURCE), False)]
    )
    version = (await async_get_integration(hass, DOMAIN)).version
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")

    def hub() -> Hub:
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            return entry.runtime_data
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")

    async def answer(call: ServiceCall) -> None:
        await hub().async_answer(call.data["id"], call.data["appliance"])

    async def clear(call: ServiceCall) -> None:
        await hub().async_clear(call.data["id"])

    async def test(call: ServiceCall) -> None:
        await hub().async_test_question()

    async def review(call: ServiceCall) -> dict:
        return await hub().async_review()

    async def fill_costs(call: ServiceCall) -> dict:
        return await hub().async_fill_costs()

    async def add_sensor(call: ServiceCall) -> None:
        await hub().new.async_add(call.data["entity_id"], call.data.get("use"))

    async def ignore_sensor(call: ServiceCall) -> None:
        await hub().new.async_ignore(call.data["entity_id"])

    async def find_sensors(call: ServiceCall) -> dict:
        return {"found": await hub().new.async_find()}

    ident = vol.All(vol.Coerce(int), vol.Range(min=1))
    hass.services.async_register(DOMAIN, "answer", answer, vol.Schema({vol.Required("id"): ident, vol.Required("appliance"): cv.string}))
    hass.services.async_register(DOMAIN, "clear_answer", clear, vol.Schema({vol.Required("id"): ident}))
    hass.services.async_register(DOMAIN, "test_question", test)
    # they change the settings or the recorded past: administrators only
    async_register_admin_service(hass, DOMAIN, "review", review, supports_response=SupportsResponse.OPTIONAL)
    async_register_admin_service(hass, DOMAIN, "add_sensor", add_sensor, vol.Schema({vol.Required("entity_id"): cv.entity_id, vol.Optional("use"): vol.In(MEASURED)}))
    async_register_admin_service(hass, DOMAIN, "ignore_sensor", ignore_sensor, vol.Schema({vol.Required("entity_id"): cv.entity_id}))
    async_register_admin_service(hass, DOMAIN, "fill_costs", fill_costs, supports_response=SupportsResponse.OPTIONAL)
    async_register_admin_service(hass, DOMAIN, "find_sensors", find_sensors, supports_response=SupportsResponse.OPTIONAL)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: QuiConsommeEntry) -> bool:
    entry.runtime_data = hub = Hub(hass, entry)
    await hub.async_load()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    hub.start()
    await async_install(hass, str((await async_get_integration(hass, DOMAIN)).version))
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: QuiConsommeEntry) -> None:
    if entry.runtime_data.live_change:      # an appliance added on the fly: already taken into account
        entry.runtime_data.live_change = False
        return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: QuiConsommeEntry) -> bool:
    if ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_stop()
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: QuiConsommeEntry) -> None:
    await Hub(hass, entry).store.async_remove()
    await async_uninstall(hass)
