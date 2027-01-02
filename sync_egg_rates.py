import json
import os
from datetime import datetime, timezone, timedelta
import requests
from bs4 import BeautifulSoup

OUTPUT_FILE = "data/egg_rates.json"
IST = timezone(timedelta(hours=5, minutes=30))
NECC_URL = "https://www.e2necc.com/home/eggprice"

STATE_MAP = {
    "lucknow": "Uttar Pradesh", "luknow": "Uttar Pradesh", "varanasi": "Uttar Pradesh",
    "kanpur": "Uttar Pradesh", "allahabad": "Uttar Pradesh", "gorakhpur": "Uttar Pradesh",
    "patna": "Bihar", "muzaffarpur": "Bihar", "ranchi": "Jharkhand",
    "kolkata": "West Bengal", "mumbai": "Maharashtra", "pune": "Maharashtra",
    "nagpur": "Maharashtra", "bhopal": "Madhya Pradesh", "indore": "Madhya Pradesh",
    "jabalpur": "Madhya Pradesh", "barwala": "Haryana", "ludhiana": "Punjab",
    "namakkal": "Tamil Nadu", "chennai": "Tamil Nadu", "hyderabad": "Telangana",
    "warangal": "Telangana", "vijayawada": "Andhra Pradesh", "vizag": "Andhra Pradesh",
    "e.godavari": "Andhra Pradesh", "w.godavari": "Andhra Pradesh", "bengaluru": "Karnataka",
    "mysuru": "Karnataka", "hospet": "Karnataka", "raipur": "Chhattisgarh",
    "surat": "Gujarat", "ahmedabad": "Gujarat", "delhi": "Delhi",
    "ajmer": "Rajasthan", "brahmapur": "Odisha", "chittoor": "Andhra Pradesh"
}

def get_state(city_name):
    clean = city_name.lower().replace("(cc)", "").replace("(wb)", "").replace("(od)", "").strip()
    for key, state in STATE_MAP.items():
        if key in clean:
            return state
    return "Other States"

def fetch_necc_rates():
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    res = requests.get(NECC_URL, headers=headers, timeout=20)
    res.raise_for_status()

    soup = BeautifulSoup(res.text, "html.parser")
    now_ist = datetime.now(IST)
    zones = {}

    for tr in soup.find_all("tr"):
        cols = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cols) < 2:
            continue
        city = cols[0].strip()
        if not city or city in ("Name of Zone / City", "Name Of Zone / Day", "Prevailing Prices", "NECC SUGGESTED EGG PRICES"):
            continue

        valid_rates = []
        for day_idx, val in enumerate(cols[1:], start=1):
            val = val.strip()
            if val in ("", "-"):
                continue
            try:
                num = int(float(val))
                if 200 <= num <= 1200:
                    valid_rates.append((day_idx, num))
            except ValueError:
                continue

        if not valid_rates:
            continue

        latest_day, per_100 = valid_rates[-1]
        prev_100 = valid_rates[-2][1] if len(valid_rates) >= 2 else per_100
        change = per_100 - prev_100

        state = get_state(city)
        clean_city = city.replace("Luknow", "Lucknow").strip()
        per_egg = round(per_100 / 100.0, 2)
        per_tray = round(per_egg * 30, 1)

        rate_date = now_ist.replace(day=min(latest_day, 28))
        zones.setdefault(state, {})[clean_city] = {
            "per_egg": per_egg,
            "per_100": per_100,
            "per_tray": per_tray,
            "change": change,
            "date": rate_date.strftime("%Y-%m-%d"),
            "label": rate_date.strftime("%d %b %Y")
        }

    if not zones:
        raise ValueError("No egg rates parsed from NECC HTML")

    return {
        "updated_at": now_ist.strftime("%Y-%m-%d %H:%M IST"),
        "source": "NECC (e2necc.com)",
        "zones": dict(sorted(zones.items()))
    }

def main():
    os.makedirs("data", exist_ok=True)
    try:
        data = fetch_necc_rates()
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Updated {OUTPUT_FILE} with {len(data['zones'])} states.")
    except Exception as e:
        print(f"NECC fetch failed ({e}). Keeping existing data safe.")

if __name__ == "__main__":
    main()
