"""Shared discovery and light detail helpers."""

import asyncio

from pywizlight import discovery, wizlight

from app.models import LightResponse, LightState, LightFeatures, RGB


async def discover_all() -> list[tuple[wizlight, LightResponse]]:
    """Discover all lights and return (wizlight_instance, response_model) pairs."""
    bulbs = await discovery.discover_lights(broadcast_space="255.255.255.255")
    tasks = [_build_light_response(b) for b in bulbs]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    pairs = []
    for bulb, result in zip(bulbs, results):
        if not isinstance(result, Exception):
            pairs.append((bulb, result))
    return pairs


async def _build_light_response(light: wizlight) -> LightResponse:
    state = await light.updateState()
    config_resp = await light.getBulbConfig()
    config = config_resp.get("result", {}) if config_resp else {}
    bulbtype = await light.get_bulbtype()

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
        ip=light.ip,
        mac=light.mac or config.get("mac"),
        room_id=config.get("roomId"),
        home_id=config.get("homeId"),
        module_name=config.get("moduleName"),
        firmware=config.get("fwVersion"),
        bulb_type=bulbtype.bulb_type.value if bulbtype else None,
        features=features,
        state=light_state,
    )
