import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
MODELS_DIR = BASE_DIR / "models"

UPLOAD_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://cumulus:cumulus@localhost:5432/cumulus",
)

AVAILABLE_MODELS = {
    "classification": ["mobilenet_v3", "efficientnet_b0", "resnet50"],
    "detection": ["yolov8n", "rtdetr", "ssd"],
    "segmentation": ["yolov8n-seg", "sam"],
    "tracking": ["bytetrack", "deepsort"],
}

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
