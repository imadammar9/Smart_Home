# Home Assistant ecosystem, protocols and integrations

Numbers in brackets refer to `sources.json`.

## Native Home Assistant building blocks

**Sections view** [78]
- A grid of sections. Up to four side by side by default; fewer on small screens; stacked on phones.
- Each section has a width, an optional heading, and visibility conditions (same conditions as the conditional card).
- Automatic sections fill themselves from devices and stay current.
- Since release 2026.5 a section can carry its own theme, plus a background colour and opacity. [79]
- A footer card can stay pinned while scrolling.
- Drag and drop to reorder; "dense" placement fills gaps.

**Tile card** [77]
- Icon, name, state, optional badge, and "features" (extra controls) below or inline.
- Tapping the body opens detail; tapping the icon toggles. A round icon background means the icon is tappable.
- State line can show state, last changed, or any attribute, with relative time.
- Colour comes from state, domain and device class unless set.

**Live demo embeds** [12]
- `https://demo.home-assistant.io/embed.js` renders real cards, sections, views or whole dashboards on any web page against a pretend backend in the browser.
- Wrap entity states in `<ha-embed-provider>`, then add `<ha-embed-card>`, `<ha-embed-section>`, `<ha-embed-view>` or `<ha-embed-dashboard>`.
- Lights, climate and covers respond as the real ones do. No edit mode.
- **Use for us:** a sales demo page or a client preview without a hub. Our own app already has a demo mode, so this matters mainly if we ever ship standard Home Assistant dashboards.

**Icons** [71, 64, 75, 74]
- Home Assistant uses Material Design Icons. Many have no "off" variant, so show off with a slash, opacity or container change.
- Extra packs load as a small script: brand icons (`phu:`), Hue fixtures (`hue:`), KNX forum icons (`kuf:`), Hass-Custom-Icons (`cust:`, GPL-3.0).

## Community cards

| Project | What it is | Idea to take | Licence or note |
|---|---|---|---|
| **Bubble Card** [81] | Minimal cards plus pop-ups and a store of over 100 modules | Pop-up sheets opened by a link or by an entity state; many ways to close; a bottom row of room buttons that reorders by motion | Needs no other card |
| **Mushroom** [83, 85] | Rounded, consistent cards, fully editable without code | A slim row of "chips" at the top for presence, weather, power; one card type per device kind; deliberately limited options | No dependencies |
| **UI Lovelace Minimalist** [84] | A theme built on button-card templates | Card anatomy: status dot, icon, two text lines, optional controls. Colour by category: orange for light and electricity, red for heating, blue for on/off, green for outdoors | Built on button-card |
| **Liquid Glass Tile Card V2** [10] | Frosted multi-row tile in the iOS 26 style | Toggle, bar and ring rows; glowing lens knob; haptic tick per 10%; live lamp colour; linked power reading; confirmation on risky rows | Sections view only |
| **Custom Card Features** [87] | Extra controls for tiles | Buttons with press-and-hold "momentary" mode, selectors, spinboxes that send once after you stop, swipeable toggles | Haptics optional |
| **Material You theme** [86] | Material Design 3 for Home Assistant | 28px corners; colours generated from one base colour; can follow an Android phone's accent | Needs card-mod and a companion module |
| **Dwains Dashboard, GlassHome** [8] | Auto-generated room dashboards; a React front end with drag-and-drop | Generate rooms from the hub's areas so setup is near zero | GlassHome is advanced |

**Native or custom?** The cited Reddit thread comparing native dashboards with Mushroom and Bubble could not be opened. From the readable sources: cards that depend on card-mod load slower and can break when casting; native tiles are fastest and safest. [79, 88]

## Themes [88]

Six theme collections compared in November 2026:

| Theme | Entries | Needs card-mod | Note |
|---|---|---|---|
| iOS Themes | 28 | No | Seven colours, light and dark |
| HA LCARS | 27 | Yes (71 references) | Breaks without it |
| Catppuccin | 7 | No | Clean |
| Frosted Glass | 6 | Yes | Look depends on the background behind panels |
| Graphite | 5 | No in practice | Clean dark mode |
| Material You | 1 | No | Cleanest install |

The reviewer ended up building a custom theme. For a branded product, own the theme and avoid dependencies.

## Floorplans

| Project | How it works | Strong ideas | Limits |
|---|---|---|---|
| **Easy Floorplan** [15] | Card with a visual editor, drawn as SVG, MIT | Walls, doors that animate from contact sensors, lights casting coloured pools, presence ripples, "follow the sun" dimming, room polygons coloured by state, multiple floors, skins | The page read shows a 2D plan only |
| **House Plan** [16] | Integration plus card, MIT, in the default community store | Rooms bound to hub areas so devices appear by themselves; lamp glow and wall shadows; flat or 2.5D; robot vacuum path; kiosk mode for wall displays; locks cannot be opened by an accidental tap | Editors need a mouse; viewing works on touch |
| **HA Interactive Floorplan** [89] | Two cards (viewer and editor), MIT, live demo without a hub | Each light has a polygon zone that is fully tappable; soft blur at edges; real lamp colour; camera dot blinks while recording; long press for detail | Small project |
| **ha-floorplan** [90] | Maps entities onto any SVG with CSS | Not limited to plans: remotes, doorbells | Hand-made SVG and configuration |
| **Helpers** [91] | floorplan-studio, HA-floorplanner-gui, a heatmap generator | Browser tools that export a plan | Experimental |
| **openHAB floorplan pages** [13] | Markers over an image, zoom and pan | Marker with icon, tooltip and action | Simple |

**Use for us:** the project already has a real 3D model of the first home and a web viewer. The same model could show live state (lamps glowing in their real colour, doors open, leak location) and take taps on rooms. The projects above show the interaction rules: whole-room tap areas, long press for detail, safe handling of locks, a kiosk view.

## Hardware for dashboards [8, 38]

- Tablets: best for family control. iPads feel smooth; Android offers more sizes and prices.
- Raspberry Pi with touchscreen: flexible wall terminal, more work.
- E-ink (for example Seeed reTerminal E1002 with ESPHome): calm, always-on status in a hallway.
- Ready-made panels: Echo Hub, Apple HomeView. Closed systems.

## Protocols and integrations

The research document is about interfaces, so this section is short. Extend it with separate research before choosing hardware.

| Topic | What the sources say |
|---|---|
| **Matter** | Google now controls Matter devices locally from Android for faster response. Samsung TVs from 2022 include a hub with Matter, Thread and Zigbee. Apple HomeView works with Matter accessories. Aqara users find Matter setup confusing. [7, 11, 40, 28] |
| **Thread and Zigbee** | Built into Samsung hubs; Zigbee was built into the Echo Show 10. Our door lock plan uses Zigbee. [11, 39] |
| **Apple Home** | Home hub is a HomePod, Apple TV or HomeView. Guest access and activity history exist for locks. [1, 44] |
| **Hue** | Needs the Hue Bridge for full features; links into SmartThings, Apple Home, Alexa, Google. [26, 24] |
| **Tuya** | Cloud-first; users report devices dropping offline and wrong state. Prefer local integrations where possible. [37] |
| **Voice** | Alexa, Google Assistant and Siri all control third-party devices; partner support for Google Assistant is shrinking according to reviewers. [2] |
| **Local versus cloud** | The most common complaints across every cloud app are disconnects, delays and wrong state. Apple Home is praised for working offline. A local hub is our strongest technical argument. [1, 18, 31, 37] |
| **Limits elsewhere** | SmartThings: 200 devices, 20 rooms, 20 members per location, 10 locations per account. Useful when a client compares. [23] |
