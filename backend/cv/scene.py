import json
from pathlib import Path
from functools import lru_cache

import torch
from PIL import Image
from torchvision import transforms

from cv.base import timed, cached

TRAINED_DIR = Path(__file__).resolve().parent.parent / "trained"

TIMM_NAMES = {
    "resnet50":        "resnet50",
    "efficientnet_b0": "efficientnet_b0",
    "mobilenetv3":     "mobilenetv3_large_100",
    "vit_tiny":        "vit_tiny_patch16_224",
    "convnext_tiny":   "convnext_tiny",
}

IMG = 224
_MEAN, _STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]

_TF = transforms.Compose([
    transforms.Resize((IMG, IMG)),
    transforms.ToTensor(),
    transforms.Normalize(_MEAN, _STD),
])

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
    avail = available_models()
    pool = avail or list(res.keys())
    return max(pool, key=lambda k: res[k].get("f1", 0))

def _build(model_key):
    import timm
    classes = get_classes()
    model = timm.create_model(
        TIMM_NAMES[model_key], pretrained=False, num_classes=len(classes)
    )
    state = torch.load(TRAINED_DIR / f"{model_key}.pt", map_location="cpu")
    model.load_state_dict(state)
    model.eval()
    return model

def classify_scene(image_path: str, model_key: str, topk: int = 3):
    if model_key not in TIMM_NAMES:
        raise ValueError(f"Unknown scene model: {model_key}")
    if not (TRAINED_DIR / f"{model_key}.pt").exists():
        raise FileNotFoundError(f"{model_key}.pt not found in trained/")

    model = cached(f"scene:{model_key}", lambda: _build(model_key))
    classes = get_classes()

    img = Image.open(image_path).convert("RGB")
    batch = _TF(img).unsqueeze(0)

    with timed() as t:
        with torch.no_grad():
            probs = torch.softmax(model(batch), dim=1)[0]

    k = min(topk, len(classes))
    top_p, top_i = torch.topk(probs, k)
    predictions = [
        {"label": classes[int(i)], "confidence": round(float(p), 4)}
        for p, i in zip(top_p, top_i)
    ]
    return {
        "inference_ms": round(t["ms"], 2),
        "result": {"predictions": predictions},
    }
