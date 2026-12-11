"""Smart Home Co. guest gateway for Home Assistant.

Enable with one line in configuration.yaml:

    shc:

Optional: list exactly which devices guests may use.

    shc:
      guest_entities:
        - light.living_ceiling
        - climate.living_ac

Guest house TVs read /api/shc/tv (adverts, weather, currency: nothing private, no login).
The host uploads adverts to /api/shc/ads from the host app (admin login required); they are
kept in <config>/www/shc/ads and served by Home Assistant at /local/shc/ads/.

Guest phones talk to /api/shc/guest/* with a door code, never with a Home Assistant login.
The host app manages bookings over the normal authenticated websocket (admin only).
"""
from __future__ import annotations

import logging
import os
import time
from datetime import timedelta

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .core import (AD_MAX_BYTES, Gateway, GatewayError, ad_kind, ad_looks_right, clean_info, default_guest_entity,
                   is_ad_name, jod_rates, list_ads, new_ad_name)

_LOGGER = logging.getLogger(__name__)
RATES_URL = "https://api.frankfurter.dev/v1/latest?base=USD&symbols=EUR,GBP"
RATES_EVERY = timedelta(hours=6)
FORECAST_SECONDS = 1800

DOMAIN = "shc"
TOKEN_HEADER = "X-SHC-Guest"
ATTRS = ("friendly_name", "device_class", "brightness", "supported_color_modes", "current_position",
         "temperature", "current_temperature", "hvac_modes", "min_temp", "max_temp", "unit_of_measurement")


class Runtime:
    def __init__(self, hass: HomeAssistant, gateway: Gateway, store: Store, listed: list[str] | None) -> None:
        self.hass, self.gw, self.store, self.listed = hass, gateway, store, listed
        self.rates_url, self.per_usd, self.rates_date = RATES_URL, None, ""
        self._forecast, self._forecast_at = [], -FORECAST_SECONDS

    async def save(self) -> None:
        await self.store.async_save(self.gw.as_dict())

    def guest_entities(self) -> set[str]:
        if self.listed:
            return {e for e in self.listed if self.hass.states.get(e) is not None}
        reg = er.async_get(self.hass)
        out = set()
        for st in self.hass.states.async_all():
            entry = reg.async_get(st.entity_id)
            if entry and (entry.hidden_by or entry.disabled_by or entry.entity_category):
                continue
            if default_guest_entity(st.entity_id, st.attributes.get("device_class")):
                out.add(st.entity_id)
        return out

    def area_of(self, entity_id: str) -> str | None:
        entry = er.async_get(self.hass).async_get(entity_id)
        if not entry:
            return None
        area_id = entry.area_id
        if not area_id and entry.device_id:
            device = dr.async_get(self.hass).async_get(entry.device_id)
            area_id = device.area_id if device else None
        area = ar.async_get(self.hass).async_get_area(area_id) if area_id else None
        return area.name if area else None

    def snapshot(self, booking: dict) -> dict:
        entities = []
        for eid in sorted(self.guest_entities()):
            st = self.hass.states.get(eid)
            if st is None:
                continue
            entities.append({"entity_id": eid, "state": st.state, "area": self.area_of(eid),
                             "attributes": {k: st.attributes[k] for k in ATTRS if k in st.attributes}})
        return {"home": self.hass.config.location_name, "guest": booking["guest"].split(" ")[0],
                "from": booking["from"], "until": booking["to"], "info": self.gw.info, "entities": entities}

    # ----- guest house TV: adverts, weather, currency -----
    @property
    def ads_dir(self) -> str:
        return self.hass.config.path("www", "shc", "ads")

    def _ad_names(self) -> list[str]:
        try:
            return os.listdir(self.ads_dir)
        except OSError:
            return []

    async def ads(self) -> list[dict]:
        names = await self.hass.async_add_executor_job(self._ad_names)
        return [{"name": a["name"], "kind": a["kind"], "src": "/local/shc/ads/" + a["name"]} for a in list_ads(names)]

    async def refresh_rates(self, _now=None) -> None:
        """Ask the rate source how many euros and pounds a dollar buys. Failure keeps the last answer."""
        try:
            async with async_get_clientsession(self.hass).get(self.rates_url, timeout=15) as resp:
                data = await resp.json(content_type=None)
            rates = data.get("rates") if isinstance(data, dict) else None
            if isinstance(rates, dict):
                self.per_usd, self.rates_date = rates, str(data.get("date", ""))[:10]
        except Exception as err:  # noqa: BLE001  the TV still shows the pegged currencies
            _LOGGER.warning("Could not refresh currency rates: %s", err)

    async def weather(self) -> dict | None:
        states = self.hass.states.async_all("weather")
        if not states:
            return None
        st = states[0]
        now = time.monotonic()
        if now - self._forecast_at > FORECAST_SECONDS:
            self._forecast_at = now
            try:
                got = await self.hass.services.async_call(
                    "weather", "get_forecasts", {"entity_id": st.entity_id, "type": "daily"},
                    blocking=True, return_response=True)
                days = (got or {}).get(st.entity_id, {}).get("forecast") or []
                self._forecast = [{"date": str(d.get("datetime", ""))[:10], "condition": d.get("condition"),
                                   "high": d.get("temperature"), "low": d.get("templow")} for d in days[:4]]
            except Exception as err:  # noqa: BLE001  current weather is still shown
                _LOGGER.debug("No daily forecast from %s: %s", st.entity_id, err)
        return {"condition": st.state, "temperature": st.attributes.get("temperature"),
                "unit": st.attributes.get("temperature_unit", "°C"), "days": self._forecast}

    async def tv(self) -> dict:
        return {"home": self.hass.config.location_name, "ads": await self.ads(), "weather": await self.weather(),
                "rates": jod_rates(self.per_usd), "rates_date": self.rates_date,
                "review": self.gw.info.get("review", "")}


