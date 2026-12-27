"""Tests for how a config entry behaves around an API outage."""

from datetime import timedelta

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

DOMAIN = "carbon_intensity_uk"


async def setup_entry(hass):
    """Add and set up an entry."""
    entry = MockConfigEntry(domain=DOMAIN, data={"postcode": "RG41"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def current_index(hass, entry):
    """Return the state of the current index sensor."""
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_current_period_index"
    )
    return hass.states.get(entity_id)


async def advance(hass, **delta):
    """Move time forward and let the integration react."""
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(**delta))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_setup_finishes_by_itself_after_outage(hass, api):
    """An entry added during an outage loads once the API recovers."""
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert entry.reason

    api.healthy("RG41")
    await advance(hass, minutes=2)
    assert entry.state is ConfigEntryState.LOADED
    assert current_index(hass, entry).state == "low"


async def test_sensor_is_unavailable_during_outage(hass, api):
    """A loaded sensor goes unavailable and comes back with its forecast."""
    api.healthy("RG41")
    entry = await setup_entry(hass)
    assert current_index(hass, entry).state == "low"

    api.reset()
    await advance(hass, minutes=11)
    assert entry.state is ConfigEntryState.LOADED
    assert current_index(hass, entry).state == STATE_UNAVAILABLE

    api.healthy("RG41")
    await advance(hass, minutes=22)
    state = current_index(hass, entry)
    assert state.state == "low"
    assert state.attributes["forecast"]
