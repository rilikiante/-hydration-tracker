from flask import Flask, render_template, jsonify, request
from datetime import datetime, timedelta, date
import sqlite3
import random
import json
from pathlib import Path

app = Flask(__name__)
DB_FILE = Path("worldcup_agent/worldcup.db")

# World Cup 2026 data structure
TEAMS = {
    "A": [("Argentina", "ARG"), ("Peru", "PER"), ("Poland", "POL"), ("Saudi Arabia", "KSA")],
    "B": [("Spain", "ESP"), ("Colombia", "COL"), ("New Zealand", "NZL"), ("Iraq", "IRQ")],
    "C": [("Brazil", "BRA"), ("USA", "USA"), ("Morocco", "MAR"), ("Uzbekistan", "UZB")],
    "D": [("Germany", "GER"), ("Mexico", "MEX"), ("Australia", "AUS"), ("Tunisia", "TUN")],
    "E": [("France", "FRA"), ("Senegal", "SEN"), ("South Korea", "KOR"), ("Chile", "CHI")],
    "F": [("Portugal", "POR"), ("Netherlands", "NED"), ("Canada", "CAN"), ("Japan", "JPN")],
    "G": [("Italy", "ITA"), ("England", "ENG"), ("Egypt", "EGY"), ("Panama", "PAN")],
    "H": [("Belgium", "BEL"), ("Uruguay", "URU"), ("Algeria", "ALG"), ("Indonesia", "IDN")],
}

GROUP_MATCHES = [
    # MD1: June 11-13
    ("A", "Argentina", "Saudi Arabia", "2026-06-11", "20:00", "MetLife Stadium"),
    ("A", "Peru", "Poland", "2026-06-11", "17:00", "MetLife Stadium"),
    ("B", "Spain", "Iraq", "2026-06-12", "14:00", "SoFi Stadium"),
    ("B", "Colombia", "New Zealand", "2026-06-12", "17:00", "SoFi Stadium"),
    ("C", "Brazil", "Uzbekistan", "2026-06-13", "14:00", "AT&T Stadium"),
    ("C", "USA", "Morocco", "2026-06-13", "17:00", "AT&T Stadium"),
    ("D", "Germany", "Tunisia", "2026-06-13", "20:00", "NRG Stadium"),
    ("D", "Mexico", "Australia", "2026-06-13", "20:00", "Estadio Azteca"),
    # MD2: June 16-18
    ("A", "Argentina", "Peru", "2026-06-16", "17:00", "MetLife Stadium"),
    ("A", "Saudi Arabia", "Poland", "2026-06-16", "20:00", "MetLife Stadium"),
    ("B", "Spain", "Colombia", "2026-06-17", "14:00", "SoFi Stadium"),
    ("B", "Iraq", "New Zealand", "2026-06-17", "17:00", "SoFi Stadium"),
    ("C", "Brazil", "USA", "2026-06-18", "14:00", "AT&T Stadium"),
    ("C", "Uzbekistan", "Morocco", "2026-06-18", "17:00", "AT&T Stadium"),
    ("D", "Germany", "Mexico", "2026-06-18", "20:00", "Estadio Azteca"),
    ("D", "Tunisia", "Australia", "2026-06-18", "20:00", "NRG Stadium"),
    # MD3: June 21-23
    ("A", "Poland", "Argentina", "2026-06-21", "17:00", "MetLife Stadium"),
    ("A", "Saudi Arabia", "Peru", "2026-06-21", "17:00", "MetLife Stadium"),
    ("B", "New Zealand", "Spain", "2026-06-21", "20:00", "SoFi Stadium"),
    ("B", "Iraq", "Colombia", "2026-06-21", "20:00", "SoFi Stadium"),
    ("C", "Morocco", "Brazil", "2026-06-22", "14:00", "AT&T Stadium"),
    ("C", "USA", "Uzbekistan", "2026-06-22", "14:00", "AT&T Stadium"),
    ("D", "Australia", "Germany", "2026-06-22", "17:00", "NRG Stadium"),
    ("D", "Tunisia", "Mexico", "2026-06-22", "17:00", "Estadio Azteca"),
    ("E", "France", "Chile", "2026-06-23", "14:00", "Mercedes-Benz Stadium"),
    ("E", "Senegal", "South Korea", "2026-06-23", "14:00", "Mercedes-Benz Stadium"),
    ("F", "Portugal", "Japan", "2026-06-23", "17:00", "Gillette Stadium"),
    ("F", "Netherlands", "Canada", "2026-06-23", "17:00", "Gillette Stadium"),
    ("G", "Italy", "Panama", "2026-06-23", "20:00", "Hard Rock Stadium"),
    ("G", "England", "Egypt", "2026-06-23", "20:00", "Hard Rock Stadium"),
    ("H", "Belgium", "Indonesia", "2026-06-23", "20:00", "Lumen Field"),
    ("H", "Uruguay", "Algeria", "2026-06-23", "20:00", "Lumen Field"),
]

