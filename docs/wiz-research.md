# WiZ Lights Research

Research findings for building our own API to control WiZ smart lights.

## Protocol Overview

WiZ lights communicate over **UDP on port 38899** using JSON-RPC payloads. There is no official public API — the community reverse-engineered the protocol. This means we have full freedom to build our own abstraction on top of raw UDP.

- **Transport:** UDP (connectionless, no handshake)
- **Light receives on:** port 38899
- **App receives on:** port 38900
- **Payload format:** `{"method": "...", "params": {...}}`
- **Requirement:** Must be on the same network subnet as the lights

## Raw UDP Commands

### Get current state
```json
{"method": "getPilot", "params": {}}
```
Returns: MAC address, signal strength, power state, scene ID, RGB values, color temp, brightness.

### Set color (RGB + brightness)
```json
{"method": "setPilot", "params": {"r": 255, "g": 0, "b": 128, "dimming": 80}}
```

### Set color temperature
```json
{"method": "setPilot", "params": {"temp": 4000, "dimming": 80}}
```
Range: 2200K (warm) to 6500K (cool).

### Set scene
```json
{"method": "setPilot", "params": {"sceneId": 4}}
```

### Turn on/off
```json
{"method": "setState", "params": {"state": true}}
{"method": "setState", "params": {"state": false}}
```

### Get system config
```json
{"method": "getSystemConfig", "params": {}}
```

### Register with a light
```json
{"method": "registration", "id": 1, "params": {"phoneIp": "10.0.0.5", "phoneMac": "AAAAAAAAAAAA", "register": true}}
```
When `register` is `true`, the light will start sending `syncPilot` heartbeat packets (every ~5 seconds) to the registered IP on port 38900. These heartbeats contain the light's current state (color, brightness, power, MAC, rssi). Setting `register` to `false` removes the registration.

### Discover lights (broadcast)
**Method 1 — getPilot broadcast:** Send `getPilot` to the broadcast address `255.255.255.255:38899`. Each light on the network responds with its state.

**Method 2 — registration broadcast (what pywizlight uses):**
```json
{"method": "registration", "params": {"phoneMac": "AAAAAAAAAAAA", "register": false, "phoneIp": "1.2.3.4", "id": "1"}}
```
Broadcast this to `255.255.255.255:38899`. Each light responds with a JSON result containing its MAC address. The dummy IP/MAC values don't matter since `register: false` means we're just probing, not subscribing to heartbeats. pywizlight re-broadcasts every 1 second for 5 seconds to handle UDP packet loss, collecting responses into `DiscoveredBulb` objects containing the light's IP (from the UDP source address) and MAC (from the JSON response).

### Get device info
```json
{"method": "getDevInfo", "params": {}}
```

## Addressing and Identification

Lights are addressed by **IP address** for sending commands (UDP packets go to `<light-ip>:38899`). Each light also has a **MAC address** that serves as its unique, persistent identifier — IP addresses can change via DHCP, but the MAC stays constant.

After discovery, pywizlight creates `wizlight` objects initialized with both IP and MAC. For ongoing use, you can instantiate a `wizlight` directly with a known IP: `wizlight("192.168.1.27")` or with a custom port: `wizlight("192.168.1.27", port=12345)`.

## Heartbeat / syncPilot

After registration (`register: true`), the light sends `syncPilot` UDP packets every ~5 seconds to the registered IP on port 38900. These contain the light's full current state:
```json
{"method": "syncPilot", "params": {"mac": "a8bb50xxxxxx", "rssi": -65, "src": "hb", "state": true, "sceneId": 12, "r": 255, "g": 128, "b": 0, "dimming": 80}}
```
The WiZ app uses these heartbeats to keep its UI in sync. You can also spoof these packets to trick the app into showing false states (no authentication).

## What We Can Control

| Feature | Parameter | Range |
|---|---|---|
| Brightness | `dimming` | 10–100 (0 = off) |
| RGB color | `r`, `g`, `b` | 0–255 each |
| Color temperature | `temp` | 2200–6500 (Kelvin) |
| Warm white | `w` | 0–255 |
| Cold white | `c` | 0–255 |
| Scene | `sceneId` | 1–35, 1000 |
| Effect speed | `speed` | 20–200 |
| Power state | `state` | true/false |

## Built-in Scenes

| ID | Name | ID | Name | ID | Name |
|---|---|---|---|---|---|
| 1 | Ocean | 13 | Cool White | 25 | Mojito |
| 2 | Romance | 14 | Night Light | 26 | Club |
| 3 | Sunset | 15 | Focus | 27 | Christmas |
| 4 | Party | 16 | Relax | 28 | Halloween |
| 5 | Fireplace | 17 | True Colors | 29 | Candlelight |
| 6 | Cozy | 18 | TV Time | 30 | Golden White |
| 7 | Forest | 19 | Plant Growth | 31 | Pulse |
| 8 | Pastel Colors | 20 | Spring | 32 | Steampunk |
| 9 | Wake-up | 21 | Summer | 33 | Diwali |
| 10 | Bedtime | 22 | Fall | 34 | White |
| 11 | Warm White | 23 | Deep Dive | 35 | Alarm |
| 12 | Daylight | 24 | Jungle | 1000 | Rhythm |

