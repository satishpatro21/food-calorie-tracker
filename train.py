"""
train.py — train a custom food detector.

Run this on a machine/Colab with a GPU. It produces weights/best.pt, which
detector.py picks up automatically on the next app run.

1. Prepare a dataset in YOLO format (Roboflow exports this for you):
       food_dataset/
         images/train/*.jpg   labels/train/*.txt
         images/val/*.jpg     labels/val/*.txt
       data.yaml   <- edit the copy in this repo to match your classes
2. Run:  python train.py
3. Copy runs/detect/train/weights/best.pt  ->  weights/best.pt

Colab quickstart:
    !pip install ultralytics
    from ultralytics import YOLO
    YOLO("yolo26n.pt").train(data="data.yaml", epochs=100, imgsz=640)
"""

import os
import shutil
from ultralytics import YOLO

DATA_YAML = "data.yaml"
BASE_MODEL = "yolo26n.pt"   # n=fastest. Use yolo26s/m for more accuracy if you have GPU headroom.
EPOCHS = 100
IMG_SIZE = 640


def main():
    if not os.path.exists(DATA_YAML):
        raise SystemExit(f"Missing {DATA_YAML}. Point it at your dataset first.")

    model = YOLO(BASE_MODEL)
    results = model.train(
        data=DATA_YAML,
        epochs=EPOCHS,
        imgsz=IMG_SIZE,
        patience=20,          # early-stop if val stops improving
        batch=16,             # lower to 8 if you hit out-of-memory
        name="food_detector",
    )

    # copy best weights to where detector.py expects them
    best = os.path.join(results.save_dir, "weights", "best.pt")
    os.makedirs("weights", exist_ok=True)
    shutil.copy(best, os.path.join("weights", "best.pt"))
    print("\nDone. Custom weights copied to weights/best.pt")
    print("Restart the Flask app — it will use your model automatically.")


if __name__ == "__main__":
    main()
