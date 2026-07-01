from pathlib import Path
from config import MODELS_DIR

def main():
    MODELS_DIR.mkdir(exist_ok=True)
    print("Downloading ultralytics weights ->", MODELS_DIR)

    from ultralytics import YOLO, SAM
    for name in ["yolov8n.pt", "yolov8n-seg.pt", "rtdetr-l.pt"]:
        print(f"  {name}")
        YOLO(str(MODELS_DIR / name)) if (MODELS_DIR / name).exists() else YOLO(name)
    print("  mobile_sam.pt")
    SAM("mobile_sam.pt")

    print("Downloading torchvision weights (classification + SSD)")
    from torchvision import models
    from torchvision.models import (
        MobileNet_V3_Large_Weights, EfficientNet_B0_Weights, ResNet50_Weights,
    )
    from torchvision.models.detection import ssd300_vgg16, SSD300_VGG16_Weights
    models.mobilenet_v3_large(weights=MobileNet_V3_Large_Weights.DEFAULT)
    models.efficientnet_b0(weights=EfficientNet_B0_Weights.DEFAULT)
    models.resnet50(weights=ResNet50_Weights.DEFAULT)
    ssd300_vgg16(weights=SSD300_VGG16_Weights.DEFAULT)

    for p in Path(".").glob("*.pt"):
        target = MODELS_DIR / p.name
        if not target.exists():
            p.rename(target)
    print("Done.")

if __name__ == "__main__":
    main()
