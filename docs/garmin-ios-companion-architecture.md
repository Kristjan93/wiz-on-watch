# Watch ↔ iOS Companion App Architecture

How a Garmin fenix 7 watch app talks to an iOS companion app, explained for an LLM writing the code.

---

## The Big Picture

```
┌─────────────────┐         BLE          ┌─────────────────┐       UDP/WiFi       ┌─────────────┐
│   fenix 7 Watch │◄──────────────────►│   iOS App        │◄──────────────────►│  WiZ Lights  │
│   (Monkey C)    │  Garmin BLE protocol │   (Swift)        │   port 38899        │  (on LAN)    │
└─────────────────┘                      └─────────────────┘                      └─────────────┘
```

**The watch cannot talk to the lights directly.** It has no WiFi access, no raw sockets, no UDP. Everything goes through the phone.

The phone is the bridge: it receives commands from the watch over BLE, translates them to UDP packets, sends them to the WiZ lights on the local network, and sends the results back to the watch.

**Important:** The watch doesn't even talk directly to the phone over BLE. It talks to the **Garmin Connect app** on the phone, which relays to your companion app:

```
Watch App  ←BLE→  Garmin Connect App  ←IPC→  Your iOS Companion App  ←UDP→  WiZ Lights
(Monkey C)         (must be installed)         (Swift)                        (on LAN)
```

---

## The Full Journey: From Zero to Working App

### Phase 0: Accounts & Prerequisites

1. **Create a Garmin account** at https://www.garmin.com if you don't have one.

2. **Register as a Connect IQ developer** at https://www.garmin.com/en-US/forms/ciq-registration/. This gives you access to the SDK downloads and the Connect IQ Store for publishing.

3. **EU developers (EEA):** Since February 2024, first-time app publishers must verify their identity with Garmin to have apps visible in the EEA. Do this early — it can take time.

4. **Install prerequisites on your Mac:**
   - **Java JDK 8+** — the Connect IQ SDK and compiler need it
   - **VS Code** — primary IDE for Monkey C development
   - **Xcode** — for the iOS companion app (Swift)
   - **Garmin Connect app** on your iPhone — the BLE relay layer (App Store)

5. **Own a real Garmin watch and a real iPhone.** There is no way around this. The iOS Simulator has no BLE. The Connect IQ simulator doesn't simulate companion app communication. You need both physical devices from day one of integration testing.

### Phase 1: Watch App Setup (Monkey C)

6. **Download the Connect IQ SDK Manager** from https://developer.garmin.com/connect-iq/sdk/. Launch it, complete first-time setup, download the latest SDK and your target device (fenix 7 Pro).

7. **Install the Monkey C VS Code extension** — search "Monkey C" in the VS Code Extensions Marketplace (official Garmin extension). It provides syntax highlighting, build integration, simulator launching, and device deployment.

8. **Generate a developer key** — in VS Code, open Command Palette (Cmd+Shift+P) → "Monkey C: Generate a Developer Key". This creates an RSA 4096-bit key.

   **CRITICAL: Back up this key and never lose it.** If you lose the key, you can never update any app you've published with it. Store it somewhere safe outside the project.

9. **Create a new Connect IQ project** — Command Palette → "Monkey C: New Project". Select "Device App" for our use case. Pick fenix 7 Pro as the target device.

10. **Note the app UUID** in `manifest.xml` — this UUID must match exactly on the iOS side. It looks like `a3421fee-d289-106a-538c-b9547ab12095`. Copy it somewhere; you'll need it for the iOS app.

11. **Add the Communications permission** in `manifest.xml`:
    ```xml
    <uses-permission id="Communications"/>
    ```

12. **Build and test in the simulator** — Run → Start Debugging (F5). The simulator can test UI, menus, and layout, but **cannot test companion app communication**.

### Phase 2: iOS Companion App Setup (Swift)

13. **Clone the Connect IQ iOS SDK:**
    ```
    git clone https://github.com/garmin/connectiq-companion-app-sdk-ios
    ```
    Or add it via Swift Package Manager in Xcode.

