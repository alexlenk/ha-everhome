"""Tests for Everhome covers."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

import pytest
from homeassistant.components.cover import (
    ATTR_CURRENT_POSITION,
    CoverDeviceClass,
    CoverEntityFeature,
)
from homeassistant.const import (
    ATTR_ASSUMED_STATE,
    ATTR_DEVICE_CLASS,
    ATTR_ENTITY_ID,
    ATTR_ICON,
    ATTR_SUPPORTED_FEATURES,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.everhome.const import DOMAIN

from .conftest import DEVICE_URL, execute_url, make_device


@pytest.mark.usefixtures("setup_integration")
async def test_cover_states_and_attributes(hass: HomeAssistant) -> None:
    """States map from states.general; awnings use out/in."""
    shutter = hass.states.get("cover.kinderzimmer")
    assert shutter.state == "open"  # general "up"
    assert shutter.attributes[ATTR_CURRENT_POSITION] == 100
    assert shutter.attributes[ATTR_DEVICE_CLASS] == CoverDeviceClass.SHUTTER
    assert shutter.attributes[ATTR_ICON] == "mdi:window-shutter"
    assert shutter.attributes[ATTR_ASSUMED_STATE] is True
    assert shutter.attributes[ATTR_SUPPORTED_FEATURES] == (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    awning = hass.states.get("cover.terrasse")
    assert awning.state == "closed"  # general "in" = retracted
    assert awning.attributes[ATTR_CURRENT_POSITION] == 0
    assert awning.attributes[ATTR_DEVICE_CLASS] == CoverDeviceClass.AWNING

    garage = hass.states.get("cover.garage")
    assert garage.state == "closed"
    assert garage.attributes[ATTR_DEVICE_CLASS] == CoverDeviceClass.GARAGE
    assert garage.attributes[ATTR_ICON] == "mdi:garage"


@pytest.mark.parametrize(
    ("subtype", "general", "state", "device_class", "icon"),
    [
        ("awning", "out", "open", CoverDeviceClass.AWNING, "mdi:awning-outline"),
        ("blind", "down", "closed", CoverDeviceClass.BLIND, "mdi:blinds"),
        ("curtain", "up", "open", CoverDeviceClass.BLIND, "mdi:curtains"),
        ("shutter", None, "unknown", CoverDeviceClass.SHUTTER, "mdi:window-shutter"),
        ("shutter", "on", "unknown", CoverDeviceClass.SHUTTER, "mdi:window-shutter"),
    ],
)
async def test_cover_state_mapping(
    hass: HomeAssistant,
    application_credentials: None,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    subtype: str,
    general: str | None,
    state: str,
    device_class: CoverDeviceClass,
    icon: str,
) -> None:
    """Each subtype gets its device class/icon; unknown states stay unknown."""
    states = {"general": general} if general else {}
    aioclient_mock.get(DEVICE_URL, json=[make_device(1, subtype, "Test", states)])
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    entity = hass.states.get("cover.test")
    assert entity.state == state
    assert entity.attributes[ATTR_DEVICE_CLASS] == device_class
    assert entity.attributes[ATTR_ICON] == icon
    if state == "unknown":
        assert ATTR_CURRENT_POSITION not in entity.attributes


@pytest.mark.parametrize(
    ("service", "action"),
    [("open_cover", "up"), ("close_cover", "down"), ("stop_cover", "stop")],
)
async def test_cover_services(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    service: str,
    action: str,
) -> None:
    """Services send the matching action and trigger a refresh."""
    aioclient_mock.post(execute_url(8), text="")
    calls_before = len(aioclient_mock.mock_calls)

    await hass.services.async_call(
        "cover", service, {ATTR_ENTITY_ID: "cover.kinderzimmer"}, blocking=True
    )
    await hass.async_block_till_done()

    new_calls = aioclient_mock.mock_calls[calls_before:]
    assert new_calls[0][2] == {"action": action}
    # A refresh of the device list follows the command
    assert any(str(call[1]) == DEVICE_URL for call in new_calls[1:])


@pytest.mark.parametrize(
    ("entity_id", "device_id", "position", "action"),
    [
        # cover.kinderzimmer is open (100): anything below closes it
        ("cover.kinderzimmer", 8, 75, "down"),
        ("cover.kinderzimmer", 8, 25, "down"),
        ("cover.kinderzimmer", 8, 0, "down"),
        ("cover.kinderzimmer", 8, 100, "up"),
        # cover.garage is closed (0): anything above opens it
        ("cover.garage", 10, 25, "up"),
        ("cover.garage", 10, 75, "up"),
        ("cover.garage", 10, 100, "up"),
        ("cover.garage", 10, 0, "down"),
    ],
)
async def test_cover_set_position_maps_to_direction(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    entity_id: str,
    device_id: int,
    position: int,
    action: str,
) -> None:
    """A position request opens or closes fully in its direction."""
    aioclient_mock.post(execute_url(device_id), text="")
    calls_before = len(aioclient_mock.mock_calls)

    await hass.services.async_call(
        "cover",
        "set_cover_position",
        {ATTR_ENTITY_ID: entity_id, "position": position},
        blocking=True,
    )
    await hass.async_block_till_done()

    new_calls = aioclient_mock.mock_calls[calls_before:]
    assert str(new_calls[0][1]) == execute_url(device_id)
    assert new_calls[0][2] == {"action": action}


async def test_cover_set_position_unknown_state(
    hass: HomeAssistant,
    application_credentials: None,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """With an unknown state, 50 and above opens and below 50 closes."""
    aioclient_mock.get(DEVICE_URL, json=[make_device(8, "shutter", "Kinderzimmer", {})])
    aioclient_mock.post(execute_url(8), text="")
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("cover.kinderzimmer").state == "unknown"

    for position, action in ((50, "up"), (49, "down")):
        calls_before = len(aioclient_mock.mock_calls)
        await hass.services.async_call(
            "cover",
            "set_cover_position",
            {ATTR_ENTITY_ID: "cover.kinderzimmer", "position": position},
            blocking=True,
        )
        new_calls = aioclient_mock.mock_calls[calls_before:]
        assert new_calls[0][2] == {"action": action}


async def test_cover_service_failure_raises(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """A rejected command surfaces as an error in the service call (#22)."""
    aioclient_mock.post(execute_url(8), status=HTTPStatus.BAD_GATEWAY)

    with pytest.raises(HomeAssistantError, match="HTTP 502"):
        await hass.services.async_call(
            "cover",
            "close_cover",
            {ATTR_ENTITY_ID: "cover.kinderzimmer"},
            blocking=True,
        )


async def test_cover_registry_entries(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """unique_id keeps the existing format; device info uses documented fields."""
    entry = entity_registry.async_get("cover.kinderzimmer")
    assert entry.unique_id == f"{DOMAIN}_test_entry_id_8"

    device = device_registry.async_get(entry.device_id)
    assert (DOMAIN, 8) in device.identifiers
    assert device.name == "Kinderzimmer"
    assert device.manufacturer == "Everhome"
    assert device.model == "Shutter"
    assert device.sw_version is None


def _actions(*keys: str, **extra: Any) -> list[dict[str, Any]]:
    """Build a device's actions list; `extra` is added to every action."""
    return [{"key": key, "type": "button", **extra} for key in keys]


async def _setup_device(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    device: dict[str, Any],
) -> None:
    aioclient_mock.get(DEVICE_URL, json=[device])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(
        "cover", service, {ATTR_ENTITY_ID: "cover.test", **data}, blocking=True
    )


def _bodies(aioclient_mock: AiohttpClientMocker) -> list[dict[str, Any]]:
    """Return the bodies of all execute calls so far."""
    return [c[2] for c in aioclient_mock.mock_calls if str(c[1]) == execute_url(1)]


@pytest.mark.usefixtures("application_credentials")
@pytest.mark.parametrize(
    ("subtype", "listed", "expected"),
    [
        ("awning", ("in", "out", "stop"), ["out", "in"]),
        ("awning", (), ["out", "in"]),
        ("awning", ("up", "down", "stop"), ["up", "down"]),
        ("shutter", ("up", "down", "stop"), ["up", "down"]),
        ("garagedoor", ("open", "close"), ["open", "close"]),
    ],
)
async def test_cover_uses_listed_actions(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    subtype: str,
    listed: tuple[str, ...],
    expected: list[str],
) -> None:
    """Open/close use the keys the device lists; awnings default to out/in."""
    device = make_device(1, subtype, "Test", {}, actions=_actions(*listed))
    await _setup_device(hass, mock_config_entry, aioclient_mock, device)
    aioclient_mock.post(execute_url(1), text="")

    await _call(hass, "open_cover")
    await _call(hass, "close_cover")

    assert _bodies(aioclient_mock) == [{"action": key} for key in expected]


@pytest.mark.usefixtures("application_credentials")
@pytest.mark.parametrize(
    ("general", "service", "expected"),
    [
        # Stored state already matches: flip it first
        (
            "up",
            "open_cover",
            [
                {"action": "state-set", "statekey": "general", "set": "down"},
                {"action": "up"},
            ],
        ),
        (
            "down",
            "close_cover",
            [
                {"action": "state-set", "statekey": "general", "set": "up"},
                {"action": "down"},
            ],
        ),
        # Stored state differs: just send the command
        ("down", "open_cover", [{"action": "up"}]),
        ("up", "stop_cover", [{"action": "stop"}]),
        (None, "open_cover", [{"action": "up"}]),
    ],
)
async def test_cover_resets_matching_stored_state(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    general: str | None,
    service: str,
    expected: list[dict[str, Any]],
) -> None:
    """A command matching everHome's stored state is preceded by state-set (#22)."""
    device = make_device(
        1,
        "shutter",
        "Test",
        {"general": general},
        actions=_actions("up", "down", "stop", "state-set"),
    )
    await _setup_device(hass, mock_config_entry, aioclient_mock, device)
    aioclient_mock.post(execute_url(1), text="")

    await _call(hass, service)

    assert _bodies(aioclient_mock) == expected


@pytest.mark.usefixtures("application_credentials")
async def test_cover_without_state_set_only_sends_command(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """Devices that don't list state-set get just the command."""
    device = make_device(
        1, "shutter", "Test", {"general": "up"}, actions=_actions("up", "down", "stop")
    )
    await _setup_device(hass, mock_config_entry, aioclient_mock, device)
    aioclient_mock.post(execute_url(1), text="")

    await _call(hass, "open_cover")

    assert _bodies(aioclient_mock) == [{"action": "up"}]


@pytest.mark.usefixtures("application_credentials")
async def test_cover_sends_command_if_state_set_fails(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """A rejected state-set doesn't keep the command from being sent."""

    async def _reject_state_set(method, url, data):
        status = HTTPStatus.BAD_REQUEST if data["action"] == "state-set" else 200
        return AiohttpClientMockResponse(method, url, status=status)

    device = make_device(
        1, "shutter", "Test", {"general": "up"}, actions=_actions("up", "state-set")
    )
    await _setup_device(hass, mock_config_entry, aioclient_mock, device)
    aioclient_mock.post(execute_url(1), side_effect=_reject_state_set)

    await _call(hass, "open_cover")

    assert [b["action"] for b in _bodies(aioclient_mock)] == ["state-set", "up"]


@pytest.mark.usefixtures("application_credentials")
@pytest.mark.parametrize(
    ("states", "value_max", "state", "position"),
    [
        ({"position": 0}, 100, "closed", 0),
        ({"position": 40}, 100, "open", 40),
        ({"position": 100}, None, "open", 100),
        ({"position": 127.5}, 255, "open", 50),
        # The position wins over states.general
        ({"position": 40, "general": "down"}, 100, "open", 40),
        # Not a number: fall back to states.general
        ({"position": None, "general": "down"}, 100, "closed", 0),
        ({"position": True, "general": "down"}, 100, "closed", 0),
    ],
)
async def test_cover_reported_position(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    states: dict[str, Any],
    value_max: int | None,
    state: str,
    position: int,
) -> None:
    """states.position gives the state and position, 0 = closed (#36)."""
    device = make_device(
        1, "shutter", "Test", states, actions=_actions("position", value_max=value_max)
    )
    await _setup_device(hass, mock_config_entry, aioclient_mock, device)

    entity = hass.states.get("cover.test")
    assert entity.state == state
    assert entity.attributes[ATTR_CURRENT_POSITION] == position


@pytest.mark.usefixtures("application_credentials")
@pytest.mark.parametrize(("value_max", "value"), [(100, 30), (None, 30), (255, 76)])
async def test_cover_set_real_position(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    value_max: int | None,
    value: int,
) -> None:
    """Covers that list the position action get the exact position (#36)."""
    device = make_device(
        1,
        "shutter",
        "Test",
        {"position": 80},
        actions=_actions("up", "down", "position", value_max=value_max),
    )
    await _setup_device(hass, mock_config_entry, aioclient_mock, device)
    aioclient_mock.post(execute_url(1), text="")

    await _call(hass, "set_cover_position", position=30)

    assert _bodies(aioclient_mock) == [{"action": "position", "position": value}]


@pytest.mark.usefixtures("application_credentials")
async def test_cover_set_position_already_there(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """Without a position action, a request for the current position does nothing."""
    device = make_device(
        1, "shutter", "Test", {"position": 40}, actions=_actions("up", "down")
    )
    await _setup_device(hass, mock_config_entry, aioclient_mock, device)

    await _call(hass, "set_cover_position", position=40)

    assert _bodies(aioclient_mock) == []
