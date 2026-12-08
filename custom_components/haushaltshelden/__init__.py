"""Synchronize Haushaltshelden with Home Assistant."""

from datetime import timedelta
import logging
from uuid import uuid4

from aiohttp import ClientError, ClientTimeout
from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import API, DOMAIN

LOGGER = logging.getLogger(__name__)


class HouseholdCoordinator(DataUpdateCoordinator):
    """Fetch one household snapshot and submit changes to its shared lists."""

    def __init__(self, hass, entry):
        super().__init__(hass, LOGGER, name=DOMAIN, config_entry=entry,
                         update_interval=timedelta(minutes=1))
        self.session = async_get_clientsession(hass)
        self.token = entry.data["token"]
        self.extended = self.token.startswith("hhha2_")
        self.platforms = [Platform.SENSOR]
        if self.extended:
            self.platforms.extend([Platform.TODO, Platform.CALENDAR])

    async def request(self, method, body=None):
        action = "home_assistant_sync" if self.extended else "home_assistant_feed"
        try:
            async with self.session.request(
                method, API, params={"action": action}, json=body,
                headers={"X-HH-Integration-Token": self.token},
                timeout=ClientTimeout(total=10), allow_redirects=False,
            ) as response:
                if response.status == 401:
                    raise ConfigEntryAuthFailed("Haushaltshelden connection revoked")
                if 400 <= response.status < 500 and method == "POST":
                    result = await response.json()
                    raise HomeAssistantError(result.get("error", "Haushaltshelden rejected the change"))
                response.raise_for_status()
                result = await response.json()
                if not isinstance(result, dict):
                    raise ValueError("Invalid response")
                if self.extended and not isinstance(result.get("modules"), dict):
                    raise ValueError("Invalid sync response")
                if not self.extended and type(result.get("due")) is not int:
                    raise ValueError("Invalid legacy response")
                return result
        except (ClientError, TimeoutError, ValueError) as error:
            raise UpdateFailed("Haushaltshelden could not be reached") from error

    async def _async_update_data(self):
        return await self.request("GET")

    async def change(self, collection, operation, item_id, fields=None):
        try:
            await self.request("POST", {
                "list": collection, "operation": operation, "id": item_id,
                "fields": fields or {},
            })
        except ConfigEntryAuthFailed:
            self.config_entry.async_start_reauth(self.hass)
            raise
        await self.async_refresh()


async def _async_pantry_action(hass, call):
    """Apply a stock change to the configured Haushalt."""
    allowed = {"operation", "id", "product", "name", "mode", "quantity", "minimum", "target", "unit", "status", "category"}
    if set(call.data) - allowed:
        raise HomeAssistantError("Unknown pantry field")
    user_id = call.context.user_id
    if user_id:
        user = await hass.auth.async_get_user(user_id)
        if user is None or not user.is_admin:
            raise HomeAssistantError("Pantry actions require administrator rights")
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.runtime_data.extended:
            data = dict(call.data)
            operation = data.pop("operation", "update")
            item_id = data.pop("id", None)
            product = data.pop("product", None)
            if operation == "create":
                item_id = item_id or uuid4().hex
                if product:
                    data.setdefault("name", product)
            elif not item_id and product:
                await entry.runtime_data.async_refresh()
                matches = [row for row in entry.runtime_data.data["pantry"] if row["name"] == product]
                if len(matches) == 1:
                    item_id = matches[0]["id"]
            if not item_id:
                raise HomeAssistantError("Select the ID of an existing pantry item")
            await entry.runtime_data.change("pantry", operation, item_id, data)
            return
    raise HomeAssistantError("No extended Haushaltshelden connection configured")


async def async_setup(hass, config):
    """Register actions for manual use and automations."""
    async def pantry_action(call):
        await _async_pantry_action(hass, call)

    hass.services.async_register(DOMAIN, "change_pantry", pantry_action)
    return True


async def async_setup_entry(hass, entry):
    """Set up the paired connection."""
    coordinator = HouseholdCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, coordinator.platforms)
    return True


async def async_unload_entry(hass, entry):
    """Unload the entities of the connection."""
    return await hass.config_entries.async_unload_platforms(entry, entry.runtime_data.platforms)

