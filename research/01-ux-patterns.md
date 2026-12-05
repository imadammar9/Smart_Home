# UX patterns and rules

Each rule ends with the sources it comes from, as numbers from `sources.json`.

## 1. Home screen

**Order of content, top to bottom** [9]
1. Home-wide safety or connection alerts.
2. Favourite controls, above the fold.
3. Remaining devices grouped by room.
4. Active scenes and scheduled automations.
5. Account, integrations and firmware live in Settings, not here.

**The first screen answers three questions fast:** what is happening, what needs attention, what can I control right now. [9]

| Block | Best for | Requirement |
|---|---|---|
| Favourite devices | Daily controls | Large touch targets, instant state feedback |
| Room cards | Medium and large homes | Device count, alerts, room temperature or motion |
| Priority alert strip | Safety and reliability | Persistent, never blocking |
| Scene shortcuts | Repeated routines | One tap, with confirmation for risky ones |
| Energy summary | Ongoing optimisation | A simple trend, not dense analytics |

- Size follows frequency and risk. A thermostat earns more space than a humidity sensor. A lock earns a visible confirmed state. [9]
- Let people reorder and choose favourites. Testers ask for this every time. [59, 58]
- Security devices get more visual weight than comfort devices. [59]
- A summary of the home at the top is now standard: Google "what's happening at home", Samsung "Home Insight", Apple notification summaries. [2, 11, 18, 1]
- Context can reorder things: Bubble Card moves the room with motion to the front; dashboards are heading toward shortcuts chosen by time, room and occupancy. [81, 9]
- Show few things, reveal more on condition. Conditional cards and sections keep dense homes readable. [8, 78]

## 2. Navigation

- Rooms first. Offer device types as a secondary view for bulk jobs such as checking every lock or camera. [9]
- openHAB generates three views from one model of the home: by location, by equipment, by property (for example every temperature). Worth copying as filters. [76]
- Spatial navigation: a plan of the home where tapping a room opens its controls uses spatial memory. One agency reports 72% of testers preferred it (vendor figure). [56]
- Pop-up sheets over the current screen feel more like an app than page changes. Give several ways to close: swipe down, close button, back. A sheet may open by itself when something needs attention, such as a security event. [81]
- Keep depth shallow. Complaints about Hue, ecobee, Alexa and Apple Home all mention settings buried in menus. [26, 31, 58, 1]
- Use the same names and the same state logic on phone, tablet, TV, watch and wall panel. [9]

## 3. Device card

**Contains** [9, 77]
- Name in plain words ("Front door lock", never a model number).
- Room or zone.
- Live state, including offline and updating.
- Last event with time when trust matters ("Locked at 9:14 PM").
- One primary action. One or two secondary controls at most.

**Does not contain:** schedules, calibration, full history, modes. Those open in a detail sheet. [9]

**Tap model worth copying from Home Assistant's Tile card:** tapping the icon toggles, tapping the body opens detail. A round background behind the icon signals that it is tappable; no background means no action. [77, 64]

**Lights, the Google Home 2025 model:** [7]
- Touching the tile adjusts brightness; it no longer toggles.
- A separate power button sits at the top corner.
- The percentage is shown as text, with a haptic tick while dragging.
- The off state changes the shape of the control, not only its colour.
- Colours are a horizontal row of presets; the first opens full colour and temperature pickers.
- Favourite, history, help and settings sit in a sheet behind a three-dot button.

**Other useful details**
- A linked power reading under the device name ("42 W"). [10]
- Haptic tick every 10% while dragging a slider. [10]
- Read-only entities get a status pill, not a fake switch. [10]
- Risky actions take a confirmation; safe ones never do. On House Plan, locks cannot be opened by an accidental tap. [10, 16]
- Widget-style controls cut task time by 35% in one agency test (vendor figure). [56]

## 4. State and feedback

- Show state three ways: colour, words, motion. Colour alone fails in bright rooms, in dark themes and for colour-blind people. [9]
- Distinct states to design for every device: on, off, offline, updating, locked, unlocked, active, idle. [9]
- A command with no visible confirmation feels broken even if the device obeys a second later. Show the journey: sent, applied, failed. [9, 59]
- Many icons have no "off" version, so an off device can look on. Fix with a slash, lower opacity, or a different container. [64]
- Show real light colour and brightness on the tile or plan. [10, 89]
- Motion explains cause and effect. It is not decoration. Google's plug switch animation is praised because it confirms the action. [9, 7]
- Offline devices deserve a recovery path. Samsung added an offline diagnostics screen. [18]

## 5. Alerts

| Level | Examples | Treatment |
|---|---|---|
| Low | Plug disconnected, update available | Inline banner |
| Time-sensitive | Motion, door opened, guest arrived | Push notification |
| Safety or security | Smoke, water leak, exterior door unlocked, camera failed | Persistent strip plus push; confirmation dialog for the dangerous action |

