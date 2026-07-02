from flask import Flask, render_template, jsonify, request
from datetime import datetime
import sqlite3
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus, urlparse
from pathlib import Path
import random
import time

app = Flask(__name__)
DB_FILE = Path("service_finder/finder.db")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
}


def init_db():
    DB_FILE.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS providers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, handle TEXT, service_type TEXT, location TEXT,
        phone TEXT, email TEXT, website TEXT, instagram_url TEXT,
        bio TEXT, services TEXT, address TEXT, rating REAL,
        source TEXT, found_at TEXT, contacted INTEGER DEFAULT 0
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, value TEXT
    )''')
    c.execute('''INSERT OR IGNORE INTO settings (key, value) VALUES ('phone', '')''')
    c.execute('''INSERT OR IGNORE INTO settings (key, value) VALUES ('callmebot_key', '')''')
    c.execute('''INSERT OR IGNORE INTO settings (key, value) VALUES ('default_location', 'Lagos')''')
    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def extract_phone(text):
    """Extract Nigerian or international phone numbers from text"""
    if not text:
        return None
    # Nigerian patterns: +234, 080, 070, 090, 081, 091
    patterns = [
        r'(?:\+234|0)[78901]\d{9}',
        r'(?:\+234)[\s\-]?[78901]\d{9}',
        r'(?:\+234\s?)[78901]\d{9}',
        r'(?:234)[\s\-]?[78901]\d{9}',
        r'\b0[78901]\d{9}\b',
        r'\b\+234\d{10}\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, text.replace(" ", "").replace("-", ""))
        if match:
            num = match.group()
            # Normalize to +234
            if num.startswith("0") and len(num) == 11:
                num = "+234" + num[1:]
            elif num.startswith("234") and len(num) == 13:
                num = "+" + num
            return num
    return None


def extract_email(text):
    if not text:
        return None
    match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    return match.group() if match else None


def search_providers(service_type, location):
    """Search for Instagram-based service providers via web search"""
    providers = []
    
    # Try multiple search strategies
    queries = [
        f"site:instagram.com {service_type} {location}",
        f"{service_type} {location} instagram phone",
        f"{service_type} {location} contact whatsapp",
    ]
    
    seen_handles = set()
    
    for query in queries:
        try:
            # Use DuckDuckGo Lite (no JS, easy to scrape)
            url = f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}"
            resp = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(resp.text, "html.parser")
            
            results = soup.find_all("a", class_="result-link")
            
            for link in results[:15]:
                href = link.get("href", "")
                text = link.get_text(strip=True)
                
                # Check if it's an Instagram profile
                if "instagram.com" in href and "/p/" not in href and "/reel/" not in href and "/stories/" not in href:
                    parsed = urlparse(href)
                    path = parsed.path.strip("/").split("/")[0]
                    if path and path not in seen_handles and len(path) > 2 and not path.startswith("explore"):
                        seen_handles.add(path)
                        
                        # Get snippet
                        snippet = ""
                        parent = link.find_parent("tr")
                        if parent:
                            snippet_td = parent.find_next_sibling("tr")
                            if snippet_td:
                                snippet = snippet_td.get_text(strip=True)
                        
                        # Try to fetch Instagram page for bio
                        bio = snippet
                        phone = extract_phone(snippet + " " + text)
                        
                        # Try to get more info from the IG page
                        if not phone:
                            try:
                                ig_resp = requests.get(f"https://www.instagram.com/{path}/", headers=HEADERS, timeout=10)
                                ig_text = ig_resp.text
                                phone = extract_phone(ig_text)
                                if not bio or len(bio) < 20:
                                    # Extract meta description or og:description
                                    meta_match = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', ig_text)
                                    if meta_match:
                                        bio = meta_match.group(1)
                            except Exception:
                                pass
                        
                        # Build name from handle
                        name = path.replace(".", " ").replace("_", " ").title()
                        
                        providers.append({
                            "name": name,
                            "handle": path,
                            "instagram_url": f"https://www.instagram.com/{path}/",
                            "phone": phone,
                            "email": extract_email(snippet),
                            "bio": bio[:200] if bio else "",
                            "service_type": service_type,
                            "location": location,
                            "source": "instagram_web",
                            "found_at": datetime.now().isoformat()
                        })
            
            time.sleep(1)  # Be polite
        except Exception as e:
            print(f"Search error for query '{query}': {e}")
            continue
    
    # Also try Google search via a simple HTML endpoint if available
    if not providers:
        try:
            # Bing web search (often easier to scrape)
            bing_url = f"https://www.bing.com/search?q={quote_plus(f'{service_type} {location} instagram')}&count=20"
            resp = requests.get(bing_url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(resp.text, "html.parser")
            
            for li in soup.find_all("li", class_="b_algo"):
                a = li.find("a")
                if not a:
                    continue
                href = a.get("href", "")
                if "instagram.com" in href:
                    parsed = urlparse(href)
                    path = parsed.path.strip("/").split("/")[0]
                    if path and path not in seen_handles:
                        seen_handles.add(path)
                        text = a.get_text(strip=True)
                        snippet = li.get_text(strip=True)
                        
                        providers.append({
                            "name": text[:50] or path.title(),
                            "handle": path,
                            "instagram_url": f"https://www.instagram.com/{path}/",
                            "phone": extract_phone(snippet),
                            "email": extract_email(snippet),
                            "bio": snippet[:200],
                            "service_type": service_type,
                            "location": location,
                            "source": "bing",
                            "found_at": datetime.now().isoformat()
                        })
        except Exception as e:
            print(f"Bing search error: {e}")
    
    return providers


def send_whatsapp_clicktochat(phone, message):
    """Generate a WhatsApp click-to-chat link"""
    encoded = quote_plus(message)
    return f"https://wa.me/{phone}?text={encoded}"


def send_via_callmebot(api_key, phone, message):
    """Send message via CallMeBot free WhatsApp API"""
    try:
        url = f"https://api.callmebot.com/whatsapp.php?phone={phone}&text={quote_plus(message)}&apikey={api_key}"
        resp = requests.get(url, timeout=15)
        return resp.status_code == 200
    except Exception as e:
        print(f"CallMeBot error: {e}")
        return False


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/search", methods=["POST"])
def search():
    data = request.get_json()
    service = data.get("service", "").strip()
    location = data.get("location", "").strip()
    
    if not service or not location:
        return jsonify({"error": "Service and location are required"}), 400
    
    providers = search_providers(service, location)
    
    # Save to DB
    db = get_db()
    for p in providers:
        db.execute('''INSERT OR IGNORE INTO providers 
            (name, handle, service_type, location, phone, email, instagram_url, bio, source, found_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (p["name"], p["handle"], p["service_type"], p["location"], 
             p["phone"], p["email"], p["instagram_url"], p["bio"], p["source"], p["found_at"]))
    db.commit()
    db.close()
    
    return jsonify({"providers": providers, "count": len(providers)})


