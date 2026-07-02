"""
recommender.py
Calculates a daily calorie goal (Mifflin-St Jeor BMR x activity) and gives
rule-based diet feedback. No ML here on purpose — rules are honest, debuggable,
and enough for a real, working recommender. Swap in a model later if you like.
"""

ACTIVITY = {
    "sedentary": 1.2,      # little/no exercise
    "light": 1.375,        # 1-3 days/week
    "moderate": 1.55,      # 3-5 days/week
    "active": 1.725,       # 6-7 days/week
    "very_active": 1.9,    # hard training / physical job
}

GOAL_ADJUST = {
    "lose": -500,    # ~0.5 kg/week deficit
    "maintain": 0,
    "gain": 400,     # lean surplus
}


def daily_goal(weight_kg, height_cm, age, sex, activity="moderate", goal="maintain"):
    """Return target daily kcal. sex: 'male' or 'female'."""
    # Mifflin-St Jeor
    bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age
    bmr += 5 if sex.lower().startswith("m") else -161

    tdee = bmr * ACTIVITY.get(activity, 1.55)
    target = tdee + GOAL_ADJUST.get(goal, 0)
    return round(target)


def recommend(consumed, goal_kcal, macros):
    """
    consumed:  kcal eaten so far today
    goal_kcal: daily target
    macros:    {"protein":g, "carbs":g, "fat":g} eaten so far
    Returns remaining budget + a list of plain-language tips.
    """
    remaining = round(goal_kcal - consumed)
    tips = []

    if consumed == 0:
        tips.append("No meals logged yet today. Scan your first meal to get started.")
        return {"remaining_kcal": remaining, "status": "empty", "tips": tips}

    # calorie budget
    if remaining < -100:
        tips.append(f"You're {abs(remaining)} kcal over target. Keep the next meal light.")
        status = "over"
    elif remaining < goal_kcal * 0.15:
        tips.append("You're close to your target. A light snack is all that's left.")
        status = "on_track"
    else:
        tips.append(f"{remaining} kcal left today — room for a full meal.")
        status = "under"

    # protein check (aim ~25% of calories from protein)
    protein_kcal = macros.get("protein", 0) * 4
    if consumed > 0 and protein_kcal < 0.20 * consumed:
        tips.append("Protein is running low. Add eggs, dal, paneer, or chicken.")

    # fat check (flag if >40% of calories from fat)
    fat_kcal = macros.get("fat", 0) * 9
    if consumed > 0 and fat_kcal > 0.40 * consumed:
        tips.append("Fat is a large share of today's calories. Favour lighter cooking next.")

    return {"remaining_kcal": remaining, "status": status, "tips": tips}


if __name__ == "__main__":
    g = daily_goal(70, 175, 28, "male", "moderate", "lose")
    print("goal:", g)
    print(recommend(1200, g, {"protein": 40, "carbs": 150, "fat": 30}))
    print(recommend(0, g, {"protein": 0, "carbs": 0, "fat": 0}))
