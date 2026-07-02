"""
nutrition.py
Maps detected food labels to nutrition facts and totals them up.

Two estimation modes:
  - "serving" (default): each detected item = one standard serving. Simple, reliable.
  - "area":  scales calories by bounding-box area vs. a reference. Crude portion proxy.
             Honest about being approximate — see estimate_from_detections().
"""

import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "nutrition_data.json"), "r") as f:
    _RAW = json.load(f)

# strip the _comment key
NUTRITION = {k: v for k, v in _RAW.items() if not k.startswith("_")}

# reference box area (fraction of image) that we treat as "one standard serving"
# in area mode. Tuned loosely; this is an approximation, not physics.
_REF_AREA_FRACTION = 0.10


def lookup(label):
    """Return nutrition dict for a food label, or None if unknown."""
    return NUTRITION.get(label.lower())


def known_foods():
    return sorted(NUTRITION.keys())


def estimate_from_detections(detections, mode="serving", image_area=None):
    """
    detections: list of dicts, each {"label": str, "box_area": float or None}
                box_area is pixel area of the bounding box (optional).
    mode:       "serving" or "area".
    image_area: total pixels in the image (required for area mode).

    Returns a dict with per-item breakdown, totals, and any unmatched labels.
    """
    items = []
    unmatched = []
    totals = {"kcal": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0}

    for det in detections:
        label = det["label"].lower()
        facts = NUTRITION.get(label)
        if facts is None:
            unmatched.append(label)
            continue

        scale = 1.0
        if mode == "area" and image_area and det.get("box_area"):
            frac = det["box_area"] / image_area
            scale = max(0.25, min(3.0, frac / _REF_AREA_FRACTION))  # clamp 0.25x–3x

        item = {
            "label": label,
            "serving": facts["serving"],
            "portion_scale": round(scale, 2),
            "kcal": round(facts["kcal"] * scale, 1),
            "protein": round(facts["protein"] * scale, 1),
            "carbs": round(facts["carbs"] * scale, 1),
            "fat": round(facts["fat"] * scale, 1),
        }
        items.append(item)
        for k in totals:
            totals[k] += item[k]

    totals = {k: round(v, 1) for k, v in totals.items()}
    return {"items": items, "totals": totals, "unmatched": unmatched}


if __name__ == "__main__":
    # quick self-test
    dets = [
        {"label": "pizza", "box_area": 30000},
        {"label": "apple", "box_area": 8000},
        {"label": "unicorn", "box_area": 500},
    ]
    print("serving mode:", estimate_from_detections(dets))
    print("area mode:   ", estimate_from_detections(dets, mode="area", image_area=200000))
