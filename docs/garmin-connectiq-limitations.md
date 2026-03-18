# Garmin Connect IQ / Monkey C Limitations & Solutions

Target device: **fenix 7 Sapphire Pro** (System 5, API level 4.0.0+)

---

## 1. Memory Limits

The single most impactful constraint. Memory is allocated **per app type**, not per device storage.

### Typical limits (System 5 devices like fenix 7 series)

| App Type    | Memory Budget |
|-------------|---------------|
| Device App  | ~128 KB       |
| Watch Face  | ~508 KB (newer), ~92 KB (older) |
| Widget      | ~64 KB        |
| Data Field  | ~28–32 KB     |

The compiled app size **including all loaded resources** (fonts, localization strings, bitmaps, settings) counts toward this limit. Exceeding it produces a "PRG core sections too big" error at compile time, or an out-of-memory crash at runtime.

Exact limits for your target device are in the SDK at:
`Devices/<device>/compiler.json`

### How people deal with it

- **Use ByteArray instead of Array.** A ByteArray element is ~1/5 the size of a regular Array element (no object wrapper per entry). Use for any bulk numeric data.
- **Pre-calculate and cache.** Compute expensive values (sunrise/sunset, derived stats) once in `onLayout()` and store in arrays. Draw from cache in `onUpdate()`.
- **Minimize resources.** Custom fonts and bitmaps are the biggest memory hogs. Use system fonts where possible. Reduce bitmap color depth. Avoid bundling multiple font sizes.
- **Strip localization.** Each language adds strings that load into memory. Support only the languages you need.
- **Compiler optimization level 2.** Use `-O2` (or the VS Code equivalent) for release builds. The compiler performs constant folding, constant substitution, branch elimination, and dead code removal automatically.
- **Prefer local variables over globals.** Local variable access is ~8x faster than global and uses less overhead. Copy global/array values into locals before tight loops, then copy back.
- **Avoid deep class hierarchies.** Each class and inheritance layer has overhead. Flatten where possible.
- **Use enums for constants.** Enums are inlined by the compiler and take no runtime memory, unlike `const` variables which allocate objects.
- **Split large data structures.** The Storage API (SDK 2.4+) allows ~100 KB total, but each individual item is capped at 8 KB. Split large arrays across multiple keys.

---

## 2. Storage Constraints

### Old Object Store (pre-SDK 2.4)
- Max ~6 KB total per app.
- Very limited; essentially just settings persistence.

### New Storage API (SDK 2.4+)
- ~100 KB total capacity.
- Individual item limit: 8 KB max.
- More memory-efficient: only requested values are loaded (old store loaded everything at startup).
- Use `StorageFullException` to handle overflow gracefully.
- **Caution:** On older/lower-memory devices, the full 100 KB may not be available.

---

## 3. Background Service Restrictions

Background services let watch faces and data fields perform tasks (like HTTP requests) that the foreground app cannot.

| Constraint | Detail |
|------------|--------|
| Max execution time | **30 seconds** per temporal event |
| No Timer API | Cannot use `Timer` in background — use sensor events (~1/sec) as a clock substitute |
| Limited API surface | Only a subset of modules available (no UI, limited sensors) |
| Scheduling | Temporal events fire at system-determined intervals, not precise times |
| Memory | Background process has its own (smaller) memory allocation |

### Workarounds
- Offload heavy computation to background service, pass results back via `Background.exit()` / `onBackgroundData()`.
- For periodic work, register temporal events and accept imprecise timing.
- Build an async task queue if processing exceeds 30 seconds — break work into chunks across multiple background invocations.

---

## 4. Watchdog Timer

The system enforces **execution time limits** on all code paths. If your `onUpdate()` or any callback takes too long, the watchdog kills the app.

### Symptoms
- App crashes silently on device but works in simulator.
- Complex drawing or JSON parsing triggers the kill.

### Solutions
- Keep `onUpdate()` fast. Target < 100 ms. Pre-calculate everything.
- For complex data processing (e.g., parsing large JSON), use **iterative processing** instead of recursion to avoid both stack overflow and watchdog limits.
- There is no API to query remaining watchdog budget — you must profile and stay well under the limit.

