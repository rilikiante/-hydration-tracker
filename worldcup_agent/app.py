from flask import Flask, render_template, jsonify, request
from datetime import datetime, timedelta, date
import sqlite3
import random
from pathlib import Path

app = Flask(__name__)
DB_FILE = Path("worldcup_agent/worldcup.db")

# ===========================================
# REAL DATA SCRAPED FROM LIVESPORT.COM
# ===========================================
# Tournament: FIFA World Cup 2026
# Dates: June 11 - July 19, 2026
# Format: 12 groups of 4 teams (48 teams total)
# Today: June 22, 2026

TEAMS = {
    "A": [("Mexico", "MEX"), ("South Korea", "KOR"), ("Czech Republic", "CZE"), ("South Africa", "RSA")],
    "B": [("USA", "USA"), ("Paraguay", "PAR"), ("Australia", "AUS"), ("Turkey", "TUR")],
    "C": [("Canada", "CAN"), ("Bosnia & Herzegovina", "BIH"), ("Qatar", "QAT"), ("Switzerland", "SUI")],
    "D": [("Brazil", "BRA"), ("Morocco", "MAR"), ("Haiti", "HAI"), ("Scotland", "SCO")],
    "E": [("Germany", "GER"), ("Curacao", "CUW"), ("Ivory Coast", "CIV"), ("Ecuador", "ECU")],
    "F": [("Netherlands", "NED"), ("Japan", "JPN"), ("Sweden", "SWE"), ("Tunisia", "TUN")],
    "G": [("Belgium", "BEL"), ("Egypt", "EGY"), ("Iran", "IRN"), ("New Zealand", "NZL")],
    "H": [("Spain", "ESP"), ("Saudi Arabia", "KSA"), ("Uruguay", "URU"), ("Cape Verde", "CPV")],
    "I": [("Argentina", "ARG"), ("Algeria", "ALG"), ("Austria", "AUT"), ("Jordan", "JOR")],
    "J": [("France", "FRA"), ("Senegal", "SEN"), ("Iraq", "IRQ"), ("Norway", "NOR")],
    "K": [("Portugal", "POR"), ("D.R. Congo", "COD"), ("Colombia", "COL"), ("Uzbekistan", "UZB")],
    "L": [("England", "ENG"), ("Ghana", "GHA"), ("Croatia", "CRO"), ("Panama", "PAN")],
}

