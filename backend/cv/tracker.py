from pathlib import Path
from collections import defaultdict
import cv2
from cv.base import timed, cached
from config import MODELS_DIR

OUTPUT_DIR = MODELS_DIR.parent / "uploads" / "_cv_out"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

_TRACKER_CFG = {
    "bytetrack": "bytetrack.yaml",
    "deepsort": "botsort.yaml",
}

def _load_yolo():
    from ultralytics import YOLO
    return cached("track:yolov8n", lambda: YOLO(str(MODELS_DIR / "yolov8n.pt")))

def track(video_path: str, model_key: str, conf: float = 0.35):
    if model_key not in _TRACKER_CFG:
        raise ValueError(f"Unknown tracking model: {model_key}")

    model = _load_yolo()
    cfg = _TRACKER_CFG[model_key]

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    out_path = OUTPUT_DIR / f"{Path(video_path).stem}_{model_key}_track.mp4"
    writer = cv2.VideoWriter(
        str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h)
    )

    unique_ids = set()
    class_ids = defaultdict(set)
    frames = 0

    with timed() as t:
        results = model.track(
            source=video_path, tracker=cfg, conf=conf,
            stream=True, verbose=False, persist=True,
        )
        for r in results:
            frames += 1
            frame = r.plot()
            writer.write(frame)
            if r.boxes is not None and r.boxes.id is not None:
                for tid, cls in zip(
                    r.boxes.id.tolist(), r.boxes.cls.tolist()
                ):
                    unique_ids.add(int(tid))
                    class_ids[r.names[int(cls)]].add(int(tid))

    writer.release()
    elapsed_s = t["ms"] / 1000.0
    per_class = {k: len(v) for k, v in class_ids.items()}

    return {
        "inference_ms": round(t["ms"], 2),
        "fps": round(frames / elapsed_s, 2) if elapsed_s > 0 else None,
        "result": {
            "frames": frames,
            "unique_objects": len(unique_ids),
            "per_class": per_class,
        },
        "output_path": str(out_path),
    }