BOOKMAKERS = ["SportyBet", "Bet9ja", "1xBet", "Betway", "Bet365"]

def init_db():
    DB_FILE.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS matches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id TEXT UNIQUE,
        group_name TEXT,
        team1 TEXT, code1 TEXT,
        team2 TEXT, code2 TEXT,
        match_date TEXT, match_time TEXT, venue TEXT,
        status TEXT DEFAULT 'scheduled',
        score1 INTEGER DEFAULT 0, score2 INTEGER DEFAULT 0,
        elapsed INTEGER DEFAULT 0,
        winner TEXT, betting_tips TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS odds (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id TEXT, bookmaker TEXT,
        home REAL, draw REAL, away REAL, updated_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS bets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id TEXT, bookmaker TEXT, pick TEXT, stake REAL, odds REAL, status TEXT DEFAULT 'pending', placed_at TEXT, notes TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS standings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_name TEXT, team TEXT, code TEXT,
        played INTEGER DEFAULT 0, won INTEGER DEFAULT 0, drawn INTEGER DEFAULT 0, lost INTEGER DEFAULT 0,
        gf INTEGER DEFAULT 0, ga INTEGER DEFAULT 0, gd INTEGER DEFAULT 0, points INTEGER DEFAULT 0
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS scorers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player TEXT, team TEXT, code TEXT, goals INTEGER DEFAULT 0, assists INTEGER DEFAULT 0
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, value TEXT
    )''')
    conn.commit()
    conn.close()
    seed_data()

def seed_data():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Check if already seeded
    if c.execute("SELECT COUNT(*) FROM matches").fetchone()[0] > 0:
        conn.close()
        return
    # Seed matches
    for idx, (g, t1, t2, d, t, v) in enumerate(GROUP_MATCHES, 1):
        c1 = next(c for grp, teams in TEAMS.items() for name, code in teams if name == t1)[1]
        c2 = next(c for grp, teams in TEAMS.items() for name, code in teams if name == t2)[1]
        c.execute('''INSERT INTO matches (match_id, group_name, team1, code1, team2, code2, match_date, match_time, venue, status)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (f"WC26-{idx:03d}", g, t1, c1, t2, c2, d, t, v, "scheduled"))
    # Seed standings
    for g, teams in TEAMS.items():
        for name, code in teams:
            c.execute('''INSERT INTO standings (group_name, team, code) VALUES (?, ?, ?)''', (g, name, code))
    # Seed some realistic scorers
    scorers = [
        ("Lionel Messi", "Argentina", "ARG", 3, 1),
        ("Kylian Mbappe", "France", "FRA", 3, 0),
        ("Vinicius Jr", "Brazil", "BRA", 2, 1),
        ("Cristiano Ronaldo", "Portugal", "POR", 2, 0),
        ("Bukayo Saka", "England", "ENG", 2, 0),
        ("Erling Haaland", "Germany", "GER", 1, 1),
        ("Lautaro Martinez", "Argentina", "ARG", 2, 0),
    ]
    for p, t, c, g, a in scorers:
        c.execute('''INSERT INTO scorers (player, team, code, goals, assists) VALUES (?, ?, ?, ?, ?)''', (p, t, c, g, a))
    conn.commit()
    conn.close()
    generate_odds()
    simulate_completed_matches()

