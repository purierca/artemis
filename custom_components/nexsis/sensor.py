"""Minimal Artemis-style sensors; never substitute for official NexSIS."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (CONF_MODE, CONF_SOURCE, MODE_BRIDGE, EVENT_NOTIFICATION)
from .model import notification_time


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.data[CONF_MODE] == MODE_BRIDGE:
        async_add_entities([StatusSensor(entry), InterventionsSensor(entry)])
    else:
        async_add_entities([NotificationSensor(entry)])


class StatusSensor(CoordinatorEntity, SensorEntity):
    _attr_name = "Statut NexSIS"
    _attr_icon = "mdi:account-clock"
    _attr_has_entity_name = False

    def __init__(self, entry):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = entry.entry_id + "_status"

    @property
    def native_value(self):
        return self.coordinator.data.label

    @property
    def extra_state_attributes(self):
        s = self.coordinator.data
        return {
            "code": s.code, "next_status": s.next_label, "next_code": s.next_code,
            "next_change": s.next_change.isoformat() if s.next_change else None,
            "available_personnel": s.available_personnel,
            "observed_at": s.observed_at.isoformat(),
            "writable": False, "can_cycle": False, "source": "authorized_bridge",
        }


class InterventionsSensor(CoordinatorEntity, SensorEntity):
    _attr_name = "Interventions NexSIS"
    _attr_icon = "mdi:fire-truck"
    _attr_has_entity_name = False

    def __init__(self, entry):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = entry.entry_id + "_interventions"

    @property
    def native_value(self):
        return self.coordinator.data.active_intervention_count

    @property
    def extra_state_attributes(self):
        return {
            "observed_at": self.coordinator.data.observed_at.isoformat(),
            "source": "authorized_bridge", "aggregate_only": True,
        }


class NotificationSensor(SensorEntity):
    _attr_name = "NexSIS last notification"
    _attr_icon = "mdi:bell"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(self, entry):
        self._entry_id = entry.entry_id
        self._source = entry.data[CONF_SOURCE]
        self._attr_unique_id = entry.entry_id + "_last_notification"
        self._attr_native_value = None
        self._attr_available = False

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        state = self.hass.states.get(self._source)
        self._attr_available = bool(state and state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE))
        if self._attr_available:
            # Show the existing timestamp, but never replay the event on startup.
            self._attr_native_value = notification_time(dict(state.attributes))
        self.async_on_remove(async_track_state_change_event(self.hass, [self._source], self._changed))

    @callback
    def _changed(self, event):
        state = event.data.get("new_state")
        self._attr_available = bool(state and state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE))
        if self._attr_available:
            stamp = notification_time(dict(state.attributes))
            if stamp is not None and (self._attr_native_value is None or stamp > self._attr_native_value):
                self._attr_native_value = stamp
                self.hass.bus.async_fire(EVENT_NOTIFICATION, {
                    "config_entry_id": self._entry_id, "posted_at": stamp.isoformat()
                })
        self.async_write_ha_state()
