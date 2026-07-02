from flask import Flask, render_template, jsonify
from datetime import datetime, date
import sqlite3
from pathlib import Path

app = Flask(__name__)
DB_FILE = Path("worldcup_agent/worldcup.db")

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

REAL_MATCHES = [
    ("A", "Mexico", "South Africa", "2026-06-11", "15:00", "Estadio Azteca", 2, 0, "finished"),
    ("A", "South Korea", "Czech Republic", "2026-06-11", "22:00", "MetLife Stadium", 2, 1, "finished"),
    ("A", "Mexico", "South Korea", "2026-06-18", "21:00", "Estadio Azteca", 1, 0, "finished"),
    ("A", "Czech Republic", "South Africa", "2026-06-18", "12:00", "MetLife Stadium", 1, 1, "finished"),
    ("A", "Mexico", "Czech Republic", "2026-06-25", "20:00", "Estadio Azteca", None, None, "scheduled"),
    ("A", "South Korea", "South Africa", "2026-06-25", "17:00", "MetLife Stadium", None, None, "scheduled"),

    ("B", "USA", "Paraguay", "2026-06-12", "21:00", "AT&T Stadium", 4, 1, "finished"),
    ("B", "Australia", "Turkey", "2026-06-12", "15:00", "SoFi Stadium", 2, 0, "finished"),
    ("B", "USA", "Australia", "2026-06-19", "15:00", "AT&T Stadium", 2, 0, "finished"),
    ("B", "Paraguay", "Turkey", "2026-06-19", "18:00", "SoFi Stadium", 1, 2, "finished"),
    ("B", "USA", "Turkey", "2026-06-25", "14:00", "AT&T Stadium", None, None, "scheduled"),
    ("B", "Paraguay", "Australia", "2026-06-25", "17:00", "SoFi Stadium", None, None, "scheduled"),

    ("C", "Canada", "Bosnia & Herzegovina", "2026-06-12", "15:00", "BC Place", 1, 1, "finished"),
    ("C", "Qatar", "Switzerland", "2026-06-13", "15:00", "Gillette Stadium", 1, 1, "finished"),
    ("C", "Canada", "Qatar", "2026-06-18", "18:00", "BC Place", 2, 6, "finished"),
    ("C", "Switzerland", "Bosnia & Herzegovina", "2026-06-18", "21:00", "Gillette Stadium", 4, 1, "finished"),
    ("C", "Canada", "Switzerland", "2026-06-25", "20:00", "BC Place", None, None, "scheduled"),
    ("C", "Qatar", "Bosnia & Herzegovina", "2026-06-25", "17:00", "Gillette Stadium", None, None, "scheduled"),

    ("D", "Brazil", "Morocco", "2026-06-13", "18:00", "NRG Stadium", 1, 1, "finished"),
    ("D", "Haiti", "Scotland", "2026-06-13", "21:00", "Mercedes-Benz Stadium", 0, 1, "finished"),
    ("D", "Brazil", "Haiti", "2026-06-19", "20:30", "NRG Stadium", 3, 0, "finished"),
    ("D", "Scotland", "Morocco", "2026-06-19", "18:00", "Mercedes-Benz Stadium", 0, 1, "finished"),
    ("D", "Brazil", "Scotland", "2026-06-25", "14:00", "NRG Stadium", None, None, "scheduled"),
    ("D", "Morocco", "Haiti", "2026-06-25", "17:00", "Mercedes-Benz Stadium", None, None, "scheduled"),

    ("E", "Germany", "Curacao", "2026-06-14", "13:00", "Lumen Field", 7, 1, "finished"),
    ("E", "Ivory Coast", "Ecuador", "2026-06-14", "16:00", "Levi's Stadium", 1, 0, "finished"),
    ("E", "Germany", "Ivory Coast", "2026-06-20", "16:00", "Lumen Field", 2, 1, "finished"),
    ("E", "Curacao", "Ecuador", "2026-06-20", "20:00", "Levi's Stadium", 0, 0, "finished"),
    ("E", "Germany", "Ecuador", "2026-06-26", "14:00", "Lumen Field", None, None, "scheduled"),
    ("E", "Curacao", "Ivory Coast", "2026-06-26", "17:00", "Levi's Stadium", None, None, "scheduled"),

    ("F", "Netherlands", "Japan", "2026-06-14", "16:00", "SoFi Stadium", 2, 2, "finished"),
    ("F", "Sweden", "Tunisia", "2026-06-14", "22:00", "Allegiant Stadium", 5, 1, "finished"),
    ("F", "Netherlands", "Sweden", "2026-06-20", "13:00", "SoFi Stadium", 5, 1, "finished"),
    ("F", "Tunisia", "Japan", "2026-06-21", "00:00", "Allegiant Stadium", 0, 4, "finished"),
    ("F", "Netherlands", "Tunisia", "2026-06-26", "17:00", "SoFi Stadium", None, None, "scheduled"),
    ("F", "Sweden", "Japan", "2026-06-26", "20:00", "Allegiant Stadium", None, None, "scheduled"),

    ("G", "Belgium", "Egypt", "2026-06-15", "15:00", "MetLife Stadium", 1, 1, "finished"),
    ("G", "Iran", "New Zealand", "2026-06-15", "21:00", "Hard Rock Stadium", 2, 2, "finished"),
    ("G", "Belgium", "Iran", "2026-06-21", "15:00", "MetLife Stadium", 0, 0, "finished"),
    ("G", "Egypt", "New Zealand", "2026-06-21", "21:00", "Hard Rock Stadium", 3, 1, "finished"),
    ("G", "Belgium", "New Zealand", "2026-06-26", "14:00", "MetLife Stadium", None, None, "scheduled"),
    ("G", "Egypt", "Iran", "2026-06-26", "20:00", "Hard Rock Stadium", None, None, "scheduled"),

    ("H", "Spain", "Cape Verde", "2026-06-15", "12:00", "Gillette Stadium", 0, 0, "finished"),
    ("H", "Saudi Arabia", "Uruguay", "2026-06-15", "18:00", "BC Place", 1, 1, "finished"),
    ("H", "Spain", "Saudi Arabia", "2026-06-21", "12:00", "Gillette Stadium", 4, 0, "finished"),
    ("H", "Uruguay", "Cape Verde", "2026-06-21", "18:00", "BC Place", 2, 2, "finished"),
    ("H", "Spain", "Uruguay", "2026-06-26", "17:00", "Gillette Stadium", None, None, "scheduled"),
    ("H", "Saudi Arabia", "Cape Verde", "2026-06-26", "20:00", "BC Place", None, None, "scheduled"),

    ("I", "Argentina", "Algeria", "2026-06-16", "21:00", "AT&T Stadium", 3, 0, "finished"),
    ("I", "Austria", "Jordan", "2026-06-17", "00:00", "Mercedes-Benz Stadium", 3, 1, "finished"),
    ("I", "Argentina", "Austria", "2026-06-22", "13:00", "AT&T Stadium", None, None, "scheduled"),
    ("I", "Jordan", "Algeria", "2026-06-22", "23:00", "Mercedes-Benz Stadium", None, None, "scheduled"),
    ("I", "Argentina", "Jordan", "2026-06-27", "14:00", "AT&T Stadium", None, None, "scheduled"),
    ("I", "Algeria", "Austria", "2026-06-27", "17:00", "Mercedes-Benz Stadium", None, None, "scheduled"),

    ("J", "France", "Senegal", "2026-06-16", "15:00", "SoFi Stadium", 3, 1, "finished"),
    ("J", "Iraq", "Norway", "2026-06-16", "18:00", "Allegiant Stadium", 1, 4, "finished"),
    ("J", "France", "Iraq", "2026-06-22", "17:00", "SoFi Stadium", None, None, "scheduled"),
    ("J", "Norway", "Senegal", "2026-06-22", "20:00", "Allegiant Stadium", None, None, "scheduled"),
    ("J", "France", "Norway", "2026-06-27", "17:00", "SoFi Stadium", None, None, "scheduled"),
    ("J", "Senegal", "Iraq", "2026-06-27", "20:00", "Allegiant Stadium", None, None, "scheduled"),

    ("K", "Portugal", "D.R. Congo", "2026-06-17", "13:00", "MetLife Stadium", 1, 1, "finished"),
    ("K", "Colombia", "Uzbekistan", "2026-06-17", "22:00", "Hard Rock Stadium", 3, 1, "finished"),
    ("K", "Portugal", "Colombia", "2026-06-23", "13:00", "MetLife Stadium", None, None, "scheduled"),
    ("K", "D.R. Congo", "Uzbekistan", "2026-06-23", "16:00", "Hard Rock Stadium", None, None, "scheduled"),
    ("K", "Portugal", "Uzbekistan", "2026-06-27", "20:00", "MetLife Stadium", None, None, "scheduled"),
    ("K", "D.R. Congo", "Colombia", "2026-06-27", "23:00", "Hard Rock Stadium", None, None, "scheduled"),

    ("L", "England", "Croatia", "2026-06-17", "16:00", "AT&T Stadium", 4, 2, "finished"),
    ("L", "Ghana", "Panama", "2026-06-17", "19:00", "Gillette Stadium", 1, 0, "finished"),
    ("L", "England", "Ghana", "2026-06-23", "16:00", "AT&T Stadium", None, None, "scheduled"),
    ("L", "Croatia", "Panama", "2026-06-23", "19:00", "Gillette Stadium", None, None, "scheduled"),
    ("L", "England", "Panama", "2026-06-27", "14:00", "AT&T Stadium", None, None, "scheduled"),
    ("L", "Croatia", "Ghana", "2026-06-27", "17:00", "Gillette Stadium", None, None, "scheduled"),
]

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
        winner TEXT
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
    conn.commit()
    conn.close()
    seed_data()


