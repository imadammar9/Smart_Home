# Competitors and reference products

Figures are as shown on the store pages in early December 2026. Review themes come from the few reviews each page displays.

## Phone apps

| App | Rating shown | What it does well | What users complain about | Lesson for us |
|---|---|---|---|---|
| **Apple Home** | 2.2 (about 7K, US App Store) | Works locally and offline; scenes; time-limited guest access to locks; activity history for doors and sensors; four cameras on the Home tab; adaptive lighting and temperature; energy view | Cluttered and hard to customise; tabs that cannot be hidden; no control over who sees which camera or device; one viewer per camera | Let the owner hide what they do not use. Offer fine-grained sharing. |
| **Google Home** | 4.6 (about 1.4M, iOS) | Status of the home at a glance; device dashboards; camera live view and event history; ask in plain language (Gemini); new light controller (see patterns file) | Slow and cumbersome for thermostats; shrinking partner support; 681 MB download | Speed and small size are selling points. Copy the light controller ideas. |
| **Samsung SmartThings** | 4.6 (over 5M, Android) | Redesigned Home tab with quick access; Home Insight summary; routine insights (top three routines, recent activity); offline diagnostics screen; faster control on the same Wi-Fi as the hub; watch tiles; 3D map view; AI energy mode | Disconnects, several taps to get a response, login loops, widgets forgetting their device | Local control and honest offline handling. A device health screen. |
| **Amazon Alexa** | 4.4 (about 5.6M, Android) | Home page with quick controls; customisable Devices views; speaker groups; intercom | Updates removed habits people relied on; cluttered home with suggestions; hard to move devices between groups | Do not fill Home with suggestions. Never remove a habit without a replacement. |
| **Philips Hue** | 4.4 (about 160K, Android) | Rooms and zones; over 30 designer scenes; scene from a photo; natural light through the day; wake, sleep, home and away, sunset routines; security centre; home-screen widgets | Settings buried in menus; inconsistent automation options; sign-in failures; forced room assignment | Scenes are the product. Keep options consistent across automations. |
| **Aqara Home** | 4.5 (about 17K, Android) | Homes and rooms; leak, motion, climate monitoring; sensor automations; scenes | Account required; remote door opening takes four taps; lock connection drops; Matter setup confusing; Arabic users ask for Arabic | One-tap door flow with a safe confirm. Arabic is a differentiator. |
| **ecobee** | 4.8 (about 233K, iOS) | Thermostat, cameras, sensors and energy in one; maintenance and filter reminders; arrive-home preheating | Changes taking minutes to apply or reverting; manual reconnect after Wi-Fi loss; menus hard to navigate | Reconnect by itself. Confirm that a change really applied. |
| **ecobee SmartBuildings** | 3.1 (about 30) | All thermostats across buildings in one list | Too many taps per unit; no grouping or tags | If we manage many client homes, build grouping from day one. |
| **Tuya Smart** | 4.6 (about 530K, Android) | Cross-brand control; routines by time, weather, device state; energy tips | Devices offline after updates; wrong state shown; several disconnected Tuya apps; unrelated AI features piled in | Stay focused on the home. State must be true. |

## What the leaders shipped in 2025 and 2026

- A summary of the home at the top of the first screen (Google, Samsung, Apple).
- Redesigned Home tabs built around favourites and quick access (Samsung, Amazon).
- Camera event history as a first-class view (Google, Apple).
- Energy monitoring and saving modes (Samsung, Apple, ecobee, Tuya).
- An assistant that takes plain-language requests (Gemini for Home, Alexa Plus, Siri AI).
- Local control over Matter for speed and reliability (Google).
- According to the research document, Apple ended support for the original HomeKit architecture on 10 February 2026. The cited video could not be opened, so treat the date as unconfirmed.

## Smart displays and wall panels

| Product | Price shown | Notes |
|---|---|---|
| **Apple HomeView** | $299 | 7-inch, tabletop or wall model (mount about $60 extra). Launched 13 November 2026, not in the EU. Faces with widgets, a Home Modular face of favourite accessories, up to nine camera feeds, profiles for six people recognised by face or voice, guest access limits, works with Matter. Reviewers: premium design, good HomeKit and Matter integration, screen sometimes too small, expensive. |
| **Amazon Echo Hub** | $180 | 8-inch control-only wall panel. Liked: easy setup, proximity wake, customisable home screen, intuitive. Disliked: slow response, no dark mode, camera previews only for Ring. |
| **Amazon Echo Show 8, 11, 15** | $150, $220, $300 | Media displays with widgets. The 15 is wall-mounted like a picture frame; its widgets feel awkward. The 11 shows many ads by default. |
| **Google Nest Hub (2nd gen)** | $100 | 7-inch, no camera, hand gestures, Gemini for Home. Praised for intuitive interface and smart home controls. |
| **Google Nest Hub Max** | $229 | 10-inch with camera and face match; hard to find. |

**Lessons for a luxury wall panel or our TV launcher**
- Control first, no ads, no entertainment clutter.
- Must respond instantly; slowness is the top complaint about the one dedicated panel on the market.
- Offer a dark mode and wake on approach.
- Show cameras from any brand.
- Personal content only after the person is recognised; guests see a limited view.
- At $299 Apple now sells the "premium panel" story. Our answer is what Apple cannot do: any brand of device, Arabic, guest and booking flows, a panel styled for the specific home.

## Open-source platforms

| Platform | Idea worth taking |
|---|---|
| **Home Assistant** | Sections layout, Tile card tap model, conditional visibility, per-section themes, live demo embeds. See file 03. |
| **openHAB** | One model of the home generates Location, Equipment and Properties views automatically. Fixed layouts for wall tablets. Page visibility by role (not a security boundary, as their docs warn). A built-in chatbot. |

## Our position

| We have | Others lack |
|---|---|
| Full Arabic and right-to-left | Aqara users ask for Arabic; most luxury installers ship English-only panels |
| Guest page with door code, no account, no app | Big apps require accounts and installs |
| Bookings, arrival and checkout routines | None of the consumer apps handle short stays |
| Local hub, works on the home network | Cloud apps suffer disconnects and delays |
| One brand look across phone, guest page and TV | Each vendor app looks different |
| A real 3D model of the home | Samsung has a 3D map view; few others do |

| Others have | We lack |
|---|---|
| Cameras with event history | A placeholder card only, no live view or history |
| Automations and routine builders | Only fixed arrival and checkout routines |
| Push notifications | None yet |
| Energy trends | A single live power number |
| Favourites and reordering | Home shows "on now", not chosen favourites |
| Roles beyond owner and guest | No resident, installer or manager role |
| Widgets, watch, voice | None |
