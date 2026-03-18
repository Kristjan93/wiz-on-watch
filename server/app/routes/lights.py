import asyncio

from fastapi import APIRouter, HTTPException
from pywizlight import wizlight, PilotBuilder
from pywizlight.exceptions import WizLightTimeOutError
from pywizlight.scenes import get_id_from_scene_name

from app.bulb_cache import cache, get_live_state
from app.models import (
    LightResponse,
    LightStateRequest,
    LightsListResponse,
    SuccessResponse,
)

router = APIRouter(prefix="/lights", tags=["Lights"])


async def _apply_state(light: wizlight, body: LightStateRequest) -> None:
    """Apply a state change to a single wizlight instance."""
    if body.on is False:
        await light.turn_off()
        return

    kwargs = {}
    if body.on is True:
        kwargs["state"] = True
    if body.brightness is not None:
        kwargs["brightness"] = body.brightness
    if body.rgb is not None:
        kwargs["rgb"] = (body.rgb.r, body.rgb.g, body.rgb.b)
    if body.color_temp is not None:
        kwargs["colortemp"] = body.color_temp
    if body.scene is not None:
        kwargs["scene"] = get_id_from_scene_name(body.scene)
    if body.speed is not None:
        kwargs["speed"] = body.speed

    if kwargs:
        await light.turn_on(PilotBuilder(**kwargs))


@router.get(
    "",
    response_model=LightsListResponse,
    summary="List all lights",
    description="Return all cached lights with live state.",
)
async def get_lights():
    await cache.ensure_initialized()
    pairs = cache.all_bulbs()

    lights: list[LightResponse] = []
    for bulb, meta in pairs:
        state = await get_live_state(bulb)
        lights.append(meta.model_copy(update={"state": state}))

    return LightsListResponse(count=len(lights), lights=lights)


@router.get(
    "/{mac}",
    response_model=LightResponse,
    summary="Get a single light",
    description="Get details and current state for a specific light by its MAC address.",
)
async def get_light(mac: str):
    await cache.ensure_initialized()
    bulb = cache.get_bulb(mac)
    meta = cache.get_metadata(mac)
    if not bulb or not meta:
        raise HTTPException(status_code=404, detail=f"Light with MAC {mac} not found")

    state = await get_live_state(bulb)
    return meta.model_copy(update={"state": state})


@router.put(
    "/{mac}/state",
    response_model=SuccessResponse,
    summary="Control a single light",
    description="Set the state of a specific light by MAC address. All fields are optional — only send what you want to change.",
)
async def set_light_state(mac: str, body: LightStateRequest):
    await cache.ensure_initialized()
    bulb = cache.get_bulb(mac)
    if not bulb:
        raise HTTPException(status_code=404, detail=f"Light with MAC {mac} not found")

    try:
        await _apply_state(bulb, body)
        return SuccessResponse(success=True, message="Light updated")
    except WizLightTimeOutError:
        # IP may have changed — re-discover and retry once
        await cache.refresh()
        bulb = cache.get_bulb(mac)
        if not bulb:
            raise HTTPException(status_code=404, detail=f"Light with MAC {mac} not found after re-discovery")
        try:
            await _apply_state(bulb, body)
            return SuccessResponse(success=True, message="Light updated (after re-discovery)")
        except Exception as e:
            raise HTTPException(status_code=502, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put(
    "/state",
    response_model=SuccessResponse,
    summary="Control all lights",
    description="Set the state of every light on the network. All fields are optional — only send what you want to change.",
)
async def set_all_lights_state(body: LightStateRequest):
    await cache.ensure_initialized()
    pairs = cache.all_bulbs()
    if not pairs:
        raise HTTPException(status_code=404, detail="No lights found on the network")

    errors: list[str] = []
    tasks = [_apply_state(bulb, body) for bulb, _ in pairs]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    for (bulb, meta), result in zip(pairs, results):
        if isinstance(result, Exception):
            errors.append(f"{meta.mac}: {result}")

    succeeded = len(pairs) - len(errors)
    return SuccessResponse(
        success=len(errors) == 0,
        message=f"{succeeded}/{len(pairs)} lights updated",
        errors=errors,
    )
