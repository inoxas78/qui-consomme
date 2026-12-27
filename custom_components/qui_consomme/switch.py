"""Pause or resume the questions."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import QuiConsommeEntry
from .entity import Base
from .hub import Hub


async def async_setup_entry(hass: HomeAssistant, entry: QuiConsommeEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([Questions(entry.runtime_data)])


class Questions(Base, SwitchEntity):
    _attr_icon = "mdi:cellphone-message"

    def __init__(self, hub: Hub) -> None:
        super().__init__(hub, "questions")

    @property
    def is_on(self) -> bool:
        return self.hub.asking

    async def _set(self, on: bool) -> None:
        self.hub.asking = on
        await self.hub._save()
        self.hub.refresh()

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)
