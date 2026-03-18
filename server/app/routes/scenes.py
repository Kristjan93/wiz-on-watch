from fastapi import APIRouter
from pywizlight.bulblibrary import BulbClass
from pywizlight.scenes import SCENES, SCENES_BY_CLASS

from app.models import BulbTypeScenesResponse, SceneInfo, ScenesListResponse

router = APIRouter(prefix="/scenes", tags=["Scenes"])

BULB_TYPE_LABELS = {
    BulbClass.RGB: "RGB Tunable",
    BulbClass.TW: "Tunable White",
    BulbClass.DW: "Dimmable White",
}

SCENE_NAME_TO_ID = {name: id for id, name in SCENES.items()}


@router.get(
    "",
    response_model=ScenesListResponse,
    summary="List available scenes",
    description="Returns all available scenes grouped by bulb type. Not all scenes work on all bulb types — check which scenes your bulb supports before using them in PUT endpoints.",
)
async def get_scenes():
    bulb_types = []
    for bulb_class, label in BULB_TYPE_LABELS.items():
        scene_names = SCENES_BY_CLASS.get(bulb_class, [])
        scenes = [
            SceneInfo(id=SCENE_NAME_TO_ID[name], name=name)
            for name in sorted(scene_names)
        ]
        bulb_types.append(BulbTypeScenesResponse(bulb_type=label, scenes=scenes))

    return ScenesListResponse(bulb_types=bulb_types)
