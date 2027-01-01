import json
import os
from datetime import datetime, timezone, timedelta
import requestsimport json
import os
from datetime import datetime, timezone, timedelta
import requests
from bs4 import BeautifulSoup

OUTPUT_FILE = "data/egg_rates.json"
IST = timezone(timedelta(hours=5, minutes=30))
NECC_URL = "https://www.e2necc.com/home/eggprice"

STATE_MAP = {
    "lucknow": "Uttar Pradesh", "luknow": "Uttar Pradesh",
    "varanasi": "Uttar Pradesh", "kanpur": "Uttar Pradesh",
    "allahabad": "Uttar Pradesh", "gorakhpur": "Uttar Pradesh",
    "patna": "Bihar", "muzaffarpur": "Bihar",
    "ranchi": "Jharkhand", "kolkata": "West Bengal",
    "mumbai": "Maharashtra", "pune": "Maharashtra", "nagpur": "Maharashtra",
    "bhopal": "Madhya Pradesh", "indore": "Madhya Pradesh", "jabalpur": "Madhya Pradesh",
    "barwala": "Haryana", "ludhiana": "Punjab",
    "namakkal": "Tamil Nadu", "chennai": "Tamil Nadu",
    "hyderabad": "Telangana", "warangal": "Telangana",
    "vijayawada": "Andhra Pradesh", "vizag": "Andhra Pradesh",
    "e.godavari": "Andhra Pradesh", "w.godavari": "Andhra Pradesh",
    "bengaluru": "Karnataka", "mysuru": "Karnataka", "hospet": "Karnataka",
    "raipur": "Chhattisgarh", "surat": "Gujarat", "ahmedabad": "Gujarat",
    "delhi": "Delhi", "ajmer": "Rajasthan"
}

def get_state(city_name):
    clean = city_name.lower().replace("(cc)", "").replace("(wb)", "").strip()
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
    fallback_iso = now_ist.strftime("%Y-%m-%d")
    fallback_label = now_ist.strftime("%d %b %Y")
    zones = {}

    for tr in soup.find_all("tr"):
        cols = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cols) >= 2:
            city = cols[0].strip()
            rate_str = cols[1].strip()
            if not city or rate_str in ("", "-", "Name of Zone / City", "Prevailing Prices"):
                continue
            try:
                per_100 = int(float(rate_str))
            except ValueError:
                continue
            if per_100 < 200 or per_100 > 1200:
                continue

            state = get_state(city)
            clean_city = city.replace("Luknow", "Lucknow").strip()
            per_egg = round(per_100 / 100.0, 2)
            per_tray = round(per_egg * 30, 1)

            zones.setdefault(state, {})[clean_city] = {
                "per_egg": per_egg,
                "per_100": per_100,
                "per_tray": per_tray,
                "change": 0,
                "date": fallback_iso,
                "label": fallback_label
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
from bs4 import BeautifulSoup

OUTPUT_FILE = "data/egg_rates.json"
IST = timezone(timedelta(hours=5, minutes=30))
NECC_URL = "https://www.e2necc.com/home/eggprice"

STATE_MAP = {
    "lucknow": "Uttar Pradesh", "luknow": "Uttar Pradesh",
    "varanasi": "Uttar Pradesh", "kanpur": "Uttar Pradesh",
    "allahabad": "Uttar Pradesh", "gorakhpur": "Uttar Pradesh",
    "patna": "Bihar", "muzaffarpur": "Bihar",
    "ranchi": "Jharkhand", "kolkata": "West Bengal",
    "mumbai": "Maharashtra", "pune": "Maharashtra", "nagpur": "Maharashtra",
    "bhopal": "Madhya Pradesh", "indore": "Madhya Pradesh", "jabalpur": "Madhya Pradesh",
    "barwala": "Haryana", "ludhiana": "Punjab",
    "namakkal": "Tamil Nadu", "chennai": "Tamil Nadu",
    "hyderabad": "Telangana", "warangal": "Telangana",
    "vijayawada": "Andhra Pradesh", "vizag": "Andhra Pradesh",
    "e.godavari": "Andhra Pradesh", "w.godavari": "Andhra Pradesh",
    "bengaluru": "Karnataka", "mysuru": "Karnataka", "hospet": "Karnataka",
    "raipur": "Chhattisgarh", "surat": "Gujarat", "ahmedabad": "Gujarat",
    "delhi": "Delhi", "ajmer": "Rajasthan"
}

def get_state(city_name):
    clean = city_name.lower().replace("(cc)", "").replace("(wb)", "").strip()
    for key, state in STATE_MAP.items():
        if key in clean:
            return state
    return "Other States"

def fetch_necc_rates():
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    res = requests.get(NECC_URL, headers=headers, timeout=20)
    res.raise_for_status()

    soup = BeautifulSoup(res.text, "html.parser")
    zones = {}

    for tr in soup.find_all("tr"):
        cols = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cols) >= 2:
            city = cols[0].strip()
            rate_str = cols[1].strip()
            if not city or rate_str in ("", "-", "Name of Zone / City", "Prevailing Prices"):
                continue
            try:
                per_100 = int(float(rate_str))
            except ValueError:
                continue
            if per_100 < 200 or per_100 > 1200:
                continue

            state = get_state(city)
            clean_city = city.replace("Luknow", "Lucknow").strip()
            per_egg = round(per_100 / 100.0, 2)
            per_tray = round(per_egg * 30, 1)

            zones.setdefault(state, {})[clean_city] = {
                "per_egg": per_egg,
                "per_100": per_100,
                "per_tray": per_tray,
                "change": 0
            }

    if not zones:
        raise ValueError("No egg rates parsed from NECC HTML")

    return {
        "updated_at": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"),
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
