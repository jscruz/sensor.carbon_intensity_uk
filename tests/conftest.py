"""Fixtures that fake the Carbon Intensity API at the HTTP level.

The real carbon_intensity_uk library runs in every test, so these tests also
cover how it reacts to each kind of response.
"""

from datetime import datetime, timedelta, timezone
import json
import re
from unittest.mock import MagicMock, Mock, patch

import aiohttp
import pytest

# Import before Home Assistant's test harness adds its own custom_components
# package to the path, which would hide this one.
import custom_components.carbon_intensity_uk  # noqa: F401

REGIONAL_URL = re.compile(
    r"https://api\.carbonintensity\.org\.uk"
    r"/regional/intensity/[^/]+/fw48h/postcode/(?P<outward_code>.*)"
)
NATIONAL_URL = re.compile(
    r"https://api\.carbonintensity\.org\.uk/intensity/[^/]+/fw24h/"
)
FIRST_PERIOD = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)


def _periods(count):
    """Build half-hour periods whose lowest intensity is the third one."""
    periods = []
    for i in range(count):
        start = FIRST_PERIOD + timedelta(minutes=30 * i)
        periods.append(
            {
                "from": start.strftime("%Y-%m-%dT%H:%MZ"),
                "to": (start + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%MZ"),
                "intensity": {"forecast": 40 if i == 2 else 100 + i, "index": "low"},
                "generationmix": [
                    {"fuel": "wind", "perc": 60.5},
                    {"fuel": "gas", "perc": 20.0},
                    {"fuel": "imports", "perc": 19.5},
                ],
            }
        )
    return periods


def regional_payload(outward_code):
    """Build a healthy regional response."""
    return {
        "data": {
            "regionid": 13,
            "shortname": "London",
            "postcode": outward_code,
            "data": _periods(97),
        }
    }


class FakeResponse:
    """The parts of aiohttp.ClientResponse that the library uses."""

    def __init__(self, status=200, body="{}", exception=None):
        """Initialize."""
        self._status = status
        self._body = body
        self._exception = exception

    async def __aenter__(self):
        """Send the request."""
        if self._exception:
            raise self._exception
        return self

    async def __aexit__(self, *args):
        """Close the response."""

    def raise_for_status(self):
        """Raise the same error as aiohttp."""
        if self._status >= 400:
            raise aiohttp.ClientResponseError(Mock(), (), status=self._status)

    async def json(self):
        """Decode the body."""
        return json.loads(self._body)


class FakeApi:
    """Program the responses of the Carbon Intensity API.

    Anything that is not programmed gets an empty object, as in issue #17.
    """

    def __init__(self):
        """Initialize."""
        self.reset()

    def reset(self):
        """Go back to answering every request with an empty object."""
        self.national = FakeResponse()
        self._regional = {}
        self.requested = []

    def regional(self, outward_code, **response):
        """Set the regional response for one outward code."""
        self._regional[outward_code] = FakeResponse(**response)

    def healthy(self, *outward_codes):
        """Answer normally for these outward codes."""
        for outward_code in outward_codes:
            self.regional(outward_code, body=json.dumps(regional_payload(outward_code)))
        self.national = FakeResponse(body=json.dumps({"data": _periods(48)}))

    def get(self, url, **kwargs):
        """Answer a request; stands in for aiohttp.ClientSession.get."""
        if match := REGIONAL_URL.fullmatch(url):
            self.requested.append(match["outward_code"])
            return self._regional.get(match["outward_code"], FakeResponse())
        assert NATIONAL_URL.fullmatch(url), f"Unexpected request: {url}"
        return self.national


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load the integration from custom_components."""


@pytest.fixture
def api():
    """Replace the network with a fake API."""
    fake = FakeApi()
    session = MagicMock()
    session.return_value.__aenter__.return_value = fake
    session.return_value.__aexit__.return_value = False
    with patch("carbonintensity.client.aiohttp.ClientSession", session):
        yield fake
