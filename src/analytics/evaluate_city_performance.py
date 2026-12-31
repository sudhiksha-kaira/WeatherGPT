
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ==========================================
# CONFIGURATION
# ==========================================

DATA_FILE = Path("data/processed/ml/splits/validation.csv")

MODEL_DIR = Path("models/weather_forecasting")

REPORT_DIR = Path("reports/ml")

MODEL_CONFIG = {
    "temperature": {
        "target": "target_temperature_next_day",
        "baseline": "temperature_2m_mean",
        "models": [
            "temperature_linear_regression.joblib",
            "temperature_random_forest.joblib"
        ]
    },
    "precipitation": {
        "target": "target_precipitation_next_day",
        "baseline": "precipitation_sum",
        "models": [
            "precipitation_gradient_boosting.joblib",
            "precipitation_random_forest.joblib"
        ]
    }
}

EXCLUDED_COLUMNS = [
    "date",
    "target_date",
    "target_temperature_next_day",
    "target_precipitation_next_day"
]


# ==========================================
# METRIC CALCULATION
# ==========================================

def calculate_metrics(actual, predicted):

    predicted = np.asarray(predicted)

    # Rainfall cannot be negative
    predicted = np.maximum(predicted, 0)

    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(
        mean_squared_error(actual, predicted)
    )

    r2 = r2_score(actual, predicted)

    return {
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2
    }


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():

    print("\n========== WEATHERGPT CITY-WISE EVALUATION ==========\n")

    # Step 1: Validate input files
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Validation file missing: {DATA_FILE}")

    if not MODEL_DIR.exists():
        raise FileNotFoundError(f"Model directory missing: {MODEL_DIR}")

    # Step 2: Load validation data
    validation = pd.read_csv(DATA_FILE)

    print(f"Validation records: {len(validation)}")

    # Step 3: Prepare features
    feature_columns = [
        col for col in validation.columns
        if col not in EXCLUDED_COLUMNS
    ]

    X = validation[feature_columns].copy()

    print(f"Input features: {len(feature_columns)}")
    print(f"Cities: {validation['city'].nunique()}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    all_results = []

    # Step 4: Evaluate each forecasting target
    for target_name, config in MODEL_CONFIG.items():

        print(f"\n========== {target_name.upper()} ==========")

        target_column = config["target"]
        baseline_column = config["baseline"]

        y_actual = validation[target_column].to_numpy()

        # Evaluate persistence baseline city by city
        for city in sorted(validation["city"].unique()):

            city_mask = (
                validation["city"].to_numpy() == city
            )

            actual_city = y_actual[city_mask]

            baseline_predictions = validation.loc[
                city_mask, baseline_column
            ].to_numpy()

            metrics = calculate_metrics(
                actual_city,
                baseline_predictions
            )

            all_results.append({
                "target": target_name,
                "city": city,
                "model": "Persistence Baseline",
                **metrics
            })

        # Evaluate saved candidate models
        for model_filename in config["models"]:

            model_path = MODEL_DIR / model_filename

            if not model_path.exists():
                raise FileNotFoundError(
                    f"Model not found: {model_path}"
                )

            print(f"\nEvaluating {model_filename}...")

            model = joblib.load(model_path)

            predictions = model.predict(X)

            if target_name == "precipitation":
                predictions = np.maximum(predictions, 0)

            # Evaluate city by city
            for city in sorted(validation["city"].unique()):

                city_mask = (
                    validation["city"].to_numpy() == city
                )

                actual_city = y_actual[city_mask]
                predicted_city = predictions[city_mask]

                metrics = calculate_metrics(
                    actual_city,
                    predicted_city
                )

                all_results.append({
                    "target": target_name,
                    "city": city,
                    "model": model_filename.replace(".joblib", ""),
                    **metrics
                })

    # Step 5: Create results DataFrame
    results_df = pd.DataFrame(all_results)

    results_df = results_df.sort_values(
        by=["target", "city", "MAE"]
    ).reset_index(drop=True)

    # Step 6: Save detailed report
    detailed_file = REPORT_DIR / "city_wise_model_performance.csv"

    results_df.to_csv(
        detailed_file,
        index=False
    )

    # Step 7: Calculate overall summary by model
    summary_df = (
        results_df
        .groupby(["target", "model"])
        .agg(
            average_city_MAE=("MAE", "mean"),
            average_city_RMSE=("RMSE", "mean"),
            average_city_R2=("R2", "mean"),
            cities_evaluated=("city", "nunique")
        )
        .reset_index()
    )

    summary_file = REPORT_DIR / "city_wise_model_summary.csv"

    summary_df.to_csv(
        summary_file,
        index=False
    )

    # Step 8: Display summary
    print("\n========== CITY-WISE MODEL SUMMARY ==========\n")

    print(
        summary_df.to_string(
            index=False,
            formatters={
                "average_city_MAE": "{:.4f}".format,
                "average_city_RMSE": "{:.4f}".format,
                "average_city_R2": "{:.4f}".format
            }
        )
    )

    # Step 9: Identify best model for each target
    print("\n========== BEST CITY-WISE MODEL ==========\n")

    for target_name in MODEL_CONFIG:

        target_summary = summary_df[
            summary_df["target"] == target_name
        ]

        best = target_summary.loc[
            target_summary["average_city_MAE"].idxmin()
        ]

        print(
            f"{target_name.title()}: {best['model']} "
            f"| Average city MAE: "
            f"{best['average_city_MAE']:.4f}"
        )

    print("\n========== REPORTS SAVED ==========")

    print(detailed_file)
    print(summary_file)

    print("\nCITY-WISE EVALUATION COMPLETED SUCCESSFULLY!")


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
