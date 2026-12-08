"""Link a Home Assistant instance using browser approval."""

import asyncio
import hashlib
import secrets

from aiohttp import ClientError, ClientTimeout
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import API, DOMAIN, ORIGIN


class HaushaltsheldenConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Wait for approval in the Haushaltshelden app."""

    VERSION = 1

    def __init__(self) -> None:
        self._task: asyncio.Task[str | None] | None = None
        self._url = ""

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return await self.async_step_approve()

    async def async_step_reauth(self, entry_data):
        return await self.async_step_approve()

    async def async_step_reconfigure(self, user_input=None):
        return await self.async_step_approve()

    async def async_step_approve(self, user_input=None):
        if self._task is None:
            proof = secrets.token_hex(32)
            pairing = hashlib.sha256(f"sync:{proof}".encode("ascii")).hexdigest()
            self._url = f"{ORIGIN}/#home_assistant_sync={pairing}"
            self._task = self.hass.async_create_task(
                self._wait_for_approval(proof), "Haushaltshelden pairing"
            )
        if not self._task.done():
            return self.async_show_progress(
                step_id="approve",
                progress_action="pair",
                description_placeholders={"url": self._url},
                progress_task=self._task,
            )
        return self.async_show_progress_done(next_step_id="finish")

    async def async_step_finish(self, user_input=None):
        token = self._task.result() if self._task else None
        if not token:
            return self.async_abort(reason="pairing_failed")
        if self.source == config_entries.SOURCE_REAUTH:
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates={"token": token})
        if self.source == config_entries.SOURCE_RECONFIGURE:
            return self.async_update_reload_and_abort(self._get_reconfigure_entry(), data_updates={"token": token})
        return self.async_create_entry(title="Haushaltshelden", data={"token": token})

    async def _wait_for_approval(self, proof: str) -> str | None:
        session = async_get_clientsession(self.hass)
        timeout = ClientTimeout(total=10)
        try:
            async with asyncio.timeout(600):
                while True:
                    try:
                        async with session.post(
                            API,
                            params={"action": "home_assistant_pair_claim"},
                            json={"proof": proof, "version": 2},
                            timeout=timeout,
                            allow_redirects=False,
                        ) as response:
                            if response.status == 200:
                                payload = await response.json()
                                token = payload.get("token")
                                return token if isinstance(token, str) else None
                            if response.status != 202:
                                return None
                    except (ClientError, TimeoutError, ValueError):
                        pass
                    await asyncio.sleep(4)
        except TimeoutError:
            return None
