from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_db
from db.models import File, Tag
from db.schemas import CVRequest, CVResponse, ModelMetric
from config import AVAILABLE_MODELS
from cv import classifier, detector, segmentor, tracker

router = APIRouter(prefix="/api/cv", tags=["cv"])

@router.get("/models")
async def get_models():
    return AVAILABLE_MODELS

def _output_url(path: str | None) -> str | None:
    if not path:
        return None
    return f"/api/cv/output/{Path(path).name}"

@router.post("/run", response_model=CVResponse)
async def run_cv(req: CVRequest, db: AsyncSession = Depends(get_db)):
    f = await db.get(File, req.file_id)
    if not f:
        raise HTTPException(404, "File not found")
    if req.task not in AVAILABLE_MODELS:
        raise HTTPException(400, f"Unknown task: {req.task}")

    metrics: list[ModelMetric] = []
    output_url = None
    collected_tags: dict[str, float] = {}

    for model_key in req.models:
        if model_key not in AVAILABLE_MODELS[req.task]:
            raise HTTPException(400, f"{model_key} not valid for {req.task}")

        if req.task == "classification":
            r = classifier.classify(f.path, model_key)
            for p in r["result"]["predictions"][:3]:
                collected_tags[p["label"]] = max(
                    collected_tags.get(p["label"], 0), p["confidence"]
                )
        elif req.task == "detection":
            r = detector.detect(f.path, model_key)
            output_url = _output_url(r.get("output_path")) or output_url
            for d in r["result"]["detections"]:
                collected_tags[d["label"]] = max(
                    collected_tags.get(d["label"], 0), d["confidence"]
                )
        elif req.task == "segmentation":
            r = segmentor.segment(f.path, model_key)
            output_url = _output_url(r.get("output_path")) or output_url
        elif req.task == "tracking":
            if f.type != "video":
                raise HTTPException(400, "Tracking requires a video file")
            r = tracker.track(f.path, model_key)
            output_url = _output_url(r.get("output_path")) or output_url
            for label in r["result"]["per_class"]:
                collected_tags[label] = 1.0

        metrics.append(ModelMetric(
            model=model_key,
            inference_ms=r["inference_ms"],
            fps=r.get("fps"),
            result=r["result"],
        ))

    if req.save_tags and collected_tags:
        for label, conf in collected_tags.items():
            db.add(Tag(file_id=f.id, label=label,
                       confidence=round(conf, 4), source="cv"))
        await db.commit()

    return CVResponse(
        task=req.task,
        file_id=req.file_id,
        output_url=output_url,
        metrics=metrics,
    )

from fastapi.responses import FileResponse
from config import UPLOAD_DIR

@router.get("/output/{name}")
async def get_output(name: str):
    path = UPLOAD_DIR / "_cv_out" / name
    if not path.exists():
        raise HTTPException(404, "Output not found")
    return FileResponse(str(path))
