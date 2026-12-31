import json
import unicodedata
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
PREDICTIONS_FILE = (
    BASE_DIR / "data" / "processed" / "ml" / "live_predictions.json"
)


def load_predictions():
    if not PREDICTIONS_FILE.exists():
        return None, "ML prediction file not found."

    try:
        with PREDICTIONS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"Could not read ML predictions: {exc}"

    predictions = data.get("predictions", [])

    if not isinstance(predictions, list) or not predictions:
        return None, "No ML predictions are available."

    return data, None



def normalize_city_name(city):
    city = str(city or "").split(",")[0].strip().casefold()

    city = unicodedata.normalize("NFKD", city)
    city = "".join(
        char for char in city
        if not unicodedata.combining(char)
    )

    city = "".join(char for char in city if char.isalnum())

    aliases = {
        "siricilla": "sircilla",
    }

    return aliases.get(city, city)


def get_city_prediction(data, city):
    searched_name = normalize_city_name(city)

    for item in data.get("predictions", []):
        trained_name = normalize_city_name(item.get("city", ""))

        if trained_name == searched_name:
            return item

    return None

def prediction_freshness(prediction):
    prediction_date = prediction.get("prediction_date")

    try:
        target_date = date.fromisoformat(prediction_date)
    except (TypeError, ValueError):
        return "INVALID", "Prediction date is missing or invalid."

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

    if target_date < today:
        return "STALE", f"Prediction is outdated. Target date: {target_date}."

    if target_date > today:
        return "FUTURE", f"Prediction is for {target_date}."

    return "CURRENT", f"Prediction is for today, {target_date}."


def predict_city_now(city, latitude=None, longitude=None):
    """Predict from recent weather. Cities outside the training set need coordinates."""
    from src.ml.live_weather_collector import INPUT_FILE, fetch_city
    from src.ml.weather_predictor import load_models, predict_city_weather

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        records = json.load(file)

    wanted = normalize_city_name(city)
    record = next(
        (r for r in records
         if normalize_city_name(r["location"]["city_name"]) == wanted),
        None,
    )
    if record is None:
        # The models ignore an unknown name and rely on weather and coordinates.
        record = {"location": {
            "city_name": city, "state_name": "Unknown", "country": "India",
            "latitude": float(latitude), "longitude": float(longitude),
            "timezone": "Asia/Kolkata",
        }}
    return predict_city_weather(fetch_city(record), *load_models())
