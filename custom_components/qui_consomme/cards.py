"""Cards that also show on a page opened while Home Assistant is still starting.

An integration announces its cards when it is set up. A tablet that reloads its page before that never hears of them.
The www folder and the list of dashboard resources are there much earlier: keep a copy of the cards in them.
"""

from __future__ import annotations

import logging
from pathlib import Path
import shutil

from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
SOURCE = Path(__file__).parent / "frontend" / "cards.js"
LOCAL_URL = f"/local/{DOMAIN}/cards.js"


def _copy(www: Path) -> bool:
    """Copy the cards. False when Home Assistant started without a www folder: it is only served after a restart."""
    served = www.is_dir()
    target = www / DOMAIN / "cards.js"
    data = SOURCE.read_bytes()
    if not target.is_file() or target.read_bytes() != data:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return served


async def _resources(hass: HomeAssistant) -> tuple[ResourceStorageCollection | None, list[dict]]:
    """The dashboard resources, and ours among them. None when they are written by hand in YAML."""
    data = hass.data.get(LOVELACE_DATA)
    if data is None or not isinstance(data.resources, ResourceStorageCollection):
        return None, []
    await data.resources.async_get_info()       # loads them: writing before that would erase the others
    return data.resources, [r for r in data.resources.async_items() if r["url"].split("?")[0] == LOCAL_URL]


async def async_install(hass: HomeAssistant, version: str) -> None:
    """Best effort: without it, the cards still work once Home Assistant has started."""
    resources, ours = await _resources(hass)
    if resources is None:
        return
    try:
        if not await hass.async_add_executor_job(_copy, Path(hass.config.path("www"))):
            return
        url = f"{LOCAL_URL}?v={version}"
        if not ours:
            await resources.async_create_item({"res_type": "module", "url": url})
            return
        if ours[0]["url"] != url:
            await resources.async_update_item(ours[0]["id"], {"url": url})
        for extra in ours[1:]:
            await resources.async_delete_item(extra["id"])
    except (OSError, HomeAssistantError) as err:
        _LOGGER.warning("The cards could not be copied to the www folder: %s", err)


async def async_uninstall(hass: HomeAssistant) -> None:
    """Leave nothing behind."""
    resources, ours = await _resources(hass)
    for item in ours:
        await resources.async_delete_item(item["id"])
    await hass.async_add_executor_job(lambda: shutil.rmtree(hass.config.path("www", DOMAIN), ignore_errors=True))
