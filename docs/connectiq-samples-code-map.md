# Connect IQ Sample Code Map

Reference map of all Monkey C sample code available locally for AI-assisted development.

**Total:** ~12,838 lines of Monkey C across 25 projects (13 official + 11 community + 1 empty placeholder set)

---

## Official Garmin Samples (`reverse-engineer/connectiq-apps/`)

### Device Apps

| Project | LOC | Files | Key APIs | What It Demonstrates |
|---------|-----|-------|----------|---------------------|
| **bluetooth-mesh-sample** | 691 | 9 | BluetoothLowEnergy, Timer, Menu2 | BLE mesh networking — provisioning, configuring, and controlling mesh devices (light bulbs). Uses BluetoothMeshBarrel dependency. |
| **disc-golf** | 1,684 | 13 | Communications, Timer | Phone-watch sync via Communications mailbox. Course/hole/player data models, score tracking, multi-device layouts. |
| **lidar-theremin** | 339 | 6 | Ant, Attention (playTone) | ANT+ sensor communication with a LiDAR rangefinder. Distance-based audio tone generation. |
| **namaste** | 697 | 8 | Sensor, Activity, ActivityRecording, FitContributor, Ant, UserProfile | Accelerometer at 4Hz, heart rate zones, FIT session recording with custom fields. Full sensor + activity lifecycle. |

### Watchfaces

| Project | LOC | Files | Key APIs | What It Demonstrates |
|---------|-----|-------|----------|---------------------|
| **DanceDanceGarmin** | 214 | 4 | Graphics, Timer | Animation controller pattern — frame management and state transitions. |
| **TypedFace** | 537 | 10 | Graphics, System | Complication architecture — abstract `Complicated` base class with Battery/Steps/HR/Date/ActiveMinutes subclasses. Settings change handler. |

### Barrels (Shared Libraries)

| Project | LOC | Files | Key APIs | What It Demonstrates |
|---------|-----|-------|----------|---------------------|
| **BluetoothMeshBarrel** | 3,457 | 31 | BluetoothLowEnergy, Cryptography, Timer | **Largest sample.** Full BLE Mesh protocol stack: network/transport PDUs, ECDH key exchange, AES-CCM encryption, provisioning workflow, device/key management, persistence. Includes unit tests. |
| **GenericChannelHeartRateBarrel** | 245 | 3 | Ant (GenericChannel) | ANT+ HR sensor driver — channel config, pairing, RX_FAIL handling, data parsing. Abstract delegate pattern. |
| **Semicircles** | 279 | 2 | Position, Math | Coordinate conversion (semicircles/radians/Position.Location). Fast haversine distance with integer math. |
| **LogMonkey** | 428 | 4 | System | Logging utility with Debug/Warn/Error levels. Compile-time annotations (`logDebug`, `logError`, `logWarn`) for conditional inclusion. Debug vs release variants. |

### Datafields

| Project | LOC | Files | Key APIs | What It Demonstrates |
|---------|-----|-------|----------|---------------------|
| **GenericAntPlusHeartRateField** | 648 | 9 | Ant, FitContributor | Datafield lifecycle. Singleton sensor pattern. Min/max/avg stats. Custom settings UI with CharacterFactory/NumberPicker. Unit tests for MinMaxAvg. |

### Widgets

| Project | LOC | Files | Key APIs | What It Demonstrates |
|---------|-----|-------|----------|---------------------|
| **strava-api** | 539 | 9 | Communications, Positioning | **OAuth flow end-to-end.** Web requests to Strava API. Connection state routing (no phone → no auth → ready). Transaction pattern for API calls. |

### Audio Providers

| Project | LOC | Files | Key APIs | What It Demonstrates |
|---------|-----|-------|----------|---------------------|
| **monkeymusic** | 891 | 13 | Media, Communications | AudioContentProviderApp lifecycle. ContentDelegate/SyncDelegate pattern. Media sync with OAuth. |

---

## Community Samples (`reverse-engineer/connectiq-samples/`)

### Watchfaces

| Project | LOC | Files | Key APIs | What It Demonstrates |
|---------|-----|-------|----------|---------------------|
| **simple-digital** | 102 | 2 | WatchFace, Graphics, Time, Application | Minimal watchface. 12/24h format, date display, settings via properties. Good starter template. |
| **simple-analog** | 295 | 4 | WatchFace, Graphics, Math, System | Analog clock with hands (hour/minute/second), tick marks, date box, battery indicator. **Device-specific overrides** via `DeviceOverride` module pattern (DefaultDevice vs FR230). |
| **big-digital** | 431 | 3 | WatchFace, Graphics, ActivityMonitor, BufferedBitmap | Large display with steps arc/bar, move warning, battery bar, optional second timezone. **Partial update support** (`onPartialUpdate` for 1Hz). Power budget handling via `WatchFaceDelegate.onPowerBudgetExceeded`. |
| **zen-digital** | 383 | 3 | WatchFace, Graphics, ActivityMonitor | Zen mode pattern — blanks screen via `onEnterSleep`/`onExitSleep`, only renders during gesture. Steps, battery, timezone. |

