"""
database.py
SQLite storage for the tracker. Two tables: users (profile + goal) and meals
(one row per logged food item). Daily/weekly views are just SUM ... GROUP BY.
"""

import sqlite3
import os
from datetime import datetime, timedelta

_HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(_HERE, "tracker.db")


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                weight_kg REAL, height_cm REAL, age INTEGER,
                sex TEXT, activity TEXT, goal TEXT,
                goal_kcal INTEGER
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS meals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                logged_at TEXT NOT NULL,
                food TEXT NOT NULL,
                kcal REAL, protein REAL, carbs REAL, fat REAL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)


def create_user(name, weight_kg, height_cm, age, sex, activity, goal, goal_kcal):
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO users (name, weight_kg, height_cm, age, sex, activity, goal, goal_kcal)
               VALUES (?,?,?,?,?,?,?,?)""",
            (name, weight_kg, height_cm, age, sex, activity, goal, goal_kcal),
        )
        return cur.lastrowid


def get_user(user_id):
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def log_meal(user_id, food, kcal, protein, carbs, fat):
    with _conn() as c:
        c.execute(
            """INSERT INTO meals (user_id, logged_at, food, kcal, protein, carbs, fat)
               VALUES (?,?,?,?,?,?,?)""",
            (user_id, datetime.now().isoformat(), food, kcal, protein, carbs, fat),
        )


def totals_for_day(user_id, day=None):
    """Sum of macros for a given YYYY-MM-DD (default today)."""
    day = day or datetime.now().strftime("%Y-%m-%d")
    with _conn() as c:
        row = c.execute(
            """SELECT COALESCE(SUM(kcal),0)  AS kcal,
                      COALESCE(SUM(protein),0) AS protein,
                      COALESCE(SUM(carbs),0)   AS carbs,
                      COALESCE(SUM(fat),0)     AS fat,
                      COUNT(*) AS n
               FROM meals WHERE user_id=? AND substr(logged_at,1,10)=?""",
            (user_id, day),
        ).fetchone()
        return dict(row)


def meals_for_day(user_id, day=None):
    day = day or datetime.now().strftime("%Y-%m-%d")
    with _conn() as c:
        rows = c.execute(
            """SELECT food, kcal, protein, carbs, fat, logged_at
               FROM meals WHERE user_id=? AND substr(logged_at,1,10)=?
               ORDER BY logged_at DESC""",
            (user_id, day),
        ).fetchall()
        return [dict(r) for r in rows]


def weekly_summary(user_id):
    """kcal per day for the last 7 days, oldest first."""
    out = []
    for i in range(6, -1, -1):
        day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        t = totals_for_day(user_id, day)
        out.append({"date": day, "kcal": round(t["kcal"], 1)})
    return out


if __name__ == "__main__":
    init_db()
    uid = create_user("Demo", 70, 175, 28, "male", "moderate", "maintain", 2400)
    log_meal(uid, "pizza", 285, 12, 36, 10)
    log_meal(uid, "apple", 95, 0.5, 25, 0.3)
    print("day totals:", totals_for_day(uid))
    print("weekly:", weekly_summary(uid))