## Existing Libraries

### pywizlight (Python)
- GitHub: https://github.com/sbidy/pywizlight
- The most mature library. Async Python using `asyncio`.
- Provides discovery, PilotBuilder for commands, bulb type detection, CLI tool.
- **We can reference this for protocol details but build our own cleaner API.**

### Others
- **adafruit_wiz** — CircuitPython, good for embedded/microcontroller use
- **wizPy** — simpler Python wrapper
- **OpenWiz** — C# library
- Various Go, Dart, and Node implementations exist on GitHub

## Key Design Considerations for Our API

### 1. UDP is unreliable — we need retry logic
UDP packets can be lost silently. The light never acknowledges receipt in a guaranteed way. Our API must:
- Retry sends (2–3 attempts with short delays)
- Have configurable timeouts
- Not assume a command succeeded just because no error was thrown

### 2. No native group/broadcast control
There is no "set all lights to blue" command. We must:
- Maintain a registry of known light IPs
- Send commands to each light individually
- Use `asyncio.gather()` or similar to parallelize sends and minimize visible delay between bulbs

### 3. Discovery is broadcast-based and subnet-bound
- UDP broadcast (`255.255.255.255`) does not cross subnets/VLANs
- Lights on a separate IoT VLAN won't be found unless the network is configured to allow it
- **However:** once you know a light's IP, unicast UDP control works across subnets/VLANs as long as the router allows UDP 38899 traffic between the segments. Discovery is the hard part; control just needs IP reachability.
- We should support both auto-discovery and manual IP configuration
- For cross-VLAN discovery, options include: UDP broadcast relay/helper on the router, or running discovery from a device on the lights' subnet and feeding IPs to the controller

### 4. Brightness floor is 10, not 0
- Setting `dimming` to 0 turns the bulb off
- Minimum visible brightness is 10
- Our API should handle this edge case cleanly

### 5. Color modes are mutually exclusive
You can set RGB **or** color temperature **or** warm/cold white **or** a scene — not combinations. Sending `temp` overrides any RGB values and vice versa. Our API should make this explicit and not let users set conflicting parameters.

### 6. asyncio pitfalls
- `asyncio.create_task()` has been known to break UDP transmission in pywizlight
- The `loop` parameter was deprecated in Python 3.8 and removed in 3.10
- We should use modern asyncio patterns (Python 3.11+)

## What We Cannot Do (Limitations)

- **No cloud/remote control via UDP** — local network only. The WiZ Pro API (OAuth + GraphQL at `docs.pro.wizconnected.com`) exists for cloud control but is commercial/enterprise-only. The WiZ app itself uses the cloud (`mqtt.wiz.world`) for remote access when away from home. You can block the lights' internet access and local UDP control still works, but after ~12 hours without cloud connectivity the official app loses the ability to talk to the lights (third-party UDP control is unaffected)
- **No custom scene creation** — limited to the 35 built-in scenes (we can simulate custom effects by rapidly changing colors in code)
- **No scheduling via local API** — schedules are cloud/app only
- **No firmware updates** — only via official app
- **No reliable power-cycle state memory** — bulbs may not restore last setting after power loss
- **No cross-subnet without network config** — router/VLAN changes needed if lights are segmented

## Common Pitfalls Others Have Hit

1. **`WizLightTimeOutError`** — Most reported issue. UDP packets lost on busy WiFi. Need retries.
2. **Subnet isolation** — Lights on IoT VLAN invisible to dev machine. Need same subnet or routing rules.
3. **Unrecognized bulb types** — Some models not in pywizlight's database. Our API should handle unknown bulbs gracefully.
4. **Home Assistant "unavailable" flicker** — The HA integration frequently loses track of lights. This is a UDP reliability problem, not a light problem.
5. **Sending commands too fast** — Lights can't process rapid-fire UDP packets. Need small delays (50–100ms) between commands to the same bulb.
6. **Assuming brightness 0 = dimmest** — It actually means off. Minimum is 10.
7. **Mixing color modes** — Setting RGB then temp doesn't blend them; temp overwrites RGB entirely.

## References

- https://github.com/sbidy/pywizlight — Primary Python library and protocol reference
- https://aleksandr.rogozin.us/blog/2021/8/13/hacking-philips-wiz-lights-via-command-line — Raw command-line control walkthrough
- https://blog.dammitly.net/2019/10/cheap-hackable-wifi-light-bulbs-or-iot.html — Deep protocol analysis, heartbeat spoofing, DNS blocking
- https://github.com/myselfshravan/wiz-hack — Advanced projects (music viz, ambilight, stock sentiment)
- https://docs.pro.wizconnected.com/ — WiZ Pro commercial API (GraphQL)
- https://learn.adafruit.com/control-wiz-lights-with-circuitpython/overview — CircuitPython approach