@app.route("/api/history")
def history():
    db = get_db()
    rows = db.execute("SELECT * FROM providers ORDER BY found_at DESC LIMIT 100").fetchall()
    db.close()
    return jsonify({"providers": [dict(r) for r in rows]})


@app.route("/api/whatsapp/send", methods=["POST"])
def send_whatsapp():
    data = request.get_json()
    providers = data.get("providers", [])
    
    db = get_db()
    phone = db.execute("SELECT value FROM settings WHERE key = 'phone'").fetchone()
    api_key = db.execute("SELECT value FROM settings WHERE key = 'callmebot_key'").fetchone()
    db.close()
    
    user_phone = phone["value"] if phone else ""
    user_key = api_key["value"] if api_key else ""
    
    if not user_phone:
        return jsonify({"error": "Please set your WhatsApp phone number in settings first"}), 400
    
    # Build message
    lines = [f"🔍 *Service Provider Results*", f"Found {len(providers)} providers:\n"]
    for i, p in enumerate(providers, 1):
        lines.append(f"*{i}. {p['name']}*")
        lines.append(f"📍 Instagram: {p['instagram_url']}")
        if p.get("phone"):
            lines.append(f"📞 Phone: {p['phone']}")
        if p.get("bio"):
            lines.append(f"📝 {p['bio'][:100]}")
        lines.append("")
    
    message = "\n".join(lines)
    
    # If CallMeBot key is set, send via API
    if user_key:
        success = send_via_callmebot(user_key, user_phone, message)
        if success:
            return jsonify({"success": True, "method": "callmebot", "message": message})
    
    # Otherwise return click-to-chat link
    chat_link = send_whatsapp_clicktochat(user_phone, message)
    return jsonify({"success": True, "method": "click-to-chat", "link": chat_link, "message": message})


@app.route("/api/settings", methods=["GET", "POST"])
def settings():
    db = get_db()
    if request.method == "POST":
        data = request.get_json()
        for key in ["phone", "callmebot_key", "default_location"]:
            if key in data:
                db.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, data[key]))
        db.commit()
    
    rows = db.execute("SELECT * FROM settings").fetchall()
    db.close()
    return jsonify({"settings": {r["key"]: r["value"] for r in rows}})


@app.route("/api/contact/<int:provider_id>", methods=["POST"])
def mark_contacted(provider_id):
    db = get_db()
    db.execute("UPDATE providers SET contacted = 1 WHERE id = ?", (provider_id,))
    db.commit()
    db.close()
    return jsonify({"success": True})


init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5003)
