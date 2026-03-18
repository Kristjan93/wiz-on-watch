from fastapi import FastAPI
from scalar_fastapi import get_scalar_api_reference

from app.bulb_cache import cache
from app.routes import lights, rooms, scenes

app = FastAPI(
    title="WiZ Lights API",
    description="Local API for discovering and controlling WiZ smart lights over UDP.",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
)

app.include_router(lights.router)
app.include_router(rooms.router)
app.include_router(scenes.router)


@app.post(
    "/refresh",
    summary="Re-discover lights",
    description="Force a fresh UDP discovery scan and update the bulb cache. Use this after adding new lights or if a bulb changed IP.",
)
async def refresh():
    count = await cache.refresh()
    return {"message": f"Discovery complete: {count} bulbs found"}


@app.get("/", include_in_schema=False)
async def scalar_docs():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title="WiZ Lights API",
    )