14. **Create a new Xcode project** (iOS App, Swift, SwiftUI or UIKit).

15. **Add `ConnectIQ.xcframework`** to your project — drag from the cloned SDK repo, or use SPM. The framework is Objective-C, so you may need a bridging header for some APIs.

16. **Register a custom URL scheme** in your Xcode project — this is how Garmin Connect communicates back to your app. Set it in Target → Info → URL Types.

17. **Set `CFBundleDisplayName`** in `Info.plist`. (See Pitfall #1 below — this will silently break everything if missing.)

18. **Enable Background Mode** — Target → Signing & Capabilities → Background Modes → check **"Uses Bluetooth LE accessories"**. Without this, your app dies when backgrounded and the watch can't reach it.

19. **Use the same UUID** from step 10 when creating the `IQApp` object:
    ```swift
    let watchAppUUID = UUID(uuidString: "a3421fee-d289-106a-538c-b9547ab12095")!
    ```
    **The UUID must have dashes.** (See Pitfall #2 below.)

### Phase 3: Sideloading to Watch for Testing

20. **Build the watch app for device** — in VS Code, Command Palette → "Monkey C: Build for Device". This produces a `.prg` file.

21. **Connect the watch to your Mac via USB.** On macOS, the watch uses MTP (not USB Mass Storage), so **it won't appear in Finder**. You need a third-party MTP tool like [OpenMTP](https://openmtp.ganeshrvel.com/) or [Android File Transfer](https://www.android.com/filetransfer/).

22. **Copy the `.prg` file** to `/GARMIN/APPS/` on the watch.

23. **Eject and disconnect.** The watch will move the PRG into internal storage immediately — you won't see it in the file system afterwards. This is normal.

24. **Find your app** on the watch under Activities & Apps or the app drawer.

**Note:** Sideloaded apps cannot be uninstalled from the Connect IQ phone app. You must use **Garmin Express** on desktop to remove them.

### Phase 4: Integration Testing

25. **Install the watch app** on the watch (step 20-24).
26. **Run the iOS companion app** on a real iPhone.
27. **Make sure Garmin Connect is running** on the same iPhone and paired with the watch.
28. **Open the watch app** — it should be able to communicate with the companion app.
29. **Keep the iOS app in the foreground** initially for debugging. Background mode is fragile (see Pitfall #5).

### Phase 5: Publishing (when ready)

30. **Build a release `.iq` file** — "Monkey C: Export Project" in VS Code with optimization level 2 (`-O2`).

31. **Submit to the Connect IQ Store** at https://apps.garmin.com/developer/. Upload the `.iq` file, add screenshots, description, and select supported devices.

32. **Garmin reviews the app** — this process can be slow and opaque. There are no SLAs published.

33. **SDK version requirements tighten over time.** As of 2025 Q2, sideloading on System 8 devices requires SDK 7.4.3+. Store uploads require SDK 8.1+ (as of July 2025). Check current requirements before publishing.

---

## Two Separate Apps, Two Separate Languages

| Component | Language | SDK | Runs On |
|-----------|----------|-----|---------|
| Watch app | Monkey C | Connect IQ SDK | fenix 7 Sapphire Pro |
| Companion app | Swift | Connect IQ iOS SDK (`ConnectIQ.xcframework`) | iPhone |

They communicate over **BLE** using Garmin's proprietary protocol. You don't manage BLE directly — both SDKs abstract it away.

---

## How Messages Flow

### Watch → Phone (sending a command)

**Watch side (Monkey C):**
```monkeyc
using Toybox.Communications as Comm;

// Send a dictionary to the phone app
var message = {
    "type" => "light_control",
    "mac" => "A8:BB:50:12:34:56",
    "action" => "on",
    "brightness" => 80
};
Comm.transmit(message, null, new CommListener());

// Listener to know if send succeeded or failed
class CommListener extends Comm.ConnectionListener {
    function initialize() {
        ConnectionListener.initialize();
    }
    function onComplete() {
        // Message delivered to phone
    }
    function onError() {
        // BLE_QUEUE_FULL, phone out of range, etc.
    }
}
```

**Phone side (Swift):**
```swift
// In your app, register to receive messages from the watch
ConnectIQ.sharedInstance().register(forDeviceEvents: device, delegate: self)

// When a message arrives from the watch:
func deviceDidSendMessage(_ message: [AnyHashable: Any], from device: IQDevice, to app: IQApp) {
    guard let type = message["type"] as? String else { return }

    if type == "light_control" {
        let mac = message["mac"] as? String ?? ""
        let action = message["action"] as? String ?? ""
        let brightness = message["brightness"] as? Int ?? 100

        // Now send UDP to the WiZ light on local network
        sendWizCommand(mac: mac, action: action, brightness: brightness)
    }
}
```

### Phone → Watch (sending results back)

**Phone side (Swift):**
```swift
// Send response back to the watch app
let response: [String: Any] = [
    "type": "light_status",
    "mac": "A8:BB:50:12:34:56",
    "state": true,
    "brightness": 80
]
ConnectIQ.sharedInstance().sendMessage(response, to: app, progress: nil) { result in
    // result tells you if delivery succeeded
}
```

**Watch side (Monkey C):**
```monkeyc
// Register once at app startup
Comm.registerForPhoneAppMessages(method(:onPhoneMessage));

// Called when phone sends a message
function onPhoneMessage(msg) {
    var data = msg.data;  // This is the dictionary the phone sent
    var type = data["type"];

    if (type.equals("light_status")) {
        var mac = data["mac"];
        var state = data["state"];
        var brightness = data["brightness"];
        // Update the UI
        WatchUi.requestUpdate();
    }
}
```

### Alternative: Mailbox pattern (older, simpler)

The disc-golf sample uses `Comm.setMailboxListener()` instead of `registerForPhoneAppMessages()`. Messages queue up in a mailbox and you iterate through them:

```monkeyc
// Set up mailbox listener (once, in initialize)
Comm.setMailboxListener(method(:onMail));

function onMail(mailIter) {
    var mail = mailIter.next();
    Comm.emptyMailbox();  // Always empty after reading

    if (mail != null && mail instanceof Lang.Dictionary) {
        var type = mail.get("type");
        var payload = mail.get("payload");
        // Handle message...
    }
}
```

**Use `registerForPhoneAppMessages` for new apps.** The mailbox API is older and being phased out.

---

## Data Types That Cross the BLE Bridge

Both sides send and receive these types (they serialize automatically):

| Type | Monkey C | Swift |
|------|----------|-------|
| Integer | `Number` | `Int` / `NSNumber` |
| Float | `Float` | `Float` / `NSNumber` |
| String | `String` | `String` |
| Boolean | `Boolean` | `Bool` / `NSNumber` |
| Array | `Array` | `[Any]` / `NSArray` |
| Dictionary | `Dictionary` | `[AnyHashable: Any]` / `NSDictionary` |
| Byte array | `ByteArray` | `Data` |

**Dictionaries are the standard message format.** Both sample apps (disc-golf, Comm Watch) use dictionaries with a `"type"` key to distinguish message kinds.

### Size limits

BLE bandwidth is low. Keep messages small:
- Individual BLE packets are ~20 bytes (negotiable up to ~512 with BLE 5.0)
- The SDK handles fragmentation/reassembly, but large messages are slow
- Sending too fast triggers `BLE_QUEUE_FULL` error
- **No guaranteed delivery** — implement your own ack if critical

---

## Common Pitfalls (Things That Break With No Obvious Error)

### Pitfall #1: Missing CFBundleDisplayName (iOS)

**Symptom:** Device selection returns nothing. No error. No crash. Just silence.

**Cause:** The Connect IQ iOS SDK requires `CFBundleDisplayName` in your `Info.plist`. Without it, the SDK's device picker silently fails.

**Fix:**
```xml
<key>CFBundleDisplayName</key>
<string>WiZ Lights</string>
```

### Pitfall #2: UUID Without Dashes (iOS)

**Symptom:** iOS companion app sends messages but the watch never receives them, or vice versa.

**Cause:** The UUID in your Swift code must include dashes. If your `manifest.xml` has `a3421feed289106a538cb9547ab12095`, your Swift code needs `a3421fee-d289-106a-538c-b9547ab12095` (with dashes). Without dashes, communication silently fails.

**Fix:**
```swift
// WRONG — will silently fail
let uuid = UUID(uuidString: "a3421feed289106a538cb9547ab12095")

// RIGHT
let uuid = UUID(uuidString: "a3421fee-d289-106a-538c-b9547ab12095")
```

### Pitfall #3: IQApp Constructor Confusion (iOS)

**Symptom:** Code doesn't compile, or app references don't match.

**Cause:** The SDK docs show `IQApp(uuid:device:)` but the actual framework sometimes requires `IQApp(uuid:storeUuid:device:)`. The `storeUuid` parameter is **not critical for communication** — you can pass `nil`.

**Fix:**
```swift
// Both work:
let app = IQApp(uuid: watchAppUUID, store: nil, device: device)
let app = IQApp(uuid: watchAppUUID, storeUuid: watchAppUUID, device: device)
```

### Pitfall #4: iOS App Gets Killed in Background

**Symptom:** Communication works when the iOS app is in the foreground but stops when the user switches to another app.

**Cause:** iOS suspends/kills background apps aggressively. Without proper background mode configuration, your companion app dies and the watch gets no response.

**Fix:** Enable Background Mode → "Uses Bluetooth LE accessories" in Xcode capabilities. Even with this, iOS may still kill your app after extended inactivity. The SDK documentation on background behavior is sparse and largely unanswered in forums — expect to discover edge cases through testing.

**Workaround:** Design the watch app to gracefully handle no response. Show a timeout message. Let the user retry. Never assume the phone will always answer.

### Pitfall #5: Garmin Connect App Not Running / Not Paired

**Symptom:** `System.getDeviceSettings().phoneConnected` returns `false`, or messages send but never arrive.

**Cause:** The Garmin Connect app on the iPhone is the BLE relay. If it's not running, not paired, or has lost its BLE connection (which happens more than you'd think), nothing works. In January 2026, Garmin Connect iOS v5.21 caused mass unpairing across devices — the entire connection infrastructure is outside your control.

**Fix:** Always check `phoneConnected` before attempting communication. Show a clear "Phone not connected" state in the UI. Guide the user: "Open Garmin Connect on your phone."

### Pitfall #6: Sideloading on macOS

**Symptom:** You connect the watch via USB but it doesn't appear in Finder.

**Cause:** Modern Garmin watches (anything with music support) use MTP file transfer, not USB Mass Storage. macOS does not natively support MTP.

**Fix:** Install [OpenMTP](https://openmtp.ganeshrvel.com/) or similar MTP client. Navigate to `/GARMIN/APPS/` and copy your `.prg` file there. After disconnecting, the file will vanish from the filesystem (moved to internal storage) — this is normal.

### Pitfall #7: Can't Uninstall Sideloaded Apps

**Symptom:** The Connect IQ phone app doesn't show your sideloaded app. You can't remove it.

**Cause:** Sideloaded apps bypass the Connect IQ Store, so the phone app doesn't know about them.

**Fix:** Use **Garmin Express** on desktop to manage/remove sideloaded apps. There is no other way.

### Pitfall #8: Simulator vs Device Divergence

**Symptom:** Everything works in the Connect IQ simulator. Everything breaks on the real watch.

**Cause:** The simulator has different memory limits, timing, and API behavior than real hardware. It also cannot simulate companion app communication at all.

**Fix:** Test on real hardware early and often. Don't build the whole app in the simulator and then try the watch. Get the watch ↔ phone communication working first with a trivial ping/pong, then build features on top.

### Pitfall #9: SDK Version Mismatch Between Watch and iOS

**Symptom:** Communication works on one watch firmware but breaks after a firmware update.

**Cause:** Garmin firmware updates can change BLE behavior. The Fenix 7X firmware 14.36 broke iOS companion app detection entirely (still unresolved as of the bug report). Also, using an old Comm example with a new SDK version causes failures.

**Fix:** Keep your Connect IQ SDK and the iOS SDK at matching/latest versions. Pin firmware versions during active development if possible. Watch Garmin's developer forums for breaking changes.

### Pitfall #10: Developer Key Loss

**Symptom:** You want to update a published app but get "Signature check failed."

**Cause:** The RSA 4096-bit developer key is the identity that signs your apps. If you lose it, you can never update any app you published with it. You'd have to create a new key and publish as a new app (losing all existing users/reviews).

**Fix:** Back up the key immediately after generation. Store it in a password manager, encrypted cloud storage, or wherever you keep critical credentials. The key must be exactly 4096-bit RSA — 2048-bit will compile but fail at the store.

### Pitfall #11: nil Values in Messages

**Symptom:** Crash on the iOS side when processing a message from the watch.

**Cause:** Monkey C dictionaries can contain `null` values. When these cross the BLE bridge, they may arrive as `NSNull` in Swift, not as `nil`. Standard `as? String` casts will fail silently, and force-unwrapping will crash.

**Fix:** On the iOS side, always check for `NSNull`:
```swift
func safeString(_ value: Any?) -> String? {
    if value is NSNull { return nil }
    return value as? String
}
```

On the Monkey C side, never send `null` values — omit the key instead.

---

## Message Protocol Design (for our WiZ lights app)

Define a simple, flat dictionary protocol. Both sides must agree on these keys.

### Watch → Phone messages

```monkeyc
// Discover lights on the network
{ "type" => "discover" }

// Control a specific light
{ "type" => "control", "mac" => "A8:BB:50:12:34:56",
  "on" => true, "brightness" => 80, "temp" => 4000 }

// Set a scene
{ "type" => "scene", "mac" => "A8:BB:50:12:34:56", "sceneId" => 11 }

// Control a room (all lights)
{ "type" => "room_control", "roomId" => 123, "on" => true }
```

### Phone → Watch messages

```monkeyc
// Discovery results (keep small — only send what the watch needs)
{ "type" => "lights",
  "lights" => [
    { "mac" => "A8:BB:50:12:34:56", "name" => "Desk", "on" => true, "b" => 80 },
    { "mac" => "A8:BB:50:AA:BB:CC", "name" => "Floor", "on" => false, "b" => 0 }
  ]
}

// Command acknowledgment
{ "type" => "ack", "mac" => "A8:BB:50:12:34:56", "ok" => true }

// Error
{ "type" => "error", "msg" => "Light not found" }
```

**Keep keys short** (1-3 chars where possible) to save BLE bandwidth and watch memory. Use `"b"` not `"brightness"`, `"t"` not `"temperature"`.

---

## App Lifecycle — What Happens When

```
1. User opens watch app
2. Watch: check System.getDeviceSettings().phoneConnected
   - false → show "Connect phone" screen
   - true → send { "type" => "discover" } to phone
3. Phone receives discover, sends UDP broadcast to 255.255.255.255:38899
4. Phone collects responses, sends { "type" => "lights", ... } back to watch
5. Watch displays list of lights in Menu2
6. User selects a light, toggles it
7. Watch sends { "type" => "control", "mac" => "...", "on" => true }
8. Phone sends UDP to that light, gets response
9. Phone sends { "type" => "ack", ... } back to watch
10. Watch updates UI
```

**Failure states to handle at every step:**
- Step 2: Phone not connected → show message, stop
- Step 3: iOS app not running → watch times out, show retry
- Step 4: No lights found → phone sends `{ "type" => "lights", "lights" => [] }`
- Step 7: BLE_QUEUE_FULL → wait, retry once
- Step 8: Light unreachable (off network) → phone sends `{ "type" => "error" }`
- Step 9: No ack received within timeout → watch shows "No response"

---

## Key Constraints for the LLM to Remember

1. **The watch never talks to the network.** All network I/O happens on the phone. The watch only sends/receives dictionaries over BLE.
2. **Three apps in the chain.** Watch app → Garmin Connect app → Your iOS app. If any link breaks, communication fails.
3. **Keep messages tiny.** Every byte crosses a slow BLE link. Short keys, minimal data.
4. **No guaranteed delivery.** Messages can be lost. Design for it (retry, or accept eventual consistency).
5. **Phone app must be running.** If the user killed it or iOS suspended it, messages fail silently. Enable BLE background mode but don't trust it absolutely.
6. **Garmin Connect must be installed** on the phone and paired with the watch. Your app talks to Garmin Connect, not directly to BLE.
7. **Matching UUIDs with dashes.** The watch app's `manifest.xml` UUID and the iOS app's UUID string must match exactly, and the iOS side **must include dashes**.
8. **Dictionary is the message format.** Always use `{ "type" => "xxx", ...payload }` pattern.
9. **Test on real hardware only.** iOS Simulator cannot do BLE. The Connect IQ simulator cannot do companion app comms.
10. **Dictionaries are expensive on the watch** (~128 KB budget). Don't store received data in dicts long-term — parse into arrays or flat variables immediately.
11. **Developer key is forever.** Back it up. Lose it = can never update published apps.
12. **macOS sideloading requires MTP tools.** Finder doesn't see the watch. Use OpenMTP.
13. **Watch for NSNull on iOS.** Monkey C `null` values arrive as `NSNull`, not Swift `nil`.

---

## Reference Code in This Repo

| Sample | Path | What to learn |
|--------|------|---------------|
| **disc-golf** | `reverse-engineer/connectiq-apps/device-apps/disc-golf/` | Mailbox listener, dictionary message protocol with type/payload pattern, phone→watch data sync |
| **strava-api** | `reverse-engineer/connectiq-apps/widgets/strava-api/` | Connection state routing (`!phoneConnected → !authed → ready`), OAuth flow, web request transaction pattern |
| **bluetooth-mesh-sample** | `reverse-engineer/connectiq-apps/device-apps/bluetooth-mesh-sample/` | BLE device control (light on/off), menu-driven device selection — closest UI pattern to our app |

## External Reference

- [Connect IQ iOS SDK](https://github.com/garmin/connectiq-companion-app-sdk-ios) — the framework
- [Official iOS Example (Obj-C)](https://github.com/garmin/connectiq-companion-app-example-ios) — pairs with "Comm Watch" sample in SDK
- [Swift iOS Example](https://github.com/dougw/Garmin-ExampleApp-Swift) — Swift 3 port of above (older but readable)
- [Bidirectional comms example](https://github.com/MatyasKriz/ios-connect-iq-comms) — modern Swift, clean message ping-pong pattern
- [iOS SDK Guide](https://developer.garmin.com/connect-iq/core-topics/mobile-sdk-for-ios/) — official docs
- [CIQ Developer Registration](https://www.garmin.com/en-US/forms/ciq-registration/) — sign up
- [App Review Guidelines](https://developer.garmin.com/connect-iq/app-review-guidelines/) — store requirements
- [Connect IQ Store Publishing](https://developer.garmin.com/connect-iq/core-topics/publishing-to-the-store/) — submission process
- [Forum: iOS Companion App Issues](https://forums.garmin.com/developer/connect-iq/f/discussion/4502/ios-companion-app) — UUID/constructor pitfalls
- [Forum: Sideloading Problems](https://forums.garmin.com/developer/connect-iq/f/discussion/367718/sideload-prg-file-no-longer-working) — MTP and file handling
- [Forum: Fenix 7 Detection Bug](https://forums.garmin.com/developer/connect-iq/i/bug-reports/connect-iq-ios-companion-app-does-not-detect-apps-on-fenix7-watch) — firmware-related breakage
