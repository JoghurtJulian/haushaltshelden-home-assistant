"""Expose the shared calendar and meal plan."""

from datetime import date, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from homeassistant.components.calendar import CalendarEntity, CalendarEntityFeature, CalendarEvent
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

TZ = ZoneInfo("Europe/Berlin")
SLOTS = {"morning": "Frühstück", "noon": "Mittagessen", "evening": "Abendessen", "snack": "Snack"}


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up the household and meal calendars."""
    async_add_entities([HouseholdCalendar(entry.runtime_data, "events"),
                        HouseholdCalendar(entry.runtime_data, "meals")])


class HouseholdCalendar(CoordinatorEntity, CalendarEntity):
    """Expose scheduled items with local date and time."""

    def __init__(self, coordinator, collection):
        super().__init__(coordinator)
        self.collection = collection
        self.module = "calendar" if collection == "events" else "meals"
        self._attr_unique_id = f"haushaltshelden_{collection}"
        self._attr_name = "Haushaltshelden Kalender" if collection == "events" else "Haushaltshelden Essensplan"
        if collection == "events":
            self._attr_supported_features = (
                CalendarEntityFeature.CREATE_EVENT | CalendarEntityFeature.UPDATE_EVENT | CalendarEntityFeature.DELETE_EVENT
            )

    @property
    def available(self):
        return super().available and self.coordinator.data["modules"][self.module]

    def _events(self):
        for row in self.coordinator.data[self.collection]:
            try:
                begin_day = date.fromisoformat(row["date"])
                end_day = date.fromisoformat(row["endDate"]) if row.get("endDate") else None
                if row.get("time") and not row.get("allDay") and self.collection == "events":
                    start = datetime.fromisoformat(f"{begin_day}T{row['time']}").replace(tzinfo=TZ)
                    end = datetime.fromisoformat(f"{end_day or begin_day}T{row['endTime']}").replace(tzinfo=TZ) if row.get("endTime") else start + timedelta(hours=1)
                else:
                    start = begin_day
                    end = end_day or (begin_day + timedelta(days=1))
                if end <= start:
                    continue
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
            yield CalendarEvent(uid=row["id"], summary=row["name"], start=start, end=end,
                                description=SLOTS.get(row.get("slot")) if self.collection == "meals" else row.get("description"),
                                location=row.get("location"))

    @staticmethod
    def _start(event):
        if isinstance(event.start, datetime):
            return event.start
        return datetime.combine(event.start, datetime.min.time(), TZ)

    @staticmethod
    def _end(event):
        if isinstance(event.end, datetime):
            return event.end
        return datetime.combine(event.end, datetime.min.time(), TZ)

    @property
    def event(self):
        now = datetime.now(TZ)
        return min((event for event in self._events() if self._end(event) > now), key=self._start, default=None)

    async def async_get_events(self, hass, start_date, end_date):
        return sorted(
            (event for event in self._events() if self._end(event) > start_date and self._start(event) < end_date),
            key=self._start,
        )

    @staticmethod
    def _fields(event):
        if event.get("rrule"):
            raise HomeAssistantError("Haushaltshelden unterstützt hier nur einzelne Termine.")
        start = event.get("dtstart", event.get("dtstart_date"))
        end = event.get("dtend", event.get("dtend_date"))
        values = {}
        if isinstance(start, datetime) and isinstance(end, datetime):
            start, end = start.astimezone(TZ), end.astimezone(TZ)
            values.update(date=start.date().isoformat(), time=start.strftime("%H:%M"),
                          endDate=end.date().isoformat(), endTime=end.strftime("%H:%M"), allDay=False)
        elif isinstance(start, date) and isinstance(end, date):
            values.update(date=start.isoformat(), endDate=end.isoformat(), endTime="", allDay=True)
        for key in ("summary", "description", "location"):
            if key in event:
                values["name" if key == "summary" else key] = event[key] or ""
        return values

    async def async_create_event(self, **kwargs):
        await self.coordinator.change("events", "create", uuid4().hex, self._fields(kwargs))

    async def async_update_event(self, uid, event, recurrence_id=None, recurrence_range=None):
        await self.coordinator.change("events", "update", uid, self._fields(event))

    async def async_delete_event(self, uid, recurrence_id=None, recurrence_range=None):
        await self.coordinator.change("events", "delete", uid)

