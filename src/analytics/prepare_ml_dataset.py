
from pathlib import Path

import numpy as np
import pandas as pd


# ==========================================
# CONFIGURATION
# ==========================================

INPUT_FILE = Path("data/raw/historical_weather_2021_2025.csv")

OUTPUT_DIR = Path("data/processed/ml")
OUTPUT_FILE = OUTPUT_DIR / "weather_forecasting_dataset.csv"

TARGET_COLUMNS = [
    "temperature_2m_mean",
    "precipitation_sum"
]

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
    "weather_code"
]


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():

    print("\n========== WEATHERGPT ML DATA PREPARATION ==========\n")

    # Step 1: Load dataset
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input dataset not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE)

    print("Original dataset loaded successfully")
    print(f"Original records: {len(df)}")
    print(f"Original columns: {len(df.columns)}")

    # Step 2: Validate required columns
    required_columns = [
        "date", "city", "state", "country",
        "latitude", "longitude"
    ] + WEATHER_COLUMNS

    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    # Step 3: Convert data types
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    for col in WEATHER_COLUMNS + ["latitude", "longitude"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df["date"].isna().any():
        raise ValueError("Invalid or missing dates detected")

    if df[["city", "state", "country"]].isna().any().any():
        raise ValueError("Missing city, state, or country values detected")

    # Step 4: Sort by city and date
    df = df.sort_values(
        by=["city", "date"]
    ).reset_index(drop=True)

    # Step 5: Check duplicate city-date records
    duplicates = df.duplicated(
        subset=["city", "date"]
    ).sum()

    if duplicates > 0:
        raise ValueError(
            f"Found {duplicates} duplicate city-date records"
        )

    # Step 6: Check consecutive daily observations
    date_gaps = (
        df.groupby("city")["date"]
        .diff()
        .dropna()
        .ne(pd.Timedelta(days=1))
        .sum()
    )

    if date_gaps > 0:
        raise ValueError(
            f"Found {date_gaps} non-consecutive date intervals"
        )

    print("Date ordering and continuity validated")

    # Step 7: Create date-based features
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["day"] = df["date"].dt.day
    df["day_of_year"] = df["date"].dt.day_of_year
    df["day_of_week"] = df["date"].dt.day_of_week

    # Indian meteorological seasons
    month_to_season = {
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
        11: "Post-Monsoon"
    }

    df["season"] = df["month"].map(month_to_season)

    # Cyclical date features
    df["month_sin"] = np.sin(
        2 * np.pi * df["month"] / 12
    )
    df["month_cos"] = np.cos(
        2 * np.pi * df["month"] / 12
    )

    df["day_of_year_sin"] = np.sin(
        2 * np.pi * df["day_of_year"] / 365.25
    )
    df["day_of_year_cos"] = np.cos(
        2 * np.pi * df["day_of_year"] / 365.25
    )

    # Step 8: Create wind direction features
    wind_radians = np.deg2rad(
        df["wind_direction_10m_dominant"]
    )

    df["wind_direction_sin"] = np.sin(wind_radians)
    df["wind_direction_cos"] = np.cos(wind_radians)

    # Step 9: Create lag features
    print("Creating historical lag features...")

    grouped = df.groupby("city", sort=False)

    for col in WEATHER_COLUMNS:

        for lag in [1, 2, 3, 7]:

            df[f"{col}_lag_{lag}"] = grouped[col].shift(lag)

    # Step 10: Create rolling average features
    print("Creating rolling average features...")

    for col in [
        "temperature_2m_mean",
        "precipitation_sum",
        "relative_humidity_2m_mean",
        "wind_speed_10m_max"
    ]:

        for window in [3, 7]:

            df[f"{col}_rolling_{window}d"] = (
                df.groupby("city", sort=False)[col]
                .transform(
                    lambda series: series.rolling(
                        window=window,
                        min_periods=window
                    ).mean()
                )
            )

    # Step 11: Create next-day forecasting targets
    print("Creating next-day prediction targets...")

    df["target_temperature_next_day"] = (
        df.groupby("city", sort=False)[
            "temperature_2m_mean"
        ].shift(-1)
    )

    df["target_precipitation_next_day"] = (
        df.groupby("city", sort=False)[
            "precipitation_sum"
        ].shift(-1)
    )

    # Step 12: Remove rows with incomplete features or targets
    original_count = len(df)

    df = df.dropna().reset_index(drop=True)

    removed_count = original_count - len(df)

    # Step 13: Validate prepared dataset
    if df.empty:
        raise ValueError("Prepared dataset is empty")

    if df.isna().any().any():
        raise ValueError("Missing values remain in prepared dataset")

    if not np.isfinite(
        df.select_dtypes(include=[np.number]).to_numpy()
    ).all():
        raise ValueError("Infinite values detected")

    # Step 14: Save prepared dataset
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df.to_csv(OUTPUT_FILE, index=False)

    # Step 15: Display final report
    print("\n========== ML DATASET VALIDATION ==========")

    print(f"Original records: {original_count}")
    print(f"Removed records: {removed_count}")
    print(f"Prepared records: {len(df)}")
    print(f"Unique cities: {df['city'].nunique()}")
    print(f"Final columns: {len(df.columns)}")
    print(f"Missing values: {df.isna().sum().sum()}")

    print("\nForecasting targets:")
    print("- Next-day mean temperature")
    print("- Next-day precipitation")

    print("\nOutput saved successfully:")
    print(OUTPUT_FILE)

    print("\nML DATASET PREPARATION COMPLETED SUCCESSFULLY!")


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
