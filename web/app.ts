import toast from "sonner-js";

// ——— Types ———

interface RGB {
  r: number;
  g: number;
  b: number;
}

interface LightState {
  on?: boolean;
  brightness?: number;
  color_temp?: number;
  rgb?: RGB;
  scene?: string;
  speed?: number;
}

interface Light {
  ip: string;
  mac: string;
  room_id?: number;
  home_id?: number;
  module_name?: string;
  firmware?: string;
  bulb_type?: string;
  features?: {
    color: boolean;
    color_temp: boolean;
    effect: boolean;
    brightness: boolean;
  };
  state?: LightState;
}

interface Room {
  room_id: number;
  light_count: number;
  lights: Light[];
}

interface RoomsResponse {
  count: number;
  rooms: Room[];
}

type View = "rooms" | "room-options" | "lights" | "controls";
type Tab = "daily" | "dynamic" | "color";
type ControlTarget = "room" | "light";

interface Route {
  view: View;
  roomId?: number;
  mac?: string;
  target?: ControlTarget;
}

// ——— Constants ———

const API = "/api";
const app = document.getElementById("app")!;

const DAILY_SCENES = [
  "Warm white", "Cool white", "Daylight", "Night light", "Golden white",
  "White", "Cozy", "Focus", "Relax", "TV time", "Plantgrowth",
  "Wake-up", "Bedtime", "True colors",
] as const;
const DYNAMIC_SCENES = [
  "Ocean", "Romance", "Sunset", "Party", "Fireplace", "Forest",
  "Pastel colors", "Spring", "Summer", "Fall", "Deep dive",
  "Jungle", "Mojito", "Club", "Christmas", "Halloween",
  "Candlelight", "Pulse", "Steampunk", "Diwali", "Alarm", "Snowy sky",
] as const;

// ——— State ———

let currentView: View = "rooms";
let rooms: Room[] = [];
let selectedRoom: Room | null = null;
let selectedLight: Light | null = null;
let activeTab: Tab = "daily";
let controlTarget: ControlTarget | null = null;

// ——— Router ———

function routeToState(path: string): Route {
  const parts = path.replace(/^\/+|\/+$/g, "").split("/").filter(Boolean);

  // / or /rooms
  if (parts.length === 0 || (parts.length === 1 && parts[0] === "rooms")) {
    return { view: "rooms" };
  }
  // /rooms/:roomId
  if (parts.length === 2 && parts[0] === "rooms") {
    return { view: "room-options", roomId: parseInt(parts[1]!) };
  }
  // /rooms/:roomId/lights
  if (parts.length === 3 && parts[0] === "rooms" && parts[2] === "lights") {
    return { view: "lights", roomId: parseInt(parts[1]!) };
  }
  // /rooms/:roomId/lights/:mac
  if (parts.length === 4 && parts[0] === "rooms" && parts[2] === "lights") {
    return { view: "controls", roomId: parseInt(parts[1]!), mac: parts[3]!, target: "light" };
  }
  // /rooms/:roomId/controls
  if (parts.length === 3 && parts[0] === "rooms" && parts[2] === "controls") {
    return { view: "controls", roomId: parseInt(parts[1]!), target: "room" };
  }

  return { view: "rooms" };
}

function stateToPath(): string {
  switch (currentView) {
    case "rooms": return "/";
    case "room-options": return `/rooms/${selectedRoom!.room_id}`;
    case "lights": return `/rooms/${selectedRoom!.room_id}/lights`;
    case "controls":
      if (controlTarget === "room") return `/rooms/${selectedRoom!.room_id}/controls`;
      return `/rooms/${selectedRoom!.room_id}/lights/${selectedLight!.mac}`;
    default: return "/";
  }
}

function navigate(view: View, pushState = true): void {
  currentView = view;
  if (pushState) {
    const path = stateToPath();
    history.pushState(null, "", path);
  }
  render();
}

window.addEventListener("popstate", () => {
  applyRoute(location.pathname, false);
});

