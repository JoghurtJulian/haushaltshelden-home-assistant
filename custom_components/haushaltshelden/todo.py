"""Expose the household shopping list as a native to-do list."""

from uuid import uuid4

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up the shopping list."""
    async_add_entities([HouseholdShopping(entry.runtime_data)])


class HouseholdShopping(CoordinatorEntity, TodoListEntity):
    """Synchronize shopping items with Haushaltshelden."""

    _attr_name = "Haushaltshelden Einkaufsliste"
    _attr_unique_id = "haushaltshelden_shopping"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    @property
    def available(self):
        return super().available and self.coordinator.data["modules"]["shopping"]

    @property
    def todo_items(self):
        return [
            TodoItem(uid=row["id"], summary=row["name"],
                     status=TodoItemStatus.COMPLETED if row.get("done") else TodoItemStatus.NEEDS_ACTION,
                     description=" ".join(str(row.get(field) or "") for field in ("quantity", "unit")).strip())
            for row in self.coordinator.data["shopping"]
        ]

    @staticmethod
    def fields(item):
        fields = {}
        if item.summary is not None:
            fields["name"] = item.summary
        if item.status is not None:
            fields["done"] = item.status == TodoItemStatus.COMPLETED
        if item.description is not None:
            quantity, _, unit = item.description.strip().partition(" ")
            fields.update(quantity=quantity, unit=unit)
        return fields

    async def async_create_todo_item(self, item):
        await self.coordinator.change("shopping", "create", uuid4().hex, self.fields(item))

    async def async_update_todo_item(self, item):
        previous = next((row for row in self.todo_items if row.uid == item.uid), None)
        fields = self.fields(item)
        if previous:
            original = self.fields(previous)
            fields = {key: value for key, value in fields.items() if original.get(key) != value}
            if item.description is None and previous.description:
                fields.update(quantity="", unit="")
        await self.coordinator.change("shopping", "update", item.uid, fields)

    async def async_delete_todo_items(self, uids):
        for uid in uids:
            await self.coordinator.change("shopping", "delete", uid)

