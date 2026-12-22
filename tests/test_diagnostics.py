"""Tests for Everhome diagnostics."""

from __future__ import annotations

import json

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.everhome.diagnostics import async_get_config_entry_diagnostics

from .conftest import DEVICE_URL, make_device


async def test_diagnostics(
    hass: HomeAssistant,
    application_credentials: None,
    mock_config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """States and actions are included; personal data and tokens are not."""
    actions = [{"key": "up", "type": "button"}]
    device = make_device(
        1,
        "shutter",
        "Private name",
        {"position": 40},
        actions=actions,
        userid=4711,
        address="private-address",
    )
    aioclient_mock.get(DEVICE_URL, json=[device])
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)

    result = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert result["last_update_success"] is True
    assert result["account_id_found"] is True
    [shown] = result["devices"]
    assert shown["states"] == {"position": 40}
    assert shown["actions"] == actions
    assert {"name", "userid", "address", "homeid"} <= set(shown["other_fields"])

    text = json.dumps(result)
    for private in ("Private name", "4711", "private-address", "test_access_token"):
        assert private not in text
