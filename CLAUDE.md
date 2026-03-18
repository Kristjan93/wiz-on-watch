# WiZ Lights

Local API for controlling WiZ smart lights over UDP.

## Reference

- [docs/pywizlight-code-map.md](docs/pywizlight-code-map.md) — Full code map of the pywizlight library (modules, classes, methods, line numbers, protocol spec). Use when porting WiZ UDP protocol to Swift.
- Source code: `reverse-engineer/pywizlight/` — local clone of https://github.com/sbidy/pywizlight

## Garmin Connect IQ (fenix 7 Sapphire Pro)

Watch app development using Monkey C. Target: fenix 7 Sapphire Pro (System 5, ~128 KB device app memory).

### Reference Docs

- [docs/garmin-connectiq-limitations.md](docs/garmin-connectiq-limitations.md) — Memory limits, background services, watchdog, network, display, language constraints, and solutions
- [docs/garmin-ai-tooling-landscape.md](docs/garmin-ai-tooling-landscape.md) — MCP servers, Docker containers, CI/CD, optimizer tools for AI-assisted Monkey C development
- [docs/connectiq-samples-code-map.md](docs/connectiq-samples-code-map.md) — Full map of 25 sample projects (~12,838 LOC) with patterns, APIs used, and relevance ranking
- [docs/garmin-ios-companion-architecture.md](docs/garmin-ios-companion-architecture.md) — How watch ↔ iOS companion app communication works, message protocol, code examples for both sides, full setup journey, 11 pitfalls
- [docs/homekit-vs-udp-comparison.md](docs/homekit-vs-udp-comparison.md) — HomeKit/Matter vs raw UDP for light control. Verdict: UDP primary, HomeKit optional for names only

### Sample Code (local)

- `reverse-engineer/connectiq-apps/` — Official Garmin samples (device apps, watchfaces, barrels, datafields, widgets, audio provider)
- `reverse-engineer/connectiq-samples/` — Community samples (watchfaces, libraries, snippets)

### Key Monkey C Constraints

- ~128 KB memory for device apps — use ByteArray over Array, enums over const, minimize resources
- No raw sockets — watch talks to iOS companion app over BLE, phone does all network I/O
- Architecture: Watch (Monkey C) ←BLE→ iOS App (Swift) ←UDP→ WiZ Lights
- 30-second background service limit, no Timer in background
- Dictionaries are expensive — prefer arrays
- Many errors are fatal and uncatchable — code defensively
- Always test on real device; simulator behavior diverges

## Server

### What This Is

Proof of concept Python server for controlling WiZ smart lights over local UDP. This is a prototype — not production code. Will be replaced later.

### Running

All Python code lives in `server/`. Run from there.

- Dev server: `cd server && uv run main.py` (port 8000, auto-reload)
- Test all endpoints: `cd server && uv run scripts/test_api.py` (port 8001)
- API docs: Scalar at `http://localhost:8000/`

### Key Decisions

- FastAPI + pywizlight (temporary — will replace with custom UDP)
- Lights addressed by MAC address (stable across DHCP)
- Fresh discovery on every API call (no cache)
- All control payload fields optional — send only what changes
- Bulbs don't remember state after off/on — must re-send scene/color

### Protocol & Research

- [docs/wiz-research.md](docs/wiz-research.md) — UDP protocol details, raw commands, discovery
- [docs/pywizlight-code-map.md](docs/pywizlight-code-map.md) — pywizlight library internals
- [docs/future-ideas.md](docs/future-ideas.md) — WiZ Pro cloud API, custom UDP plans
- Protocol docs: https://github.com/UselessMnemonic/OpenWiz
- Room/light names are cloud-only (numeric room_id is all we get locally)
- WiZ Pro API docs: https://docs.pro.wizconnected.com/

## Web Frontend

### What This Is

Vanilla JS single-page app for controlling WiZ lights. Mimics the WiZ iOS app v2 flow. Lives in `web/`.

### Running

- `bun run web/server.ts` → `http://localhost:7847`
- Requires the FastAPI server running on port 8000

### Stack

- Bun server (`web/server.ts`) — serves static files, bundles app.js with `Bun.build()`, proxies `/api/*` → FastAPI on port 8000
- Vanilla HTML/CSS/JS — no framework
- `sonner-js@1.1.3` — toast notifications (vanilla, zero deps, installed via bun)

### UI Flow

1. Rooms list with on/off toggles
2. Click room → "Lights" or "Control" buttons
3. Lights → individual light list → click light → CONTROLS-VIEW
4. Control → CONTROLS-VIEW for whole room
5. CONTROLS-VIEW has three tabs: Daily (static scenes), Dynamic (animated scenes), Color (RGB inputs)

### Design Decisions

- Light background (`#f0ece4`), plant green palette (`#1b4332`, `#2d6a4f`, `#52b788`)
- Hard edges everywhere — zero border-radius on cards, buttons, toggles, inputs, tabs
- Syne font — bold, uppercase headings and labels
- All views centered horizontally and vertically in outlined panel boxes
- Scene items centered with visible backgrounds
- Active scenes: solid green with white text
- Toasts: sonner-js, bottom-right, rich colors, descriptive messages explaining what happened
- Loading: custom peeing-man-on-lightbulb SVG animation with explicit status text
- Every action gets a toast: info on start, success on completion, error on failure

## Future Ideas

See [docs/future-ideas.md](docs/future-ideas.md) for planned work:

- WiZ Pro Cloud API integration (get light/room names)
- Replace pywizlight with custom UDP implementation
