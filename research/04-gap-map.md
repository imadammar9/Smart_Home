# Gap map: research against the current app

Checked against the code on `main` on 2026-12-05 (`index.html`, `guest.html`, `hub/`). The Android TV launcher lives in pull request 1 and was not inspected line by line.
Pattern references point to sections of [01-ux-patterns.md](01-ux-patterns.md).

## What the app already does well

| Pattern | Where it is in the app |
|---|---|
| Alerts at the top of Home (1) | Alert banner for leak and smoke above everything, plus a connection pill |
| Home summary (1) | Four stats: inside temperature, lights on, door state, live power |
| Scene shortcuts (6) | Scene row on Home; arrival and checkout routines on the Host tab |
| Rooms-first navigation (2) | Rooms tab |
| State in more than colour (4) | A device that is on inverts to an ivory tile and also shows its state in words; unavailable devices get their own style |
| Safe handling of risky actions (3) | Locking is one tap; unlocking goes through a sheet. Guests cannot touch locks at all, and the hub enforces it |
| Detail in a sheet (2, 3) | Lights with brightness, covers, climate and locks open a sheet |
| Activity history (5) | Activity list on the Security tab, with a toast for bad events |
| Guest access limited in time (7) | Door code works from check-in day to checkout day, with lockout after wrong tries |
| No forced account for guests (8) | QR code plus door code, nothing to install |
| Local and offline-aware (4) | Talks to the hub directly; offline shell through the service worker; reconnects |
| Arabic and right to left | Whole app and guest page |
| One look everywhere (10) | Same graphite, gold and glass style in host app and guest page |

## Gaps, ranked

Effort: S is about a day, M a few days, L a week or more. "Hub" means it needs a real Home Assistant to finish.

### Do first

| # | Gap | Why (pattern) | What to build | Effort |
|---|---|---|---|---|
| 1 | No per-command feedback | A tap with no confirmation feels broken (4) | Tile shows "sending", then confirms or reverts with a short failure note and Retry | S |
| 2 | Alerts lack a next action | Every alert pairs with a safe action (5) | Buttons on the banner: Lock door, Call, Dismiss; an "unlocked for 10 minutes" alert; ranked levels | S |
| 3 | No chosen favourites | Favourites above the fold, reorderable (1) | Long-press a tile to pin it to Home; drag to reorder; keep "On now" below | M |
| 4 | Tiles lack room and last event | Card anatomy (3) | Room name under the device name outside its room view; "Locked 9:14 PM" on locks and doors | S |
| 5 | Activity log lives only in the open session | Visible history for locks and sensors (5) | Read history from the hub (logbook) so it survives reloads; filter by door, guest, alarm | M, Hub |
| 6 | Accessibility is thin | State and labels for everyone (4, 12) | Labels on every icon button, live region for alerts, focus order in sheets, reduced-motion coverage, contrast check on glass | S |

### Do next

| # | Gap | Why | What to build | Effort |
|---|---|---|---|---|
| 7 | No push notifications | Time-sensitive events need push (5) | Web push for leak, smoke, door left open, guest arrived. iPhone needs the app installed to the home screen and a secure address | M, Hub |
| 8 | Light control is basic | Google's controller model (3) | Slide on the tile for brightness, separate power button, colour and warmth presets in a row, percentage in text | M |
| 9 | No live cameras | Standard in every competitor (2) | Live view card and event snapshots from the hub | M, Hub |
| 10 | No automations | Sentence builder with templates (6) | Start with five templates (Good night, Away, Welcome home, Sunset lights, Door left open) shown as editable sentences | L, Hub |
| 11 | Guest page extras | One-tap, low-friction guest experience (7, 8) | Check-in and checkout hours, house guide, call or message the host, checkout button that runs the routine | M |
| 12 | Door flow for the host | Aqara's four-tap door is a top complaint (2) | One tap plus a hold-to-confirm, straight from Home | S |
| 13 | Roles | Owner, resident, installer, manager (7) | Resident role without bookings or settings; installer view with device health | L, Hub |
| 14 | Sign-in by pasted token | Setup friction (8) | Home Assistant sign-in flow in place of a pasted long-lived token | M, Hub |

### Later, and differentiators

| # | Idea | Why | Effort |
|---|---|---|---|
| 15 | Live 3D home as navigation | Spatial selection is preferred by testers; we already own a 3D model and viewer (2, 9) | Tap a room in the model to open it; lamps glow in real colour; leak and open-door markers | L |
| 16 | Wall panel mode | Distance design, fixed layout, kiosk (9) | A landscape, large-target, always-on view of the same app, dark by default, wakes on approach if the tablet allows | M |
| 17 | By-type view | Secondary navigation for bulk jobs (2) | Filter chips on Rooms: lights, climate, covers, locks, sensors | S |
| 18 | Energy trend | Simple trend, not analytics (1) | Today and this week against last, from the hub's energy data | M, Hub |
| 19 | Device health screen | Offline diagnostics (4) | List of offline or low-battery devices with last seen; useful for our own service visits | M, Hub |
| 20 | Scene gallery | Designer scenes sell lighting (6) | A small set of named, photographed scenes per room | M |
| 21 | Many homes in one account | Grouping and tags from day one (7) | Home switcher for clients with several properties, and for our support team | L |
| 22 | Voice and assistant | Everyone has one; value today is summaries (11) | Home Assistant's own assistant later; a daily summary line on Home first | L |
| 23 | Home-screen shortcuts | Widgets are not possible for an installed web app | App shortcuts in the manifest for two or three scenes | S |

## Guest page, specifically

| Research says | Guest page today | Gap |
|---|---|---|
| Guests see a limited view | Allowlist enforced on the hub | None |
| No account, proximity or QR setup | QR and door code | None |
| Arabic available | Yes | None |
| One-tap everyday actions | Lights, curtains, climate, scenes | Add check-out button and Wi-Fi join code |
| Help close at hand | Wi-Fi and phone info | Add house guide and direct message link |
| Clear feedback and offline state | Basic offline notice | Same command feedback as gap 1 |

## TV launcher and wall panel

| Research says | Check in the launcher |
|---|---|
| Readable from the sofa, few large items | Font sizes and focus rings at three metres |
| Instant response | Time from remote press to state change |
| Same names and states as the phone app | Shared wording for rooms, devices, scenes |
| Guests see a limited, welcoming view | Guest door code and welcome screens exist as mock-ups |
| Up to nine cameras on Apple's panel | Decide if the door camera appears on TV when the bell rings |
| No ads, no clutter | Keep the app row short |

## Things to avoid, learned from others

- Filling Home with suggestions and promotions (Alexa, Echo Show).
- Showing a state that is not true, or hiding that a device is offline (Tuya, SmartThings).
- Changes that silently fail to apply (ecobee).
- Requiring an account or email code to use something already paid for (Aqara).
- Burying daily controls in menus (Hue, Apple Home).
- Removing a habit in an update without a replacement (Alexa Plus).
- Depending on third-party styling add-ons that break on update (card-mod themes).
- Unrelated features bolted on (Tuya's calorie and pet tools).