### Libraries

| Project | LOC | Files | What It Demonstrates |
|---------|-----|-------|---------------------|
| **activity-indicator** | 202 | 2 | Animated loading spinner. Handles round/semi-round/rectangle screens differently. Timer-driven animation at 200ms intervals. |
| **text-picker** | 379 | 2 | Custom text input widget. Character-by-character A-Z/0-9 selection. Min/max length validation. Long-press rapid scrolling via Timer. |
| **position-delegate** | 53 | 1 | GPS location wrapper. Filters by signal quality and timestamp before invoking callback. Clean delegation pattern. |
| **solar-events** | 138 | 1 | Sunrise/sunset/dawn/dusk/golden hour calculator. Julian date math. **Result caching** by day+longitude for performance. |

### Snippets

| File | LOC | What It Demonstrates |
|------|-----|---------------------|
| **get_properties.mc** | 91 | Safe property getters with type coercion (String→Number, String→Boolean, Float→Number). Defensive defaults. |
| **get_properties2.mc** | 67 | Alternative pattern with `getTypedProperty()` helper and assertions. |
| **distance_between_points.mc** | 48 | Equirectangular distance approximation. Fast for short distances. SDK version conditional for `toRadians`. |

---

## Most Relevant Samples for Our Project (WiZ Lights on fenix 7)

For a **device app that controls smart lights**, these samples are the most directly useful:

| Priority | Sample | Why |
|----------|--------|-----|
| 1 | **bluetooth-mesh-sample** + **BluetoothMeshBarrel** | BLE device control (light bulbs on/off). Closest to our use case. Menu-driven device selection. |
| 2 | **strava-api** | OAuth + web requests + connection state management. Pattern for any API-backed app. |
| 3 | **disc-golf** | Communications mailbox, multi-screen navigation, data models, phone-watch sync. |
| 4 | **TypedFace** | Complication/abstract class architecture. Clean class hierarchy pattern. |
| 5 | **GenericAntPlusHeartRateField** | Singleton pattern, settings UI, datafield lifecycle. |
| 6 | **LogMonkey** | Debug logging with compile-time annotations. Essential for development. |
| 7 | **get_properties.mc** (snippet) | Property getters — copy/adapt for settings management. |
| 8 | **activity-indicator** | Loading spinner for async operations (e.g., waiting for light discovery). |
| 9 | **solar-events** | Caching pattern for computed values. |

---

## Patterns Worth Extracting

### App Architecture Patterns
- **State routing** (strava-api): `if !connected → ConnectView; elif !authed → LoginView; else → MainView`
- **Singleton sensor** (GenericAntPlusHeartRateField): `HeartRateSensor.getInstance()`
- **Abstract delegate** (GenericChannelHeartRateBarrel): `HeartRateSensorDelegate` with `onUpdate()`/`onPaired()`
- **Device-specific overrides** (simple-analog): `DeviceOverride` module swapped via jungle file
- **Complication hierarchy** (TypedFace): abstract `Complicated` → `ComplicatedBattery`, etc.

### Memory Patterns
- **Compile-time annotations** (LogMonkey): `(:logDebug)` strips debug code from release builds
- **Result caching** (solar-events): cache by day+longitude, avoid recalculation
- **Integer math** (Semicircles): semicircle format avoids floating point for coordinate math
- **Property type coercion** (snippets): safe getters prevent runtime type errors

### Communication Patterns
- **BLE mesh** (BluetoothMeshBarrel): full PDU assembly, encryption, provisioning workflow
- **ANT+ channel** (GenericChannelHeartRateBarrel): channel config, pairing, data parsing
- **Web requests** (strava-api): `Communications.makeWebRequest()` with transaction pattern
- **OAuth** (strava-api/monkeymusic): `makeOAuthRequest()` → token storage → authenticated API calls

### UI Patterns
- **Partial updates** (big-digital): `onPartialUpdate()` for 1Hz with power budget check
- **Zen mode** (zen-digital): blank screen in sleep, render only during gesture
- **Custom menu** (bluetooth-mesh-sample): provisioning picker with `NumberFactory`
- **Text input** (text-picker): character-by-character picker with validation
- **Loading indicator** (activity-indicator): screen-shape-adaptive spinner
