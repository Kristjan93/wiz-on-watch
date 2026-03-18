# pywizlight Code Map

> Reference for porting pywizlight (Python) to a Swift networking service.
> Source: `reverse-engineer/pywizlight/pywizlight/`
> Repository: https://github.com/sbidy/pywizlight

---

## How to use this document

Read this document before writing any Swift code. It maps every module, class, and method in pywizlight with file paths and line numbers. When porting a feature, find it here first, then read the Python source at the indicated location.

Also read `docs/wiz-research.md` for protocol-level detail and known pitfalls. Read `main.py` for a working end-to-end example of discovery + state retrieval.

---

## Module dependency graph

```
__init__.py (public API)
    |
    +-- bulb.py (main control class, PilotBuilder, PilotParser)
    |       |
    |       +-- protocol.py (UDP datagram transport)
    |       +-- bulblibrary.py (bulb type detection, feature flags)
    |       +-- scenes.py (scene ID/name mappings)
    |       +-- rgbcw.py (color space conversion)
    |       |       +-- vec.py (vector math)
    |       +-- utils.py (socket creation, MAC generation, JSON serialization)
    |       +-- exceptions.py (error types)
    |       +-- push_manager.py (live state updates via syncPilot)
    |       +-- models.py (DiscoveredBulb, BulbRegistry)
    |
    +-- discovery.py (broadcast-based light discovery)
            |
            +-- models.py
            +-- utils.py
```

---

## Protocol specification

### Transport

- UDP port **38899**: lights receive commands, respond on same port
- UDP port **38900**: lights send push updates (syncPilot, firstBeat)
- No authentication, no encryption
- JSON-RPC payloads, no framing — one JSON object per datagram

### Request format

```json
{"method": "<method_name>", "params": {<parameters>}}
```

### Response format

```json
{"method": "<method_name>", "result": {<data>}, "error": null}
```

On error:

```json
{"method": "<method_name>", "error": {"code": -32601, "message": "Method not found"}}
```

### Command methods

| Method | Direction | Params | Purpose |
|---|---|---|---|
| `getPilot` | request | `{}` | Get current light state |
| `setPilot` | request | `{state, dimming, speed, sceneId, r, g, b, w, c, temp, ...}` | Set light state (turns on) |
| `setState` | request | `{state}` | Set on/off without changing other params |
| `getSystemConfig` | request | `{}` | Get MAC, firmware version, module name |
| `getUserConfig` | request | `{}` | Get white range, room/home IDs |
| `getModelConfig` | request | `{}` | Get extended capabilities (firmware >1.22) |
| `getPower` | request | `{}` | Get power consumption in milliwatts |
| `registration` | request | `{phoneIp, register, phoneMac}` | Register for push updates |
| `reboot` | request | `{}` | Reboot device |
| `reset` | request | `{}` | Factory reset |
| `syncPilot` | push (from bulb) | same as getPilot result | State change notification |
| `firstBeat` | push (from bulb) | `{mac}` | New device announcement |

### Response fields (getPilot / syncPilot)

| Field | Type | Range | Purpose |
|---|---|---|---|
| `state` | bool | | On/off |
| `dimming` | int | 10-100 | Brightness percentage (0 = off) |
| `speed` | int | 10-200 | Animation speed |
| `sceneId` | int | 1-36, 1000 | Active scene |
| `temp` | int | 2200-6500 | Color temperature in Kelvin |
| `r`, `g`, `b` | int | 0-255 | RGB color values |
| `w` | int | 0-255 | Warm white LED value |
| `c` | int | 0-255 | Cold white LED value |
| `mac` | string | | Device MAC address |
| `pc` | int | | Power consumption in milliwatts |
| `src` | string | | Source of last change (e.g. "pir", "wfa1") |
| `ts` | int | | Timestamp |
| `rssi` | int | | WiFi signal strength |

### Protocol rules

- Color modes are **mutually exclusive**: RGB, color temp, or scene. Setting one clears the others.
- Brightness floor is **10**. Values below 10 are treated as off.
- UDP is unreliable. Retry with exponential backoff (see retry logic below).
- Discovery uses broadcast to `255.255.255.255:38899`.
- Discovery is subnet-bound. No cross-subnet without router config.
- Send commands with 50-100ms minimum delay between them.

