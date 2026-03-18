"""Persistent cache for wizlight bulb instances.

Discovers once, reuses bulb objects for all subsequent commands.
The per-instance asyncio.Lock in wizlight serializes concurrent
commands to the same bulb automatically.
"""

import asyncio
import logging

from pywizlight import discovery, wizlight
from pywizlight.exceptions import WizLightTimeOutError, WizLightConnectionError

from app.models import LightFeatures, LightResponse, LightState, RGB

logger = logging.getLogger(__name__)


class BulbCache:
    def __init__(self) -> None:
        self._bulbs: dict[str, wizlight] = {}  # MAC -> wizlight
        self._metadata: dict[str, LightResponse] = {}  # MAC -> cached metadata
        self._lock = asyncio.Lock()
        self._initialized = False

    async def ensure_initialized(self) -> None:
        """Discover bulbs on first access."""
        if not self._initialized:
            await self.refresh()

    async def refresh(self) -> int:
        """Run discovery and update the cache. Returns number of bulbs found."""
        async with self._lock:
            logger.info("Running UDP discovery...")
            bulbs = await discovery.discover_lights(
                broadcast_space="255.255.255.255"
            )

            for bulb in bulbs:
                try:
                    meta = await _build_metadata(bulb)
                except Exception:
                    logger.warning("Failed to get metadata for %s", bulb.ip)
                    continue

                mac = meta.mac
                if not mac:
                    continue

                if mac in self._bulbs:
                    # Update IP if it changed (DHCP)
                    old = self._bulbs[mac]
                    if old.ip != bulb.ip:
                        logger.info("Bulb %s IP changed: %s -> %s", mac, old.ip, bulb.ip)
                    self._bulbs[mac] = bulb
                else:
                    self._bulbs[mac] = bulb

                self._metadata[mac] = meta

            self._initialized = True
            logger.info("Discovery complete: %d bulbs cached", len(self._bulbs))
            return len(self._bulbs)

    def get_bulb(self, mac: str) -> wizlight | None:
        """Get a cached wizlight instance by MAC."""
        return self._bulbs.get(mac.lower()) or self._bulbs.get(mac)

    def get_metadata(self, mac: str) -> LightResponse | None:
        """Get cached metadata by MAC."""
        return self._metadata.get(mac.lower()) or self._metadata.get(mac)

    def all_bulbs(self) -> list[tuple[wizlight, LightResponse]]:
        """All cached (bulb, metadata) pairs."""
        return [
            (self._bulbs[mac], self._metadata[mac])
            for mac in self._bulbs
            if mac in self._metadata
        ]

    def bulbs_in_room(self, room_id: int) -> list[tuple[wizlight, LightResponse]]:
        """Cached (bulb, metadata) pairs for a given room."""
        return [
            (bulb, meta)
            for bulb, meta in self.all_bulbs()
            if meta.room_id == room_id
        ]

    def room_ids(self) -> set[int]:
        """All known room IDs."""
        return {meta.room_id for meta in self._metadata.values() if meta.room_id is not None}


async def get_live_state(bulb: wizlight) -> LightState | None:
    """Fetch current state from a bulb (fast UDP round-trip, no discovery)."""
    try:
        state = await bulb.updateState()
    except (WizLightTimeOutError, WizLightConnectionError):
        return None
    if not state:
        return None

    r, g, b = state.get_rgb()
    return LightState(
        on=state.get_state(),
        brightness=state.get_brightness(),
        color_temp=state.get_colortemp(),
        rgb=RGB(r=r, g=g, b=b) if r is not None else None,
        scene=state.get_scene(),
        speed=state.get_speed(),
    )


async def _build_metadata(bulb: wizlight) -> LightResponse:
    """Build metadata from a freshly discovered bulb."""
    state = await bulb.updateState()
    config_resp = await bulb.getBulbConfig()
    config = config_resp.get("result", {}) if config_resp else {}
    bulbtype = await bulb.get_bulbtype()

    features = None
    if bulbtype and bulbtype.features:
        features = LightFeatures(
            color=bulbtype.features.color,
            color_temp=bulbtype.features.color_tmp,
            effect=bulbtype.features.effect,
            brightness=bulbtype.features.brightness,
        )

    light_state = None
    if state:
        r, g, b = state.get_rgb()
        light_state = LightState(
            on=state.get_state(),
            brightness=state.get_brightness(),
            color_temp=state.get_colortemp(),
            rgb=RGB(r=r, g=g, b=b) if r is not None else None,
            scene=state.get_scene(),
            speed=state.get_speed(),
        )

    return LightResponse(
        ip=bulb.ip,
        mac=bulb.mac or config.get("mac"),
        room_id=config.get("roomId"),
        home_id=config.get("homeId"),
        module_name=config.get("moduleName"),
        firmware=config.get("fwVersion"),
        bulb_type=bulbtype.bulb_type.value if bulbtype else None,
        features=features,
        state=light_state,
    )


# Singleton instance
cache = BulbCache()
