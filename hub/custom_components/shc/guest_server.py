"""The guest page on its own port, safe to put behind a public link (Cloudflare Tunnel).

This small web server answers only:

    /                      the guest page
    /guest.html            the same page
    /icon-192.png          its icon
    /api/shc/guest/*       sign in with a door code, read and control the guest devices

Everything else is "not found". Home Assistant's own pages, its login and its API are not on
this port at all, so a tunnel pointed here cannot reach them whatever its settings.

No Home Assistant imports, so it can be tested alone. The integration passes in a small
"home" object: home_name(), guest_entities(), snapshot(booking) and async call(domain, service, data).
"""
from __future__ import annotations

import asyncio
import ipaddress
import pathlib

from aiohttp import web

try:
    from .core import Gateway, GatewayError, NeedLink
except ImportError:  # run outside the package (tests, dev server)
    from core import Gateway, GatewayError, NeedLink

TOKEN_HEADER = "X-SHC-Guest"
# Addresses the tunnel add-on connects from on a Home Assistant OS hub, plus this machine itself.
DEFAULT_TRUSTED_PROXIES = ("172.30.33.0/24", "127.0.0.1/32", "::1/128")
MAX_BODY = 4096
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex, nofollow",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'unsafe-inline'; "
        "style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
        "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
}


def parse_networks(items) -> list:
    return [ipaddress.ip_network(str(i).strip(), strict=False) for i in (items or DEFAULT_TRUSTED_PROXIES)]


def client_address(request: web.Request, trusted: list) -> str:
    """The guest's own address, used for the wrong-code pause.

    Behind the tunnel every request arrives from the tunnel add-on, so the real address is in the
    CF-Connecting-IP header. That header is believed only when the request comes from a trusted
    proxy; anyone else could have typed it themselves.
    """
    peer = request.remote or "?"
    try:
        ip = ipaddress.ip_address(peer)
    except ValueError:
        return peer
    if any(ip in net for net in trusted):
        try:
            ip = ipaddress.ip_address(request.headers.get("CF-Connecting-IP", "").strip())
        except ValueError:
            pass
    if ip.version == 6:
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        # One phone or one attacker owns a whole /64, so count that as one address.
        return str(ipaddress.ip_network(f"{ip}/64", strict=False).network_address)
    return str(ip)


def build_app(gw: Gateway, home, page_dir, trusted_proxies=None, need_key: bool = True) -> web.Application:
    page_dir = pathlib.Path(page_dir)
    trusted = parse_networks(trusted_proxies)

    def fail(err: GatewayError) -> web.Response:
        body = {"error": str(err)}
        if isinstance(err, NeedLink):
            body["reason"] = "link"
        return web.json_response(body, status=err.status)

    async def body_of(request: web.Request) -> dict:
        try:
            data = await request.json()
        except Exception:  # bad or oversized body
            data = None
        return data if isinstance(data, dict) else {}

    async def read(name: str) -> bytes | None:
        try:
            return await asyncio.get_running_loop().run_in_executor(None, (page_dir / name).read_bytes)
        except OSError:
            return None

    async def page(request: web.Request) -> web.Response:
        raw = await read("guest.html")
        if raw is None:
            return web.Response(status=404, text="Guest page is not installed.")
        # The page shows pretend demo devices unless it is told it is on a real hub.
        html = raw.decode("utf-8").replace("<html ", "<html data-shc-live ", 1)
        return web.Response(text=html, content_type="text/html", charset="utf-8")

    async def icon(request: web.Request) -> web.Response:
        raw = await read("icon-192.png")
        if raw is None:
            return web.Response(status=404)
        return web.Response(body=raw, content_type="image/png")

    async def hello(request: web.Request) -> web.Response:
        return web.json_response({"home": home.home_name()})

    async def login(request: web.Request) -> web.Response:
        data = await body_of(request)
        try:
            token, booking = gw.login(data.get("code", ""), client_address(request, trusted),
                                      key=data.get("key"), need_key=need_key)
        except GatewayError as err:
            return fail(err)
        return web.json_response({"token": token, "guest": booking["guest"].split(" ")[0], "until": booking["to"]})

    async def logout(request: web.Request) -> web.Response:
        gw.logout(request.headers.get(TOKEN_HEADER))
        return web.json_response({"ok": True})

    async def state(request: web.Request) -> web.Response:
        try:
            booking = gw.session(request.headers.get(TOKEN_HEADER))
        except GatewayError as err:
            return fail(err)
        return web.json_response(home.snapshot(booking))

    async def call(request: web.Request) -> web.Response:
        data = await body_of(request)
        try:
            gw.session(request.headers.get(TOKEN_HEADER))
            domain, service = str(data.get("domain", "")), str(data.get("service", ""))
            clean = gw.check_call(domain, service, data.get("data"), home.guest_entities())
        except GatewayError as err:
            return fail(err)
        await home.call(domain, service, clean)
        return web.json_response({"ok": True})

    @web.middleware
    async def harden(request: web.Request, handler):
        try:
            response = await handler(request)
        except web.HTTPException as err:  # not found, wrong method, body too large
            response = web.Response(status=err.status, text="Not found" if err.status == 404 else err.reason)
        response.headers.update(HEADERS)
        return response

    app = web.Application(middlewares=[harden], client_max_size=MAX_BODY)
    app.add_routes([
        web.get("/", page),
        web.get("/guest.html", page),
        web.get("/icon-192.png", icon),
        web.get("/api/shc/guest/hello", hello),
        web.post("/api/shc/guest/login", login),
        web.post("/api/shc/guest/logout", logout),
        web.get("/api/shc/guest/state", state),
        web.post("/api/shc/guest/call", call),
    ])
    return app


async def start(app: web.Application, port: int, host: str = "0.0.0.0") -> web.AppRunner:
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, host, port).start()
    return runner