---

## Module-by-module reference

---

### exceptions.py

**Path**: `pywizlight/exceptions.py`
**Purpose**: Custom exception hierarchy.

| Exception | Lines | When raised |
|---|---|---|
| `WizLightError` | 4-7 | Base class for all errors |
| `WizLightConnectionError` | 10-13 | UDP connection failure |
| `WizLightTimeOutError` | 16-19 | No response after all retries |
| `WizLightNotKnownBulb` | 22-25 | Module name not recognized |
| `WizLightMethodNotFound` | 28-31 | Bulb does not support requested method |

---

### models.py

**Path**: `pywizlight/models.py`
**Purpose**: Data containers for discovery results.

| Class | Lines | Fields | Notes |
|---|---|---|---|
| `DiscoveredBulb` | 7-13 | `ip_address`, `mac_address` | Frozen dataclass |
| `BulbRegistry` | 15-27 | internal dict by MAC | `register(bulb)`, `bulbs()` property |

---

### protocol.py

**Path**: `pywizlight/protocol.py`
**Purpose**: asyncio DatagramProtocol for UDP send/receive.

| Method | Lines | What it does |
|---|---|---|
| `__init__()` | 11-19 | Stores response callback and error callback |
| `datagram_received()` | 21-23 | Passes raw bytes to response callback |
| `error_received()` | 25-29 | Passes error to error callback |
| `connection_lost()` | 31-33 | Logs connection close |

**Swift equivalent**: `NWConnection` with UDP parameters, or a `NWListener` for receiving push updates.

---

### discovery.py

**Path**: `pywizlight/discovery.py`
**Purpose**: Broadcast UDP to find lights on the local network.

**Constants**:
- `PORT = 38899` (line 15)
- `DEFAULT_WAIT_TIME = 5.0` (line 16)
- `REGISTER_MESSAGE` (line 21) — the broadcast registration payload

**BroadcastProtocol class** (lines 27-73):

| Method | Lines | What it does |
|---|---|---|
| `__init__()` | 27-39 | Sets up loop, registry, broadcast address |
| `connection_made()` | 41-44 | Triggers first broadcast |
| `broadcast_registration()` | 46-51 | Sends registration message every 1 second |
| `datagram_received()` | 53-64 | Parses JSON response, extracts MAC, registers bulb |
| `connection_lost()` | 66-73 | Signals completion or error |

**Functions**:

| Function | Lines | What it does |
|---|---|---|
| `find_wizlights()` | 76-93 | Broadcast discovery, returns `list[DiscoveredBulb]` |
| `discover_lights()` | 96-105 | Wrapper returning `wizlight` instances |

**Swift equivalent**: Create a `NWConnection` to `255.255.255.255:38899` with UDP, send registration message, collect responses for N seconds.

---

### bulblibrary.py

**Path**: `pywizlight/bulblibrary.py`
**Purpose**: Bulb type detection from module name string. Determines what features a bulb supports.

**BulbClass enum** (lines 48-60):

| Value | Meaning |
|---|---|
| `TW` | Tunable White (warm/cold white LEDs) |
| `DW` | Dimmable White (brightness only) |
| `RGB` | Full RGB color support |
| `SOCKET` | Smart socket (on/off only) |
| `FANDIM` | Fan with dimmable light |

**Features dataclass** (lines 25-37):

Fields: `color`, `color_tmp`, `effect`, `brightness`, `dual_head`, `fan`, `fan_breeze_mode`, `fan_reverse` — all booleans.

**KelvinRange dataclass** (lines 40-45):

Fields: `min`, `max` — integer Kelvin values.

**BulbType class** (lines 102-195):

Core method is `BulbType.from_data(module_name, kelvin_list, fw_version, white_channels, white_to_color_ratio)`.

Detection matrix based on module name pattern:

| Pattern in name | BulbClass | Color | ColorTemp | Effects |
|---|---|---|---|---|
| `RGB` | RGB | yes | yes | yes |
| `TW` | TW | no | yes | yes |
| `SOCKET` | SOCKET | no | no | no |
| `FANDIM` | FANDIM | no | no | no |
| `DH` (no RGB/TW) | DW | no | no | yes |
| `SH` (no RGB/TW) | DW | no | no | yes |
| default | DW | no | no | yes |

