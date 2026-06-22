from flask import Flask, render_template, jsonify, request
from datetime import datetime, timedelta
import sqlite3
import random
import json
from pathlib import Path

app = Flask(__name__)
DB_FILE = Path("client_agent/leads.db")

# Outreach templates engine
TEMPLATES = {
    "email": {
        "default": [
            "Hi {name},\n\nI came across {business} and was impressed by {compliment}.\n\nI help {industry} businesses like yours {outcome}. Recently, I helped a similar business {result}.\n\nWould you be open to a quick 10-minute chat this week to see if there's a fit?\n\nBest,\n{my_name}",
            "Subject: Quick idea for {business}\n\nHi {name},\n\nI noticed {business} {pain_observation}. I specialize in fixing exactly that for {industry} businesses.\n\n{case_line}\n\nCan I send over a 2-minute loom video showing how I'd approach {business} specifically?\n\nCheers,\n{my_name}",
            "Hi {name},\n\nMost {industry} owners I speak with tell me their biggest headache is {pain_point}.\n\nI built a system that {outcome}. No fluff, just results.\n\nWorth a 10-minute call to see how it applies to {business}?\n\n{my_name}"
        ]
    },
    "linkedin": {
        "default": [
            "Hi {name}, love what {business} is doing in the {industry} space. I help similar businesses {outcome}. Would love to connect and share a quick idea that worked for a competitor of yours.",
            "Hey {name}, saw {business} online — {compliment}. Quick question: are you currently looking to {desired_outcome}? I have a framework that might help. Open to a brief chat?",
            "{name}, I specialize in helping {industry} businesses solve {pain_point}. Not pitching — just genuinely curious if that's a current priority for {business}. If yes, happy to share a case study."
        ]
    },
    "whatsapp": {
        "default": [
            "Hi {name}, this is {my_name}. I came across {business} and I help {industry} businesses {outcome}. Quick question: are you open to new strategies for {pain_point} this quarter?",
            "Hey {name}! {my_name} here. I work with {industry} owners to {outcome}. I have a case study from a business similar to {business} — worth a 5-min voice note?",
            "Hi {name}, not sure if this is relevant, but I help {industry} businesses fix {pain_point}. Would a quick chat about {business} be useful, or should I circle back next month?"
        ]
    }
}

INDUSTRY_OUTCOMES = {
    "restaurant": ["attract 30% more customers through digital marketing", "automate bookings and reduce no-shows", "build a loyal customer base with zero ad spend"],
    "salon": ["fill empty appointment slots with automated reminders", "increase repeat bookings by 40%", "build a personal brand that clients rave about"],
    "e-commerce": ["reduce cart abandonment and boost conversions", "automate customer support and save 10+ hours/week", "scale ads profitably without burning budget"],
    "coaching": ["generate qualified leads on autopilot", "build a high-ticket funnel that converts", "create content that positions you as the go-to expert"],
    "tech": ["ship features faster with AI-assisted development", "reduce cloud infrastructure costs by 30%", "automate QA and deployment pipelines"],
    "default": ["save 10+ hours per week through automation", "attract better clients without cold calling", "build systems that scale without hiring more staff"]
}

PAIN_OBSERVATIONS = {
    "restaurant": ["isn't showing up on Google Maps when locals search for food", "has empty tables during weekdays", "is getting beat by new spots with better Instagram presence"],
    "salon": ["is losing clients to cheaper chains nearby", "has gaps in the schedule that cost money every day", "relies only on walk-ins instead of bookings"],
    "e-commerce": ["is getting traffic but no sales", "has customers asking the same questions repeatedly", "is spending on ads without seeing ROAS"],
    "coaching": ["is posting content but not getting discovery calls", "has followers but no paying clients", "is trading time for money with no productized offers"],
    "tech": ["is spending too much time on repetitive bugs", "has deployment processes that break weekly", "is struggling to keep up with feature requests"],
    "default": ["could be growing faster with the right systems", "is losing time to repetitive tasks that could be automated", "has potential but lacks a clear digital strategy"]
}

COMPLIMENTS = [
    "has a really strong brand presence",
    "clearly puts customer experience first",
    "is doing something fresh in the market",
    "has built impressive loyalty with customers",
    "stands out from competitors in the area"
]

CASE_LINES = [
    "I just helped a similar business double their inbound leads in 6 weeks.",
    "One of my clients in the same niche saw a 3x return within the first month.",
    "I recently worked with a business like yours and freed up 15 hours of admin time per week.",
    "A similar client of mine went from 10 to 50 qualified leads per month using this approach."
]