---

## 5. Network / Communication Limits

| Constraint | Detail |
|------------|--------|
| HTTPS only | HTTP is not supported; all requests must use HTTPS |
| Request limits | Exceeding undocumented rate limits triggers error `-402` |
| Payload size | Response size is limited; large JSON may fail to parse |
| No sockets | No raw TCP/UDP — only `makeWebRequest()` and `makeJsonRequest()` |
| Phone dependency | Network requests route through the paired phone's Garmin Connect app |

### Workarounds
- Minimize payload size — have your server return only essential data.
- Implement retry logic with backoff for `-402` errors.
- Parse JSON iteratively to avoid stack overflow on large responses.
- Use background services for network calls from watch faces and data fields.

---

## 6. Display & Graphics Constraints

The fenix 7 Sapphire Pro uses a **MIP (memory-in-pixel) display**, 260x260, 64 colors.

| Constraint | Detail |
|------------|--------|
| Limited color palette | 64 colors on MIP displays |
| No anti-aliasing | Lines and text are aliased |
| Full-screen bitmaps | A 260x260 64-color bitmap can eat significant memory (~33 KB+) |
| onUpdate frequency | Watch faces: once/minute (once/second when actively viewed) |
| onPartialUpdate | Available on CIQ 2.3+ for second-level updates with lower power |

### Workarounds
- Use `onPartialUpdate()` for second-hand or live data — only redraw the changed region.
- Avoid full-screen bitmap buffers. Draw procedurally where possible.
- Use system fonts instead of custom bitmap fonts.
- For AMOLED devices: limit always-on mode to 10% pixel activation and 1-minute refresh.

---

## 7. Language / Monkey C Limitations

| Limitation | Detail |
|------------|--------|
| No generics | Duck typing only — no compile-time generic containers |
| Fatal errors | Many error conditions are **fatal** and cannot be caught with try/catch |
| Weak type system | Type annotations are optional and advisory (gradual typing via `-l` flag) |
| No threads | Single-threaded execution only |
| Limited string ops | `SimpleDataField` does not accept strings; string operations are memory-heavy |
| Stack size | Small stack — deep recursion or nested function calls cause stack overflow |
| No bitwise on Long | Some bitwise operations limited to 32-bit Number type |

### Workarounds
- Code defensively: check for null/invalid states **before** operations rather than relying on try/catch.
- Use iterative algorithms instead of recursive ones.
- Enable gradual type checking (`-l 2` or `--typecheck gradual`) to catch type errors at compile time.
- Keep class hierarchies flat and prefer composition.

---

## 8. Debugging & Tooling Pain Points

| Issue | Detail |
|-------|--------|
| Simulator vs device divergence | Apps may work in simulator but crash on device (different memory, timing, API behavior) |
| Profiler unreliable | Can mislabel or misreport entries |
| Crash logs | Check `Garmin/Logs/CIQ_LOG.txt` on device — often the only debugging tool |
| No step debugger on device | Debugging is print-based on real hardware |
| Mac tooling issues | VS Code extension has had Mac-specific bugs (e.g., v1.1.0 broken, v1.0.11 works) |

### Workarounds
- Always test on real device before shipping — simulator is not authoritative.
- Use `System.println()` liberally; check `CIQ_LOG.txt` for crash details.
- Monitor peak memory in simulator via `File > View Memory`.
- Pin working VS Code extension versions if you hit tooling regressions.

---

## 9. App Distribution & Store

| Issue | Detail |
|-------|--------|
| Multi-device support | Must test and potentially adjust layouts/memory for dozens of devices |
| Review process | Can be slow and opaque |
| No partial updates | Users must download the full app for any update |

### Workarounds
- Use the `compiler.json` per-device limits to set realistic device support lists.
- Test on the lowest-memory device you plan to support first.
- Use resource qualifiers (round vs. semi-round, screen size) to serve appropriate layouts.

---

## 10. Menu / List Item Practical Limits

There is **no hard-coded max item count** in `Menu2` or `CustomMenu` — the limit is purely memory-driven. Each `MenuItem` is a full Monkey C object carrying a label string, optional sublabel, identifier, and icon reference.

