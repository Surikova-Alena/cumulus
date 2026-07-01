from functools import lru_cache
from PIL import Image
import torch
from torchvision import models
from torchvision.models import (
    MobileNet_V3_Large_Weights,
    EfficientNet_B0_Weights,
    ResNet50_Weights,
)
from cv.base import timed, cached

_BUILDERS = {
    "mobilenet_v3": (
        lambda: models.mobilenet_v3_large(weights=MobileNet_V3_Large_Weights.DEFAULT).eval(),
        MobileNet_V3_Large_Weights.DEFAULT,
    ),
    "efficientnet_b0": (
        lambda: models.efficientnet_b0(weights=EfficientNet_B0_Weights.DEFAULT).eval(),
        EfficientNet_B0_Weights.DEFAULT,
    ),
    "resnet50": (
        lambda: models.resnet50(weights=ResNet50_Weights.DEFAULT).eval(),
        ResNet50_Weights.DEFAULT,
    ),
}

@lru_cache(maxsize=1)
def _categories():
    return ResNet50_Weights.DEFAULT.meta["categories"]

def _load(model_key):
    builder, weights = _BUILDERS[model_key]
    model = cached(f"cls:{model_key}", builder)
    transform = cached(f"cls_tf:{model_key}", lambda: weights.transforms())
    return model, transform

def classify(image_path: str, model_key: str, topk: int = 5):
    if model_key not in _BUILDERS:
        raise ValueError(f"Unknown classification model: {model_key}")

    model, transform = _load(model_key)
    img = Image.open(image_path).convert("RGB")
    batch = transform(img).unsqueeze(0)

    with timed() as t:
        with torch.no_grad():
            logits = model(batch)
            probs = torch.softmax(logits, dim=1)[0]

    cats = _categories()
    top_p, top_i = torch.topk(probs, topk)
    predictions = [
        {"label": cats[idx], "confidence": round(float(p), 4)}
        for p, idx in zip(top_p, top_i)
    ]

    return {
        "inference_ms": round(t["ms"], 2),
        "result": {"predictions": predictions},
    }