---

### scenes.py

**Path**: `pywizlight/scenes.py`
**Purpose**: Scene ID to name mapping and per-bulb-type scene lists.

**SCENES dict** (lines 8-46): 35 named scenes + Rhythm (ID 1000).

| ID | Name | ID | Name |
|---|---|---|---|
| 1 | Ocean | 19 | Jungle |
| 2 | Romance | 20 | Valentines |
| 3 | Sunset | 21 | Christmas |
| 4 | Party | 22 | Kwanzaa |
| 5 | Fireplace | 23 | Halloween |
| 6 | Cozy | 24 | Candle Light |
| 7 | Forest | 25 | Golden White |
| 8 | Pastel Colors | 26 | Pulse |
| 9 | Wake-up | 27 | Steampunk |
| 10 | Bedtime | 28 | Diwali |
| 11 | Warm White | 29 | White |
| 12 | Daylight | 30 | Alarm |
| 13 | Cool White | 31 | Space |
| 14 | Night Light | 32 | Rhythm |
| 15 | Focus | 33 | -- |
| 16 | Relax | 34 | -- |
| 17 | True Colors | 35 | Spring |
| 18 | TV Time | 36 | Summer |
| 1000 | Rhythm | | |

**Scene lists by bulb type** (lines 48-55):
- `TW_SCENES`: subset of IDs valid for Tunable White
- `DW_SCENES`: subset of IDs valid for Dimmable White
- `SCENES_BY_CLASS`: maps BulbClass to list of scene names

**Utility**: `get_id_from_scene_name(name)` (lines 58-68) — reverse lookup.

---

### utils.py

**Path**: `pywizlight/utils.py`
**Purpose**: Socket creation, value conversion, JSON serialization.

| Function | Lines | What it does |
|---|---|---|
| `hex_to_percent()` | 10-12 | 0-255 to 0-100 |
| `percent_to_hex()` | 15-17 | 0-100 to 0-255 |
| `to_wiz_json()` | 20-22 | Dict to compact JSON string (no spaces) |
| `create_udp_broadcast_socket()` | 25-27 | Socket with SO_BROADCAST |
| `create_udp_socket()` | 30-32 | Standard UDP socket |
| `_create_udp_socket()` | 35-46 | Internal: sets SO_REUSEADDR, SO_BROADCAST |
| `generate_mac()` | 49-53 | Random fake MAC for registration |
| `get_source_ip()` | 56-70 | Detect local IP that can reach a target |

---

### push_manager.py

**Path**: `pywizlight/push_manager.py`
**Purpose**: Singleton that listens on port 38900 for live state updates from registered bulbs.

**Constants**:
- `RESPOND_PORT = 38899` (line 14)
- `LISTEN_PORT = 38900` (line 15)

**PushManager class** (singleton):

| Method | Lines | What it does |
|---|---|---|
| `get()` | 21-26 | Lazy singleton accessor |
| `__init__()` | 28-37 | Initialize subscription tracking |
| `set_discovery_callback()` | 43-47 | Register callback for `firstBeat` messages |
| `start()` | 49-91 | Start UDP listener on port 38900, build registration message |
| `stop_if_no_subs()` | 93-103 | Stop listener when no active subscriptions |
| `register()` | 105-113 | Register callback for a specific MAC address |
| `_on_push()` | 115-134 | Route incoming `syncPilot` to MAC callback, `firstBeat` to discovery callback |

**Push registration flow**:
1. `wizlight.start_push()` registers a callback in PushManager
2. PushManager opens a UDP listener on port 38900
3. `wizlight.register()` sends registration message to bulb every 20 seconds
4. Bulb sends `syncPilot` to port 38900 on state changes
5. PushManager routes the update to the correct callback by MAC

---

### rgbcw.py and vec.py

**Path**: `pywizlight/rgbcw.py`, `pywizlight/vec.py`
**Purpose**: Convert between RGB/HSV and the RGBCW color space used by WiZ bulbs (RGB + cold white + warm white LEDs).