class _View(HomeAssistantView):
    requires_auth = False  # guests have no Home Assistant account; the door code is their key

    def __init__(self, rt: Runtime) -> None:
        self.rt = rt

    def fail(self, err: GatewayError):
        return self.json({"error": str(err)}, status_code=err.status)

    @staticmethod
    async def body(request) -> dict:
        try:
            data = await request.json()
        except ValueError:
            data = None
        return data if isinstance(data, dict) else {}


class HelloView(_View):
    url = "/api/shc/guest/hello"
    name = "api:shc:guest:hello"

    async def get(self, request):
        return self.json({"home": self.rt.hass.config.location_name})


class LoginView(_View):
    url = "/api/shc/guest/login"
    name = "api:shc:guest:login"

    async def post(self, request):
        data = await self.body(request)
        try:
            token, booking = self.rt.gw.login(data.get("code", ""), request.remote or "?")
        except GatewayError as err:
            return self.fail(err)
        return self.json({"token": token, "guest": booking["guest"].split(" ")[0], "until": booking["to"]})


class LogoutView(_View):
    url = "/api/shc/guest/logout"
    name = "api:shc:guest:logout"

    async def post(self, request):
        self.rt.gw.logout(request.headers.get(TOKEN_HEADER))
        return self.json({"ok": True})


class StateView(_View):
    url = "/api/shc/guest/state"
    name = "api:shc:guest:state"

    async def get(self, request):
        try:
            booking = self.rt.gw.session(request.headers.get(TOKEN_HEADER))
        except GatewayError as err:
            return self.fail(err)
        return self.json(self.rt.snapshot(booking))


class CallView(_View):
    url = "/api/shc/guest/call"
    name = "api:shc:guest:call"

    async def post(self, request):
        data = await self.body(request)
        try:
            self.rt.gw.session(request.headers.get(TOKEN_HEADER))
            domain, service = str(data.get("domain", "")), str(data.get("service", ""))
            clean = self.rt.gw.check_call(domain, service, data.get("data"), self.rt.guest_entities())
        except GatewayError as err:
            return self.fail(err)
        await self.rt.hass.services.async_call(domain, service, clean, blocking=False)
        return self.json({"ok": True})


class TvView(_View):
    """What a guest house TV shows besides the stay: adverts, weather, currency. Nothing private."""
    url = "/api/shc/tv"
    name = "api:shc:tv"

    async def get(self, request):
        return self.json(await self.rt.tv())


