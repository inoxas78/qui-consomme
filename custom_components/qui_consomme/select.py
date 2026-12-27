"""Answer the pending question from Home Assistant."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import QuiConsommeEntry
from .const import DOMAIN
from .entity import Base
from .hub import Hub


async def async_setup_entry(hass: HomeAssistant, entry: QuiConsommeEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([Answer(entry.runtime_data)])


class Answer(Base, SelectEntity):
    _attr_icon = "mdi:comment-question"

    def __init__(self, hub: Hub) -> None:
        super().__init__(hub, "answer")
        self._keys = {hub.names[k]: k for k in hub.appliances}
        self._attr_options = list(self._keys)

    @property
    def current_option(self) -> str | None:
        q = self.hub.question
        return self.hub.names.get(q["answer"]) if q and q["answer"] else None

    @property
    def extra_state_attributes(self) -> dict:
        q = self.hub.question
        return {k: q[k] for k in ("id", "watts", "since", "test")} | {"guess": self.hub.names.get(q["guess"])} if q else {}

    async def async_select_option(self, option: str) -> None:
        if not self.hub.question:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_question")
        await self.hub.async_answer(self.hub.question["id"], self._keys[option])
