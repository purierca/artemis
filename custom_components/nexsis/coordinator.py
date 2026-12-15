"""Data update coordinator for a separately authorized read-only provider."""
from datetime import timedelta
import logging

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .bridge import BridgeError, BridgeAuthError, fetch_snapshot
from .const import CONF_INTERVAL, CONF_TOKEN, CONF_URL

_LOGGER = logging.getLogger(__name__)


class NexsisCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(
            hass, _LOGGER, name="NexSIS authorized bridge",
            update_interval=timedelta(seconds=entry.data[CONF_INTERVAL]),
        )
        self._entry = entry
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self):
        try:
            return await fetch_snapshot(
                self._session, self._entry.data[CONF_URL], self._entry.data[CONF_TOKEN]
            )
        except BridgeAuthError:
            raise UpdateFailed("Provider authorization refused; reconfigure the integration") from None
        except BridgeError:
            raise UpdateFailed("Read-only provider snapshot unavailable") from None
