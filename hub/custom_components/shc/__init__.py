"""Smart Home Co. guest gateway for Home Assistant.

Enable with one line in configuration.yaml:

    shc:

Optional: list exactly which devices guests may use.

    shc:
      guest_entities:
        - light.living_ceiling
        - climate.living_ac

Guest phones talk to /api/shc/guest/* with a door code, never with a Home Assistant login.
The host app manages bookings over the normal authenticated websocket (admin only).
"""
from __future__ import annotations

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .core import Gateway, GatewayError, default_guest_entity

DOMAIN = "shc"
TOKEN_HEADER = "X-SHC-Guest"
ATTRS = ("friendly_name", "device_class", "brightness", "supported_color_modes", "current_position",
         "temperature", "current_temperature", "hvac_modes", "min_temp", "max_temp", "unit_of_measurement")


class Runtime:
    def __init__(self, hass: HomeAssistant, gateway: Gateway, store: Store, listed: list[str] | None) -> None:
        self.hass, self.gw, self.store, self.listed = hass, gateway, store, listed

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
    rt.gw.info = {k: str(msg["info"].get(k, ""))[:120] for k in ("wifi", "pass", "phone")}
    await rt.save()
    connection.send_result(msg["id"], _payload(rt))


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    conf = config.get(DOMAIN) or {}
    listed = conf.get("guest_entities") if isinstance(conf, dict) else None
    store = Store(hass, 1, DOMAIN)
    gateway = Gateway(await store.async_load(), today=lambda: dt_util.now().date())
    rt = hass.data[DOMAIN] = Runtime(hass, gateway, store, listed)
    for view in (HelloView, LoginView, LogoutView, StateView, CallView):
        hass.http.register_view(view(rt))
    for cmd in (ws_list, ws_add, ws_delete, ws_info):
        websocket_api.async_register_command(hass, cmd)
    return True
