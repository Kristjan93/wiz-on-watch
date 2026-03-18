import asyncio

from fastapi import APIRouter
from pywizlight import discovery, wizlight

router = APIRouter(prefix="/lights", tags=["lights"])


async def get_light_details(light: wizlight) -> dict:
    state = await light.updateState()
    config_resp = await light.getBulbConfig()
    config = config_resp.get("result", {}) if config_resp else {}

    bulbtype = await light.get_bulbtype()

    result = {
        "ip": light.ip,
        "mac": light.mac or config.get("mac"),
        "room_id": config.get("roomId"),
        "home_id": config.get("homeId"),
        "module_name": config.get("moduleName"),
        "firmware": config.get("fwVersion"),
        "bulb_type": bulbtype.bulb_type.value if bulbtype else None,
        "features": {
            "color": bulbtype.features.color,
            "color_temp": bulbtype.features.color_tmp,
            "effect": bulbtype.features.effect,
            "brightness": bulbtype.features.brightness,
        }
        if bulbtype and bulbtype.features
        else None,
    }

    if state:
        r, g, b = state.get_rgb()
        result["state"] = {
            "on": state.get_state(),
            "brightness": state.get_brightness(),
            "color_temp": state.get_colortemp(),
            "rgb": {"r": r, "g": g, "b": b} if r is not None else None,
            "scene": state.get_scene(),
            "speed": state.get_speed(),
        }

    return result


@router.get("")
async def get_lights():
    bulbs = await discovery.discover_lights(broadcast_space="255.255.255.255")

    tasks = [get_light_details(light) for light in bulbs]
    lights = await asyncio.gather(*tasks, return_exceptions=True)

    results = [light for light in lights if not isinstance(light, Exception)]

    return {"count": len(results), "lights": results}
