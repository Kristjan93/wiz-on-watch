from pydantic import BaseModel, Field


class RGB(BaseModel):
    r: int = Field(..., ge=0, le=255, description="Red channel", examples=[255])
    g: int = Field(..., ge=0, le=255, description="Green channel", examples=[0])
    b: int = Field(..., ge=0, le=255, description="Blue channel", examples=[100])


class LightStateRequest(BaseModel):
    """Control a light. All fields are optional — only send what you want to change."""

    on: bool | None = Field(None, description="Turn light on or off", examples=[True])
    brightness: int | None = Field(
        None,
        ge=0,
        le=255,
        description="Brightness level (0-255)",
        examples=[180],
    )
    rgb: RGB | None = Field(
        None, description="RGB color. Only works on RGB-capable bulbs."
    )
    color_temp: int | None = Field(
        None,
        ge=1000,
        le=10000,
        description="Color temperature in Kelvin (1000=warm, 10000=cool)",
        examples=[4200],
    )
    scene: str | None = Field(
        None,
        description="Scene name (e.g. 'Ocean', 'Party', 'Fireplace'). Use GET /scenes for available options.",
        examples=["Ocean"],
    )
    speed: int | None = Field(
        None,
        ge=10,
        le=200,
        description="Color changing speed for animated scenes (10-200)",
        examples=[100],
    )


class LightFeatures(BaseModel):
    color: bool = Field(..., description="Supports RGB color")
    color_temp: bool = Field(..., description="Supports color temperature adjustment")
    effect: bool = Field(..., description="Supports scenes/effects")
    brightness: bool = Field(..., description="Supports dimming")


class LightState(BaseModel):
    on: bool | None = Field(None, description="Whether the light is on")
    brightness: int | None = Field(None, description="Current brightness (0-255)")
    color_temp: int | None = Field(None, description="Current color temperature in Kelvin")
    rgb: RGB | None = Field(None, description="Current RGB color")
    scene: str | None = Field(None, description="Active scene name")
    speed: int | None = Field(None, description="Active effect speed")


class LightResponse(BaseModel):
    """Full details for a single WiZ light."""

    ip: str = Field(..., description="IP address on local network", examples=["192.168.1.12"])
    mac: str | None = Field(None, description="MAC address (unique identifier)", examples=["a8bb505e7c6c"])
    room_id: int | None = Field(None, description="Numeric room ID from WiZ app")
    home_id: int | None = Field(None, description="Numeric home ID from WiZ app")
    module_name: str | None = Field(None, description="Hardware module name", examples=["ESP14_SHRGB1C_01"])
    firmware: str | None = Field(None, description="Firmware version", examples=["1.36.0"])
    bulb_type: str | None = Field(None, description="Bulb category", examples=["RGB Tunable"])
    features: LightFeatures | None = Field(None, description="What this bulb supports")
    state: LightState | None = Field(None, description="Current light state")


class LightsListResponse(BaseModel):
    """List of all discovered lights on the network."""

    count: int = Field(..., description="Number of lights found")
    lights: list[LightResponse] = Field(..., description="List of discovered lights")


class RoomResponse(BaseModel):
    """A room grouped by room_id, containing its lights."""

    room_id: int = Field(..., description="Numeric room ID from WiZ app")
    light_count: int = Field(..., description="Number of lights in this room")
    lights: list[LightResponse] = Field(..., description="Lights in this room")


class RoomsListResponse(BaseModel):
    """All rooms discovered on the network."""

    count: int = Field(..., description="Number of rooms found")
    rooms: list[RoomResponse] = Field(..., description="List of rooms with their lights")


class SceneInfo(BaseModel):
    id: int = Field(..., description="Scene ID used in the protocol")
    name: str = Field(..., description="Human-readable scene name", examples=["Ocean"])


class BulbTypeScenesResponse(BaseModel):
    bulb_type: str = Field(..., description="Bulb type this scene list applies to")
    scenes: list[SceneInfo] = Field(..., description="Available scenes for this bulb type")


class ScenesListResponse(BaseModel):
    """Available scenes grouped by bulb type."""

    bulb_types: list[BulbTypeScenesResponse] = Field(
        ..., description="Scene lists per bulb type"
    )


class SuccessResponse(BaseModel):
    """Result of a control action."""

    success: bool = Field(..., description="Whether the action succeeded")
    message: str = Field(..., description="Status message", examples=["Light updated"])
    errors: list[str] = Field(
        default_factory=list,
        description="Any errors encountered (for bulk operations, some lights may fail)",
    )