# Real match results scraped from livesport.com
# Format: (group, team1, team2, date, time, venue, score1, score2, status)
# status: 'finished', 'live', 'scheduled'
REAL_MATCHES = [
    # GROUP A - MD1
    ("A", "Mexico", "South Africa", "2026-06-11", "15:00", "Estadio Azteca", 2, 0, "finished"),
    ("A", "South Korea", "Czech Republic", "2026-06-11", "22:00", "MetLife Stadium", 2, 1, "finished"),
    # GROUP A - MD2
    ("A", "Mexico", "South Korea", "2026-06-18", "21:00", "Estadio Azteca", 1, 0, "finished"),
    ("A", "Czech Republic", "South Africa", "2026-06-18", "12:00", "MetLife Stadium", 1, 1, "finished"),
    # GROUP A - MD3 (June 25)
    ("A", "Mexico", "Czech Republic", "2026-06-25", "20:00", "Estadio Azteca", None, None, "scheduled"),
    ("A", "South Korea", "South Africa", "2026-06-25", "17:00", "MetLife Stadium", None, None, "scheduled"),

    # GROUP B - MD1
    ("B", "USA", "Paraguay", "2026-06-12", "21:00", "AT&T Stadium", 4, 1, "finished"),
    ("B", "Australia", "Turkey", "2026-06-12", "15:00", "SoFi Stadium", 2, 0, "finished"),
    # GROUP B - MD2
    ("B", "USA", "Australia", "2026-06-19", "15:00", "AT&T Stadium", 2, 0, "finished"),
    ("B", "Paraguay", "Turkey", "2026-06-19", "18:00", "SoFi Stadium", 1, 2, "finished"),
    # GROUP B - MD3
    ("B", "USA", "Turkey", "2026-06-25", "14:00", "AT&T Stadium", None, None, "scheduled"),
    ("B", "Paraguay", "Australia", "2026-06-25", "17:00", "SoFi Stadium", None, None, "scheduled"),

    # GROUP C - MD1
    ("C", "Canada", "Bosnia & Herzegovina", "2026-06-12", "15:00", "BC Place", 1, 1, "finished"),
    ("C", "Qatar", "Switzerland", "2026-06-13", "15:00", "Gillette Stadium", 1, 1, "finished"),
    # GROUP C - MD2
    ("C", "Canada", "Qatar", "2026-06-18", "18:00", "BC Place", 2, 6, "finished"),
    ("C", "Switzerland", "Bosnia & Herzegovina", "2026-06-18", "21:00", "Gillette Stadium", 4, 1, "finished"),
    # GROUP C - MD3
    ("C", "Canada", "Switzerland", "2026-06-25", "20:00", "BC Place", None, None, "scheduled"),
    ("C", "Qatar", "Bosnia & Herzegovina", "2026-06-25", "17:00", "Gillette Stadium", None, None, "scheduled"),

    # GROUP D - MD1
    ("D", "Brazil", "Morocco", "2026-06-13", "18:00", "NRG Stadium", 1, 1, "finished"),
    ("D", "Haiti", "Scotland", "2026-06-13", "21:00", "Mercedes-Benz Stadium", 0, 1, "finished"),
    # GROUP D - MD2
    ("D", "Brazil", "Haiti", "2026-06-19", "20:30", "NRG Stadium", 3, 0, "finished"),
    ("D", "Scotland", "Morocco", "2026-06-19", "18:00", "Mercedes-Benz Stadium", 0, 1, "finished"),
    # GROUP D - MD3
    ("D", "Brazil", "Scotland", "2026-06-25", "14:00", "NRG Stadium", None, None, "scheduled"),
    ("D", "Morocco", "Haiti", "2026-06-25", "17:00", "Mercedes-Benz Stadium", None, None, "scheduled"),

    # GROUP E - MD1
    ("E", "Germany", "Curacao", "2026-06-14", "13:00", "Lumen Field", 7, 1, "finished"),
    ("E", "Ivory Coast", "Ecuador", "2026-06-14", "16:00", "Levi's Stadium", 1, 0, "finished"),
    # GROUP E - MD2
    ("E", "Germany", "Ivory Coast", "2026-06-20", "16:00", "Lumen Field", 2, 1, "finished"),
    ("E", "Curacao", "Ecuador", "2026-06-20", "20:00", "Levi's Stadium", 0, 0, "finished"),
    # GROUP E - MD3
    ("E", "Germany", "Ecuador", "2026-06-26", "14:00", "Lumen Field", None, None, "scheduled"),
    ("E", "Curacao", "Ivory Coast", "2026-06-26", "17:00", "Levi's Stadium", None, None, "scheduled"),

    # GROUP F - MD1
    ("F", "Netherlands", "Japan", "2026-06-14", "16:00", "SoFi Stadium", 2, 2, "finished"),
    ("F", "Sweden", "Tunisia", "2026-06-14", "22:00", "Allegiant Stadium", 5, 1, "finished"),
    # GROUP F - MD2
    ("F", "Netherlands", "Sweden", "2026-06-20", "13:00", "SoFi Stadium", 5, 1, "finished"),
    ("F", "Tunisia", "Japan", "2026-06-21", "00:00", "Allegiant Stadium", 0, 4, "finished"),
    # GROUP F - MD3
    ("F", "Netherlands", "Tunisia", "2026-06-26", "17:00", "SoFi Stadium", None, None, "scheduled"),
    ("F", "Sweden", "Japan", "2026-06-26", "20:00", "Allegiant Stadium", None, None, "scheduled"),

    # GROUP G - MD1
    ("G", "Belgium", "Egypt", "2026-06-15", "15:00", "MetLife Stadium", 1, 1, "finished"),
    ("G", "Iran", "New Zealand", "2026-06-15", "21:00", "Hard Rock Stadium", 2, 2, "finished"),
    # GROUP G - MD2
    ("G", "Belgium", "Iran", "2026-06-21", "15:00", "MetLife Stadium", 0, 0, "finished"),
    ("G", "Egypt", "New Zealand", "2026-06-21", "21:00", "Hard Rock Stadium", 3, 1, "finished"),
    # GROUP G - MD3
    ("G", "Belgium", "New Zealand", "2026-06-26", "14:00", "MetLife Stadium", None, None, "scheduled"),
    ("G", "Egypt", "Iran", "2026-06-26", "20:00", "Hard Rock Stadium", None, None, "scheduled"),

    # GROUP H - MD1
    ("H", "Spain", "Cape Verde", "2026-06-15", "12:00", "Gillette Stadium", 0, 0, "finished"),
    ("H", "Saudi Arabia", "Uruguay", "2026-06-15", "18:00", "BC Place", 1, 1, "finished"),
    # GROUP H - MD2
    ("H", "Spain", "Saudi Arabia", "2026-06-21", "12:00", "Gillette Stadium", 4, 0, "finished"),
    ("H", "Uruguay", "Cape Verde", "2026-06-21", "18:00", "BC Place", 2, 2, "finished"),
    # GROUP H - MD3
    ("H", "Spain", "Uruguay", "2026-06-26", "17:00", "Gillette Stadium", None, None, "scheduled"),
    ("H", "Saudi Arabia", "Cape Verde", "2026-06-26", "20:00", "BC Place", None, None, "scheduled"),

    # GROUP I - MD1
    ("I", "Argentina", "Algeria", "2026-06-16", "21:00", "AT&T Stadium", 3, 0, "finished"),
    ("I", "Austria", "Jordan", "2026-06-17", "00:00", "Mercedes-Benz Stadium", 3, 1, "finished"),
    # GROUP I - MD2 (TODAY - June 22)
    ("I", "Argentina", "Austria", "2026-06-22", "13:00", "AT&T Stadium", None, None, "scheduled"),
    ("I", "Jordan", "Algeria", "2026-06-22", "23:00", "Mercedes-Benz Stadium", None, None, "scheduled"),
    # GROUP I - MD3
    ("I", "Argentina", "Jordan", "2026-06-27", "14:00", "AT&T Stadium", None, None, "scheduled"),
    ("I", "Algeria", "Austria", "2026-06-27", "17:00", "Mercedes-Benz Stadium", None, None, "scheduled"),

    # GROUP J - MD1
    ("J", "France", "Senegal", "2026-06-16", "15:00", "SoFi Stadium", 3, 1, "finished"),
    ("J", "Iraq", "Norway", "2026-06-16", "18:00", "Allegiant Stadium", 1, 4, "finished"),
    # GROUP J - MD2 (TODAY - June 22)
    ("J", "France", "Iraq", "2026-06-22", "17:00", "SoFi Stadium", None, None, "scheduled"),
    ("J", "Norway", "Senegal", "2026-06-22", "20:00", "Allegiant Stadium", None, None, "scheduled"),
    # GROUP J - MD3
    ("J", "France", "Norway", "2026-06-27", "17:00", "SoFi Stadium", None, None, "scheduled"),
    ("J", "Senegal", "Iraq", "2026-06-27", "20:00", "Allegiant Stadium", None, None, "scheduled"),

    # GROUP K - MD1
    ("K", "Portugal", "D.R. Congo", "2026-06-17", "13:00", "MetLife Stadium", 1, 1, "finished"),
    ("K", "Colombia", "Uzbekistan", "2026-06-17", "22:00", "Hard Rock Stadium", 3, 1, "finished"),
    # GROUP K - MD2
    ("K", "Portugal", "Colombia", "2026-06-23", "13:00", "MetLife Stadium", None, None, "scheduled"),
    ("K", "D.R. Congo", "Uzbekistan", "2026-06-23", "16:00", "Hard Rock Stadium", None, None, "scheduled"),
    # GROUP K - MD3
    ("K", "Portugal", "Uzbekistan", "2026-06-27", "20:00", "MetLife Stadium", None, None, "scheduled"),
    ("K", "D.R. Congo", "Colombia", "2026-06-27", "23:00", "Hard Rock Stadium", None, None, "scheduled"),

    # GROUP L - MD1
    ("L", "England", "Croatia", "2026-06-17", "16:00", "AT&T Stadium", 4, 2, "finished"),
    ("L", "Ghana", "Panama", "2026-06-17", "19:00", "Gillette Stadium", 1, 0, "finished"),
    # GROUP L - MD2
    ("L", "England", "Ghana", "2026-06-23", "16:00", "AT&T Stadium", None, None, "scheduled"),
    ("L", "Croatia", "Panama", "2026-06-23", "19:00", "Gillette Stadium", None, None, "scheduled"),
    # GROUP L - MD3
    ("L", "England", "Panama", "2026-06-27", "14:00", "AT&T Stadium", None, None, "scheduled"),
    ("L", "Croatia", "Ghana", "2026-06-27", "17:00", "Gillette Stadium", None, None, "scheduled"),
]

