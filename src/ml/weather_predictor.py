
import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import joblib
import numpy as np
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

LIVE_WEATHER_FILE = (
    BASE_DIR / "data" / "raw" / "day1_live_weather.json"
)

MODEL_DIR = BASE_DIR / "models" / "weather_forecasting"

TEMPERATURE_MODEL_FILE = (
    MODEL_DIR / "temperature_linear_regression.joblib"
)

PRECIPITATION_MODEL_FILE = (
    MODEL_DIR / "precipitation_random_forest.joblib"
)


# --------------------------------------------------
# WEATHER FEATURES USED DURING TRAINING
# --------------------------------------------------

WEATHER_COLUMNS = [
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

ROLLING_COLUMNS = [
    "temperature_2m_mean",
    "precipitation_sum",
    "relative_humidity_2m_mean",
    "wind_speed_10m_max",
]

SEASON_MAP = {
    12: "Winter",
    1: "Winter",
    2: "Winter",
    3: "Pre-Monsoon",
    4: "Pre-Monsoon",
    5: "Pre-Monsoon",
    6: "Monsoon",
    7: "Monsoon",
    8: "Monsoon",
    9: "Monsoon",
    10: "Post-Monsoon",
    11: "Post-Monsoon",
}


# --------------------------------------------------
# LOAD TRAINED MODELS
# --------------------------------------------------

def load_models():

    if not TEMPERATURE_MODEL_FILE.exists():
        raise FileNotFoundError(
            f"Temperature model not found: "
            f"{TEMPERATURE_MODEL_FILE}"
        )

    if not PRECIPITATION_MODEL_FILE.exists():
        raise FileNotFoundError(
            f"Precipitation model not found: "
            f"{PRECIPITATION_MODEL_FILE}"
        )

    temperature_model = joblib.load(
        TEMPERATURE_MODEL_FILE
    )

    precipitation_model = joblib.load(
        PRECIPITATION_MODEL_FILE
    )

    print("Trained models loaded successfully.")

    return temperature_model, precipitation_model


# --------------------------------------------------
# BUILD FEATURES FOR ONE CITY
# --------------------------------------------------

def prepare_city_features(city_record):

    location = city_record["location"]
    weather = city_record["weather"]
    daily = weather["daily"]

    city = location["city_name"]
    state = location["state_name"]
    country = location["country"]

    latitude = float(location["latitude"])
    longitude = float(location["longitude"])

    timezone_name = location.get(
        "timezone", "Asia/Kolkata"
    )

    # Determine today's date in the city's timezone.
    today = datetime.now(
        ZoneInfo(timezone_name)
    ).date()

    # Select only completed historical days.
    historical_indices = [
        i
        for i, day in enumerate(daily["time"])
        if date.fromisoformat(day) < today
    ]

    if len(historical_indices) < 8:
        raise ValueError(
            f"{city}: Fewer than 8 completed "
            "historical days available."
        )

    # Use the latest 8 completed days.
    historical_indices = historical_indices[-8:]

    historical_dates = [
        date.fromisoformat(daily["time"][i])
        for i in historical_indices
    ]

    # Ensure all 8 days are consecutive.
    for previous, current in zip(
        historical_dates,
        historical_dates[1:]
    ):
        if current - previous != timedelta(days=1):
            raise ValueError(
                f"{city}: Historical dates are not consecutive."
            )

    # Collect the 11 weather variables.
    history = {}

    for column in WEATHER_COLUMNS:

        if column not in daily:
            raise ValueError(
                f"{city}: Missing weather field {column}"
            )

        values = []

        for index in historical_indices:

            value = daily[column][index]

            if value is None:
                raise ValueError(
                    f"{city}: Missing {column} value."
                )

            value = float(value)

            if not math.isfinite(value):
                raise ValueError(
                    f"{city}: Invalid {column} value."
                )

            values.append(value)

        history[column] = values

    # Latest completed observation date.
    observation_date = historical_dates[-1]

    # The model predicts the following day.
    target_date = observation_date + timedelta(days=1)

    # --------------------------------------------------
    # DATE FEATURES
    # --------------------------------------------------

    month = observation_date.month
    day_of_year = observation_date.timetuple().tm_yday

    features = {
        "city": city,
        "state": state,
        "country": country,
        "latitude": latitude,
        "longitude": longitude,

        "year": observation_date.year,
        "month": month,
        "day": observation_date.day,
        "day_of_year": day_of_year,
        "day_of_week": observation_date.weekday(),

        "season": SEASON_MAP[month],

        "month_sin": math.sin(
            2 * math.pi * month / 12
        ),

        "month_cos": math.cos(
            2 * math.pi * month / 12
        ),

        "day_of_year_sin": math.sin(
            2 * math.pi * day_of_year / 365.25
        ),

        "day_of_year_cos": math.cos(
            2 * math.pi * day_of_year / 365.25
        ),
    }

    # --------------------------------------------------
    # LATEST WEATHER OBSERVATIONS
    # --------------------------------------------------

    for column in WEATHER_COLUMNS:
        features[column] = history[column][-1]

    # --------------------------------------------------
    # WIND DIRECTION CYCLICAL FEATURES
    # --------------------------------------------------

    wind_direction = history[
        "wind_direction_10m_dominant"
    ][-1]

    wind_radians = math.radians(wind_direction)

    features["wind_direction_sin"] = math.sin(
        wind_radians
    )

    features["wind_direction_cos"] = math.cos(
        wind_radians
    )

    # --------------------------------------------------
    # LAG FEATURES
    # --------------------------------------------------

    for column in WEATHER_COLUMNS:

        features[f"{column}_lag_1"] = (
            history[column][-2]
        )

        features[f"{column}_lag_2"] = (
            history[column][-3]
        )

        features[f"{column}_lag_3"] = (
            history[column][-4]
        )

        features[f"{column}_lag_7"] = (
            history[column][-8]
        )

    # --------------------------------------------------
    # ROLLING MEAN FEATURES
    # --------------------------------------------------

    for column in ROLLING_COLUMNS:

        values = history[column]

        features[f"{column}_rolling_3d"] = (
            float(np.mean(values[-3:]))
        )

        features[f"{column}_rolling_7d"] = (
            float(np.mean(values[-7:]))
        )

    return features, observation_date, target_date


# --------------------------------------------------
# PREDICT NEXT-DAY WEATHER
# --------------------------------------------------

def predict_city_weather(
    city_record,
    temperature_model,
    precipitation_model
):

    features, observation_date, target_date = (
        prepare_city_features(city_record)
    )

    # Get the exact feature order expected by each model.
    temperature_columns = list(
        temperature_model.feature_names_in_
    )

    precipitation_columns = list(
        precipitation_model.feature_names_in_
    )

    if temperature_columns != precipitation_columns:
        raise ValueError(
            "The two models have different feature schemas."
        )

    missing_features = [
        column
        for column in temperature_columns
        if column not in features
    ]

    if missing_features:
        raise ValueError(
            f"Missing model features: {missing_features}"
        )

    # Construct the input DataFrame in training order.
    input_data = pd.DataFrame(
        [[features[column] for column in temperature_columns]],
        columns=temperature_columns
    )

    # Run predictions through the saved pipelines.
    temperature_prediction = float(
        temperature_model.predict(input_data)[0]
    )

    precipitation_raw = float(
        precipitation_model.predict(input_data)[0]
    )

    if not math.isfinite(temperature_prediction):
        raise ValueError("Invalid temperature prediction.")

    if not math.isfinite(precipitation_raw):
        raise ValueError("Invalid precipitation prediction.")

    # Rainfall cannot be negative.
    precipitation_prediction = max(
        0.0, precipitation_raw
    )

    return {
        "city": city_record["location"]["city_name"],
        "state": city_record["location"]["state_name"],
        "observation_date": observation_date.isoformat(),
        "prediction_date": target_date.isoformat(),

        "predicted_temperature_c": round(
            temperature_prediction, 2
        ),

        "predicted_precipitation_mm": round(
            precipitation_prediction, 2
        ),

        "raw_precipitation_prediction_mm": round(
            precipitation_raw, 2
        ),

        "temperature_model": "Linear Regression",
        "precipitation_model": "Random Forest",
    }



# --------------------------------------------------
# MAIN FUNCTION - PREDICT FOR ALL 50 CITIES
# --------------------------------------------------

def main():

    print("\n========== WEATHERGPT ML PREDICTION ==========\n")

    # Load live weather data.
    if not LIVE_WEATHER_FILE.exists():
        raise FileNotFoundError(
            f"Live weather file not found: {LIVE_WEATHER_FILE}"
        )

    with open(
        LIVE_WEATHER_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        city_records = json.load(file)

    print("Total cities loaded:", len(city_records))

    # Load trained models only once.
    temperature_model, precipitation_model = load_models()

    successful_predictions = []
    failed_predictions = []

    print("\n========== CITY-WISE PREDICTIONS ==========\n")

    # Generate predictions for every city.
    for city_record in city_records:

        city_name = city_record["location"].get(
            "city_name", "Unknown"
        )

        try:

            result = predict_city_weather(
                city_record,
                temperature_model,
                precipitation_model
            )

            successful_predictions.append(result)

            print(
                f"SUCCESS: {result['city']} | "
                f"Temperature: {result['predicted_temperature_c']} °C | "
                f"Precipitation: {result['predicted_precipitation_mm']} mm"
            )

        except Exception as error:

            failed_predictions.append({
                "city": city_name,
                "error": str(error)
            })

            print(f"FAILED: {city_name} | {error}")

    # --------------------------------------------------
    # SAVE PREDICTION RESULTS
    # --------------------------------------------------

    output_directory = (
        BASE_DIR / "data" / "processed" / "ml"
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        output_directory / "live_predictions.json"
    )

    output_data = {
        "total_cities": len(city_records),
        "successful_predictions": len(successful_predictions),
        "failed_predictions": len(failed_predictions),
        "temperature_model": "Linear Regression",
        "precipitation_model": "Random Forest",
        "predictions": successful_predictions,
        "failures": failed_predictions
    }

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output_data,
            file,
            indent=4,
            ensure_ascii=False
        )

    # --------------------------------------------------
    # FINAL REPORT
    # --------------------------------------------------

    print("\n========== FINAL ML PREDICTION REPORT ==========\n")

    print("Total Cities:", len(city_records))
    print("Successful Predictions:", len(successful_predictions))
    print("Failed Predictions:", len(failed_predictions))

    print("\nTemperature Model: Linear Regression")
    print("Precipitation Model: Random Forest")

    print("\nOutput File:", output_file)

    if successful_predictions:
        print("\nML PREDICTION PROCESS COMPLETED.")

    if failed_predictions:
        print("\nPlease investigate the failed cities.")

    print("\n================================================")


if __name__ == "__main__":
    main()
