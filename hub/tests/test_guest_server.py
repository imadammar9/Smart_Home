"""The guest page's own port: what a public link can and cannot reach."""
import sys, pathlib
from datetime import date
import pytest
pytest.importorskip("aiohttp")
pytest.importorskip("pytest_aiohttp")
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "custom_components" / "shc"))
import core, guest_server
from core import Gateway

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent   # holds guest.html and index.html
CODE, H = "482913", "X-SHC-Guest"


class Home:
    def __init__(self): self.calls = []
    def home_name(self): return "Test Home"
    def guest_entities(self): return {"light.living"}
    def snapshot(self, b): return {"home": "Test Home", "guest": b["guest"].split(" ")[0], "until": b["to"], "entities": []}
    async def call(self, domain, service, data): self.calls.append((domain, service, data))


@pytest.fixture
def gw():
    g = Gateway(today=lambda: date(2026, 12, 5))
    g.add_booking("Lina Haddad", "2026-12-04", "2026-12-07", CODE)
    return g

@pytest.fixture
def home(): return Home()

@pytest.fixture
async def client(aiohttp_client, gw, home):
    # the test client connects from 127.0.0.1, which counts as the tunnel (a trusted proxy)
    return await aiohttp_client(guest_server.build_app(gw, home, ROOT))

async def sign_in(client, gw, ip="5.5.5.5"):
    r = await client.post("/api/shc/guest/login", json={"code": CODE, "key": gw.link_key}, headers={"CF-Connecting-IP": ip})
    assert r.status == 200
    return (await r.json())["token"]


async def test_serves_only_the_guest_page(client):
    for path in ("/", "/guest.html"):
        r = await client.get(path)
        text = await r.text()
        assert r.status == 200 and "data-shc-live" in text and "Guest Panel" in text
    assert (await client.get("/icon-192.png")).status == 200

@pytest.mark.parametrize("path", [
    "/index.html", "/sw.js", "/qrcode.js", "/manifest.webmanifest", "/local/shc/index.html", "/hub/dev_server.py",
    "/api/", "/api/states", "/api/config", "/api/websocket", "/api/shc/guest", "/api/shc/bookings", "/auth/authorize",
    "/auth/token", "/lovelace", "/config", "/../index.html", "/%2e%2e/index.html", "/guest.html/../index.html",
    "/.git/config",
])
async def test_nothing_else_is_reachable(client, path):
    r = await client.get(path)
    assert r.status == 404 and "Host" not in await r.text()

async def test_wrong_methods_refused(client):
    assert (await client.get("/api/shc/guest/login")).status == 405
    assert (await client.post("/api/shc/guest/state")).status == 405
    assert (await client.post("/")).status == 405

async def test_safety_headers_everywhere(client):
    for path in ("/", "/api/shc/guest/hello", "/nope"):
        h = (await client.get(path)).headers
        assert h["Cache-Control"] == "no-store" and h["X-Frame-Options"] == "DENY" and "frame-ancestors 'none'" in h["Content-Security-Policy"]

async def test_login_needs_link_key(client, gw):
    for body in ({"code": CODE}, {"code": CODE, "key": "x" * 22}, {"code": CODE, "key": ["a"]}):
        r = await client.post("/api/shc/guest/login", json=body)
        assert r.status == 403 and (await r.json())["reason"] == "link"

async def test_stranger_without_key_cannot_lock_guests_out(client, gw):
    for _ in range(core.GLOBAL_MAX_FAILS + 10):
        assert (await client.post("/api/shc/guest/login", json={"code": "111111"})).status == 403
    await sign_in(client, gw)

async def test_guest_flow(client, gw, home):
    token = await sign_in(client, gw)
    r = await client.get("/api/shc/guest/state", headers={H: token})
    assert r.status == 200 and (await r.json())["guest"] == "Lina"
    r = await client.post("/api/shc/guest/call", headers={H: token},
                          json={"domain": "light", "service": "turn_on", "data": {"entity_id": "light.living"}})
    assert r.status == 200 and home.calls == [("light", "turn_on", {"entity_id": ["light.living"]})]
    r = await client.post("/api/shc/guest/call", headers={H: token},
                          json={"domain": "lock", "service": "unlock", "data": {"entity_id": "lock.front_door"}})
    assert r.status == 403 and len(home.calls) == 1
    assert (await client.post("/api/shc/guest/logout", headers={H: token})).status == 200
    assert (await client.get("/api/shc/guest/state", headers={H: token})).status == 401

async def test_no_token_no_access(client):
    assert (await client.get("/api/shc/guest/state")).status == 401
    assert (await client.get("/api/shc/guest/state", headers={H: "guess"})).status == 401
    r = await client.post("/api/shc/guest/call", json={"domain": "light", "service": "turn_on", "data": {"entity_id": "light.living"}})
    assert r.status == 401

async def test_wrong_code_pause_follows_the_real_visitor(client, gw):
    bad = {"code": "111111", "key": gw.link_key}
    for _ in range(core.MAX_FAILS):
        assert (await client.post("/api/shc/guest/login", json=bad, headers={"CF-Connecting-IP": "7.7.7.7"})).status == 401
    r = await client.post("/api/shc/guest/login", json={"code": CODE, "key": gw.link_key}, headers={"CF-Connecting-IP": "7.7.7.7"})
    assert r.status == 429                      # that visitor is paused
    await sign_in(client, gw, ip="8.8.8.8")     # another guest, arriving through the same tunnel, is not

async def test_big_or_broken_body_is_refused(client, gw):
    r = await client.post("/api/shc/guest/login", data=b'{"code":"' + b"1" * 10000 + b'"}', headers={"Content-Type": "application/json"})
    assert r.status in (403, 413)
    assert (await client.post("/api/shc/guest/login", data=b"not json")).status == 403
    assert (await client.post("/api/shc/guest/login", data=b"[1,2]")).status == 403


class Req:
    def __init__(self, remote, cf=None): self.remote = remote; self.headers = {"CF-Connecting-IP": cf} if cf else {}

def test_client_address_trusts_the_header_only_from_the_tunnel():
    trusted = guest_server.parse_networks(None)
    a = guest_server.client_address
    assert a(Req("172.30.33.4", "203.0.113.9"), trusted) == "203.0.113.9"        # tunnel add-on
    assert a(Req("192.168.1.50", "203.0.113.9"), trusted) == "192.168.1.50"      # someone on Wi-Fi faking it
    assert a(Req("172.30.33.4", "not-an-ip"), trusted) == "172.30.33.4"
    assert a(Req("172.30.33.4"), trusted) == "172.30.33.4"
    assert a(Req("172.30.33.4", "2001:db8:1:2:aaaa::1"), trusted) == a(Req("172.30.33.4", "2001:db8:1:2:bbbb::2"), trusted)
    assert a(Req("172.30.33.4", "::ffff:203.0.113.9"), trusted) == "203.0.113.9"
    assert a(Req(None), trusted) == "?"
    assert a(Req("10.0.0.1", "203.0.113.9"), guest_server.parse_networks(["10.0.0.0/8"])) == "203.0.113.9"