class AdsView(HomeAssistantView):
    """Host uploads one advert (picture or video). Home Assistant login required, admins only."""
    url = "/api/shc/ads"
    name = "api:shc:ads"
    requires_auth = True

    def __init__(self, rt: Runtime) -> None:
        self.rt = rt

    @staticmethod
    def admin(request) -> bool:
        user = request.get("hass_user")
        return bool(user and user.is_admin)

    async def post(self, request):
        if not self.admin(request):
            return self.json({"error": "Admins only."}, status_code=403)
        hass, folder = self.rt.hass, self.rt.ads_dir
        try:
            reader = await request.multipart()
            part = await reader.next()
            while part is not None and part.name != "file":
                part = await reader.next()
            if part is None:
                raise GatewayError("No file was sent.")
            name = new_ad_name(part.filename or "", await hass.async_add_executor_job(self.rt._ad_names))
        except GatewayError as err:
            return self.json({"error": str(err)}, status_code=400)
        limit = AD_MAX_BYTES[ad_kind(name)]
        await hass.async_add_executor_job(lambda: os.makedirs(folder, exist_ok=True))
        tmp, final = os.path.join(folder, name + ".part"), os.path.join(folder, name)
        size, problem = 0, None
        handle = await hass.async_add_executor_job(open, tmp, "wb")
        try:
            while True:
                chunk = await part.read_chunk(256 * 1024)
                if not chunk:
                    break
                if size == 0 and not ad_looks_right(name, bytes(chunk[:16])):
                    problem = "That file is not the picture or video its name says it is."
                    break
                size += len(chunk)
                if size > limit:
                    problem = f"Too large. The limit is {limit // (1024 * 1024)} MB."
                    break
                await hass.async_add_executor_job(handle.write, chunk)
        finally:
            await hass.async_add_executor_job(handle.close)
        if problem or size == 0:
            await hass.async_add_executor_job(os.remove, tmp)
            return self.json({"error": problem or "The file was empty."}, status_code=400)
        await hass.async_add_executor_job(os.replace, tmp, final)
        return self.json({"ads": await self.rt.ads()})


class AdView(AdsView):
    """Host removes one advert by the name the hub gave it."""
    url = "/api/shc/ads/{name}"
    name = "api:shc:ad"

    async def delete(self, request, name):
        if not self.admin(request):
            return self.json({"error": "Admins only."}, status_code=403)
        if not is_ad_name(name):
            return self.json({"error": "No such advert."}, status_code=404)
        try:
            await self.rt.hass.async_add_executor_job(os.remove, os.path.join(self.rt.ads_dir, name))
        except OSError:
            pass
        return self.json({"ads": await self.rt.ads()})

    post = None  # uploads go to /api/shc/ads


def _payload(rt: Runtime) -> dict:
    return {"bookings": rt.gw.bookings, "info": rt.gw.info, "guest_entities": sorted(rt.guest_entities())}


@websocket_api.websocket_command({vol.Required("type"): "shc/bookings/list"})
@websocket_api.require_admin
@callback
def ws_list(hass: HomeAssistant, connection, msg) -> None:
    connection.send_result(msg["id"], _payload(hass.data[DOMAIN]))


@websocket_api.websocket_command({
    vol.Required("type"): "shc/bookings/add",
    vol.Required("guest"): str, vol.Required("from"): str, vol.Required("to"): str,
    vol.Optional("code"): str,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_add(hass: HomeAssistant, connection, msg) -> None:
    rt: Runtime = hass.data[DOMAIN]
    try:
        rt.gw.add_booking(msg["guest"], msg["from"], msg["to"], msg.get("code"))
    except (GatewayError, ValueError) as err:
        connection.send_error(msg["id"], "invalid_booking", str(err))
        return
    await rt.save()
    connection.send_result(msg["id"], _payload(rt))


@websocket_api.websocket_command({vol.Required("type"): "shc/bookings/delete", vol.Required("booking_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_delete(hass: HomeAssistant, connection, msg) -> None:
    rt: Runtime = hass.data[DOMAIN]
    rt.gw.delete_booking(msg["booking_id"])
    await rt.save()
    connection.send_result(msg["id"], _payload(rt))


@websocket_api.websocket_command({vol.Required("type"): "shc/info/set", vol.Required("info"): dict})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_info(hass: HomeAssistant, connection, msg) -> None:
    rt: Runtime = hass.data[DOMAIN]
    rt.gw.info = clean_info(msg["info"], rt.gw.info)
    await rt.save()
    connection.send_result(msg["id"], _payload(rt))


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    conf = config.get(DOMAIN) or {}
    listed = conf.get("guest_entities") if isinstance(conf, dict) else None
    store = Store(hass, 1, DOMAIN)
    gateway = Gateway(await store.async_load(), today=lambda: dt_util.now().date())
    rt = hass.data[DOMAIN] = Runtime(hass, gateway, store, listed)
    if isinstance(conf, dict) and conf.get("rates_url"):
        rt.rates_url = str(conf["rates_url"])
    for view in (HelloView, LoginView, LogoutView, StateView, CallView, TvView, AdsView, AdView):
        hass.http.register_view(view(rt))
    hass.async_create_task(rt.refresh_rates())
    async_track_time_interval(hass, rt.refresh_rates, RATES_EVERY)
    for cmd in (ws_list, ws_add, ws_delete, ws_info):
        websocket_api.async_register_command(hass, cmd)
    return True
