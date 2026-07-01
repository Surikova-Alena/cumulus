from cv import detector, classifier, scene

CATEGORY_PEOPLE = "Люди"
CATEGORY_NATURE = "Природа"
CATEGORY_OTHER = "Другое"
CATEGORY_VIDEO = "Видео"

PERSON_CONF = 0.45

NATURE_KEYWORDS = (
    "alp", "valley", "volcano", "cliff", "promontory", "lakeside", "seashore",
    "sandbar", "geyser", "coral", "reef", "mountain", "ridge", "glacier",
    "daisy", "tree", "rapeseed", "hay", "flower", "forest", "field", "shore",
)

def fallback_categories():
    return [CATEGORY_PEOPLE, CATEGORY_NATURE, CATEGORY_OTHER, CATEGORY_VIDEO]

def all_categories():
    classes = scene.get_classes() if scene.available_models() else []
    if classes:
        return list(classes) + [CATEGORY_VIDEO]
    return fallback_categories()

def _hybrid_image(image_path: str) -> dict:
    det = detector.detect(image_path, "yolov8n", conf=PERSON_CONF)
    persons = [d for d in det["result"]["detections"] if d["label"] == "person"]
    if persons:
        best = max(persons, key=lambda d: d["confidence"])
        return {"category": CATEGORY_PEOPLE, "reason": "detection",
                "detail": f"person {best['confidence']:.2f}"}
    cls = classifier.classify(image_path, "mobilenet_v3", topk=1)
    top = cls["result"]["predictions"][0]
    is_nature = any(k in top["label"].lower() for k in NATURE_KEYWORDS)
    return {"category": CATEGORY_NATURE if is_nature else CATEGORY_OTHER,
            "reason": "classification", "detail": f"{top['label']} {top['confidence']:.2f}"}

def categorize_image(image_path: str) -> dict:
    best = scene.best_model()
    if best:
        r = scene.classify_scene(image_path, best, topk=1)
        top = r["result"]["predictions"][0]
        return {"category": top["label"], "reason": f"scene:{best}",
                "detail": f"{top['label']} {top['confidence']:.2f}"}
    return _hybrid_image(image_path)

def categorize_video(_video_path: str) -> dict:
    return {"category": CATEGORY_VIDEO, "reason": "type", "detail": "video file"}
