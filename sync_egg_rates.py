import json
import os
from datetime import datetime, timezone, timedelta
import requests

OUTPUT_FILE = "data/egg_rates.json"
IST = timezone(timedelta(hours=5, minutes=30))
EGG_API_URL = os.environ.get("EGG_API_URL", "").strip()

def load_existing_data():
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None

def fetch_live_egg_rates():
    if not EGG_API_URL:
        raise ValueError("EGG_API_URL secret is not configured")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    response = requests.get(EGG_API_URL, headers=headers, timeout=20)
    response.raise_for_status()
    raw = response.json()

    zones = {}
    records = raw.get("data", raw) if isinstance(raw, dict) else raw
    if not isinstance(records, list) or len(records) == 0:
        raise ValueError("Empty data received from egg source")

    for row in records:
        state = str(row.get("state", "")).strip()
        city = str(row.get("city", row.get("zone", ""))).strip()
        per_100 = float(row.get("per_100") or row.get("rate_100") or 0)
        if not (state and city) or per_100 == 0:
            continue
        per_egg = round(per_100 / 100.0, 2)
        per_tray = round(per_egg * 30)
        change = round(float(row.get("change", 0)))
        zones.setdefault(state, {})[city] = {
            "per_egg": per_egg,
            "per_100": round(per_100),
            "per_tray": per_tray,
            "change": change
        }

    if not zones:
        raise ValueError("No valid zone-wise egg records parsed")

    return {
        "updated_at": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"),
        "source": "NECC (e2necc.com)",
        "zones": dict(sorted(zones.items()))
    }

def main():
    os.makedirs("data", exist_ok=True)
    try:
        data = fetch_live_egg_rates()
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Successfully updated {OUTPUT_FILE} with {len(data['zones'])} states.")
    except Exception as e:
        print(f"Fetch failed ({e}). Keeping existing cached JSON safe.")
        existing = load_existing_data()
        if existing:
            print(f"Backup safe: retaining cached egg rates from {existing.get('updated_at', 'unknown')}.")
        else:
            print("No existing backup file found.")

if __name__ == "__main__":
    main()
