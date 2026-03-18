import asyncio

from fastapi import APIRouter, HTTPException

from app.bulb_cache import cache, get_live_state
from app.models import (
    LightStateRequest,
    RoomResponse,
    RoomsListResponse,
    SuccessResponse,
)
from app.routes.lights import _apply_state

router = APIRouter(prefix="/rooms", tags=["Rooms"])


@router.get(
    "",
    response_model=RoomsListResponse,
    summary="List all rooms",
    description="Return all cached rooms with live light state.",
)
async def get_rooms():
    await cache.ensure_initialized()

    rooms: list[RoomResponse] = []
    for room_id in sorted(cache.room_ids()):
        pairs = cache.bulbs_in_room(room_id)
        lights = []
        for bulb, meta in pairs:
            state = await get_live_state(bulb)
            lights.append(meta.model_copy(update={"state": state}))
        rooms.append(RoomResponse(room_id=room_id, light_count=len(lights), lights=lights))

    return RoomsListResponse(count=len(rooms), rooms=rooms)


@router.get(
    "/{room_id}",
    response_model=RoomResponse,
    summary="Get a single room",
    description="Get all lights in a specific room by its room_id.",
)
async def get_room(room_id: int):
    await cache.ensure_initialized()
    pairs = cache.bulbs_in_room(room_id)
    if not pairs:
        raise HTTPException(status_code=404, detail=f"Room {room_id} not found")

    lights = []
    for bulb, meta in pairs:
        state = await get_live_state(bulb)
        lights.append(meta.model_copy(update={"state": state}))

    return RoomResponse(room_id=room_id, light_count=len(lights), lights=lights)


@router.put(
    "/{room_id}/state",
    response_model=SuccessResponse,
    summary="Control all lights in a room",
    description="Set the state of every light in a room. All fields are optional — only send what you want to change.",
)
async def set_room_state(room_id: int, body: LightStateRequest):
    await cache.ensure_initialized()
    pairs = cache.bulbs_in_room(room_id)
    if not pairs:
        raise HTTPException(status_code=404, detail=f"Room {room_id} not found")

    errors: list[str] = []
    tasks = [_apply_state(bulb, body) for bulb, _ in pairs]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    for (bulb, meta), result in zip(pairs, results):
        if isinstance(result, Exception):
            errors.append(f"{meta.mac}: {result}")

    succeeded = len(pairs) - len(errors)
    return SuccessResponse(
        success=len(errors) == 0,
        message=f"{succeeded}/{len(pairs)} lights updated in room {room_id}",
        errors=errors,
    )
