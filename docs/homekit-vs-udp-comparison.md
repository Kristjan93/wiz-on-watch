# HomeKit/Matter vs Raw UDP for Controlling WiZ Lights

Should our iOS companion app use Apple's HomeKit framework or talk raw UDP to the lights?

---

## Option A: Raw UDP (current plan)

```
iOS App  ──UDP port 38899──►  WiZ Light (on same WiFi)
```

Direct JSON-RPC commands over local network. This is what the WiZ app itself does internally, what pywizlight does, and what our Python server prototype does.

### What works
- Full feature access: on/off, brightness, color temp, RGB, scenes (all 35+), speed, dimming
- Fast (~10-50ms round-trip on local network)
- No setup required from the user beyond lights being on WiFi
- No dependency on any third-party app or service
- Protocol is well-documented (pywizlight, OpenWiz)
- We already have it working in the Python prototype

### What's hard
- Must implement the UDP protocol ourselves in Swift (NWConnection/Network.framework)
- Must handle discovery ourselves (UDP broadcast to 255.255.255.255:38899)
- Must be on the **same WiFi network** as the lights
- Lights only respond on **2.4GHz** — if phone is on 5GHz and lights on 2.4GHz with separate subnets, discovery fails
- No light/room names (those are cloud-only in WiZ) — we only get MAC addresses and numeric room IDs

---

## Option B: HomeKit/Matter

```
iOS App  ──HomeKit API (HMHomeManager)──►  Apple Home  ──Matter/WiFi──►  WiZ Light
```

Use Apple's HomeKit framework. WiZ lights support Matter (since mid-2023), so they appear in Apple Home. Our app would control them via `HMHomeManager` / `HMAccessory` / `HMCharacteristic`.

### What works
- Apple-native API — clean Swift, well-documented by Apple
- **Room names and light names** — the user names them in Apple Home, and the API exposes those names
- **Discovery is free** — any accessory in the user's Home is automatically visible via `HMHomeManager`
- Works alongside other HomeKit devices (not WiZ-specific)
- HomeKit entitlement is publicly available — no special Apple approval needed, just add the capability in Xcode
- No MFi certification needed for the *app* (MFi is for hardware manufacturers, not for apps that control existing accessories)

### What's limited (this is the big problem)

**Matter only exposes basic controls.** The Matter specification defines what's available per device type, and for lights that means:

