"""Guard what other projects read from this integration.

Predbat finds the sensor by entity ID and reads its "forecast" attribute, using
the "from", "to" and "intensity" keys. A failure here means a breaking change.
"""

from datetime import datetime

import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

DOMAIN = "carbon_intensity_uk"

# Unique ID suffix -> (entity ID, state, unit)
SENSORS = {
    "current_period_index": ("current_index", "low", None),
    "current_period_forecast": ("current_intensity", "100", "gCO2/kWh"),
    "current_period_national_index": ("national_index", "low", None),
    "current_period_national_forecast": ("national_intensity", "100", "gCO2/kWh"),
    "current_low_carbon_percentage": ("low_carbon_percentage", "60.5", "%"),
    "current_fossil_fuel_percentage": ("fossil_fuel_percentage", "20.0", "%"),
    "lowest_period_index": ("lowest_period_index", "low", None),
    "lowest_period_forecast": ("lowest_period_intensity", "40", "gCO2/kWh"),
    "optimal_window_index": ("optimal_window_index", None, None),
    "optimal_window_forecast": ("optimal_window_intensity", None, "gCO2/kWh"),
}

ATTRIBUTES = {
    "current_period_from",
    "current_period_to",
    "current_period_forecast",
    "current_period_index",
    "current_period_national_forecast",
    "current_period_national_index",
    "current_low_carbon_percentage",
    "current_fossil_fuel_percentage",
    "lowest_period_from",
    "lowest_period_to",
    "lowest_period_forecast",
    "lowest_period_index",
    "optimal_window_from",
    "optimal_window_to",
    "optimal_window_forecast",
    "optimal_window_index",
    "optimal_window_48_from",
    "optimal_window_48_to",
    "optimal_window_48_forecast",
    "optimal_window_48_index",
    "unit",
    "forecast",
    "postcode",
}


@pytest.fixture
async def entry(hass, api):
    """Set up an entry whose entities are already registered.

    Home Assistant picks the entity ID of a new entity, and has changed how it does
    so. It keeps the ID of a registered one, which it finds by unique ID.
    """
    api.healthy("SW1A")
    entry = MockConfigEntry(domain=DOMAIN, data={"postcode": "SW1A 1AA"})
    entry.add_to_hass(hass)
    for key, (name, _, _) in SENSORS.items():
        er.async_get(hass).async_get_or_create(
            "sensor",
            DOMAIN,
            f"{entry.entry_id}_{key}",
            suggested_object_id=f"{DOMAIN}_{name}",
            config_entry=entry,
        )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


async def test_entities_and_attributes(hass, entry):
    """Entity IDs, unique IDs, units, states and attributes stay the same."""
    registered = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {item.unique_id: item.entity_id for item in registered} == {
        f"{entry.entry_id}_{key}": f"sensor.{DOMAIN}_{name}"
        for key, (name, _, _) in SENSORS.items()
    }

    for name, value, unit in SENSORS.values():
        state = hass.states.get(f"sensor.{DOMAIN}_{name}")
        if value is not None:
            assert state.state == value
        assert state.attributes.get("unit_of_measurement") == unit
        assert ATTRIBUTES <= set(state.attributes)


async def test_forecast_attribute(hass, entry):
    """The forecast that Predbat reads keeps its hourly shape."""
    attributes = hass.states.get(f"sensor.{DOMAIN}_current_index").attributes
    assert attributes["postcode"] == "SW1A"
    assert len(attributes["forecast"]) == 48
    for hour in attributes["forecast"]:
        assert set(hour) == {"from", "to", "intensity", "index", "optimal"}
        assert isinstance(hour["from"], datetime)
        assert isinstance(hour["to"], datetime)
        assert isinstance(hour["intensity"], float)
