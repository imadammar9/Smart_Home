# Design resources

Numbers in brackets refer to `sources.json`.

## Real app screens (use for flows)

| Resource | What you get | Cost noted |
|---|---|---|
| Official store listings [1, 2, 6, 18, 21, 26, 28, 31, 37] | The screens each company chose to sell with | Free |
| Mobbin [3, 48, 49, 50] | Searchable screenshots and flows from real apps, exports to Figma, has a connector for AI tools | From about $10 a month billed yearly; free tier is tiny |
| Screensdesign [3] | About 2,600 iOS apps with flow videos and store screenshots | From about $25 a month |
| Page Flows [51] | Recorded, annotated user flows from well-known apps | About $99 a year, 3-day trial |
| Home Assistant demo [5] | A live, clickable dashboard | Free |
| HA Interactive Floorplan demo [89] | A live floorplan without a hub | Free |

## Concept work (use for mood only)

- Dribbble tags and one shot [47, 52, 53, 54]: could not be read by our tools; open them by hand.
- Muzli's 30 examples [55]: a 2016 list of concept shots. Recurring subjects: thermostat dials, room cards, watch control, curtain control, monitoring dashboards.
- Pixso's eight styles [57]: soft neumorphic, black and white minimal, flat, real-scene photos, simple dark, dark and warm, green with 3D, flat illustration. "Dark and warm with fine icons" and "black and white minimal" match our direction.
- Shutterstock [61]: stock photos and device frames for marketing.

Concept shots often ignore delay, offline states and contrast. Take colour and type ideas, not layouts. [9]

## Case studies

| Study | Useful content |
|---|---|
| RonDesignLab [56] | Spatial zone selection, widget controls, scene presets, drag devices into rooms, resident-to-attendant requests with priorities. Numbers are the agency's own. |
| DEV Community [59] | Three personas, four test findings and the fixes: templates for automations, reordering, security prominence, guided tips. |
| Medium, "Hello Home" [58] | Interview findings: profiles per person, touch preferred over voice, offline mode is a must, suggestions must be overridable. Critique of the Alexa home screen. |
| Behance redesign via Reddit [60] | Could not be opened. It is the design that inspired Mushroom cards. [83] |

## UI kits and templates

| Kit | Contents | Note |
|---|---|---|
| Freebiesbug starter kit [4] | Three screens: summary, temperature, energy. Gradients and glows. | Free, licence not stated |
| CoShell watch and mobile [62] | Login, dashboard, rooms, add device, device settings, for phone and watch | Free; rare watch reference |
| TitanUI dashboard [65] | One dashboard by AR Shakir | Personal use |
| Figma community "Smart Home App" [66] | Could not be read | |
| Uizard Homelogy [67] | Entry, add device, multi-room home, family user screen | Needs Uizard Pro |
| Untitled UI [63] | Large Figma kit and React components | Paid; React and Tailwind |
| shadcn/ui [68] | Open-source accessible components | React and Tailwind |
| UX Pilot [69] | AI wireframes and flows, exports to Figma | Free start |
| Free Mockup [70] | Device frames for presentations | Check licence page |

Our app is plain HTML, CSS and JavaScript with no build step, so React kits are references for behaviour and spacing, not code we can drop in.

## Icons

| Set | Size | Note |
|---|---|---|
| Material Design Icons in Home Assistant [71] | Thousands | The names entities already use on the hub |
| Material Icons [72] | 2,100+ in five styles | Google's set |
| Phosphor [73] | Flexible family in several weights | Good match for a refined look |
| Hass-Custom-Icons [74] | Brand and service logos | GPL-3.0; keep out of our code unless licence is acceptable |
| Custom Brand Icons, Hue icons, KNX forum icons [75] | Brand logos, Hue fixtures, 900+ building icons | Loaded on the hub |

The app currently draws its own small inline icon set. Keep one set and one weight across host app, guest page and TV launcher.