| Feature | HomeKit/Matter | Raw UDP |
|---------|---------------|---------|
| On/off | Yes | Yes |
| Brightness | Yes | Yes |
| Color (RGB/HSB) | Yes | Yes |
| Color temperature | Yes | Yes |
| WiZ scenes (Ocean, Forest, Fireplace, etc.) | **No** | Yes (35+ scenes) |
| Dynamic light modes | **No** | Yes |
| Dual-zone control (for dual-zone bulbs) | **No** | Yes |
| Circadian/adaptive rhythm | **No** (Matter doesn't support it) | Yes |
| Speed (for dynamic scenes) | **No** | Yes |
| Light firmware info | **No** | Yes |
| Raw state query | **No** (KVO only) | Yes (getPilot) |

**WiZ themselves say:** "More advanced features such as dynamic light modes, customizable light scenes, and dual-zone light control are only available in the WiZ app."

### What's painful (real-world pitfalls people hit)

**1. User must set up Matter first.** Every light must be migrated to Matter in the WiZ V2 app → Settings → Integrations → Matter, then added to Apple Home. This is per-light, manual, and the WiZ V2 app has lots of bad reviews for failed migrations. If the user hasn't done this, our app sees nothing.

**2. 2.4GHz-only pairing.** Matter pairing requires the phone to be on a 2.4GHz WiFi network. Many modern routers use band steering (auto-switching between 2.4/5GHz), which breaks pairing. Users often need to create a dedicated 2.4GHz-only SSID. This is a support nightmare.

**3. "Not Responding" is common.** Forum reports of WiZ Matter lights going unresponsive in HomeKit are widespread. Adding an Apple TV as a home hub sometimes makes things worse. The "No Response" status in Apple Home is one of the most complained-about issues across all HomeKit accessories, not just WiZ.

**4. WiZ V2 app problems.** The V2 app (required for Matter migration) has had lots of bad reviews and failed upgrades. Installing V2 crashes V1. Some lights manufactured before Q2 2021 don't support Matter at all.

**5. HomeKit architecture transition.** Apple revamped the HomeKit architecture in iOS 16.4 (March 2023) and plans to end support for the old architecture by February 2026. Users who haven't migrated may hit issues.

**6. Background access limitations.** The HomeKit entitlement doesn't allow modifying HomeKit data in the background by default. For our use case (watch sends command → iOS app forwards to HomeKit), the app needs to be able to act on messages while backgrounded.

**7. Latency.** HomeKit adds a layer. UDP is ~10-50ms. HomeKit commands go through Apple's framework and then out to the light — typically 100-500ms, sometimes more if the home hub (Apple TV / HomePod) is involved.

---

## Verdict

| Criteria | Raw UDP | HomeKit/Matter |
|----------|---------|----------------|
| Feature coverage | Full (35+ scenes, dynamic modes, everything) | Basic (on/off, brightness, color only) |
| Setup required by user | None (just lights on WiFi) | Matter migration per light + Apple Home setup |
| Light/room names | No (MAC + numeric room ID only) | Yes (user-assigned names) |
| Reliability | High (direct, no middleware) | Spotty ("Not Responding" common) |
| Speed | Fast (10-50ms) | Slower (100-500ms+) |
| Dependencies | None | WiZ V2 app, Apple Home, possibly home hub |
| Implementation effort | Medium (UDP protocol in Swift) | Low (Apple API) |
| 2.4GHz issues | Same (lights are 2.4GHz only) | Worse (pairing specifically requires 2.4GHz) |

### Recommendation

**Use raw UDP as the primary control path.** It's faster, more reliable, gives full feature access, and requires zero setup from the user.

**Consider HomeKit as a secondary source for names only.** The one thing HomeKit gives us that UDP can't is human-readable light and room names. We could optionally read those from HomeKit (if the user has set up Apple Home) to label lights in the watch UI, while still sending actual commands over UDP.

### Hybrid approach (best of both)

```
Discovery + Names:  HomeKit API (if available) → get light names and room names
                    UDP broadcast (always) → get MAC addresses, capabilities, state

Control:            Always UDP → fast, full features, reliable

Fallback:           If UDP fails (different subnet?), try HomeKit as backup
```

This way:
- Users who have Apple Home set up get nice names
- Users who don't still get full functionality
- Control is always fast and feature-complete via UDP
- No hard dependency on Matter setup

---

## Sources

- [WiZ: Matter in a Nutshell](https://wizconnected.helpshift.com/hc/en/3-wiz-legacy/faq/533-matter-in-a-nutshell/)
- [WiZ: Works With](https://www.wizconnected.com/en-us/explore-wiz/works-with)
- [TechHive: WiZ Matter Update](https://www.techhive.com/article/1798413/wiz-matter-update-homekit.html)
- [SmartApfel: WiZ Matter + HomeKit](https://smartapfel.com/wiz-lighting-now-apple-home-compatible-thanks-to-matter/)
- [Apple: HomeKit Entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.homekit)
- [Apple: Enabling HomeKit](https://developer.apple.com/documentation/homekit/enabling-homekit-in-your-app)
- [Apple Developer Forums: HomeKit Entitlement Public](https://developer.apple.com/forums/thread/655308)
- [homebridge-wiz-lan](https://github.com/kpsuperplane/homebridge-wiz-lan)
- [Apple Community: WiZ pairing issues](https://discussions.apple.com/thread/255701997)
- [TidBITS: 2.4GHz Reconnection](https://tidbits.com/2024/02/13/reconnect-a-homekit-accessory-over-a-2-4-ghz-wi-fi-network/)
- [MacRumors: WiZ Matter Update](https://www.macrumors.com/2023/04/26/wiz-smart-lights-apple-home-support/)
