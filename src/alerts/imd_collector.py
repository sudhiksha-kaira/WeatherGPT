import json
import requests
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_FILE = BASE_DIR / "data" / "processed" / "imd" / "district_warnings.json"

URL = "https://reactjs.imd.gov.in/geoserver/ows"

PARAMS = {
    "service": "WFS",
    "version": "1.1.0",
    "request": "GetFeature",
    "typename": "imd:district_warnings_india",
    "srsname": "EPSG:4326",
    "outputFormat": "application/json"
}

CATEGORIES = {
    "1": "No Warning", "2": "Heavy Rain", "3": "Heavy Snow",
    "4": "Thunderstorm & Lightning", "5": "Hailstorm",
    "6": "Dust Storm", "7": "Dust Raising Winds",
    "8": "Strong Surface Winds", "9": "Heat Wave",
    "91": "Severe Heat Wave", "10": "Hot Day",
    "11": "Warm Night", "12": "Cold Wave",
    "121": "Severe Cold Wave", "13": "Cold Day",
    "131": "Severe Cold Day", "14": "Ground Frost",
    "15": "Fog", "151": "Dense Fog", "152": "Very Dense Fog",
    "16": "Very Heavy Rain", "17": "Extremely Heavy Rain",
    "18": "Hot and Humid",
    "41": "Thunderstorm & Lightning",
    "42": "Thunderstorm & Lightning",
    "43": "Thunderstorm & Lightning",
    "44": "Thunderstorm & Lightning",
    "45": "Thunderstorm & Lightning",
    "46": "Thunderstorm & Lightning"
}


def parse_updated_at(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def parse_warning(value, extra_text=""):
    codes = [
        code.strip()
        for code in str(value or "").split(",")
        if code.strip()
    ]

    if not codes or any(code not in CATEGORIES for code in codes):
        return "UNKNOWN", "Current warning code is unavailable.", codes

    descriptions = list(dict.fromkeys(CATEGORIES[c] for c in codes))

    if all(code == "1" for code in codes):
        if extra_text:
            descriptions.append(str(extra_text).strip())
        return "NO WARNING", "; ".join(descriptions), codes

    active = [CATEGORIES[c] for c in codes if c != "1"]

    if extra_text:
        active.append(str(extra_text).strip())

    return "WARNING", "; ".join(dict.fromkeys(active)), codes


def main():
    print("Connecting to official IMD GeoServer...")

    response = requests.get(
        URL,
        params=PARAMS,
        headers={"User-Agent": "WeatherGPT/1.0"},
        timeout=90
    )
    response.raise_for_status()

    data = response.json()
    features = data.get("features", [])

    if not isinstance(features, list) or len(features) < 100:
        raise RuntimeError("IMD response failed record-count validation.")

    now = datetime.now(timezone.utc)
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

    records = []
    boundaries = []
    skipped = 0

    for feature in features:
        properties = feature.get("properties") or {}
        district = str(properties.get("District") or "").strip()
        updated = parse_updated_at(properties.get("updated_at"))
        geometry = feature.get("geometry")

        if not district or updated is None:
            skipped += 1
            continue

        age = (now - updated).total_seconds()

        if age < -300 or age > 48 * 60 * 60:
            skipped += 1
            continue

        # Retain official GeoJSON geometry for coordinate-based lookup.
        if (
            isinstance(geometry, dict)
            and geometry.get("type") in ("Polygon", "MultiPolygon")
            and geometry.get("coordinates")
        ):
            boundaries.append({
                "district": district,
                "geometry": geometry
            })

        for day_number in range(1, 6):
            status, warning, codes = parse_warning(
                properties.get(f"Day_{day_number}"),
                properties.get(f"Day{day_number}_text") or ""
            )

            forecast_date = (
                today + timedelta(days=day_number - 1)
            ).isoformat()

            records.append({
                "district": district,
                "forecast_date": forecast_date,
                "day_number": day_number,
                "status": status,
                "warning": warning,
                "warning_codes": codes,
                "issue_date": properties.get("Date"),
                "updated_date": properties.get("updated_at")
            })

    if not records:
        raise RuntimeError("No valid current IMD district records found.")

    if not boundaries:
        raise RuntimeError(
            "IMD warning records were received, but no district boundary "
            "geometries were returned. Previous data was preserved."
        )

    output = {
        "source": "India Meteorological Department - Official GeoServer",
        "endpoint": URL,
        "collected_at": datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).isoformat(),
        "total_features": len(features),
        "skipped_features": skipped,
        "total_records": len(records),
        "total_district_boundaries": len(boundaries),
        "district_boundaries": boundaries,
        "records": records
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = OUTPUT_FILE.with_suffix(".tmp")

    temp_file.write_text(
        json.dumps(output, ensure_ascii=False),
        encoding="utf-8"
    )
    temp_file.replace(OUTPUT_FILE)

    print("\nIMD COLLECTION SUCCESS")
    print("Features received:", len(features))
    print("Features skipped:", skipped)
    print("District-day records:", len(records))
    print("District boundaries:", len(boundaries))
    print("Saved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