**vec.py** — basic vector math: `vecDot`, `vecLen`, `vecAdd`, `vecMul`, `vecInt`, `vecNormalize`, `vecFromAngle`. All operate on simple Python lists.

**rgbcw.py** — color conversion:

| Function | Lines | What it does |
|---|---|---|
| `trapezoid()` | 52-139 | Core algorithm: maps RGB input to linear combination of basis vectors |
| `rgb2rgbcw()` | 142-162 | RGB (0-255) to RGBCW with warm/cold white values |
| `rgbcw2hs()` | 165-207 | RGBCW back to hue (0-360) and saturation (0-100) |
| `hs2rgbcw()` | 210-227 | Hue/saturation to RGBCW |
| `convertHSfromRGBCW()` | 230-239 | Wrapper for rgbcw2hs with validation |

**Key constants**:
- `ANGLE = (pi * 2) / 3` — 120 degrees between RGB basis vectors
- `CWMAX = 128` — maximum cold/warm white LED value

**Algorithm notes**:
- Uses 3 unit vectors at 120 degree separation as RGB basis
- Discontinuous at 50% saturation: above 0.5 is RGB-dominant, below 0.5 is white-dominant
- This is non-trivial math — port carefully or copy the algorithm directly

---

### bulb.py — the main file

**Path**: `pywizlight/bulb.py`
**Purpose**: Contains PilotBuilder, PilotParser, wizlight class, retry logic, and validation helpers. This is the core of the library.

#### Constants (lines 31-77)

| Constant | Value | Purpose |
|---|---|---|
| `PORT` | 38899 | UDP command port |
| `TIMEOUT` | 13 | Total retry timeout in seconds |
| `MAX_SEND_DATAGRAMS` | 6 | Maximum retry attempts |
| `FIRST_SEND_INTERVAL` | 0.75 | Initial retry delay |
| `MAX_BACKOFF` | 3 | Maximum backoff interval |
| `PUSH_KEEP_ALIVE_INTERVAL` | 20 | Re-register for push every 20s |
| `MAX_TIME_BETWEEN_PUSH` | 33 | If no push in 33s, fall back to polling |
| `RGB_ORDER` | `["r", "g", "b"]` | Key order for RGB params |
| `RGBW_ORDER` | `["r", "g", "b", "w"]` | Key order for RGBW params |
| `RGBWW_ORDER` | `["r", "g", "b", "c", "w"]` | Key order for RGBWW params |

#### Validation helpers (lines 80-132)

| Function | Lines | Validates |
|---|---|---|
| `states_match()` | 80-92 | Compare old/new state (ignores ts, rssi, mqttCd) |
| `_rgb_in_range_or_raise()` | 95-101 | RGB values 0-255 |
| `_validate_speed_or_raise()` | 104-106 | Speed 10-200 |
| `_validate_ratio_or_raise()` | 109-111 | Ratio 0-100 |
| `_validate_fan_state_or_raise()` | 114-116 | Fan state 0-1 |
| `_validate_fan_mode_or_raise()` | 119-121 | Fan mode 1-2 |
| `_validate_fan_speed_or_raise()` | 124-127 | Fan speed 1-N |
| `_validate_fan_reverse_or_raise()` | 130-132 | Fan reverse 0-1 |

#### PilotBuilder (lines 135-275) — constructs setPilot/setState messages

| Method | Lines | What it does |
|---|---|---|
| `__init__()` | 138-178 | Accepts any combination: rgb, rgbw, rgbww, brightness, colortemp, hs_color, warm_white, cold_white, scene, speed, ratio |
| `set_pilot_message()` | 180-184 | Returns `{"method": "setPilot", "params": {...}}` |
| `set_state_message()` | 186-190 | Returns `{"method": "setState", "params": {...}}` |
| `_set_rgb()` | 236-249 | Sets r, g, b with automatic warm/cold white calculation via `rgb2rgbcw()` |
| `_set_hs_color()` | 251-261 | Sets hue/saturation via `hs2rgbcw()` |
| `_set_brightness()` | 263-269 | Converts 0-255 hex to 10-100 percent |
| `_set_colortemp()` | 271-274 | Sets color temperature in Kelvin |
| `_set_scene()` | 215-220 | Sets scene by ID |
| `_set_speed()` | 204-208 | Sets animation speed |
| `_set_ratio()` | 210-213 | Sets up/down light ratio |
| `_set_warm_white()` | 192-196 | Sets `w` parameter |
| `_set_cold_white()` | 198-202 | Sets `c` parameter |
| `_set_rgbw()` | 222-226 | Sets r, g, b, w from tuple |
| `_set_rgbww()` | 228-234 | Sets r, g, b, c, w from tuple |

