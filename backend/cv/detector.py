from pathlib import Path
import cv2
from cv.base import timed, cached
from config import MODELS_DIR

OUTPUT_DIR = MODELS_DIR.parent / "uploads" / "_cv_out"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def _load_ultralytics(weight_name):
    from ultralytics import YOLO
    return cached(f"det:{weight_name}", lambda: YOLO(str(MODELS_DIR / weight_name)))

def _load_ssd():
    import torch
    from torchvision.models.detection import (
        ssd300_vgg16, SSD300_VGG16_Weights,
    )
    def build():
        w = SSD300_VGG16_Weights.DEFAULT
        m = ssd300_vgg16(weights=w).eval()
        return m, w
    return cached("det:ssd", build)

def _draw(image_path, dets, model_key):
    img = cv2.imread(image_path)
    for d in dets:
        x1, y1, x2, y2 = [int(v) for v in d["box"]]
        cv2.rectangle(img, (x1, y1), (x2, y2), (140, 200, 180), 2)
        cv2.putText(img, f'{d["label"]} {d["confidence"]:.2f}',
                    (x1, max(y1 - 6, 12)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (140, 200, 180), 1, cv2.LINE_AA)
    out = OUTPUT_DIR / f"{Path(image_path).stem}_{model_key}_det.jpg"
    cv2.imwrite(str(out), img)
    return out

def detect(image_path: str, model_key: str, conf: float = 0.35):
    if model_key in ("yolov8n", "rtdetr"):
        weight = "yolov8n.pt" if model_key == "yolov8n" else "rtdetr-l.pt"
        model = _load_ultralytics(weight)
        with timed() as t:
            res = model(image_path, conf=conf, verbose=False)[0]
        dets = []
        for b in res.boxes:
            cls_id = int(b.cls[0])
            names = res.names
            try:
                label = names[cls_id]
            except (KeyError, IndexError):
                label = f"cls_{cls_id}"
            dets.append({
                "label": label,
                "confidence": round(float(b.conf[0]), 4),
                "box": [float(v) for v in b.xyxy[0].tolist()],
            })

    elif model_key == "ssd":
        import torch
        from PIL import Image
        model, weights = _load_ssd()
        tf = weights.transforms()
        cats = weights.meta["categories"]
        img = Image.open(image_path).convert("RGB")
        batch = [tf(img)]
        with timed() as t:
            with torch.no_grad():
                out = model(batch)[0]
        dets = []
        for box, score, lbl in zip(out["boxes"], out["scores"], out["labels"]):
            if float(score) < conf:
                continue
            li = int(lbl)
            label = cats[li] if 0 <= li < len(cats) else f"cls_{li}"
            dets.append({
                "label": label,
                "confidence": round(float(score), 4),
                "box": [float(v) for v in box.tolist()],
            })
    else:
        raise ValueError(f"Unknown detection model: {model_key}")

    out_path = _draw(image_path, dets, model_key)
    return {
        "inference_ms": round(t["ms"], 2),
        "result": {"detections": dets, "count": len(dets)},
        "output_path": str(out_path),
    }