### Rough per-item cost estimate

| Component | Approx. Cost |
|-----------|-------------|
| MenuItem object overhead | ~40–80 bytes (object header + fields) |
| Label string (e.g. 20 chars) | ~60–80 bytes (strings are objects with overhead) |
| SubLabel string | ~60–80 bytes if present |
| Icon (BitmapResource ref) | ~20 bytes ref + bitmap memory |

**Practical limits for a device app (~128 KB budget):**

Assuming your app code + resources consume ~60–80 KB, you have ~48–68 KB left for runtime objects. With ~200 bytes per simple MenuItem (label + sublabel, no icon):

| Remaining Memory | Approx. Max Items |
|------------------|-------------------|
| 30 KB free       | ~100–150 items    |
| 20 KB free       | ~65–100 items     |
| 10 KB free       | ~30–50 items      |

In practice, **20–50 items** is a comfortable range for most device apps on the fenix 7 series. Going beyond ~100 gets risky depending on what else your app allocates.

### How people deal with it

- **Lazy/paginated loading.** Don't create all MenuItems upfront. Load a page of ~15–20 items, add "Load More" as the last item.
- **Use `CustomMenu` with lightweight `CustomMenuItem`.** Override `draw()` to render text directly instead of storing icon bitmaps per item.
- **Recycle items.** Delete items that scroll far off-screen and recreate on demand.
- **Dictionaries are expensive — avoid them per item.** Use arrays or parallel arrays instead of a dict per list entry.
- **Short strings.** Every character costs memory. Truncate labels to what fits on screen (~15–20 chars on a 260px display).
- **Destroy bitmaps.** Set icon references to `null` when items scroll out of view.

### Key gotcha: "Out of objects" vs "Out of memory"

Connect IQ has an **object count limit** (device-dependent, often a few thousand). Creating many small objects (strings, MenuItems, arrays) can hit this ceiling before you run out of bytes. Watch for `"Out Of Objects"` errors in `CIQ_LOG.txt`.

---

## 11. Third-Party App Communication Architecture

Connect IQ apps cannot directly open TCP/UDP sockets. All external communication flows through one of three paths:

### Path 1: Web Requests (simplest, most common)

```
[Watch App] --BLE--> [Garmin Connect Mobile (phone)] --HTTPS--> [Your Server / 3rd Party API]
```

- **API:** `Communications.makeWebRequest(url, params, options, callback)`
- Supports GET, PUT, POST, DELETE
- Response formats: JSON, URL-encoded, plain text, GPX, FIT
- **Phone must be paired and Garmin Connect app running** — if phone is out of range, requests silently fail
- All traffic proxied through the phone; the watch never touches the network directly
- HTTPS only (ATS-compliant servers required)
- Watch faces and widgets cannot make web requests in the foreground — must use a **background service**

### Path 2: Companion App via BLE (direct phone communication)

```
[Watch App] <--BLE--> [Your Companion App (iOS/Android)]
```

For bidirectional real-time communication with your own phone app:

**Watch side (Monkey C):**
```
// Send data to phone
Communications.transmit(data, null, listener);

// Receive data from phone
Communications.registerForPhoneAppMessages(method(:onPhoneMessage));

function onPhoneMessage(msg) {
    var payload = msg.data;  // Dictionary, Array, String, Number, etc.
}
```