#### PilotBuilderEx (lines 277-346) — extended builder for fan devices

Adds: `_set_fan_state()`, `_set_fan_mode()`, `_set_fan_speed()`, `_set_fan_reverse()`.

#### PilotParser (lines 360-483) — parses getPilot/syncPilot responses

| Method | Lines | Returns |
|---|---|---|
| `get_state()` | 367-369 | bool — on/off |
| `get_source()` | 371-373 | string — source of change |
| `get_mac()` | 375-377 | string — MAC address |
| `get_power()` | 379-382 | float — watts (from milliwatts) |
| `get_warm_white()` | 384-386 | int — warm white value |
| `get_white_range()` | 388-392 | list — [min_kelvin, max_kelvin] |
| `get_extended_white_range()` | 394-401 | list — extended range (FW >1.22 uses cctRange) |
| `get_speed()` | 403-405 | int — animation speed |
| `get_ratio()` | 407-409 | int — light ratio |
| `get_scene_id()` | 411-414 | int or None — active scene |
| `get_scene()` | 416-421 | string or None — scene name |
| `get_cold_white()` | 423-425 | int — cold white value |
| `get_rgb()` | 427-433 | (r, g, b) or (None, None, None) |
| `get_rgbw()` | 435-442 | (r, g, b, w) or None |
| `get_rgbww()` | 444-452 | (r, g, b, c, w) or None |
| `get_brightness()` | 454-458 | int — 0-255 (converted from percent) |
| `get_colortemp()` | 460-462 | int — Kelvin |
| `get_fan_state()` | 464-466 | int — fan on/off |
| `get_fan_mode()` | 468-470 | int — fan mode |
| `get_fan_speed()` | 472-474 | int — fan speed |
| `get_fan_reverse()` | 476-478 | int — fan reverse |
| `get_fan_speed_range()` | 480-482 | int — max fan speed |

#### UDP retry logic (lines 485-511)

Function: `_send_udp_message_with_retry()`

Backoff schedule:
```
Attempt 1: send at 0.0s,  wait 0.75s
Attempt 2: send at 0.75s, wait 1.5s
Attempt 3: send at 2.25s, wait 3.0s
Attempt 4: send at 5.25s, wait 3.0s
Attempt 5: send at 8.25s, wait 3.0s
Attempt 6: send at 11.25s, wait 1.75s
Timeout at 13.0s → raises WizLightTimeOutError
```

Returns immediately when first response is received.

#### WizHistory (lines 514-533) — diagnostic message log

Tracks sent/received/push messages and last error. Methods: `get()`, `error()`, `message()`.

#### wizlight class (lines 535-996) — main bulb controller

**Constructor**: `__init__(ip, port=PORT, mac=None)` (lines 539-568)

**Connection management**:

| Method | Lines | What it does |
|---|---|---|
| `_ensure_connection()` | 595-609 | Creates UDP endpoint if not connected |
| `_on_response()` | 657-678 | Parses JSON response, validates method match |
| `_on_error()` | 680-684 | Handles protocol-level errors |
| `async_close()` | 975-977 | Public close method |
| `_async_close()` | 979-986 | Closes transport, cleans up |

**Push updates**:

| Method | Lines | What it does |
|---|---|---|
| `start_push()` | 625-637 | Enables live updates via PushManager |
| `register()` | 611-616 | Periodic re-registration every 20s |
| `_async_send_register()` | 618-623 | Sends registration message to bulb |
| `_on_push()` | 645-655 | Handles incoming syncPilot |
| `set_discovery_callback()` | 639-643 | Registers firstBeat callback |

**Bulb information**:

