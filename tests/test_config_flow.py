"""Tests for the config flow."""

import json
from pathlib import Path

import aiohttp
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
import pytest

import custom_components.carbon_intensity_uk as integration

from .conftest import FakeResponse

DOMAIN = "carbon_intensity_uk"


async def submit(hass, postcode):
    """Submit the user form with a postcode."""
    form = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert form["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"], {"postcode": postcode}
    )
    await hass.async_block_till_done()
    return result


def assert_created(result, postcode):
    """Check that the entry keeps the postcode exactly as it was typed."""
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == postcode
    assert result["data"] == {"postcode": postcode}


def assert_rejected(hass, result):
    """Check that the form is shown again with the postcode error."""
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "auth"}
    assert not hass.config_entries.async_entries(DOMAIN)


@pytest.mark.parametrize("postcode", ["RG41", "RG41 1AA", " rg41 1aa "])
async def test_known_postcode(hass, api, postcode):
    """A postcode that the API knows is accepted without a second lookup."""
    api.healthy("RG41", "SW1A")
    assert_created(await submit(hass, postcode), postcode)
    assert set(api.requested) == {"RG41"}


async def test_unknown_postcode_is_rejected(hass, api):
    """A null body is a wrong postcode while the API works for others."""
    api.regional("ZZ1", body="null")
    api.healthy("SW1A")
    assert_rejected(hass, await submit(hass, "ZZ1 1AA"))


async def test_http_400_is_rejected(hass, api):
    """HTTP 400 is a wrong postcode, even during an outage."""
    api.regional("ZZ1", status=400)
    assert_rejected(hass, await submit(hass, "ZZ1"))


@pytest.mark.parametrize("postcode", ["not a postcode", "12345", " ", "SW1A 1A"])
async def test_malformed_postcode_is_rejected_during_outage(hass, api, postcode):
    """An outage does not let through text that is not a postcode."""
    assert_rejected(hass, await submit(hass, postcode))


@pytest.mark.parametrize("postcode", ["RG41", "RG41 1AA", "SW1A 1AA"])
@pytest.mark.parametrize("body", ["{}", "null"])
async def test_empty_responses_do_not_block_setup(hass, api, postcode, body):
    """Issue #17: the API answers every postcode with an empty body."""
    api.regional("RG41", body=body)
    api.regional("SW1A", body=body)
    result = await submit(hass, postcode)
    assert_created(result, postcode)
    assert result["result"].state is ConfigEntryState.SETUP_RETRY


@pytest.mark.parametrize(
    "response",
    [
        {"status": 500},
        {"status": 503},
        {"exception": aiohttp.ClientConnectionError()},
        {"exception": TimeoutError()},
        {"body": "<html></html>"},
        {"body": '{"data": {}}'},
        {"body": '{"data": {"postcode": "RG41", "data": []}}'},
    ],
    ids=["500", "503", "connection", "timeout", "html", "no-periods", "no-data"],
)
async def test_service_failure_does_not_block_setup(hass, api, response):
    """A failure that says nothing about the postcode is not blamed on it."""
    api.regional("RG41", **response)
    api.healthy("SW1A")
    assert_created(await submit(hass, "RG41 1AA"), "RG41 1AA")


async def test_national_failure_does_not_block_setup(hass, api):
    """A failure of the national endpoint is not blamed on the postcode."""
    api.healthy("RG41")
    api.national = FakeResponse(status=500)
    assert_created(await submit(hass, "RG41"), "RG41")


async def test_every_error_has_a_message():
    """The form never shows a bare error key such as "auth"."""
    path = Path(integration.__file__).parent / "translations" / "en.json"
    errors = json.loads(path.read_text(encoding="utf-8"))["config"]["error"]
    assert errors["auth"]
