import json
from pathlib import Path
from functools import lru_cache

from cv.base import timed, cached

TRAINED_DIR = Path(__file__).resolve().parent.parent / "trained_det"

RUNNABLE = {"yolov8n", "rtdetr", "ssd"}

@lru_cache(maxsize=1)
def load_results():
    p = TRAINED_DIR / "results.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))

@lru_cache(maxsize=1)
def get_classes():
    return load_results().get("classes", [])

def available_models():
    res = load_results().get("results", {})
    return [k for k in res if (TRAINED_DIR / f"{k}.pt").exists()]

def best_model():
    res = load_results().get("results", {})
    if not res:
        return None
    runnable = [k for k in available_models() if k in RUNNABLE]
    if not runnable:
        return None
    return max(runnable, key=lambda k: res[k].get("map", 0))

def _build(model_key):
    from ultralytics import YOLO, RTDETR
    path = str(TRAINED_DIR / f"{model_key}.pt")
    if model_key == "rtdetr":
        return RTDETR(path)
    return YOLO(path)

def _build_ssd():
    import torch
    from torchvision.models.detection import ssd300_vgg16
    from torchvision.models.detection.ssd import SSDClassificationHead
    from torchvision.models.detection import _utils as det_utils

    classes = get_classes()
    num = len(classes) + 1
    model = ssd300_vgg16(weights=None, weights_backbone=None)
    in_ch = det_utils.retrieve_out_channels(model.backbone, (300, 300))
    num_anchors = model.anchor_generator.num_anchors_per_location()
    model.head.classification_head = SSDClassificationHead(in_ch, num_anchors, num)
    state = torch.load(TRAINED_DIR / "ssd.pt", map_location="cpu")
    model.load_state_dict(state)
    model.eval()
    return model

def _detect_ssd(image_path: str, conf: float):
    import torch
    import torchvision.transforms.functional as TF
    from PIL import Image

    model = cached("det:ssd", _build_ssd)
    classes = get_classes()
    img = Image.open(image_path).convert("RGB")
    x = TF.to_tensor(img)

    with timed() as t:
        with torch.no_grad():
            out = model([x])[0]

    detections, counts = [], {}
    for box, score, lab in zip(out["boxes"], out["scores"], out["labels"]):
        s = float(score)
        if s < conf:
            continue
        i = int(lab) - 1
        label = classes[i] if 0 <= i < len(classes) else str(i)
        detections.append({
            "label": label,
            "confidence": round(s, 4),
            "box": [round(float(v), 1) for v in box.tolist()],
        })
        counts[label] = counts.get(label, 0) + 1

    return {
        "model": "ssd",
        "inference_ms": round(t["ms"], 2),
        "result": {"detections": detections, "counts": counts, "total": len(detections)},
    }

def detect_trained(image_path: str, model_key: str | None = None, conf: float = 0.35):
    model_key = model_key or best_model()
    if not model_key:
        raise FileNotFoundError("No trained detectors available. Add weights to backend/trained_det/")
    if model_key not in RUNNABLE:
        raise ValueError(f"{model_key} inference is not supported here; use one of {sorted(RUNNABLE)}")
    if not (TRAINED_DIR / f"{model_key}.pt").exists():
        raise FileNotFoundError(f"{model_key}.pt not found in trained_det/")

    if model_key == "ssd":
        return _detect_ssd(image_path, conf)

    model = cached(f"det:{model_key}", lambda: _build(model_key))
    classes = get_classes()

    with timed() as t:
        out = model.predict(image_path, conf=conf, verbose=False)[0]

    detections = []
    counts = {}
    for b in out.boxes:
        cls_i = int(b.cls[0])
        label = classes[cls_i] if cls_i < len(classes) else str(cls_i)
        xyxy = [round(float(v), 1) for v in b.xyxy[0].tolist()]
        detections.append({
            "label": label,
            "confidence": round(float(b.conf[0]), 4),
            "box": xyxy,
        })
        counts[label] = counts.get(label, 0) + 1

    return {
        "model": model_key,
        "inference_ms": round(t["ms"], 2),
        "result": {
            "detections": detections,
            "counts": counts,
            "total": len(detections),
        },
    }
