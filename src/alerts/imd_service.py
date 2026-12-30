import json
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parents[2]
IMD_FILE = BASE_DIR / "data" / "processed" / "imd" / "district_warnings.json"

IST = ZoneInfo("Asia/Kolkata")

DISTRICT_ALIASES = {
    "MEDCHAL?MALKAJGIRI": "M. MALKAJGIRI",
    "MEDCHAL–MALKAJGIRI": "M. MALKAJGIRI",
    "MEDCHAL-MALKAJGIRI": "M. MALKAJGIRI",
    "MEDCHAL MALKAJGIRI": "M. MALKAJGIRI",
    "MALKAJGIRI": "M. MALKAJGIRI",
    "SIRCILLA": "RAJANNA SIRCILLA",
    "RAJANNA SIRCILLA": "RAJANNA SIRCILLA",
}


def normalize_district(name):
    value = unicodedata.normalize("NFKD", str(name or ""))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(value.upper().strip().split())


def canonical_district(name):
    normalized = normalize_district(name)
    return normalize_district(
        DISTRICT_ALIASES.get(normalized, normalized)
    )


def _point_on_segment(x, y, x1, y1, x2, y2):
    cross = (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)
    if abs(cross) > 1e-10:
        return False

    return (
        min(x1, x2) - 1e-10 <= x <= max(x1, x2) + 1e-10
        and min(y1, y2) - 1e-10 <= y <= max(y1, y2) + 1e-10
    )


def _inside_ring(longitude, latitude, ring):
    inside = False

    if not isinstance(ring, list) or len(ring) < 4:
        return False

    for index in range(len(ring)):
        current = ring[index]
        previous = ring[index - 1]

        x1, y1 = float(previous[0]), float(previous[1])
        x2, y2 = float(current[0]), float(current[1])

        if _point_on_segment(longitude, latitude, x1, y1, x2, y2):
            return True

        if (y1 > latitude) != (y2 > latitude):
            intersection = (
                (x2 - x1) * (latitude - y1) / (y2 - y1) + x1
            )
            if longitude < intersection:
                inside = not inside

    return inside


def _inside_polygon(longitude, latitude, polygon):
    if not polygon:
        return False

    # First ring is the exterior. Remaining rings are holes.
    if not _inside_ring(longitude, latitude, polygon[0]):
        return False

    for hole in polygon[1:]:
        if _inside_ring(longitude, latitude, hole):
            return False

    return True


def _inside_geometry(longitude, latitude, geometry):
    if not isinstance(geometry, dict):
        return False

    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates")

    try:
        if geometry_type == "Polygon":
            return _inside_polygon(longitude, latitude, coordinates)

        if geometry_type == "MultiPolygon":
            return any(
                _inside_polygon(longitude, latitude, polygon)
                for polygon in coordinates
            )
    except (TypeError, ValueError, IndexError):
        return False

    return False


def _load_data():
    data = json.loads(IMD_FILE.read_text(encoding="utf-8"))

    collected = datetime.fromisoformat(data["collected_at"])
    if collected.tzinfo is None:
        raise ValueError("IMD collection timestamp has no timezone.")

    now = datetime.now(IST)
    age = now - collected.astimezone(IST)

    if age < timedelta(minutes=-5):
        raise ValueError("IMD collection timestamp is in the future.")

    if age > timedelta(hours=24):
        raise ValueError("IMD data is outdated.")

    return data


def _unknown(district=None, message=None):
    return {
        "status": "UNKNOWN",
        "district": district,
        "warning": message or (
            "No current matching official IMD district record is available. "
            "This does not mean that there is no warning."
        ),
        "forecast_date": None,
        "updated_date": None,
    }


def _warning_for_district(data, district):
    target = canonical_district(district)

    if not target:
        return _unknown(district)

    today = datetime.now(IST).date().isoformat()

    matches = [
        record for record in data.get("records", [])
        if canonical_district(record.get("district")) == target
        and record.get("forecast_date") == today
        and record.get("day_number") == 1
    ]

    if not matches:
        return _unknown(district)

    record = max(
        matches,
        key=lambda item: str(item.get("updated_date") or "")
    )

    status = record.get("status")

    if status not in ("WARNING", "NO WARNING"):
        return _unknown(record.get("district"))

    return {
        "status": status,
        "district": record.get("district"),
        "warning": record.get("warning", ""),
        "forecast_date": record.get("forecast_date"),
        "updated_date": record.get("updated_date"),
    }


def get_imd_warning(district):
    try:
        data = _load_data()
        return _warning_for_district(data, district)
    except (OSError, ValueError, KeyError, TypeError):
        return _unknown(district, "IMD data is unavailable or outdated.")


def _is_india_location(country):
    value = str(country or "").strip().casefold()

    if not value:
        return None

    india_names = {
        "in", "ind", "india", "republic of india"
    }

    if value in india_names:
        return True

    return False


def _not_applicable():
    return {
        "status": "NOT APPLICABLE",
        "district": None,
        "warning": (
            "IMD district warnings cover Indian districts only. "
            "This location is outside India."
        ),
        "forecast_date": None,
        "updated_date": None,
        "location_resolution": "Outside India",
    }


def get_imd_warning_for_location(latitude, longitude, fallback_district=None, country=None):
    try:
        india_location = _is_india_location(country)

        if india_location is False:
            return _not_applicable()

        latitude = float(latitude)
        longitude = float(longitude)

        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return _unknown(fallback_district, "Invalid location coordinates.")

        data = _load_data()

        matching_districts = []

        for item in data.get("district_boundaries", []):
            geometry = item.get("geometry")
            district = item.get("district")

            if district and _inside_geometry(longitude, latitude, geometry):
                matching_districts.append(district)

        if matching_districts:
            # Resolve duplicate/overlapping features deterministically.
            district = sorted(
                matching_districts,
                key=lambda name: canonical_district(name)
            )[0]

            result = _warning_for_district(data, district)
            result["location_resolution"] = "IMD district boundary"
            return result

        # A name-based fallback is allowed only when the coordinate
        # is outside the available geometries.
        if fallback_district:
            result = _warning_for_district(data, fallback_district)
            result["location_resolution"] = "District-name fallback"
            return result

        return _unknown(
            None,
            "The location could not be matched to an official IMD district."
        )

    except (OSError, ValueError, KeyError, TypeError):
        return _unknown(
            fallback_district,
            "IMD data or location coordinates are unavailable."
        )