| Method | Lines | What it does |
|---|---|---|
| `get_bulbtype()` | 686-715 | Fetches and caches BulbType with features |
| `getBulbConfig()` | 887-891 | Sends getSystemConfig |
| `getModelConfig()` | 893-902 | Sends getModelConfig (FW >1.22) |
| `getUserConfig()` | 904-906 | Sends getUserConfig |
| `getMac()` | 881-885 | Gets or fetches MAC |
| `getWhiteRange()` | 717-726 | Gets kelvin min/max |
| `getExtendedWhiteRange()` | 728-742 | Gets extended kelvin range |
| `getFanSpeedRange()` | 744-758 | Gets max fan speed |
| `getSupportedScenes()` | 760-768 | Gets scenes for this bulb type |

**Light control**:

| Method | Lines | What it does |
|---|---|---|
| `turn_on(pilot)` | 793-799 | Turn on with PilotBuilder settings |
| `turn_off()` | 770-772 | Turn off |
| `set_state(pilot)` | 801-808 | Set state without turning on |
| `lightSwitch()` | 908-919 | Toggle on/off |
| `set_speed(speed)` | 782-786 | Set animation speed |
| `set_ratio(ratio)` | 788-791 | Set light ratio |
| `reboot()` | 774-776 | Reboot device |
| `reset()` | 778-780 | Factory reset |
| `get_power()` | 810-821 | Get power consumption in watts |

**Fan control**:

| Method | Lines | What it does |
|---|---|---|
| `fan_set_state()` | 824-845 | Set fan state/mode/speed/reverse |
| `fan_turn_on()` | 847-853 | Turn fan on |
| `fan_turn_off()` | 855-857 | Turn fan off |
| `fanSwitch()` | 921-932 | Toggle fan on/off |

**State**:

| Method | Lines | What it does |
|---|---|---|
| `updateState()` | 860-874 | Fetch current state via getPilot |
| `send(msg)` | 934-973 | Core send: ensures connection, sends UDP with retry, parses response |
| `diagnostics` | 570-584 | Property returning full diagnostic dict |
| `status` | 586-591 | Property returning on/off state |

---

### cli.py

**Path**: `pywizlight/cli.py`
**Purpose**: Click-based command line interface. Not relevant for Swift port. Commands: `discover`, `on`, `set-state`.

---

### __init__.py

**Path**: `pywizlight/__init__.py`
**Purpose**: Public API surface.

Exports: `wizlight`, `PilotBuilder`, `PilotParser`, `discovery`, `SCENES`, `BulbType`.

---

## Porting priority

Port in this order. Each layer depends only on the ones above it.

1. **Protocol + transport** — UDP send/receive with JSON encoding. (`protocol.py`, `utils.py`)
2. **Models + exceptions** — data types and error hierarchy. (`models.py`, `exceptions.py`)
3. **Discovery** — broadcast to find lights. (`discovery.py`)
4. **PilotBuilder + PilotParser** — construct and parse messages. (`bulb.py` lines 135-483)
5. **Retry logic** — exponential backoff for UDP. (`bulb.py` lines 485-511)
6. **wizlight class** — main controller assembling all of the above. (`bulb.py` lines 535-996)
7. **Bulb type detection** — feature flags from module name. (`bulblibrary.py`)
8. **Scenes** — scene ID/name mapping. (`scenes.py`)
9. **Color conversion** — RGB/HSV to RGBCW. (`rgbcw.py`, `vec.py`)
10. **Push manager** — live state updates. (`push_manager.py`)

---

## Swift equivalents

| Python concept | Swift equivalent |
|---|---|
| `asyncio` UDP sockets | `NWConnection` / `NWListener` (Network.framework) |
| `asyncio.DatagramProtocol` | `NWConnection` with `.udp` parameters |
| `json.loads()` / `json.dumps()` | `JSONDecoder` / `JSONEncoder` with `Codable` structs |
| `dataclass` | `struct` |
| `enum` | `enum` with `String` raw values |
| `async def` / `await` | `async` / `await` (Swift concurrency) |
| `asyncio.Future` | `CheckedContinuation` or `AsyncStream` |
| `socket.SO_BROADCAST` | `NWParameters` with `allowLocalEndpointReuse` |
| Singleton (`PushManager.get()`) | `static let shared` |
| `time.monotonic()` | `ContinuousClock.now` |
