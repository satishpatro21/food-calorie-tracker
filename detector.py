"""
detector.py
Thin wrapper around Ultralytics YOLO.

Model selection order:
  1. weights/best.pt      <- your custom-trained model, if you have one
  2. yolo26n.pt           <- pretrained, auto-downloads on first run

The pretrained model already knows these food classes (COCO):
  banana, apple, orange, sandwich, pizza, donut, cake, hot dog, broccoli, carrot
so the app works before you train anything. Train a custom model to add
rice, roti, dal, dosa, biryani, etc.
"""

import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_CUSTOM = os.path.join(_HERE, "weights", "best.pt")
_PRETRAINED = "yolo26n.pt"   # swap to yolo11n.pt if you prefer

_model = None
_model_name = None


def _load():
    global _model, _model_name
    if _model is not None:
        return _model
    from ultralytics import YOLO  # imported lazily so the rest of the app
                                  # can run/tests pass without torch installed
    if os.path.exists(_CUSTOM):
        _model, _model_name = YOLO(_CUSTOM), "custom (best.pt)"
    else:
        _model, _model_name = YOLO(_PRETRAINED), f"pretrained ({_PRETRAINED})"
    return _model


def model_info():
    _load()
    return _model_name


def detect(image_path, conf=0.35):
    """
    Run detection on an image file.
    Returns (detections, image_area) where detections is a list of
    {"label", "confidence", "box_area"}.
    """
    model = _load()
    results = model(image_path, conf=conf, verbose=False)
    r = results[0]

    h, w = r.orig_shape  # (height, width)
    image_area = float(h * w)

    detections = []
    for box in r.boxes:
        cls_id = int(box.cls)
        label = model.names[cls_id]
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        area = abs((x2 - x1) * (y2 - y1))
        detections.append({
            "label": label,
            "confidence": round(float(box.conf), 3),
            "box_area": area,
        })
    return detections, image_area


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "https://ultralytics.com/images/bus.jpg"
    print("model:", model_info())
    dets, area = detect(path)
    print("image area:", area)
    for d in dets:
        print(d)
