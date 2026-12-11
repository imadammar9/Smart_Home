# Smart Home Co. TV launcher (v0.1)

A home screen for Android TV and Google TV: the apps the installer chose, plus control of the home,
driven by the remote's arrows, OK and Back. English and Arabic (right-to-left).

| Folder | What it is |
|---|---|
| `web/index.html` | Every screen. Plain HTML, CSS and JavaScript, no build step. Opens in a browser for a demo. |
| `android/` | Small Android app that shows `web/` full screen, registers as a home screen, lists installed apps and starts them. No libraries. |

## Try the screens on a laptop
Open `tv/web/index.html` in a browser. Arrow keys move, Enter is OK, Escape is Back. It starts in the demo home (Studio 36).

To try guest mode against the pretend hub: `python3 hub/dev_server.py`, open
`http://localhost:8123/local/shc/tv/web/index.html`, then Settings, Home connection, Guest. Demo code `482913`.

## Two screen layouts (Settings, Screen layout)
- **Guest house** (the default): for rental TVs. One screen only: a large ad space with rotating slides, the stay
  (check-in, check-out, nights left, Wi-Fi), weather, currency, the allowed apps, and optionally the room controls.
  No tabs and no Settings for guests. The installer opens Settings by pressing Up five times at the top of the
  screen, then the PIN. Back or Home leaves Settings again.
- **Guest convenience**: the screen opens with the first app selected, so one press of OK starts it. Everything
  fits on one screen with no scrolling. On the ad space, Left and Right browse the adverts. After four minutes with
  no button pressed the adverts fill the whole screen with a large clock; any button brings the guest screen back.
- **Residence**: Home, Rooms and Settings tabs for an owner's own TV.

## Colours, grouped controls and what each TV controls
- **Colours** (Settings): four palettes, Midnight blue (default), Aurora violet, Emerald, Black and white. Adding
  `#aurora` (or another name) to the page address previews one without saving it.
- **Grouped controls**: controls sit under a strip of categories (Scenes, Lights, Climate, Curtains, Security,
  Appliances). Moving onto a category shows its devices in the row below; the number is how many are on.
- **This TV controls** (Settings): Whole home for a living room TV, or one room for a bedroom TV. A room TV shows
  only that room's devices and scenes, on Home and on Rooms. Smoke and leak alerts always show. This is a display
  choice on the TV, not a security limit: what a guest may control is still decided by the hub.

## Review code, check-out reminders and host messages
Set in the host app, Settings, "Guest panel details"; stored on the hub with the Wi-Fi details.
- **Google review link**: shown as a QR code on the stay card (OK enlarges it; from the ad space press towards the
  stay card to reach it), on the idle screen, and in the check-out reminder. Must start with `https://`.
- **Check-out time**: the top of the guest screen says "Check-out tomorrow at 11:00" the day before, "today" on the
  day, and counts down in the last hour. A reminder opens once on the morning of check-out, once in the last hour
  and once after the time, with the host's phone number and the review code.
- **Message on the guest TV**: one message at a time, up to 280 characters. A new message opens on the TV (and wakes
  the idle screen), then stays as a note at the top until the host empties the box.
- Reminders and messages need the stay, so they show once the guest has entered the door code on the TV. The review
  link is not private and shows without it.

Where the guest house screen gets its content (Guest or Owner connection; the demo shows samples):
- **Adverts**: pictures (JPG, PNG, WebP, best at 1920 x 780) and videos (MP4, WebM, played muted). Upload and remove
  them in the host app, Host tab, "TV adverts". They are kept on the hub in `/config/www/shc/ads/` and every TV
  picks them up within ten minutes. Up to 12; pictures up to 8 MB, videos up to 150 MB. With none, placeholders show.
- **Stay**: check-in, check-out and Wi-Fi from the booking behind the door code.
- **Weather**: the hub's own weather (Home Assistant's weather entity, so set the hub's location to Amman).
- **Currency**: USD, EUR, GBP and SAR against the dinar. Dollar and riyal use their fixed pegs (0.709 JOD per
  dollar, 3.75 riyals per dollar); euro and pound are refreshed by the hub every six hours from Frankfurter
  (European Central Bank reference rates; change with `shc: rates_url:`). Shown as "Indicative": exchange shops differ.

## The three home connections (Settings, Home connection)
- **Demo home**: pretend devices, nothing needed.
- **Owner**: full control over the Home Assistant websocket, like the phone app. Needs the hub address and a
  long-lived access token. Make a separate Home Assistant user for the TV rather than reusing an admin token:
  the token is stored on the TV.
- **Guest**: for rentals. Apps work straight away; lights, curtains, AC and scenes ask for the stay's door code
  and go through the guest gateway (`/api/shc/guest/*`), so the TV can do only what a guest may do, and stops
  working at checkout. No token is stored on the TV.

Set a **Settings PIN** on rental TVs so guests cannot change the connection or the app list.

## Build the app
GitHub builds it on every pull request that touches `tv/`: open the run under Actions, download `shc-tv-debug-apk`.
On a computer with the Android SDK: `cd tv/android && gradle assembleDebug`.

## Put it on a TV
1. On the TV: Settings, System, About, press "Android TV OS build" seven times, then turn on USB or network debugging.
2. `adb connect <tv-address>` then `adb install -r app-debug.apk`.
3. Open "Smart Home Co." from the TV's apps to check it.
4. Make it the home screen. This depends on the TV:
   - If pressing Home offers a choice of home app, pick Smart Home Co. and "Always".
   - On most Google TV devices there is no choice. Turn the stock home screen off for the TV's user, which
     can be undone: `adb shell pm disable-user --user 0 com.google.android.apps.tv.launcherx`
     (undo with `adb shell pm enable com.google.android.apps.tv.launcherx`). The package name differs by brand
     and version; some recent Google TV updates block replacing the home screen, so test on the exact model
     before promising it to a client.

## Not done yet
- Never run on a real TV: the screens are tested in a browser with keyboard arrows, the Android code is
  compile-checked and built by GitHub only.
- The debug build is signed with a throwaway key, so each new build must replace the old one by uninstalling
  first. A fixed signing key comes before any client install.
- Typing the hub address and token uses the TV's on-screen keyboard. Pairing from the phone app would be nicer.
- The hub side of adverts, weather and currency has run only on the pretend hub (`hub/dev_server.py`), not on a real Home Assistant. The currency source could not be reached from the build machine, so its reply format is unconfirmed.
- G-Guard sets are Google TV, so becoming the home screen needs the ADB step above, tested on one real set first.
- Guest house lock-down covers this app only. The remote's own Settings or Assistant buttons, where a remote has them, still open the TV's menus until the TV is set up as a locked single-purpose device (Android "device owner").
- No camera view, no "now playing", no screensaver.
