"""Support for Everhome covers."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import Any, TypeGuard

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    ACTION_POSITION,
    ACTION_STATE_SET,
    ACTION_STOP,
    COVER_CLOSE_ACTIONS,
    COVER_CLOSED_STATES,
    COVER_OPEN_ACTIONS,
    COVER_OPEN_STATES,
    COVER_SUBTYPES,
    OPPOSITE_COVER_STATE,
)
from .coordinator import EverhomeConfigEntry, EverhomeDataUpdateCoordinator
from .entity import EverhomeEntity, async_setup_platform_entities

_LOGGER = logging.getLogger(__name__)

_DEVICE_CLASS_MAP: dict[str, CoverDeviceClass] = {
    "garagedoor": CoverDeviceClass.GARAGE,
    "blind": CoverDeviceClass.BLIND,
    "curtain": CoverDeviceClass.BLIND,
    "awning": CoverDeviceClass.AWNING,
}

_ICON_MAP: dict[str, str] = {
    "garagedoor": "mdi:garage",
    "blind": "mdi:blinds",
    "curtain": "mdi:curtains",
    "awning": "mdi:awning-outline",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EverhomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Everhome covers based on a config entry."""
    async_setup_platform_entities(
        entry, async_add_entities, COVER_SUBTYPES, EverhomeCover
    )


def _is_number(value: Any) -> TypeGuard[float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class EverhomeCover(EverhomeEntity, CoverEntity):
    """Representation of an Everhome cover.

    Most covers only report "up"/"down" (or "out"/"in" for awnings) and can't
    stop at a position. A position request is still accepted for them and turned
    into a full open or close by its direction (see async_set_cover_position),
    because voice assistants such as Alexa via Matter send "raise"/"lower" as
    relative position changes. Covers with feedback also report a position, and
    can be sent to one if they list the "position" action.
    """

    # everHome can't see a cover moved by a remote or wall switch, so its state
    # may be stale; keep open and close available at all times.
    _attr_assumed_state = True
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(
        self,
        coordinator: EverhomeDataUpdateCoordinator,
        device_id: int,
        device_data: dict[str, Any],
    ) -> None:
        """Initialize the cover."""
        super().__init__(coordinator, device_id, device_data)
        subtype = device_data.get("subtype", "shutter")
        self._attr_device_class = _DEVICE_CLASS_MAP.get(
            subtype, CoverDeviceClass.SHUTTER
        )
        self._attr_icon = _ICON_MAP.get(subtype, "mdi:window-shutter")

    @property
    def _position_max(self) -> float:
        """Return the device's position value for fully open."""
        value = self.actions.get(ACTION_POSITION, {}).get("value_max")
        return value if _is_number(value) and value > 0 else 100

    @property
    def _reported_position(self) -> int | None:
        """Return states.position in percent (0 = closed), if there is one."""
        value = self.states.get("position")
        if not _is_number(value):
            return None
        return max(0, min(100, round(value / self._position_max * 100)))

    @property
    def is_closed(self) -> bool | None:
        """Return if the cover is closed, or None if the state is unknown."""
        if (position := self._reported_position) is not None:
            return position == 0
        general = self.states.get("general")
        if general in COVER_CLOSED_STATES:
            return True
        if general in COVER_OPEN_STATES:
            return False
        return None

    @property
    def current_cover_position(self) -> int | None:
        """Return the reported position, else 100 (open) or 0 (closed)."""
        if (position := self._reported_position) is not None:
            return position
        closed = self.is_closed
        if closed is None:
            return None
        return 0 if closed else 100

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the cover."""
        await self._async_move(self._open_action)

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the cover."""
        await self._async_move(self._close_action)

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Stop the cover."""
        await self._async_execute(ACTION_STOP)

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        """Move to the position, or fully open/closed in its direction.

        Without a "position" action the cover can't stop at a position, so a
        target above the current position opens the cover and a target below
        closes it; 100 always opens and 0 always closes. With an unknown state,
        50 and above opens.
        """
        position: int = kwargs[ATTR_POSITION]
        if ACTION_POSITION in self.actions:
            value = round(position / 100 * self._position_max)
            await self._async_execute(ACTION_POSITION, {ACTION_POSITION: value})
            return

        current = self.current_cover_position
        if position >= 100:
            action = self._open_action
        elif position <= 0:
            action = self._close_action
        elif current is None:
            action = self._open_action if position >= 50 else self._close_action
        elif position > current:
            action = self._open_action
        elif position < current:
            action = self._close_action
        else:
            return
        await self._async_move(action)

    @property
    def _open_action(self) -> str:
        default = "out" if self.device_data.get("subtype") == "awning" else "up"
        return self._listed_action(COVER_OPEN_ACTIONS, default)

    @property
    def _close_action(self) -> str:
        default = "in" if self.device_data.get("subtype") == "awning" else "down"
        return self._listed_action(COVER_CLOSE_ACTIONS, default)

    def _listed_action(self, candidates: Iterable[str], default: str) -> str:
        """Return the first candidate the device lists, else the default."""
        actions = self.actions
        return next((key for key in candidates if key in actions), default)

    async def _async_move(self, action: str) -> None:
        """Open or close, even if everHome's stored state already matches.

        everHome seems to skip a command that matches the state it has stored,
        which can be wrong (#22). If the device lists "state-set", flip the
        stored state first so that the command isn't skipped.
        """
        if (
            self.states.get("general") == action
            and action in OPPOSITE_COVER_STATE
            and ACTION_STATE_SET in self.actions
        ):
            try:
                await self.coordinator.execute_device_action(
                    self._device_id,
                    ACTION_STATE_SET,
                    {"statekey": "general", "set": OPPOSITE_COVER_STATE[action]},
                )
            except HomeAssistantError as err:
                # Still send the command: that's what happened without this step
                _LOGGER.warning("Could not reset everHome's stored state: %s", err)
        await self._async_execute(action)

    async def _async_execute(
        self, action: str, params: dict[str, Any] | None = None
    ) -> None:
        await self.coordinator.execute_device_action(self._device_id, action, params)
        await self.coordinator.async_request_refresh()
