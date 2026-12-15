"""UI-only setup for notification or authorized bridge mode."""
from hashlib import sha256
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .bridge import BridgeAuthError, BridgeError, fetch_snapshot
from .const import (DOMAIN, CONF_MODE, CONF_SOURCE, CONF_URL, CONF_TOKEN, CONF_INTERVAL,
                    MODE_NOTIFICATION, MODE_BRIDGE)
from .model import SnapshotError, validate_url


class NexsisConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            if user_input[CONF_MODE] == MODE_NOTIFICATION:
                return await self.async_step_notification()
            return await self.async_step_bridge()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_MODE, default=MODE_NOTIFICATION): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[MODE_NOTIFICATION, MODE_BRIDGE], translation_key="mode"
                    )
                )
            }),
        )

    async def async_step_notification(self, user_input=None):
        if user_input is not None:
            source = user_input[CONF_SOURCE]
            await self.async_set_unique_id("notification:" + source)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title="NexSIS notifications",
                data={CONF_MODE: MODE_NOTIFICATION, CONF_SOURCE: source},
            )
        return self.async_show_form(
            step_id="notification",
            data_schema=vol.Schema({
                vol.Required(CONF_SOURCE): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor")
                )
            }),
        )

    async def async_step_bridge(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                url = validate_url(user_input[CONF_URL])
                await fetch_snapshot(async_get_clientsession(self.hass), url, user_input[CONF_TOKEN])
            except SnapshotError:
                errors["base"] = "invalid_url"
            except BridgeAuthError:
                errors["base"] = "invalid_auth"
            except BridgeError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id("bridge:" + sha256(url.encode()).hexdigest())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="NexSIS authorized bridge",
                    data={CONF_MODE: MODE_BRIDGE, **user_input},
                )
        return self.async_show_form(
            step_id="bridge",
            errors=errors,
            data_schema=vol.Schema({
                vol.Required(CONF_URL): str,
                vol.Required(CONF_TOKEN): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(CONF_INTERVAL, default=120): vol.All(vol.Coerce(int), vol.Range(min=60, max=600)),
            }),
        )
