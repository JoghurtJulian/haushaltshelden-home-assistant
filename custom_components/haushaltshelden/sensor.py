"""Expose today's tasks and pantry records."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up household sensors."""
    coordinator = entry.runtime_data
    sensors = [HouseholdTasksSensor(coordinator)]
    if coordinator.extended:
        sensors.append(HouseholdPantrySensor(coordinator))
    async_add_entities(sensors)


class HouseholdTasksSensor(CoordinatorEntity, SensorEntity):
    """Number of open tasks ready today."""

    _attr_name = "Haushaltshelden fällige Aufgaben"
    _attr_unique_id = "haushaltshelden_linked_due_tasks"
    _attr_icon = "mdi:clipboard-check-outline"
    _unrecorded_attributes = frozenset({"tasks"})

    @property
    def native_value(self):
        if self.coordinator.extended:
            return sum(not task["done"] for task in self.coordinator.data["tasks"])
        return self.coordinator.data["due"]

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        if self.coordinator.extended:
            return {"enabled": data["modules"]["tasks"] or data["modules"]["life"],
                    "today": data["today"], "tasks": data["tasks"]}
        return {key: data[key] for key in ("enabled", "open", "tasks")}


class HouseholdPantrySensor(CoordinatorEntity, SensorEntity):
    """Expose the current state of the pantry."""

    _attr_name = "Haushaltshelden Vorräte"
    _attr_unique_id = "haushaltshelden_pantry"
    _attr_icon = "mdi:package-variant-closed"
    _unrecorded_attributes = frozenset({"items"})

    @property
    def available(self):
        return super().available and self.coordinator.data["modules"]["pantry"]

    @property
    def native_value(self):
        return len(self.coordinator.data["pantry"])

    @property
    def extra_state_attributes(self):
        return {"items": self.coordinator.data["pantry"]}