def init_db():
    DB_FILE.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        business_name TEXT,
        industry TEXT,
        website TEXT,
        contact TEXT,
        pain_point TEXT,
        notes TEXT,
        status TEXT DEFAULT 'new',
        priority TEXT DEFAULT 'medium',
        created_at TEXT,
        last_contact TEXT,
        next_followup TEXT,
        my_name TEXT DEFAULT 'Me',
        my_service TEXT DEFAULT 'help businesses grow'
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS outreach (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lead_id INTEGER,
        channel TEXT,
        message TEXT,
        sent_at TEXT,
        response_status TEXT DEFAULT 'pending'
    )''')
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def generate_outreach(lead, channel="email"):
    industry = lead.get("industry", "default").lower()
    if industry not in INDUSTRY_OUTCOMES:
        industry = "default"
    
    outcome = random.choice(INDUSTRY_OUTCOMES[industry])
    pain_obs = random.choice(PAIN_OBSERVATIONS[industry])
    compliment = random.choice(COMPLIMENTS)
    case_line = random.choice(CASE_LINES)
    
    templates = TEMPLATES.get(channel, TEMPLATES["email"])
    base = random.choice(templates["default"])
    
    pain = lead.get("pain_point", "wasting time on manual tasks")
    if not pain or pain.strip() == "":
        pain = "wasting time on manual tasks"
    
    desired = outcome.replace("help ", "").replace("build ", "building ").replace("automate ", "automating ")
    
    msg = base.format(
        name=lead.get("name", "there").split()[0],
        business=lead.get("business_name", "your business"),
        industry=industry,
        compliment=compliment,
        outcome=outcome,
        result="save 10+ hours/week and increase revenue by 20%",
        pain_point=pain,
        pain_observation=pain_obs,
        case_line=case_line,
        desired_outcome=desired,
        my_name=lead.get("my_name", "Me")
    )
    return msg

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/leads", methods=["GET", "POST"])
def leads():
    db = get_db()
    if request.method == "POST":
        data = request.get_json()
        now = datetime.now().isoformat()
        c = db.execute('''INSERT INTO leads 
            (name, business_name, industry, website, contact, pain_point, notes, status, priority, created_at, my_name, my_service)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (data.get("name"), data.get("business_name"), data.get("industry"), data.get("website"),
             data.get("contact"), data.get("pain_point"), data.get("notes"), data.get("status", "new"),
             data.get("priority", "medium"), now, data.get("my_name", "Me"), data.get("my_service", "help businesses grow")))
        db.commit()
        lead_id = c.lastrowid
        db.close()
        return jsonify({"success": True, "id": lead_id})
    else:
        rows = db.execute("SELECT * FROM leads ORDER BY created_at DESC").fetchall()
        db.close()
        return jsonify({"leads": [dict(r) for r in rows]})

@app.route("/api/leads/<int:lead_id>", methods=["PUT", "DELETE"])
def lead_detail(lead_id):
    db = get_db()
    if request.method == "DELETE":
        db.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
        db.commit()
        db.close()
        return jsonify({"success": True})
    else:
        data = request.get_json()
        fields = []
        values = []
        for key in ["name", "business_name", "industry", "website", "contact", "pain_point", "notes", "status", "priority", "my_name", "my_service", "last_contact", "next_followup"]:
            if key in data:
                fields.append(f"{key} = ?")
                values.append(data[key])
        if fields:
            values.append(lead_id)
            db.execute(f"UPDATE leads SET {', '.join(fields)} WHERE id = ?", values)
            db.commit()
        row = db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        db.close()
        return jsonify({"success": True, "lead": dict(row) if row else None})

@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.get_json()
    lead = data.get("lead", {})
    channel = data.get("channel", "email")
    message = generate_outreach(lead, channel)
    return jsonify({"message": message, "channel": channel})

@app.route("/api/stats")
def stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) as c FROM leads").fetchone()["c"]
    by_status = db.execute("SELECT status, COUNT(*) as c FROM leads GROUP BY status").fetchall()
    contacted = db.execute("SELECT COUNT(*) as c FROM outreach WHERE sent_at IS NOT NULL").fetchone()["c"]
    pending_followup = db.execute("SELECT COUNT(*) as c FROM leads WHERE next_followup IS NOT NULL AND next_followup <= ?", (datetime.now().isoformat(),)).fetchone()["c"]
    db.close()
    return jsonify({
        "total_leads": total,
        "total_contacted": contacted,
        "pending_followups": pending_followup,
        "by_status": {r["status"]: r["c"] for r in by_status}
    })

@app.route("/api/outreach", methods=["POST"])
def log_outreach():
    data = request.get_json()
    db = get_db()
    now = datetime.now().isoformat()
    db.execute("INSERT INTO outreach (lead_id, channel, message, sent_at) VALUES (?, ?, ?, ?)",
               (data["lead_id"], data["channel"], data["message"], now))
    db.execute("UPDATE leads SET last_contact = ? WHERE id = ?", (now, data["lead_id"]))
    # Set next followup to 3 days later
    followup = (datetime.now() + timedelta(days=3)).isoformat()
    db.execute("UPDATE leads SET next_followup = ? WHERE id = ?", (followup, data["lead_id"]))
    db.commit()
    db.close()
    return jsonify({"success": True})

@app.route("/api/outreach/<int:lead_id>")
def get_outreach(lead_id):
    db = get_db()
    rows = db.execute("SELECT * FROM outreach WHERE lead_id = ? ORDER BY sent_at DESC", (lead_id,)).fetchall()
    db.close()
    return jsonify({"outreach": [dict(r) for r in rows]})

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5001)
