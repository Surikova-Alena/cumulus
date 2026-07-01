from pathlib import Path
import numpy as np
import cv2
from cv.base import timed, cached
from config import MODELS_DIR

OUTPUT_DIR = MODELS_DIR.parent / "uploads" / "_cv_out"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def _load_yolo_seg():
    from ultralytics import YOLO
    return cached("seg:yolov8n-seg", lambda: YOLO(str(MODELS_DIR / "yolov8n-seg.pt")))

def _load_sam():
    from ultralytics import SAM
    return cached("seg:sam", lambda: SAM(str(MODELS_DIR / "mobile_sam.pt")))

def _cutout(image_path, mask, model_key):
    img = cv2.imread(image_path)
    h, w = img.shape[:2]
    mask = cv2.resize(mask.astype(np.uint8), (w, h))
    rgba = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = (mask * 255).astype(np.uint8)
    out = OUTPUT_DIR / f"{Path(image_path).stem}_{model_key}_cutout.png"
    cv2.imwrite(str(out), rgba)
    return out

def _overlay(image_path, masks, model_key):
    img = cv2.imread(image_path)
    h, w = img.shape[:2]
    color = np.array([140, 200, 180], dtype=np.uint8)
    blended = img.copy()
    for m in masks:
        m = cv2.resize(m.astype(np.uint8), (w, h))
        idx = m.astype(bool)
        blended[idx] = (0.5 * blended[idx] + 0.5 * color).astype(np.uint8)
    out = OUTPUT_DIR / f"{Path(image_path).stem}_{model_key}_seg.jpg"
    cv2.imwrite(str(out), blended)
    return out

def segment(image_path: str, model_key: str):
    if model_key == "yolov8n-seg":
        model = _load_yolo_seg()
        with timed() as t:
            res = model(image_path, verbose=False)[0]
        masks = []
        if res.masks is not None:
            masks = [m for m in res.masks.data.cpu().numpy()]
        count = len(masks)

    elif model_key == "sam":
        model = _load_sam()
        with timed() as t:
            res = model(image_path, verbose=False)[0]
        masks = []
        if res.masks is not None:
            masks = [m for m in res.masks.data.cpu().numpy()]
        count = len(masks)
    else:
        raise ValueError(f"Unknown segmentation model: {model_key}")

    overlay = _overlay(image_path, masks, model_key) if masks else None
    cutout = _cutout(image_path, masks[0], model_key) if masks else None

    return {
        "inference_ms": round(t["ms"], 2),
        "result": {"instances": count},
        "output_path": str(overlay) if overlay else None,
        "cutout_path": str(cutout) if cutout else None,
    }