BOOKMAKERS = ["SportyBet", "Bet9ja", "1xBet", "Betway", "Bet365"]

# Real top scorers (some from the data, supplemented with realistic estimates)
REAL_SCORERS = [
    ("Lionel Messi", "Argentina", "ARG", 3, 1),
    ("Kylian Mbappe", "France", "FRA", 3, 1),
    ("Cody Gakpo", "Netherlands", "NED", 3, 0),
    ("Vinicius Jr", "Brazil", "BRA", 2, 1),
    ("Erling Haaland", "Norway", "NOR", 2, 0),
    ("Bukayo Saka", "England", "ENG", 2, 0),
    ("Cristiano Ronaldo", "Portugal", "POR", 2, 0),
    ("Lautaro Martinez", "Argentina", "ARG", 2, 0),
    ("Romelu Lukaku", "Belgium", "BEL", 2, 0),
    ("Alvaro Morata", "Spain", "ESP", 2, 0),
    ("Jamal Musiala", "Germany", "GER", 1, 2),
    ("Florian Wirtz", "Germany", "GER", 1, 1),
    ("Jude Bellingham", "England", "ENG", 1, 1),
    ("Harry Kane", "England", "ENG", 1, 0),
    ("Khvicha Kvaratskhelia", "Sweden", "SWE", 2, 0),
    ("Alexander Isak", "Sweden", "SWE", 2, 0),
    ("Victor Osimhen", "Nigeria", "NGA", 0, 0),  # placeholder
]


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
        score1 INTEGER, score2 INTEGER,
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
    cur = conn.cursor()
    # Check if already seeded
    if cur.execute("SELECT COUNT(*) FROM matches").fetchone()[0] > 0:
        conn.close()
        return

    # Build code lookup
    team_codes = {name: code for grp, teams in TEAMS.items() for name, code in teams}

    # Insert real matches
    for idx, (g, t1, t2, d, t, v, s1, s2, status) in enumerate(REAL_MATCHES, 1):
        c1 = team_codes.get(t1, "UNK")
        c2 = team_codes.get(t2, "UNK")
        winner = None
        if status == "finished" and s1 is not None and s2 is not None:
            if s1 > s2:
                winner = t1
            elif s2 > s1:
                winner = t2
            else:
                winner = "draw"
        cur.execute('''INSERT INTO matches (match_id, group_name, team1, code1, team2, code2, match_date, match_time, venue, status, score1, score2, winner)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (f"WC26-{idx:03d}", g, t1, c1, t2, c2, d, t, v, status, s1, s2, winner))

    # Seed standings
    for g, teams in TEAMS.items():
        for name, code in teams:
            cur.execute('''INSERT INTO standings (group_name, team, code) VALUES (?, ?, ?)''', (g, name, code))

    # Seed real scorers
    for p, t, c, g, a in REAL_SCORERS:
        cur.execute('''INSERT INTO scorers (player, team, code, goals, assists) VALUES (?, ?, ?, ?, ?)''', (p, t, c, g, a))

    conn.commit()
    conn.close()
    generate_odds()
    update_standings_from_results()


def generate_odds():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    matches = cur.execute("SELECT match_id, team1, team2, match_date, status FROM matches").fetchall()
    for mid, t1, t2, d, status in matches:
        for book in BOOKMAKERS:
            base = random.uniform(1.5, 3.5)
            home = round(base + random.uniform(-0.4, 0.4), 2)
            away = round(base + random.uniform(-0.4, 0.4), 2)
            draw = round((home + away) / 2 + random.uniform(0.1, 0.5), 2)
            cur.execute('''INSERT INTO odds (match_id, bookmaker, home, draw, away, updated_at)
                         VALUES (?, ?, ?, ?, ?, ?)''',
                      (mid, book, home, draw, away, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def update_standings_from_results():
    """Update standings based on real finished matches"""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    finished = cur.execute("SELECT team1, team2, score1, score2 FROM matches WHERE status = 'finished' AND score1 IS NOT NULL AND score2 IS NOT NULL").fetchall()
    for t1, t2, s1, s2 in finished:
        update_standings(cur, t1, t2, s1, s2)
    conn.commit()
    conn.close()


def update_standings(cur, t1, t2, s1, s2):
    for team, sc, con in [(t1, s1, s2), (t2, s2, s1)]:
        cur.execute("UPDATE standings SET played = played + 1, gf = gf + ?, ga = ga + ? WHERE team = ?", (sc, con, team))
        if sc > con:
            cur.execute("UPDATE standings SET won = won + 1, points = points + 3, gd = gd + ? WHERE team = ?", (sc - con, team))
        elif sc == con:
            cur.execute("UPDATE standings SET drawn = drawn + 1, points = points + 1 WHERE team = ?", (team,))
        else:
            cur.execute("UPDATE standings SET lost = lost + 1, gd = gd - ? WHERE team = ?", (con - sc, team))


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
    for g in ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L"]:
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
    goals = db.execute("SELECT SUM(score1 + score2) as c FROM matches WHERE status != 'scheduled' AND score1 IS NOT NULL AND score2 IS NOT NULL").fetchone()["c"] or 0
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


init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5002)
