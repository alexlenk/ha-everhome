"""Diagnostics support for Everhome.

The data is meant to be attached to public GitHub issues, so only fields that
describe a device's type, states and actions are included. Names of other
fields are listed without their values.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import EverhomeConfigEntry

_DEVICE_FIELDS = {
    "id",
    "subtype",
    "type",
    "states",
    "statedefinitions",
    "actions",
    "ts",
    "disabled",
    "invert",
    "protocol",
    "productid",
    "manufacturerid",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: EverhomeConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    return {
        "last_update_success": coordinator.last_update_success,
        "account_id_found": coordinator.account_id is not None,
        "devices": [
            {
                **{key: device[key] for key in _DEVICE_FIELDS & device.keys()},
                "other_fields": sorted(device.keys() - _DEVICE_FIELDS),
            }
            for device in coordinator.data.values()
        ],
    }
