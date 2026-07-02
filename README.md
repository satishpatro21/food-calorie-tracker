# Plate — Food Scan &amp; Calorie Tracker

A working food-recognition + calorie-tracking web app. Upload or snap a photo of a
meal, get detected foods with calories and macros, log them, and track progress
toward a personalised daily goal.

Built with **YOLO (Ultralytics)** for detection and **Flask** for the app. It runs
**out of the box** on a pretrained model, then gets better when you train your own.

---

## What's inside

| File | Job |
|---|---|
| `detector.py` | YOLO wrapper — detects foods, returns labels + boxes |
| `nutrition.py` | Maps foods → calories/macros; two portion modes |
| `nutrition_data.json` | The nutrition table (edit this to add foods) |
| `recommender.py` | BMR-based daily goal + rule-based diet tips |
| `database.py` | SQLite storage for users and meal logs |
| `app.py` | Flask backend + JSON API |
| `templates/`, `static/` | The single-page UI |
| `train.py`, `data.yaml` | Train a custom food detector |

---

## Run it (5 minutes)

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000**. Set your profile, then scan a meal.

**On first run** the app downloads a pretrained YOLO model that already recognises
these foods: banana, apple, orange, sandwich, pizza, donut, cake, hot dog,
broccoli, carrot. Try a photo of any of those to see the full flow work.

---

## The two portion modes

- **Standard serving** — each detected item counts as one standard serving. Reliable.
- **Scale by size** — scales calories by how large the food appears in frame. A rough
  proxy for portion size, clamped to 0.25×–3×. Approximate by design — single-photo
  portion estimation is an open problem, so treat this as a helpful hint, not truth.

---

## Train your own model (to add rice, roti, dal, dosa…)

The pretrained model only knows ~10 Western foods. To recognise your own:

1. **Get labelled data.** Easiest path: [Roboflow Universe](https://universe.roboflow.com)
   has food-detection datasets you can export in YOLO format. Or label your own with
   [Roboflow Annotate](https://roboflow.com) / [Label Studio](https://labelstud.io).
   Keep it to **15–30 foods** — a focused model beats a sprawling one.
2. **Point `data.yaml`** at your dataset and list your classes (already stubbed with
   Indian foods as an example).
3. **Train** (use a GPU — Google Colab's free tier works):
   ```bash
   python train.py
   ```
   This writes `weights/best.pt`.
4. **Add matching entries** to `nutrition_data.json` (the keys must match your class
   names exactly).
5. **Restart the app.** `detector.py` picks up `weights/best.pt` automatically.

---

## Nutrition data

`nutrition_data.json` is a plain table you can extend freely. For real, sourced
values use the free [USDA FoodData Central API](https://fdc.nal.usda.gov/api-guide.html),
or the Indian Food Composition Tables (IFCT) for Indian dishes.

---

## Deploy

Flask runs anywhere. For a free host, try **Render** or **Railway**. One gotcha:
model weights are large, so don't commit `best.pt` to git — upload it as a release
asset or to cloud storage and download it on startup.

---

## Honest limitations

- Calorie accuracy depends entirely on your nutrition table and portion assumptions.
- Detection is only as good as your training data — bad lighting and mixed dishes are hard.
- This is a solid portfolio / learning build, not a medical tool.
