"""Adds config flow for Carbon Intensity."""
import re

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
import logging
_LOGGER = logging.getLogger(__name__)

from carbonintensity.client import (
    Client as CarbonIntentisityApi,
    InvalidPostcodeError,
    normalize_postcode,
)

from custom_components.carbon_intensity_uk.const import (  # pylint: disable=unused-import
    CONF_POSTCODE,
    DOMAIN,
    PLATFORMS,
)

# Outward code of a UK postcode, e.g. SW1A
OUTWARD_CODE = re.compile(r"[A-Z]{1,2}[0-9][A-Z0-9]?")

# Known to exist (Westminster), used to tell an API outage from a wrong postcode
REFERENCE_OUTWARD_CODE = "SW1A"


class CarbonIntensityFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Carbon Intensity UK."""

    VERSION = 1
    CONNECTION_CLASS = config_entries.CONN_CLASS_CLOUD_POLL

    def __init__(self):
        """Initialize."""
        self._errors = {}

    async def async_step_user(
        self, user_input=None  # pylint: disable=bad-continuation
    ):
        """Handle a flow initialized by the user."""
        self._errors = {}

        # Uncomment the next 2 lines if only a single instance of the integration is allowed:
        # if self._async_current_entries():
        #     return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            valid = await self._test_credentials(user_input[CONF_POSTCODE])
            if valid:
                _LOGGER.debug("Postcode %s validated, creating config entry", user_input[CONF_POSTCODE])
                return self.async_create_entry(
                    title=user_input[CONF_POSTCODE], data=user_input
                )
            else:
                _LOGGER.warning("Postcode %s failed validation — check it is a valid UK postcode area", user_input[CONF_POSTCODE])
                self._errors["base"] = "auth"

            return await self._show_config_form(user_input)

        return await self._show_config_form(user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return CarbonIntensityOptionsFlowHandler()

    async def _show_config_form(self, user_input):  # pylint: disable=unused-argument
        """Show the configuration form to edit location data."""
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_POSTCODE): str,}),
            errors=self._errors,
        )

    async def _test_credentials(self, postcode):
        """Return false only if the postcode itself is at fault.

        If the API is failing, a well-formed postcode is accepted: Home Assistant
        keeps retrying the setup of the entry until the API recovers.
        """
        try:
            await CarbonIntentisityApi(postcode).async_get_data()
            _LOGGER.debug("API connectivity test for postcode %s succeeded", postcode)
            return True
        except Exception as exception:  # pylint: disable=broad-except
            _LOGGER.warning("API connectivity test for postcode %s failed: %s", postcode, exception)
            error = exception

        outward_code = normalize_postcode(postcode)
        if not OUTWARD_CODE.fullmatch(outward_code):
            return False
        if isinstance(error, aiohttp.ClientResponseError) and error.status == 400:
            return False
        # The API gives the same empty answer for an unknown postcode as it does for
        # every postcode during an outage, so check one that is known to exist.
        if (
            isinstance(error, InvalidPostcodeError)
            and outward_code != REFERENCE_OUTWARD_CODE
            and await self._api_knows_reference_postcode()
        ):
            return False

        _LOGGER.warning(
            "Carbon Intensity API is not returning data, accepting postcode %s without checking it",
            postcode,
        )
        return True

    async def _api_knows_reference_postcode(self):
        """Return true if the API returns data for a postcode known to exist."""
        try:
            await CarbonIntentisityApi(REFERENCE_OUTWARD_CODE).async_get_data()
            return True
        except Exception as exception:  # pylint: disable=broad-except
            _LOGGER.debug("API returned no data for the reference postcode: %s", exception)
        return False


class CarbonIntensityOptionsFlowHandler(config_entries.OptionsFlow):
    """Carbon Intensity UK config flow options handler."""

    def __init__(self):
        """Initialize options flow."""
        # self.config_entry is provided by the OptionsFlow base class (HA 2024.11+)
        # and must not be set here: it is a read-only property since HA 2025.12.
        self.options = {}

    async def async_step_init(self, user_input=None):  # pylint: disable=unused-argument
        """Manage the options."""
        self.options = dict(self.config_entry.options)
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        """Handle a flow initialized by the user."""
        if user_input is not None:
            self.options.update(user_input)
            return await self._update_options()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(x, default=self.options.get(x, True)): bool
                    for x in sorted(PLATFORMS)
                }
            ),
        )

    async def _update_options(self):
        """Update config entry options."""
        return self.async_create_entry(
            title=self.config_entry.data.get(CONF_POSTCODE), data=self.options
        )
