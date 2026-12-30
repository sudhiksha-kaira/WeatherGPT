import json
import sys
import time
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = ROOT / "data" / "raw" / "day1_live_weather.json"
OUTPUT_FILE = ROOT / "data" / "raw" / "day1_live_weather.json"
API_URL = "https://api.open-meteo.com/v1/forecast"

DAILY_FIELDS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "rain_sum",
    "relative_humidity_2m_mean",
    "wind_speed_10m_max",
    "wind_direction_10m_dominant",
    "pressure_msl_mean",
    "cloud_cover_mean",
    "weather_code",
]

def fetch_city(record):
    location = record["location"]
    city = location["city_name"]

    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "daily": ",".join(DAILY_FIELDS),
        "past_days": 8,
        "forecast_days": 1,
        "timezone": location.get("timezone") or "Asia/Kolkata",
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }

    weather = None
    last_error = None

    for attempt in range(4):
        try:
            response = requests.get(API_URL, params=params, timeout=45)
            response.raise_for_status()
            weather = response.json()
            break
        except requests.RequestException as error:
            last_error = error
            wait = 2 ** (attempt + 1)
            print(f"Retry {attempt + 1}/4 for {city} in {wait}s: {error}")
            time.sleep(wait)

    if weather is None:
        raise last_error

    daily = weather.get("daily", {})
    dates = daily.get("time", [])

    if len(dates) < 8:
        raise ValueError("Insufficient daily observations")

    for field in DAILY_FIELDS:
        if field not in daily or len(daily[field]) != len(dates):
            raise ValueError(f"Missing or incomplete field: {field}")

    return {
        "location": location,
        "weather": weather,
        "collected_at": datetime.now().isoformat(),
    }

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Location source missing: {INPUT_FILE}")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        locations = json.load(file)

    if not isinstance(locations, list) or not locations:
        raise ValueError("Location source is empty or invalid")

    test_city = sys.argv[1] if len(sys.argv) > 1 else None

    if test_city:
        matches = [
            item for item in locations
            if item.get("location", {}).get("city_name", "").casefold()
            == test_city.casefold()
        ]
        if not matches:
            raise ValueError(f"City not found in location data: {test_city}")

        result = fetch_city(matches[0])
        daily = result["weather"]["daily"]
        print("TEST SUCCESS")
        print("City:", result["location"]["city_name"])
        print("Daily records:", len(daily["time"]))
        print("Latest dates:", daily["time"][-3:])
        print("Required weather fields:", len(DAILY_FIELDS))
        return

    collected = []
    failures = []

    for record in locations:
        city = record.get("location", {}).get("city_name", "Unknown")
        try:
            collected.append(fetch_city(record))
            print("SUCCESS:", city)
        except Exception as error:
            failures.append({"city": city, "error": str(error)})
            print("FAILED:", city, "|", error)
        time.sleep(0.5)

    if not collected:
        raise RuntimeError("No cities collected. Original data was preserved.")

    if failures:
        print("\nCollection incomplete. Existing data file preserved.")
        raise RuntimeError(
            f"{len(failures)} cities failed. Fix failures before replacing data."
        )

    temp_file = OUTPUT_FILE.with_suffix(".tmp")
    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(collected, file, indent=4, ensure_ascii=False)

    temp_file.replace(OUTPUT_FILE)

    print("\nCOLLECTION COMPLETE")
    print("Successful cities:", len(collected))
    print("Failed cities:", len(failures))
    print("Saved:", OUTPUT_FILE)

    if failures:
        print("Failures:", json.dumps(failures, indent=2))

if __name__ == "__main__":
    main()

