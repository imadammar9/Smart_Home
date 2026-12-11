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
- **Residence**: Home, Rooms and Settings tabs for an owner's own TV.

The ad slides, weather and currency are placeholders with sample values for now (marked "Sample" on screen).
The stay dates are real in Guest connection: they come from the booking behind the door code.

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
- Guest house layout: adverts, weather and currency are placeholders, not live yet.
- Guest house lock-down covers this app only. The remote's own Settings or Assistant buttons, where a remote has them, still open the TV's menus until the TV is set up as a locked single-purpose device (Android "device owner").
- No camera view, no "now playing", no screensaver.
