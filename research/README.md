# App research knowledge base

Built on 2026-12-05 from the research document "Smart Home App Design Collection" and the 91 links it cites.
Read this before designing or building any screen of the app, the guest page, the TV launcher or a wall panel.

## Files

| File | Use it when |
|---|---|
| [01-ux-patterns.md](01-ux-patterns.md) | Designing any screen. The rules to follow, each with its source. |
| [02-competitors.md](02-competitors.md) | Deciding a feature. What Apple, Google, Samsung, Amazon, Hue, Aqara, ecobee and Tuya do, and what their users complain about. |
| [03-home-assistant-ecosystem.md](03-home-assistant-ecosystem.md) | Building on Home Assistant. Native cards, community cards, themes, floorplans, openHAB ideas, protocols and integrations. |
| [04-gap-map.md](04-gap-map.md) | Planning work. What the app already does, what is missing, and a ranked backlog. |
| [05-design-resources.md](05-design-resources.md) | Looking for visual references, UI kits and icons. |
| [sources.json](sources.json) | Looking up one source. All 91 links with category, read status and the key takeaway. |

## The ten findings that matter most

1. **Control surface first, settings app second.** A light must feel as fast as the wall switch. Every command needs visible feedback: sent, applied, or failed.
2. **Home screen order:** safety and connection alerts, then favourite controls, then rooms, then scenes and schedules. Settings stay out of the way.
3. **Rooms lead, device types follow.** People think in spaces. A by-type view (all lights, all locks) is a secondary tool.
4. **Device card anatomy:** plain name, room, live state, last event where trust matters, one primary action, at most two secondary. Everything else goes to a detail sheet.
5. **Alerts are ranked by consequence** and each one carries its next safe action (Lock door, View camera, Retry).
6. **State is shown three ways:** colour, words and motion. Never colour alone. Off and offline must look different from on.
7. **Automations read as a sentence** ("When ..., if ..., then ...") with a preview before saving, and start from ready-made templates.
8. **Roles matter:** owner, resident, guest, child, installer, property manager. The app has owner and guest only.
9. **Users of every big app complain about the same things:** devices dropping offline, wrong state, clutter, too many taps for the door, forced accounts, ads. Being local, quiet, fast and account-free for guests is a real advantage.
10. **Our unusual assets** are full Arabic with right-to-left layout (Aqara users ask for Arabic and do not get it), the separate guest page with door code, the bookings tab, and a real 3D model of the home that could become spatial navigation.

## How reliable this is

- Of the 91 links, 73 were opened and read in full, 8 were partial (duplicates of another listing, or pages that only half loaded) and 10 could not be opened (two Reddit threads, three YouTube videos, four Dribbble pages, one ecobee help page). Each is marked in `sources.json`.
- Store ratings, prices and release dates are as the pages showed them in early December 2026. Check again before quoting them to a client.
- Review themes come from the three or four reviews each store page shows, so they are hints, not statistics.
- Agency case-study numbers (RonDesignLab's 72%, 35%, 41%) are the vendor's own and have no stated sample size.
- A few claims in the research document did not match the page it cites. These are noted in `sources.json` under `caveat`.
- The research document is about interface design. It says little about protocols, so that part of file 03 is thin and should be extended by separate research.

## Keeping it current

Add new sources to `sources.json`, put the lesson in the matching file, and update the backlog in `04-gap-map.md` when a gap is closed. Keep private details out: this repository is public.
