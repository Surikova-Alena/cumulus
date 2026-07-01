from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_db
from db.models import File, Tag
from cv import scene, detect_trained

router = APIRouter(prefix="/api/trained", tags=["trained"])

@router.get("/results")
async def results():
    data = scene.load_results()
    return {
        "classes": data.get("classes", []),
        "results": data.get("results", {}),
        "available": scene.available_models(),
        "best": scene.best_model(),
    }

@router.get("/det_results")
async def det_results():
    data = detect_trained.load_results()
    return {
        "classes": data.get("classes", []),
        "results": data.get("results", {}),
        "available": detect_trained.available_models(),
        "best": detect_trained.best_model(),
    }

@router.post("/detect/{file_id}")
async def detect(file_id: int, model: str | None = None,
                 db: AsyncSession = Depends(get_db)):
    f = await db.get(File, file_id)
    if not f:
        raise HTTPException(404, "File not found")
    if f.type != "image":
        raise HTTPException(400, "Detection works on images")
    try:
        r = detect_trained.detect_trained(f.path, model)
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(400, str(e))
    for d in r["result"]["detections"][:20]:
        db.add(Tag(file_id=f.id, label=d["label"],
                   confidence=d["confidence"], source="cv"))
    await db.commit()
    return r

@router.post("/classify/{file_id}")
async def classify(file_id: int, model: str | None = None,
                   db: AsyncSession = Depends(get_db)):
    f = await db.get(File, file_id)
    if not f:
        raise HTTPException(404, "File not found")
    if f.type != "image":
        raise HTTPException(400, "Scene classification works on images")

    model_key = model or scene.best_model()
    if not model_key:
        raise HTTPException(400, "No trained models available. Add weights to backend/trained/")

    r = scene.classify_scene(f.path, model_key)
    top = r["result"]["predictions"][0]
    db.add(Tag(file_id=f.id, label=top["label"],
               confidence=top["confidence"], source="cv"))
    await db.commit()
    return {"model": model_key, **r}