async function applyRoute(path: string, pushState = false): Promise<void> {
  const route = routeToState(path);

  if (route.view === "rooms") {
    currentView = "rooms";
    if (pushState) history.pushState(null, "", "/");
    render();
    return;
  }

  // Deep link — need rooms data first
  if (rooms.length === 0) {
    app.innerHTML = showLoading("Loading", "Fetching room data...");
    try {
      const data: RoomsResponse = await apiGet("/rooms");
      rooms = data.rooms;
    } catch {
      currentView = "rooms";
      render();
      return;
    }
  }

  if (route.roomId != null) {
    selectedRoom = rooms.find(r => r.room_id === route.roomId) ?? null;
    if (!selectedRoom) {
      currentView = "rooms";
      if (pushState) history.pushState(null, "", "/");
      render();
      return;
    }
  }

  if (route.mac) {
    selectedLight = selectedRoom!.lights.find(l => l.mac === route.mac) ?? null;
    if (!selectedLight) {
      currentView = "lights";
      if (pushState) history.pushState(null, "", `/rooms/${selectedRoom!.room_id}/lights`);
      render();
      return;
    }
    controlTarget = "light";
    activeTab = "daily";
  }

  if (route.target === "room") {
    controlTarget = "room";
    selectedLight = null;
    activeTab = "daily";
  }

  currentView = route.view;
  if (pushState) history.pushState(null, "", stateToPath());
  render();
}

// ——— Init Sonner ———

toast.config({
  toastOptions: {
    closeButton: false,
    richColors: true,
    position: "bottom-right",
  },
});

// ——— Peeing man SVG ———

function peeManSVG(): string {
  return `
    <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">
      <g style="animation: man-bob 1.2s ease-in-out infinite">
        <circle cx="30" cy="24" r="7" stroke="#1b4332" stroke-width="2.5" fill="none"/>
        <line x1="30" y1="31" x2="30" y2="58" stroke="#1b4332" stroke-width="2.5" stroke-linecap="round"/>
        <polyline points="30,40 22,48" stroke="#1b4332" stroke-width="2.5" stroke-linecap="round" fill="none"/>
        <polyline points="30,40 42,50" stroke="#1b4332" stroke-width="2.5" stroke-linecap="round" fill="none"/>
        <polyline points="30,58 22,76" stroke="#1b4332" stroke-width="2.5" stroke-linecap="round" fill="none"/>
        <polyline points="30,58 38,76" stroke="#1b4332" stroke-width="2.5" stroke-linecap="round" fill="none"/>
      </g>
      <path d="M42,50 Q58,52 68,68 Q74,78 76,82"
            stroke="#52b788" stroke-width="2" stroke-linecap="round" fill="none"
            stroke-dasharray="4 3"
            style="animation: stream-flow 0.4s linear infinite"/>
      <circle cx="74" cy="86" r="1.2" fill="#52b788" opacity="0.6" style="animation: bulb-flicker 0.8s ease-in-out infinite"/>
      <circle cx="79" cy="84" r="1" fill="#52b788" opacity="0.5" style="animation: bulb-flicker 0.6s ease-in-out infinite 0.2s"/>
      <circle cx="72" cy="88" r="0.8" fill="#52b788" opacity="0.4" style="animation: bulb-flicker 0.7s ease-in-out infinite 0.4s"/>
      <g>
        <ellipse cx="80" cy="88" rx="14" ry="12" fill="#d8f3dc" opacity="0.3"
                 style="animation: bulb-flicker 1.5s ease-in-out infinite"/>
        <path d="M72,88 Q72,74 80,74 Q88,74 88,88" stroke="#1b4332" stroke-width="2" fill="none"/>
        <path d="M77,84 L80,78 L83,84" stroke="#40916c" stroke-width="1.2" fill="none"
              style="animation: bulb-flicker 0.8s ease-in-out infinite"/>
        <rect x="74" y="88" width="12" height="6" rx="0" stroke="#1b4332" stroke-width="2" fill="none"/>
        <line x1="74" y1="91" x2="86" y2="91" stroke="#1b4332" stroke-width="1"/>
      </g>
    </svg>
  `;
}

// ——— Loading view ———