- Every alert carries its next safe action: Lock door, View camera, Retry, Dismiss. [9]
- Keep a visible history for locks, cameras, alarms and sensors. [9, 1]
- Group related notifications into one summary. [1]
- A notifications tab with an event log tests well. [59]

## 6. Scenes and automations

- Scenes are one tap. Use names from life: Relax, Focus, Movie night, Good night, Away. [56, 27]
- Hue ships over 30 designer scenes and builds a scene from a photo. Ready-made beauty matters more than a blank editor. [27, 26]
- Automation builder as a sentence: "When motion is detected, if it is after sunset, then turn on the hallway light for 5 minutes." Four steps: trigger, conditions, actions, plain-language preview. [9]
- Start from templates ("Bedtime", "Leave home"). A blank builder was too hard for non-technical testers. [59]
- Proven everyday automations: wake up and go to sleep, home and away, sunset and sunrise, timers, random timing to look occupied, action when motion stops. [27, 26]
- Offer the same time options everywhere. Hue users complain that sunrise and sunset work in some automations and not others. [26]
- Show which routines are used most and what ran recently. [18]
- If the system suggests or learns, the person must be able to override. People want help, not autonomy. [58]

## 7. People and permissions

- Roles to plan for: owner, resident, guest, child, installer, property manager. Limit risky controls by role without hiding everyday ones. [9]
- Guest access should be time-limited and cover locks specifically. [1]
- Apple Home users complain they cannot choose who sees which camera or device. Granular sharing is a gap in the market. [1]
- Ask for a permission at the moment the feature needs it, with the reason, never in a long first-run list. [9]
- Profiles per family member are a strong wish; shared settings cause conflicts. [58]
- Multi-site managers need grouping and tags; ecobee's business app is criticised for lacking them. [34]

## 8. Onboarding and setup

- Forced accounts, activation emails and password rules are a top complaint (Aqara, Samsung login loops). Ask for as little as possible. [28, 18]
- Pairing must be forgiving: QR scanning that fails and unclear Matter steps cost trust. [26, 28]
- Start people with ready scenes and a working home, not an empty screen. [56]
- Teach with short tips in place, not a manual. [59]
- Apple's display sets up by holding a phone near it. Proximity beats typing. [43]

## 9. Wall panels, displays and TV

- Design for distance: large targets, few items, glanceable widgets. A 7-inch screen is unreadable from a few steps away. [38, 8]
- A dedicated control panel (Echo Hub) is liked for an intuitive, customisable home screen and for waking by proximity. It is criticised for slow response and for lacking a dark mode. [38]
- Advertising on a home display is resented. [38]
- Apple HomeView: a "Home Modular" face with favourite accessories, tiles for temperature, lights, cameras; tapping temperature opens humidity, air quality and related shades and fans; up to nine camera feeds; personal profiles for six people; guest access limits. [40, 41, 42, 44]
- Fixed layouts suit a wall tablet because the screen never changes; responsive layouts suit phones. [80]
- A wall dashboard can mix a huge clock with dense detail sections using per-section themes. [79, 78]
- A kiosk mode shows only the plan or the panel, full screen, with sizes saved per display. [16]
- Match content to hardware: e-ink for calm always-on status, tablet for family control. Define the panel's main job before styling it. [8]

## 10. Visual style

- Dark, warm tones with fine icons read as refined and premium. Black and white with generous space reads as high-end. [57]
- Frosted glass depends entirely on what sits behind it; over a plain background it looks flat. Keep text contrast safe. [88, 10]
- Glass tiles: adjustable background opacity, a glowing "lens" on sliders, live colour from the lamp. [10]
- Card-based layouts replace long lists. [56]
- Real photos or a real model of the home shorten learning because people recognise their own space. [57, 56]
- Rounded corners around 28px define the Material 3 look; our look is closer to Apple's. [86]
- Avoid decorative concept layouts that ignore latency, offline states and contrast. Dribbble shots are mood, not specification. [9]

## 11. Voice and AI

- All large platforms now put an assistant in front: Gemini for Home, Alexa Plus, Siri AI, Tuya's AI assistant. [2, 21, 40, 37]
- Reviewers say Gemini still struggles with some device control and Alexa Plus broke habits people relied on. [38, 21]
- Research participants often prefer touch to voice because of noise and misheard commands. [58]
- Useful AI today: summaries of events, describing camera clips, searching history. [1, 2]

## 12. Checklist before shipping a screen

- [ ] Can someone tell on, off and offline apart without colour?
- [ ] Does every tap show sent, done or failed?
- [ ] Is the most used control reachable in one tap from Home?
- [ ] Is the name plain language, with its room?
- [ ] Does each alert offer a safe next action?
- [ ] Do risky actions (unlock, disarm, delete) ask first, and nothing else?
- [ ] Does it read correctly in Arabic, right to left?
- [ ] Are touch targets large enough for a thumb, and for a wall panel at arm's length?
- [ ] Does it still make sense when the hub or the internet is unreachable?
- [ ] Are the names and states identical on the host app, guest page and TV launcher?
