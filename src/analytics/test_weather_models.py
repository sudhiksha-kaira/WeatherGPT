
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ==========================================
# CONFIGURATION
# ==========================================

TEST_FILE = Path("data/processed/ml/splits/test.csv")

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

    # Prevent negative rainfall predictions
    predicted = np.maximum(predicted, 0)

    return {
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": np.sqrt(mean_squared_error(actual, predicted)),
        "R2": r2_score(actual, predicted)
    }


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():

    print("\n========== WEATHERGPT FINAL MODEL TESTING ==========\n")

    # Step 1: Validate files
    if not TEST_FILE.exists():
        raise FileNotFoundError(f"Test file not found: {TEST_FILE}")

    # Step 2: Load untouched test dataset
    test = pd.read_csv(TEST_FILE)

    print(f"Test records: {len(test)}")
    print(f"Cities: {test['city'].nunique()}")

    print(
        f"Test target dates: "
        f"{test['target_date'].min()} to "
        f"{test['target_date'].max()}"
    )

    # Step 3: Prepare features
    feature_columns = [
        col for col in test.columns
        if col not in EXCLUDED_COLUMNS
    ]

    X_test = test[feature_columns].copy()

    print(f"Input features: {len(feature_columns)}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    overall_results = []
    city_results = []

    # Step 4: Evaluate both forecasting targets
    for target_name, config in MODEL_CONFIG.items():

        print(f"\n========== {target_name.upper()} TESTING ==========")

        target_column = config["target"]
        baseline_column = config["baseline"]

        y_actual = test[target_column].to_numpy()

        # Persistence baseline
        baseline_predictions = test[baseline_column].to_numpy()

        baseline_metrics = calculate_metrics(
            y_actual,
            baseline_predictions
        )

        overall_results.append({
            "target": target_name,
            "model": "Persistence Baseline",
            **baseline_metrics
        })

        print(
            f"Persistence Baseline | "
            f"MAE: {baseline_metrics['MAE']:.4f} | "
            f"RMSE: {baseline_metrics['RMSE']:.4f} | "
            f"R2: {baseline_metrics['R2']:.4f}"
        )

        # City-wise baseline metrics
        for city in sorted(test["city"].unique()):

            mask = test["city"].to_numpy() == city

            metrics = calculate_metrics(
                y_actual[mask],
                baseline_predictions[mask]
            )

            city_results.append({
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

            model = joblib.load(model_path)

            print(f"\nTesting {model_filename}...")

            predictions = model.predict(X_test)

            if target_name == "precipitation":
                predictions = np.maximum(predictions, 0)

            metrics = calculate_metrics(
                y_actual,
                predictions
            )

            overall_results.append({
                "target": target_name,
                "model": model_filename.replace(".joblib", ""),
                **metrics
            })

            print(
                f"MAE: {metrics['MAE']:.4f} | "
                f"RMSE: {metrics['RMSE']:.4f} | "
                f"R2: {metrics['R2']:.4f}"
            )

            # City-wise evaluation
            for city in sorted(test["city"].unique()):

                mask = test["city"].to_numpy() == city

                city_metrics = calculate_metrics(
                    y_actual[mask],
                    predictions[mask]
                )

                city_results.append({
                    "target": target_name,
                    "city": city,
                    "model": model_filename.replace(".joblib", ""),
                    **city_metrics
                })

    # Step 5: Save overall test comparison
    overall_df = pd.DataFrame(overall_results)

    overall_df.to_csv(
        REPORT_DIR / "final_test_model_comparison.csv",
        index=False
    )

    # Step 6: Save city-wise test performance
    city_df = pd.DataFrame(city_results)

    city_df.to_csv(
        REPORT_DIR / "final_test_city_performance.csv",
        index=False
    )

    # Step 7: Display overall results
    print("\n========== FINAL TEST COMPARISON ==========\n")

    print(
        overall_df.to_string(
            index=False,
            formatters={
                "MAE": "{:.4f}".format,
                "RMSE": "{:.4f}".format,
                "R2": "{:.4f}".format
            }
        )
    )

    print("\n========== FINAL TEST REPORTS ==========")

    print(REPORT_DIR / "final_test_model_comparison.csv")
    print(REPORT_DIR / "final_test_city_performance.csv")

    print("\nWEATHERGPT FINAL TESTING COMPLETED!")


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