function showLoading(title: string, detail: string): string {
  return `
    <div class="loading-overlay animate-in">
      ${peeManSVG()}
      <div class="loading-title">${title}</div>
      <div class="loading-detail">${detail}</div>
    </div>
  `;
}

// ——— API ———

async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) throw new Error(`${res.status}`);
  return res.json();
}

async function apiPut<T>(path: string, body: Record<string, unknown>): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status}`);
  return res.json();
}

// ——— Render ———

function render(): void {
  switch (currentView) {
    case "rooms": renderRooms(); break;
    case "room-options": renderRoomOptions(); break;
    case "lights": renderLights(); break;
    case "controls": renderControls(); break;
  }
}

function renderRooms(): void {
  app.innerHTML = `
    <div class="header animate-in">
      <h1>WiZ Lights</h1>
      <p>My Home</p>
    </div>
    <div class="panel animate-in">
      ${showLoading("Scanning network", "Looking for WiZ lights on your WiFi...")}
    </div>
  `;

  toast.info("Scanning your local network for WiZ lights...");

  apiGet<RoomsResponse>("/rooms").then(data => {
    rooms = data.rooms;
    if (rooms.length === 0) {
      app.innerHTML = `
        <div class="header animate-in">
          <h1>WiZ Lights</h1>
          <p>My Home</p>
        </div>
        <div class="panel animate-in">
          <div class="error-msg">No lights found on the network</div>
        </div>
      `;
      toast.warning("No WiZ lights were found. Make sure your lights are powered on and connected to WiFi.");
      return;
    }

    const total = rooms.reduce((n, r) => n + r.lights.length, 0);
    toast.success(`Discovered ${total} light${total !== 1 ? "s" : ""} across ${rooms.length} room${rooms.length !== 1 ? "s" : ""}`);

    const roomItems = rooms.map(room => {
      const anyOn = room.lights.some(l => l.state?.on);
      const count = room.lights.length;
      return `
        <div class="room-item" data-room-id="${room.room_id}">
          <span class="room-name">Room ${room.room_id}</span>
          <span class="room-count">${count} light${count !== 1 ? "s" : ""}</span>
          <button class="toggle ${anyOn ? "on" : ""}" data-toggle-room="${room.room_id}" onclick="event.stopPropagation()"></button>
          <span class="room-arrow">›</span>
        </div>
      `;
    }).join("");

    app.innerHTML = `
      <div class="header animate-in">
        <h1>WiZ Lights</h1>
        <p>My Home</p>
      </div>
      <div class="panel-flush animate-in">
        ${roomItems}
      </div>
    `;

    bindRoomEvents();
  }).catch(() => {
    app.querySelector(".panel")!.innerHTML = `
      <div class="error-msg">Could not reach the WiZ API</div>
    `;
    toast.error("Cannot connect to the WiZ API at localhost:8000. Make sure the server is running.");
  });
}

function bindRoomEvents(): void {
  document.querySelectorAll<HTMLElement>(".room-item").forEach(el => {
    el.addEventListener("click", () => {
      selectedRoom = rooms.find(r => r.room_id === parseInt(el.dataset.roomId!)) ?? null;
      if (!selectedRoom) return;
      toast.info(`Opened Room ${selectedRoom.room_id} — ${selectedRoom.lights.length} light${selectedRoom.lights.length !== 1 ? "s" : ""}`);
      navigate("room-options");
    });
  });

  document.querySelectorAll<HTMLElement>("[data-toggle-room]").forEach(el => {
    el.addEventListener("click", async (e) => {
      e.stopPropagation();
      const roomId = parseInt(el.dataset.toggleRoom!);
      const room = rooms.find(r => r.room_id === roomId);
      if (!room) return;
      const anyOn = room.lights.some(l => l.state?.on);
      const newState = !anyOn;
      const action = newState ? "on" : "off";
      const count = room.lights.length;

      el.classList.toggle("on", newState);
      toast.info(`Turning ${action} all ${count} lights in Room ${roomId}...`);

      try {
        await apiPut(`/rooms/${roomId}/state`, { on: newState });
        room.lights.forEach(l => { if (l.state) l.state.on = newState; });
        toast.success(`Room ${roomId}: all ${count} lights turned ${action}`);
      } catch {
        el.classList.toggle("on", anyOn);
        toast.error(`Failed to turn ${action} Room ${roomId}. Check that the lights are reachable.`);
      }
    });
  });
}

function renderRoomOptions(): void {
  const count = selectedRoom!.lights.length;

  app.innerHTML = `
    <button class="back-btn animate-in" onclick="goBack()">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
      Back
    </button>
    <div class="view-title animate-in">Room ${selectedRoom!.room_id}</div>
    <div class="panel animate-in">
      <p style="font-size:13px; color:var(--text-secondary); font-weight:600; text-transform:uppercase; letter-spacing:1px; margin-bottom:16px; text-align:center;">
        ${count} light${count !== 1 ? "s" : ""} in this room
      </p>
      <div class="options-view">
        <button class="option-btn primary" id="btn-lights">Lights</button>
        <button class="option-btn secondary" id="btn-control">Control Room</button>
      </div>
    </div>
  `;

  document.getElementById("btn-lights")!.onclick = () => {
    toast.info(`Showing individual lights in Room ${selectedRoom!.room_id}`);
    navigate("lights");
  };
  document.getElementById("btn-control")!.onclick = () => {
    controlTarget = "room";
    selectedLight = null;
    activeTab = "daily";
    toast.info(`Controlling all lights in Room ${selectedRoom!.room_id} at once`);
    navigate("controls");
  };
}

function renderLights(): void {
  const lightItems = selectedRoom!.lights.map(light => {
    const isOn = light.state?.on;
    const name = light.module_name || light.mac || "Unknown";
    return `
      <div class="light-item" data-mac="${light.mac}">
        <div class="light-dot ${isOn ? "on" : "off"}"></div>
        <span class="light-name">${name}</span>
        <span class="light-arrow">›</span>
      </div>
    `;
  }).join("");

  app.innerHTML = `
    <button class="back-btn animate-in" onclick="goBack()">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
      Back
    </button>
    <div class="view-title animate-in">Room ${selectedRoom!.room_id}</div>
    <div class="panel-flush animate-in">
      ${lightItems}
    </div>
  `;

  document.querySelectorAll<HTMLElement>(".light-item").forEach(el => {
    el.addEventListener("click", () => {
      selectedLight = selectedRoom!.lights.find(l => l.mac === el.dataset.mac) ?? null;
      if (!selectedLight) return;
      controlTarget = "light";
      activeTab = "daily";
      const name = selectedLight.module_name || selectedLight.mac;
      const status = selectedLight.state?.on ? "currently on" : "currently off";
      toast.info(`Selected ${name} — ${status}`);
      navigate("controls");
    });
  });
}

function renderControls(): void {
  const isRoom = controlTarget === "room";
  const title = isRoom
    ? `Room ${selectedRoom!.room_id}`
    : (selectedLight!.module_name || selectedLight!.mac);
  const currentScene = isRoom ? null : selectedLight!.state?.scene ?? null;
  const subtitle = isRoom
    ? `Controlling all ${selectedRoom!.lights.length} lights`
    : "Individual light control";

  app.innerHTML = `
    <button class="back-btn animate-in" onclick="goBack()">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
      Back
    </button>
    <div class="view-title animate-in">${title}</div>
    <div class="panel animate-in">
      <p style="font-size:12px; color:var(--text-secondary); font-weight:600; text-transform:uppercase; letter-spacing:1px; margin-bottom:16px; text-align:center;">
        ${subtitle}
      </p>
      <div class="tab-bar">
        <button class="tab ${activeTab === "daily" ? "active" : ""}" data-tab="daily">Daily</button>
        <button class="tab ${activeTab === "dynamic" ? "active" : ""}" data-tab="dynamic">Dynamic</button>
        <button class="tab ${activeTab === "color" ? "active" : ""}" data-tab="color">Color</button>
      </div>
      <div id="tab-content"></div>
    </div>
  `;

  document.querySelectorAll<HTMLElement>(".tab").forEach(el => {
    el.addEventListener("click", () => {
      activeTab = el.dataset.tab as Tab;
      document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
      el.classList.add("active");
      renderTabContent(currentScene);
    });
  });

  renderTabContent(currentScene);
}

function renderTabContent(currentScene: string | null): void {
  const container = document.getElementById("tab-content")!;
  const isRoom = controlTarget === "room";
  const targetName = isRoom
    ? `all lights in Room ${selectedRoom!.room_id}`
    : (selectedLight!.module_name || selectedLight!.mac);

  if (activeTab === "color") {
    const rgb = (controlTarget === "light" && selectedLight!.state?.rgb) || { r: 255, g: 128, b: 64 };
    container.innerHTML = `
      <div class="color-inputs">
        <div class="color-row">
          <span class="color-label r">R</span>
          <input class="color-input" type="number" id="color-r" value="${rgb.r}" min="0" max="255">
        </div>
        <div class="color-row">
          <span class="color-label g">G</span>
          <input class="color-input" type="number" id="color-g" value="${rgb.g}" min="0" max="255">
        </div>
        <div class="color-row">
          <span class="color-label b">B</span>
          <input class="color-input" type="number" id="color-b" value="${rgb.b}" min="0" max="255">
        </div>
        <div class="color-preview" id="color-preview" style="background: rgb(${rgb.r}, ${rgb.g}, ${rgb.b})"></div>
        <button class="color-apply-btn" id="color-apply">Apply Color</button>
      </div>
    `;

    const updatePreview = (): void => {
      const r = clamp((document.getElementById("color-r") as HTMLInputElement).value);
      const g = clamp((document.getElementById("color-g") as HTMLInputElement).value);
      const b = clamp((document.getElementById("color-b") as HTMLInputElement).value);
      document.getElementById("color-preview")!.style.background = `rgb(${r}, ${g}, ${b})`;
    };

    document.querySelectorAll(".color-input").forEach(el => el.addEventListener("input", updatePreview));

    document.getElementById("color-apply")!.addEventListener("click", () => {
      const r = clamp((document.getElementById("color-r") as HTMLInputElement).value);
      const g = clamp((document.getElementById("color-g") as HTMLInputElement).value);
      const b = clamp((document.getElementById("color-b") as HTMLInputElement).value);
      applyState(
        { rgb: { r, g, b } },
        `Changing ${targetName} to RGB(${r}, ${g}, ${b})...`,
        `Color updated on ${targetName} — now showing RGB(${r}, ${g}, ${b})`
      );
    });
    return;
  }

  const scenes: readonly string[] = activeTab === "daily" ? DAILY_SCENES : [...new Set(DYNAMIC_SCENES)];
  container.innerHTML = `
    <div class="scenes-list">
      ${scenes.map(name => `
        <div class="scene-item ${currentScene === name ? "active" : ""}" data-scene="${name}">
          ${name}
        </div>
      `).join("")}
    </div>
  `;

  document.querySelectorAll<HTMLElement>(".scene-item").forEach(el => {
    el.addEventListener("click", () => {
      const sceneName = el.dataset.scene!;
      document.querySelectorAll(".scene-item").forEach(s => s.classList.remove("active"));
      el.classList.add("active");
      applyState(
        { scene: sceneName },
        `Switching ${targetName} to "${sceneName}" scene...`,
        `"${sceneName}" scene is now active on ${targetName}`
      );
    });
  });
}

// ——— Apply state ———

async function applyState(body: Record<string, unknown>, progressMsg: string, successMsg: string): Promise<void> {
  toast.info(progressMsg);
  try {
    if (controlTarget === "room") {
      await apiPut(`/rooms/${selectedRoom!.room_id}/state`, body);
    } else {
      await apiPut(`/lights/${selectedLight!.mac}/state`, body);
    }
    toast.success(successMsg);
  } catch {
    toast.error("Something went wrong — the lights didn't respond. Check your network connection.");
  }
}

// ——— Nav ———

function goBack(): void {
  history.back();
}
(window as unknown as Record<string, unknown>).goBack = goBack;

// ——— Helpers ———

function clamp(val: string): number {
  return Math.max(0, Math.min(255, parseInt(val) || 0));
}

// ——— Boot ———

applyRoute(location.pathname, false);