**Phone side:**
- **Android:** Use the [Connect IQ Android SDK](https://github.com/garmin/connectiq-android-sdk) — Java/Kotlin library
- **iOS:** Use the Connect IQ iOS SDK — Swift/ObjC framework
- Both SDKs let you discover paired devices, open/close apps, send/receive messages

**Supported data types over BLE:** Number, Float, String, Boolean, ByteArray, Array, Dictionary

**Limitations:**
- BLE bandwidth is low (~20 bytes per packet, negotiable up to ~512 with modern BLE)
- `BLE_QUEUE_FULL` error if you send too fast
- Phone companion app must be running (foreground or background with proper permissions)
- No guaranteed delivery — implement your own ack/retry if needed

### Path 3: BLE to External Sensors (no phone needed)

```
[Watch App] <--BLE--> [BLE Sensor / Device]
```

- **API:** `Toybox.BluetoothLowEnergy` (available since CIQ 3.1)
- Direct GATT client — read/write characteristics, subscribe to notifications
- For talking to custom BLE peripherals (heart rate monitors, power meters, custom hardware)
- Does **not** go through the phone

### OAuth Authentication

For third-party APIs requiring login:
```
Communications.makeOAuthRequest(requestUrl, requestParams, resultUrl, resultType, responseParams)
```
- Opens a browser on the paired phone for the user to log in
- Token returned to the watch via `registerForOAuthMessages()`
- Store token in `Storage` for subsequent API calls

### Architecture Decision Guide

| Need | Use |
|------|-----|
| Fetch data from a REST API | `makeWebRequest()` via Path 1 |
| Real-time two-way with your phone app | BLE `transmit()` / `registerForPhoneAppMessages()` via Path 2 |
| Talk to a BLE sensor/peripheral | `BluetoothLowEnergy` GATT via Path 3 |
| User login to a 3rd party service | `makeOAuthRequest()` |
| Send data from watch face / data field | Background service + any of the above |

### Sample Code

Garmin provides a **"Comm Watch"** sample in the SDK's `samples/` folder demonstrating the companion app communication pattern end-to-end.

---

## Quick Reference: Memory Budget Checklist (fenix 7 Pro)

For a **device app** (~128 KB budget):

1. Check compiled PRG size (must fit in budget)
2. Add all resource sizes (fonts, bitmaps, strings)
3. Account for runtime allocations (arrays, objects, strings)
4. Use simulator `View Memory` to find peak usage
5. Target **< 80%** of budget to leave headroom for SDK overhead

---

## Sources

- [Garmin: Improve App Performance](https://www.garmin.com/en-US/blog/developer/improve-your-app-performance/)
- [Garmin: Speed Optimizations](https://www.garmin.com/en-US/blog/developer/app-speed-optimizations/)
- [Garmin: Optimal Monkey C](https://forums.garmin.com/developer/connect-iq/b/news-announcements/posts/optimal-monkey-c)
- [Garmin: Real Devices of Connect IQ](https://forums.garmin.com/developer/connect-iq/b/news-announcements/posts/the-real-devices-of-connect-iq-part-1)
- [Garmin: Background Services](https://developer.garmin.com/connect-iq/core-topics/backgrounding/)
- [Garmin: Objects and Memory](https://developer.garmin.com/connect-iq/monkey-c/objects-and-memory/)
- [Forum: Holistic Review of CIQ Limitations](https://forums.garmin.com/developer/connect-iq/i/bug-reports/holistic-review-of-ciq-limitations-for-large-applications)
- [Forum: Device Memory Limits](https://forums.garmin.com/developer/connect-iq/f/discussion/257633/devices-memory-limit-for-a-watchface-widget-etc)
- [Forum: Memory Optimization](https://forums.garmin.com/developer/connect-iq/f/discussion/2414/optimize-memory-usage)
- [Garmin: Connect IQ App Limits](https://support.garmin.com/en-US/?faq=tFmJJnTfs83yuPc8kttAh7)
- [Garmin: Communications API](https://developer.garmin.com/connect-iq/api-docs/Toybox/Communications.html)
- [Garmin: Menu2 API](https://developer.garmin.com/connect-iq/api-docs/Toybox/WatchUi/Menu2.html)
- [Garmin: Communicating with Mobile Apps](https://developer.garmin.com/connect-iq/core-topics/communicating-with-mobile-apps/)
- [Connect IQ Android SDK](https://github.com/garmin/connectiq-android-sdk)
- [iOS Connect IQ Comms Example](https://github.com/MatyasKriz/ios-connect-iq-comms)
- [Forum: Best Practices for Reducing Memory](https://forums.garmin.com/developer/connect-iq/f/discussion/252057/best-practices-for-reducing-memory-usage)
- [Tackling CIQ Memory Limitations (the Jungle Way)](https://starttorun.info/tackling-connect-iq-versions-screen-shapes-and-memory-limitations-the-jungle-way/)
