import json
import os
from datetime import datetime, timezone, timedelta
import requests

OUTPUT_FILE = "data/broiler_rates.json"
IST = timezone(timedelta(hours=5, minutes=30))
PRIMARY_API_URL = os.environ.get("BROILER_API_URL", "").strip()

def load_existing_data():
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None

def fetch_primary_broiler_rates():
    if not PRIMARY_API_URL:
        raise ValueError("BROILER_API_URL secret is not configured")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    response = requests.get(PRIMARY_API_URL, headers=headers, timeout=20)
    response.raise_for_status()
    raw = response.json()

    zones = {}
    records = raw.get("data", raw) if isinstance(raw, dict) else raw
    if not isinstance(records, list) or len(records) == 0:
        raise ValueError("Empty data received from broiler source")

    for row in records:
        state = str(row.get("state", "")).strip()
        city = str(row.get("city", row.get("market", ""))).strip()
        lifting = row.get("lifting_rate") or row.get("lifting") or 0
        wholesale = row.get("wholesale_rate") or row.get("wholesale") or 0
        retail = row.get("retail_rate") or row.get("retail") or 0
        category = str(row.get("category", "Medium/Big")).strip()
        if not (state and city) or lifting == 0:
            continue
        zones.setdefault(state, {})[city] = {
            "lifting": round(float(lifting)),
            "wholesale": round(float(wholesale)) if wholesale else round(float(lifting) + 15),
            "retail": round(float(retail)) if retail else round(float(lifting) + 65),
            "category": category
        }

    if not zones:
        raise ValueError("No valid zone-wise broiler records parsed")

    return {
        "updated_at": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"),
        "source": "All-India Broiler Lifting Rates",
        "zones": dict(sorted(zones.items()))
    }

def main():
    os.makedirs("data", exist_ok=True)
    try:
        data = fetch_primary_broiler_rates()
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Successfully updated {OUTPUT_FILE} with {len(data['zones'])} states.")
    except Exception as e:
        print(f"Primary fetch failed ({e}). Keeping existing backup JSON safe.")
        existing = load_existing_data()
        if existing:
            print(f"Backup safe: retaining cached rates from {existing.get('updated_at', 'unknown')}.")
        else:
            print("No existing backup file found. Please verify source endpoint manually.")

if __name__ == "__main__":
    main()
