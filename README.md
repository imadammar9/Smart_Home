# Smart Home Co. app (v0.3)

Plain HTML, CSS and JavaScript. No build step.

| File | What it is |
|---|---|
| `index.html` | Host / owner app: home, rooms, security, bookings, settings. Installs to the phone home screen. |
| `guest.html` | Guest page, fully separate. Opened by the QR code. Signs in with the door code. Holds no host access. |
| `hub/custom_components/shc/` | Home Assistant integration: checks door codes, keeps bookings, limits guests to guest devices. |
| `hub/custom_components/shc/guest_server.py` | The guest page on its own port, for a public guest link. Serves the guest page and nothing else. |
| `docs/cloudflare-guest-link.md` | How to put a property's guest page online with a Cloudflare Tunnel. |
| `hub/dev_server.py` | Pretend hub for testing on a laptop, using the same rules as the real integration. |
| `hub/tests/` | Tests for the guest rules: `python3 -m pytest hub/tests` (the guest port tests need `pip install aiohttp pytest-aiohttp`) |
| `manifest.webmanifest`, `sw.js`, icons, `qrcode.js` | Install support, offline shell, QR drawing (qrcode-generator, MIT). |

## Try it on a laptop (no hub needed)
    python3 hub/dev_server.py
Open `http://localhost:8123/local/shc/guest.html`, code `482913`. A phone on the same Wi-Fi can use
`http://<laptop-address>:8123/local/shc/guest.html`.

To try the guest page the way a public link reaches it: `python3 hub/dev_server.py --online`, then open the
`http://localhost:8234/#k=...` address it prints.

## Install on a Home Assistant hub
1. Copy everything except `hub/` to `/config/www/shc/`.
2. Copy `hub/custom_components/shc/` to `/config/custom_components/shc/`.
3. Add `shc:` to `configuration.yaml` and restart Home Assistant.
4. Host: open `http://<hub>:8123/local/shc/index.html`, Settings, My hub, paste a long-lived access token
   (must be an admin user), then Share, Add to Home Screen.
5. Host tab: add a booking, print the QR. It points to `/local/shc/guest.html`.

Guests' phones must be able to reach the hub address in the QR. If the guest Wi-Fi is isolated from the
hub, allow it through to the hub's port 8123 only, or set a public address under Settings, Guest link.

## Guest page online
Each property can have its own public link (`https://studio36.<your-domain>/`) through a Cloudflare Tunnel,
with no router changes. Setup and safety notes: [docs/cloudflare-guest-link.md](docs/cloudflare-guest-link.md).

## What guests can and cannot do
- Can: lights (on, off, brightness), curtains, AC temperature and mode, scenes named welcome/evening/movie/sleep,
  see leak and smoke alerts. Or exactly the list under `shc: guest_entities:` if you set one.
- Cannot: locks, switches (water heater, hob), cameras, scripts, anything else. Refused on the hub, not just hidden.
- A code works only from check-in day to checkout day, or from check-in time to checkout time if
  `checkin_time` and `checkout_time` are set. Five wrong tries from one phone pause it for a minute.
- Through the public link, sign-in also needs the property's link key, which is in the QR code and the host's link.

## Not done yet
- The integration has not run on a real Home Assistant yet (rules are tested; the HA wiring is not).
- Door codes are not yet programmed into the physical lock.
- The public guest link has not run behind a real tunnel yet.
- Check-in and checkout hours are one setting for the property, not per booking.
- Replacing the link key has no button in the host app yet.

## Working on this with Claude Code
Open this folder in Claude Code. The `.claude/` folder sets up:
- Hooks: the guest gateway tests run after every edit under `hub/`; a reminder to bump the cache name in `sw.js` when a cached app file changes; `qrcode.js` (third-party) cannot be edited.
- Skills: `/deploy-to-hub <hub>` and `/i18n-check` (Arabic and English texts match).
- Reviewers: `security-reviewer` (guest gateway) and `ui-reviewer` (accessibility, right-to-left, phone layout).
- `.mcp.json`: Playwright, so Claude can open the app in a browser. Needs Node.js.
