from flask import Flask, render_template, jsonify, request
from datetime import datetime, timedelta
import sqlite3
import os
from pathlib import Path

app = Flask(__name__)
DB_FILE = Path("hydration.db")
DEFAULT_INTERVAL = 2
DAILY_GOAL = 8

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        date TEXT,
        time TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value INTEGER
    )''')
    # Seed defaults if not present
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('interval_hours', ?)", (DEFAULT_INTERVAL,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('daily_goal', ?)", (DAILY_GOAL,))
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def get_setting(key, default):
    db = get_db()
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    db.close()
    return row["value"] if row else default

def set_setting(key, value):
    db = get_db()
    db.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
    db.commit()
    db.close()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/stats")
def get_stats():
    db = get_db()
    today = datetime.now().strftime("%Y-%m-%d")
    total = db.execute("SELECT COUNT(*) as cnt FROM logs WHERE date = ?", (today,)).fetchone()["cnt"]
    last_log = db.execute("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 1").fetchone()
    db.close()

    interval = get_setting("interval_hours", DEFAULT_INTERVAL)
    goal = get_setting("daily_goal", DAILY_GOAL)

    next_reminder = None
    if last_log:
        last_time = datetime.fromisoformat(last_log["timestamp"])
        next_time = last_time + timedelta(hours=interval)
        next_reminder = next_time.isoformat()

    return jsonify({
        "total_glasses": total,
        "daily_goal": goal,
        "interval_hours": interval,
        "next_reminder": next_reminder,
        "last_log": dict(last_log) if last_log else None
    })

@app.route("/api/log", methods=["POST"])
def log_glass():
    db = get_db()
    now = datetime.now()
    db.execute("INSERT INTO logs (timestamp, date, time) VALUES (?, ?, ?)",
               (now.isoformat(), now.strftime("%Y-%m-%d"), now.strftime("%H:%M")))
    db.commit()
    db.close()
    return jsonify({"success": True})

@app.route("/api/history")
def get_history():
    db = get_db()
    logs = db.execute("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 50").fetchall()
    rows = [dict(row) for row in logs]
    history = {}
    for row in rows:
        d = row["date"]
        history[d] = history.get(d, 0) + 1
    db.close()
    return jsonify({"history": history, "logs": rows})

@app.route("/api/settings", methods=["POST"])
def update_settings():
    payload = request.get_json()
    if "interval_hours" in payload:
        set_setting("interval_hours", max(1, min(12, int(payload["interval_hours"]))))
    if "daily_goal" in payload:
        set_setting("daily_goal", max(1, min(20, int(payload["daily_goal"]))))
    return jsonify({
        "success": True,
        "settings": {
            "interval_hours": get_setting("interval_hours", DEFAULT_INTERVAL),
            "daily_goal": get_setting("daily_goal", DAILY_GOAL)
        }
    })

init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
