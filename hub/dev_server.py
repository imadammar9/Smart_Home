"""Local test server: serves the app and a pretend hub with the real guest-gateway rules.

    python3 hub/dev_server.py            then open http://localhost:8123/local/shc/index.html#guest
Demo code: 482913. Phones on the same Wi-Fi can scan the QR if you open the page by this computer's address.

    python3 hub/dev_server.py --online   also runs the guest page on its own port 8234, the way a
                                         public guest link reaches it (needs: pip install aiohttp)
"""
import json, pathlib, sys
from datetime import date, timedelta
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hub" / "custom_components" / "shc"))
from core import Gateway, GatewayError  # noqa: E402

d = lambda n: (date.today() + timedelta(days=n)).isoformat()
GW = Gateway({"info": {"wifi": "Studio36-Guest", "pass": "welcome36", "phone": "+962 7 0000 0000"}})
GW.add_booking("Lina Haddad", d(-1), d(2), "482913")
GW.add_booking("Omar Khalil", d(4), d(7), "730156")
E_ = lambda s, n, **a: {"state": s, "attributes": {"friendly_name": n, **a}}
HOME = {
    "light.living_ceiling": E_("on", "Living room ceiling", supported_color_modes=["onoff"]),
    "light.living_led": E_("on", "TV wall LED", supported_color_modes=["brightness"], brightness=153),
    "light.bedroom_bedside": E_("off", "Bedside lamps", supported_color_modes=["brightness"], brightness=90),
    "cover.living_curtain": E_("open", "Curtain", current_position=100),
    "climate.living_ac": E_("heat", "Air conditioner", temperature=23, current_temperature=21.5, hvac_modes=["off", "cool", "heat", "auto"], min_temp=16, max_temp=30),
    "scene.evening": E_("scening", "Evening"),
    "binary_sensor.kitchen_leak": E_("off", "Kitchen leak sensor", device_class="moisture"),
    "lock.front_door": E_("locked", "Front door"),          # must never reach a guest
    "switch.water_heater": E_("on", "Water heater"),         # must never reach a guest
}
GUEST = {e for e in HOME if e.split(".")[0] in ("light", "cover", "climate", "scene", "binary_sensor")}


def apply(domain, service, data):
    for eid in data["entity_id"]:
        e = HOME[eid]; a = e["attributes"]
        if domain == "light":
            e["state"] = {"turn_on": "on", "turn_off": "off"}.get(service, "off" if e["state"] == "on" else "on")
            if "brightness" in data: a["brightness"] = data["brightness"]
        elif domain == "cover":
            if service == "set_cover_position": a["current_position"] = data["position"]
            elif service != "stop_cover": a["current_position"] = 100 if service == "open_cover" else 0
            e["state"] = "open" if a["current_position"] > 0 else "closed"
        elif domain == "climate":
            if service == "set_temperature": a["temperature"] = data["temperature"]
            elif service == "set_hvac_mode": e["state"] = data["hvac_mode"]
            else: e["state"] = "heat" if service == "turn_on" else "off"


class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, path):
        p = path.split("?")[0].split("#")[0]
        if p.startswith("/local/shc/"):
            rel = p[len("/local/shc/"):] or "index.html"
            target = (ROOT / rel).resolve()
            if ROOT in target.parents and "hub" not in target.relative_to(ROOT).parts:
                return str(target)
        return str(ROOT / "__missing__")
    def send(self, obj, status=200):
        b = json.dumps(obj).encode(); self.send_response(status)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def api(self, method):
        tok = self.headers.get("X-SHC-Guest"); p = self.path.split("?")[0]
        body = {}
        if method == "POST":
            try: body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            except ValueError: body = {}
            if not isinstance(body, dict): body = {}
        try:
            if p == "/api/shc/guest/hello": return self.send({"home": "Studio 36"})
            if p == "/api/shc/guest/login":
                t, b = GW.login(body.get("code", ""), self.client_address[0])
                return self.send({"token": t, "guest": b["guest"].split(" ")[0], "until": b["to"]})
            if p == "/api/shc/guest/logout": GW.logout(tok); return self.send({"ok": True})
            if p == "/api/shc/guest/state":
                b = GW.session(tok)
                return self.send({"home": "Studio 36", "guest": b["guest"].split(" ")[0], "until": b["to"], "info": GW.info,
                                  "entities": [{"entity_id": k, "area": None, **HOME[k]} for k in sorted(GUEST)]})
            if p == "/api/shc/guest/call":
                GW.session(tok)
                clean = GW.check_call(str(body.get("domain", "")), str(body.get("service", "")), body.get("data"), GUEST)
                apply(body["domain"], body["service"], clean); return self.send({"ok": True})
        except GatewayError as e:
            return self.send({"error": str(e)}, e.status)
        self.send({"error": "not found"}, 404)
    def do_GET(self):
        return self.api("GET") if self.path.startswith("/api/") else super().do_GET()
    def do_POST(self): self.api("POST")


class OnlineHome:
    """What the guest port needs to know about the pretend home."""
    def home_name(self): return "Studio 36"
    def guest_entities(self): return GUEST
    def snapshot(self, b):
        return {"home": "Studio 36", "guest": b["guest"].split(" ")[0], "until": b["to"], "info": GW.info,
                "entities": [{"entity_id": k, "area": None, **HOME[k]} for k in sorted(GUEST)]}
    async def call(self, domain, service, data): apply(domain, service, data)


def run_online(port=8234):
    import asyncio, threading
    import guest_server
    async def main():
        await guest_server.start(guest_server.build_app(GW, OnlineHome(), ROOT), port)
        await asyncio.Event().wait()
    threading.Thread(target=lambda: asyncio.run(main()), daemon=True).start()
    print(f"http://localhost:{port}/#k={GW.link_key}   (guest page as a public link sees it; code 482913)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--online"]
    if "--online" in sys.argv:
        run_online()
    port = int(args[0]) if args else 8123
    print(f"http://localhost:{port}/local/shc/index.html#guest   (code 482913)")
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