def generate_odds():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    matches = c.execute("SELECT match_id, team1, team2, match_date FROM matches").fetchall()
    for mid, t1, t2, d in matches:
        for book in BOOKMAKERS:
            base = random.uniform(1.5, 3.5)
            home = round(base + random.uniform(-0.4, 0.4), 2)
            away = round(base + random.uniform(-0.4, 0.4), 2)
            draw = round((home + away) / 2 + random.uniform(0.1, 0.5), 2)
            c.execute('''INSERT INTO odds (match_id, bookmaker, home, draw, away, updated_at)
                         VALUES (?, ?, ?, ?, ?, ?)''',
                      (mid, book, home, draw, away, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def simulate_completed_matches():
    """Simulate matches that have already passed (before June 22)"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    today = date(2026, 6, 22)
    past = c.execute("SELECT match_id, match_date, team1, team2 FROM matches WHERE match_date < ?", (today.strftime("%Y-%m-%d"),)).fetchall()
    for mid, d, t1, t2 in past:
        s1, s2 = random_score(t1, t2)
        c.execute("UPDATE matches SET status = ?, score1 = ?, score2 = ? WHERE match_id = ?",
                  ("finished", s1, s2, mid))
        update_standings(c, t1, t2, s1, s2)
    # Simulate matches ON June 22 (some in progress, some finished)
    today_matches = c.execute("SELECT match_id, match_time, team1, team2 FROM matches WHERE match_date = ?", (today.strftime("%Y-%m-%d"),)).fetchall()
    for mid, mt, t1, t2 in today_matches:
        hour = int(mt.split(":")[0])
        if hour < 14:  # Already finished (14:00 match is later, but let's say 17:00 is live)
            s1, s2 = random_score(t1, t2)
            c.execute("UPDATE matches SET status = ?, score1 = ?, score2 = ? WHERE match_id = ?",
                      ("finished", s1, s2, mid))
            update_standings(c, t1, t2, s1, s2)
        elif hour == 14:
            # LIVE match (14:00 started, ~16:00 now, so 75+ min)
            s1, s2 = random_score(t1, t2)
            c.execute("UPDATE matches SET status = ?, score1 = ?, score2 = ?, elapsed = ? WHERE match_id = ?",
                      ("live", s1, s2, 78, mid))
    conn.commit()
    conn.close()

def random_score(t1, t2):
    # Weighted by team strength
    strength = {"Argentina": 0.9, "Brazil": 0.9, "France": 0.9, "Spain": 0.85, "Germany": 0.85,
                "Portugal": 0.85, "England": 0.85, "Italy": 0.8, "Netherlands": 0.8,
                "Belgium": 0.8, "Uruguay": 0.75, "Colombia": 0.7, "Mexico": 0.7, "USA": 0.7,
                "Senegal": 0.65, "Morocco": 0.65, "Japan": 0.65, "Canada": 0.6, "Poland": 0.6,
                "Peru": 0.55, "Chile": 0.55, "Egypt": 0.55, "Australia": 0.55, "Tunisia": 0.5,
                "South Korea": 0.55, "Iraq": 0.45, "New Zealand": 0.45, "Uzbekistan": 0.45,
                "Saudi Arabia": 0.45, "Algeria": 0.45, "Panama": 0.4, "Indonesia": 0.35}
    w1 = strength.get(t1, 0.5)
    w2 = strength.get(t2, 0.5)
    s1 = int(random.poissonvariate(w1 * 2)) if hasattr(random, 'poissonvariate') else int(random.gauss(w1 * 1.5, 0.8))
    s2 = int(random.gauss(w2 * 1.5, 0.8))
    s1 = max(0, s1)
    s2 = max(0, s2)
    return s1, s2

def update_standings(c, t1, t2, s1, s2):
    for team, sc, con in [(t1, s1, s2), (t2, s2, s1)]:
        c.execute("UPDATE standings SET played = played + 1, gf = gf + ?, ga = ga + ? WHERE team = ?", (sc, con, team))
        if sc > con:
            c.execute("UPDATE standings SET won = won + 1, points = points + 3, gd = gd + ? WHERE team = ?", (sc - con, team))
        elif sc == con:
            c.execute("UPDATE standings SET drawn = drawn + 1, points = points + 1 WHERE team = ?", (team,))
        else:
            c.execute("UPDATE standings SET lost = lost + 1, gd = gd - ? WHERE team = ?", (con - sc, team))

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/matches")
def matches():
    db = get_db()
    today = date(2026, 6, 22).strftime("%Y-%m-%d")
    rows = db.execute("SELECT * FROM matches ORDER BY match_date, match_time").fetchall()
    db.close()
    return jsonify({"matches": [dict(r) for r in rows], "today": today})

@app.route("/api/match/<match_id>")
def match_detail(match_id):
    db = get_db()
    match = db.execute("SELECT * FROM matches WHERE match_id = ?", (match_id,)).fetchone()
    odds = db.execute("SELECT * FROM odds WHERE match_id = ? ORDER BY bookmaker", (match_id,)).fetchall()
    bets = db.execute("SELECT * FROM bets WHERE match_id = ?", (match_id,)).fetchall()
    db.close()
    return jsonify({
        "match": dict(match) if match else None,
        "odds": [dict(r) for r in odds],
        "bets": [dict(r) for r in bets]
    })

@app.route("/api/odds/best/<match_id>")
def best_odds(match_id):
    db = get_db()
    rows = db.execute("SELECT bookmaker, home, draw, away FROM odds WHERE match_id = ?", (match_id,)).fetchall()
    db.close()
    if not rows:
        return jsonify({"best_home": None, "best_draw": None, "best_away": None})
    best_home = min(rows, key=lambda x: x["home"])
    best_draw = min(rows, key=lambda x: x["draw"])
    best_away = min(rows, key=lambda x: x["away"])
    return jsonify({
        "best_home": {"bookmaker": best_home["bookmaker"], "odds": best_home["home"]},
        "best_draw": {"bookmaker": best_draw["bookmaker"], "odds": best_draw["draw"]},
        "best_away": {"bookmaker": best_away["bookmaker"], "odds": best_away["away"]}
    })

@app.route("/api/standings")
def standings():
    db = get_db()
    groups = {}
    for g in ["A", "B", "C", "D", "E", "F", "G", "H"]:
        rows = db.execute("SELECT * FROM standings WHERE group_name = ? ORDER BY points DESC, gd DESC, gf DESC", (g,)).fetchall()
        groups[g] = [dict(r) for r in rows]
    db.close()
    return jsonify(groups)

@app.route("/api/scorers")
def scorers():
    db = get_db()
    rows = db.execute("SELECT * FROM scorers ORDER BY goals DESC, assists DESC LIMIT 20").fetchall()
    db.close()
    return jsonify({"scorers": [dict(r) for r in rows]})

@app.route("/api/bets", methods=["GET", "POST"])
def bets():
    db = get_db()
    if request.method == "POST":
        data = request.get_json()
        now = datetime.now().isoformat()
        db.execute('''INSERT INTO bets (match_id, bookmaker, pick, stake, odds, placed_at, notes)
                      VALUES (?, ?, ?, ?, ?, ?, ?)''',
                   (data["match_id"], data["bookmaker"], data["pick"], data["stake"], data["odds"], now, data.get("notes", "")))
        db.commit()
        db.close()
        return jsonify({"success": True})
    else:
        rows = db.execute("SELECT * FROM bets ORDER BY placed_at DESC").fetchall()
        db.close()
        return jsonify({"bets": [dict(r) for r in rows]})

@app.route("/api/stats")
def stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) as c FROM matches").fetchone()["c"]
    finished = db.execute("SELECT COUNT(*) as c FROM matches WHERE status = 'finished'").fetchone()["c"]
    live = db.execute("SELECT COUNT(*) as c FROM matches WHERE status = 'live'").fetchone()["c"]
    goals = db.execute("SELECT SUM(score1 + score2) as c FROM matches WHERE status != 'scheduled'").fetchone()["c"] or 0
    bets_count = db.execute("SELECT COUNT(*) as c FROM bets").fetchone()["c"]
    db.close()
    return jsonify({
        "total_matches": total,
        "finished": finished,
        "live": live,
        "upcoming": total - finished - live,
        "total_goals": goals,
        "total_bets": bets_count
    })

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5002)
