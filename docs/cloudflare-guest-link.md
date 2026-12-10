# Put a property's guest page online (Cloudflare Tunnel)

Each property gets its own link, for example `https://studio36.<your-domain>/`. The guest scans the QR
code in the home, or taps the link in the booking message, types the door code, and gets the lights,
curtains and temperature. Nothing in the router changes.

`<your-domain>` is a placeholder. No domain is bought yet. This repository is public, so never commit a
real domain, tunnel token, link key, door code, client name or address.

Status: the guest port and its rules are covered by tests and were tried in a browser against the pretend
hub (`python3 hub/dev_server.py --online`). They have not yet run on a real Home Assistant hub or behind a
real tunnel. Do the "Check it" list at the end on the first real property.

## How it fits together

    guest phone  ->  Cloudflare  ->  tunnel add-on on the hub  ->  guest port 8234  ->  guest gateway
                                                                   (guest page only)

    Home Assistant itself (port 8123: login, dashboards, admin API) is NOT behind the guest link.

- **The guest link reaches the guest page and nothing else.** The integration runs the guest page on its
  own port (8234). That port has no Home Assistant login, dashboard or API on it, so the tunnel cannot
  expose them even if someone mis-sets it.
- **One tunnel per property.** Each hub has its own tunnel and its own token. Deleting one tunnel cuts
  off one property and leaves the rest alone.
- **Strangers cannot try door codes.** Signing in through the guest port needs two things: the door code,
  and the property's link key. The key is a long random value that the hub makes; it rides in the QR code
  and in the host's link after the `#`. Someone who only finds the web address is refused before a code is
  even looked at, and their tries cannot lock real guests out.
- **Wrong codes are slowed down.** Five wrong codes from one visitor pause that visitor for a minute; 30
  wrong codes from everyone in ten minutes pause sign-in for five minutes. Behind the tunnel the hub
  reads the visitor's real address from Cloudflare, so one guest's typos do not pause another guest.
- **Codes end at checkout.** With `checkout_time` set, the code and any phone already signed in stop at
  that time on the checkout day. Without it they run to midnight at the end of the checkout day.
- **Guests never get a Home Assistant token.** They get a short-lived session that can only use the
  guest devices and the safe actions listed in the README. Locks, cameras and switches are refused on
  the hub.

## Once for the business

1. Buy the domain and put it on Cloudflare (buy it through Cloudflare, or point its nameservers there).
2. Use a company Cloudflare account with two-step sign-in turned on. Whoever holds this account can reach
   every property's tunnel.
3. Open Zero Trust in the Cloudflare dashboard and pick the Free plan. At the time of writing it covers
   tunnels at no cost and Access for up to 50 users; check the current plan page before relying on it.

## For each property

Menu names in Cloudflare move around; the steps are what matter.

### 1. Turn on the guest port on the hub

In `configuration.yaml`:

    shc:
      guest_port: 8234
      checkin_time: "15:00"
      checkout_time: "12:00"

Keep the quotes around the times. Restart Home Assistant. From a laptop on the same network,
`http://<hub-address>:8234/` should show the guest page and `http://<hub-address>:8234/index.html` should
say "Not found".

### 2. Create the tunnel

1. Cloudflare dashboard, Zero Trust, Networks, Tunnels, create a tunnel, type Cloudflared.
2. Name it after the property (`studio36`). Copy the tunnel token. Treat it like a password: keep it in
   the company password manager, never in this repository or a chat.
3. Add a public hostname:
   - Subdomain `studio36`, domain `<your-domain>`
   - Service type `HTTP`, URL `homeassistant:8234`

   Cloudflare creates the DNS record for `studio36.<your-domain>` by itself.
4. Do not add a catch-all or any other hostname that points at port 8123 (see "Admin access" below).

### 3. Install the tunnel add-on on the hub

1. In Home Assistant, add the Cloudflared add-on (`homeassistant-apps/app-cloudflared`; Home Assistant now
   calls add-ons "apps") and install it.
2. In its configuration, set only `tunnel_token` to the token from step 2. Leave `external_hostname` and
   `additional_hosts` empty: with a token, routing is set in Cloudflare, not on the hub.
3. Start it, and turn on "Start on boot" and "Watchdog".

### 4. Point the QR code and guest message at the link

In the host app: Settings, Guest panel details, Guest link: `https://studio36.<your-domain>/`.
The app adds the property's link key to the QR code and to "Copy message for guest". Print the QR again
after this step; a QR printed earlier points at the old address.

### 5. Optional extra brake at Cloudflare

Add a rate limiting rule for the property's hostname, path `/api/shc/guest/login`, that blocks an address
making more than a few requests in ten seconds. The hub already limits wrong codes; this stops floods
before they reach the hub.

## Admin access (you and Omar)

Safest: do not put Home Assistant online at all at first. Manage the hub from the property's own network,
or over a private VPN such as Tailscale.

If you want an admin link:

1. Use a separate hostname, one level deep, for example `studio36-admin.<your-domain>`. (Free
   certificates do not cover two levels such as `admin.studio36.<your-domain>`.)
2. **First** create a Cloudflare Access application for that hostname with a policy that allows only your
   own email addresses. **Then** add the public hostname to the tunnel: service `HTTP`, URL
   `homeassistant:8123`. In this order the link is never open without the sign-in.
3. Tell Home Assistant to accept the tunnel, in `configuration.yaml`:

       http:
         use_x_forwarded_for: true
         trusted_proxies:
           - 172.30.33.0/24

4. Home Assistant's own login still applies after the Cloudflare sign-in. Turn on two-step sign-in there too.

Known limit: the Home Assistant phone app does not pass a Cloudflare Access sign-in on its own. The host
web app in a browser does, after you sign in once.

## When the internet is down

The guest link stops working until the internet returns. Everything in the home keeps working: wall
switches, Zigbee devices and automations run on the hub and do not need the internet. A phone on the home
Wi-Fi can still open the guest page at `http://<hub-address>:8234/` with the same link key.

## Changing or cutting access

- One guest: delete the booking. The code and any signed-in phone stop at once.
- Everyone holding the old QR or link: replace the link key (admin command `shc/link_key/new`; not yet a
  button in the host app), then print the QR again. Guests already signed in stay signed in until checkout.
- The whole property: delete its tunnel in Cloudflare, or stop the add-on.

## Check it

On the first real property, from a phone on mobile data (not the home Wi-Fi):

- [ ] `https://studio36.<your-domain>/` shows the guest page, not a "Demo" badge.
- [ ] `/index.html`, `/api/states`, `/auth/authorize` and `/lovelace` on that address all say "Not found".
- [ ] Typing the web address by hand (no QR) and a valid code is refused with "scan the QR code".
- [ ] Scanning the QR and typing the code works; lights respond.
- [ ] Five wrong codes pause that phone for a minute; a second phone can still sign in.
- [ ] A booking that ended, or one that has not started, is refused.
- [ ] After checkout time the signed-in phone drops back to the code screen.
- [ ] `https://www.ssllabs.com/ssltest/` or the browser padlock shows a valid certificate.
