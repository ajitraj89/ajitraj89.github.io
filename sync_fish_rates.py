import json
import os
from datetime import datetime, timezone, timedelta
import requests

OUTPUT_FILE = "data/fish_rates.json"
IST = timezone(timedelta(hours=5, minutes=30))
FMPIS_DASHBOARD_API = "https://fmpisnfdb.in/api/prices/latest"

def load_existing_data():
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None

def fetch_live_fmpis():
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    response = requests.get(FMPIS_DASHBOARD_API, headers=headers, timeout=20)
    response.raise_for_status()
    raw = response.json()

    zones = {}
    records = raw.get("data", raw) if isinstance(raw, dict) else raw
    if not isinstance(records, list) or len(records) == 0:
        raise ValueError("Empty data received from FMPIS")

    for row in records:
        state = str(row.get("state", "")).strip()
        market = str(row.get("market", row.get("district", ""))).strip()
        species = str(row.get("species", row.get("fish_name", ""))).strip()
        wholesale = row.get("wholesale_price") or row.get("min_price") or 0
        retail = row.get("retail_price") or row.get("max_price") or 0
        if not (state and market and species):
            continue
        if wholesale == 0 and retail == 0:
            continue
        zones.setdefault(state, {}).setdefault(market, {})[species] = {
            "wholesale": round(float(wholesale)),
            "retail": round(float(retail))
        }

    if not zones:
        raise ValueError("No valid zone-wise records parsed")

    return {
        "updated_at": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"),
        "source": "NFDB FMPIS",
        "zones": dict(sorted(zones.items()))
    }

def main():
    os.makedirs("data", exist_ok=True)
    try:
        data = fetch_live_fmpis()
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Successfully updated {OUTPUT_FILE} with {len(data['zones'])} states.")
    except Exception as e:
        print(f"Fetch failed ({e}). Keeping existing cached JSON safe.")
        if not load_existing_data():
            print("No existing file found. Please verify FMPIS endpoint manually.")

if __name__ == "__main__":
    main()