def seed_data():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    if cur.execute("SELECT COUNT(*) FROM matches").fetchone()[0] > 0:
        conn.close()
        return

    team_codes = {name: code for grp, teams in TEAMS.items() for name, code in teams}

    for idx, (g, t1, t2, d, t, v, s1, s2, status) in enumerate(REAL_MATCHES, 1):
        c1 = team_codes.get(t1, "UNK")
        c2 = team_codes.get(t2, "UNK")
        winner = None
        if status == "finished" and s1 is not None and s2 is not None:
            if s1 > s2: winner = t1
            elif s2 > s1: winner = t2
            else: winner = "draw"
        cur.execute('''INSERT INTO matches (match_id, group_name, team1, code1, team2, code2, match_date, match_time, venue, status, score1, score2, winner)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (f"WC26-{idx:03d}", g, t1, c1, t2, c2, d, t, v, status, s1, s2, winner))

    for g, teams in TEAMS.items():
        for name, code in teams:
            cur.execute('''INSERT INTO standings (group_name, team, code) VALUES (?, ?, ?)''', (g, name, code))

    for p, t, c, g, a in REAL_SCORERS:
        cur.execute('''INSERT INTO scorers (player, team, code, goals, assists) VALUES (?, ?, ?, ?, ?)''', (p, t, c, g, a))

    conn.commit()
    conn.close()
    update_standings_from_results()


def update_standings_from_results():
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


@app.route("/api/stats")
def stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) as c FROM matches").fetchone()["c"]
    finished = db.execute("SELECT COUNT(*) as c FROM matches WHERE status = 'finished'").fetchone()["c"]
    live = db.execute("SELECT COUNT(*) as c FROM matches WHERE status = 'live'").fetchone()["c"]
    goals = db.execute("SELECT SUM(score1 + score2) as c FROM matches WHERE status != 'scheduled' AND score1 IS NOT NULL AND score2 IS NOT NULL").fetchone()["c"] or 0
    db.close()
    return jsonify({
        "total_matches": total,
        "finished": finished,
        "live": live,
        "upcoming": total - finished - live,
        "total_goals": goals
    })


init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5002)
