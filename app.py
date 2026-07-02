"""
app.py
Flask backend. Routes:
  GET  /                 -> the single-page UI
  POST /api/user         -> create/update profile, returns user_id + goal
  POST /api/analyze      -> upload image, returns detected foods + nutrition
  POST /api/log          -> save analysed items to today's log
  GET  /api/dashboard    -> today's totals, meals, weekly chart, recommendation
"""

import os
from flask import Flask, request, jsonify, render_template

import database as db
import nutrition
import recommender

app = Flask(__name__)
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

db.init_db()


@app.route("/")
def index():
    return render_template("index.html", foods=nutrition.known_foods())


@app.route("/api/user", methods=["POST"])
def api_user():
    d = request.get_json(force=True)
    goal_kcal = recommender.daily_goal(
        float(d["weight_kg"]), float(d["height_cm"]), int(d["age"]),
        d["sex"], d.get("activity", "moderate"), d.get("goal", "maintain"),
    )
    uid = db.create_user(
        d.get("name", "You"), float(d["weight_kg"]), float(d["height_cm"]),
        int(d["age"]), d["sex"], d.get("activity", "moderate"),
        d.get("goal", "maintain"), goal_kcal,
    )
    return jsonify({"user_id": uid, "goal_kcal": goal_kcal})


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded."}), 400

    f = request.files["image"]
    path = os.path.join(UPLOAD_DIR, f.filename or "upload.jpg")
    f.save(path)

    mode = request.form.get("mode", "serving")  # 'serving' or 'area'

    try:
        from detector import detect, model_info
        detections, image_area = detect(path)
    except Exception as e:
        return jsonify({"error": f"Detection failed: {e}"}), 500

    result = nutrition.estimate_from_detections(
        detections, mode=mode, image_area=image_area
    )
    result["model"] = model_info()
    # attach confidence back onto matched items where possible
    conf_by_label = {d["label"].lower(): d["confidence"] for d in detections}
    for item in result["items"]:
        item["confidence"] = conf_by_label.get(item["label"])
    return jsonify(result)


@app.route("/api/log", methods=["POST"])
def api_log():
    d = request.get_json(force=True)
    uid = int(d["user_id"])
    for item in d["items"]:
        db.log_meal(uid, item["label"], item["kcal"],
                    item["protein"], item["carbs"], item["fat"])
    return jsonify({"ok": True, "logged": len(d["items"])})


@app.route("/api/dashboard")
def api_dashboard():
    uid = int(request.args["user_id"])
    user = db.get_user(uid)
    if not user:
        return jsonify({"error": "Unknown user."}), 404

    totals = db.totals_for_day(uid)
    rec = recommender.recommend(
        totals["kcal"], user["goal_kcal"],
        {"protein": totals["protein"], "carbs": totals["carbs"], "fat": totals["fat"]},
    )
    return jsonify({
        "goal_kcal": user["goal_kcal"],
        "totals": totals,
        "meals": db.meals_for_day(uid),
        "weekly": db.weekly_summary(uid),
        "recommendation": rec,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5050)
