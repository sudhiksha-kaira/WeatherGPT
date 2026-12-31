
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline

from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ==========================================
# CONFIGURATION
# ==========================================

DATA_DIR = Path("data/processed/ml/splits")

TRAIN_FILE = DATA_DIR / "train.csv"
VALIDATION_FILE = DATA_DIR / "validation.csv"

MODEL_DIR = Path("models/weather_forecasting")
RESULT_DIR = Path("reports/ml")

TARGETS = {
    "temperature": {
        "column": "target_temperature_next_day",
        "baseline": "temperature_2m_mean"
    },
    "precipitation": {
        "column": "target_precipitation_next_day",
        "baseline": "precipitation_sum"
    }
}

EXCLUDED_COLUMNS = [
    "date",
    "target_date",
    "target_temperature_next_day",
    "target_precipitation_next_day"
]


# ==========================================
# MODEL DEFINITIONS
# ==========================================

def get_models():

    return {
        "Linear Regression": LinearRegression(),

        "Decision Tree": DecisionTreeRegressor(
            max_depth=20,
            min_samples_leaf=5,
            random_state=42
        ),

        "Random Forest": RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        ),

        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=3,
            loss="huber",
            random_state=42
        )
    }


# ==========================================
# PREPROCESSING
# ==========================================

def create_preprocessor(X):

    categorical_columns = X.select_dtypes(
        include=["object", "category", "string"]
    ).columns.tolist()

    numerical_columns = [
        col for col in X.columns
        if col not in categorical_columns
    ]

    # Support both newer and older scikit-learn versions
    try:
        encoder = OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False
        )
    except TypeError:
        encoder = OneHotEncoder(
            handle_unknown="ignore",
            sparse=False
        )

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numerical",
                StandardScaler(),
                numerical_columns
            ),
            (
                "categorical",
                encoder,
                categorical_columns
            )
        ],
        remainder="drop"
    )

    return preprocessor


# ==========================================
# EVALUATION
# ==========================================

def evaluate_model(model_name, y_actual, y_predicted, target_name):

    # Rainfall cannot be negative.
    if target_name == "precipitation":
        y_predicted = np.maximum(y_predicted, 0)

    mae = mean_absolute_error(
        y_actual,
        y_predicted
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_actual,
            y_predicted
        )
    )

    r2 = r2_score(
        y_actual,
        y_predicted
    )

    return {
        "target": target_name,
        "model": model_name,
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2
    }


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():

    print("\n========== WEATHERGPT MODEL TRAINING ==========\n")

    # Step 1: Check required files
    if not TRAIN_FILE.exists():
        raise FileNotFoundError(f"Training file not found: {TRAIN_FILE}")

    if not VALIDATION_FILE.exists():
        raise FileNotFoundError(
            f"Validation file not found: {VALIDATION_FILE}"
        )

    # Step 2: Load training and validation data
    train = pd.read_csv(TRAIN_FILE)
    validation = pd.read_csv(VALIDATION_FILE)

    print(f"Training records: {len(train)}")
    print(f"Validation records: {len(validation)}")

    # Step 3: Prepare directories
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    # Step 4: Prepare input features
    feature_columns = [
        col for col in train.columns
        if col not in EXCLUDED_COLUMNS
    ]

    X_train = train[feature_columns].copy()
    X_validation = validation[feature_columns].copy()

    # Check feature consistency
    assert list(X_train.columns) == list(X_validation.columns)

    print(f"Input features: {len(feature_columns)}")

    # Step 5: Train and evaluate models
    results = []

    for target_name, target_info in TARGETS.items():

        target_column = target_info["column"]
        baseline_column = target_info["baseline"]

        print(f"\n========== {target_name.upper()} FORECASTING ==========")

        y_train = train[target_column]
        y_validation = validation[target_column]

        # Persistence baseline:
        # Predict tomorrow using today's observed weather.
        baseline_predictions = validation[baseline_column].to_numpy()

        baseline_result = evaluate_model(
            "Persistence Baseline",
            y_validation,
            baseline_predictions,
            target_name
        )

        results.append(baseline_result)

        print(
            f"Persistence Baseline | "
            f"MAE: {baseline_result['MAE']:.4f} | "
            f"RMSE: {baseline_result['RMSE']:.4f} | "
            f"R2: {baseline_result['R2']:.4f}"
        )

        # Train four ML models
        for model_name, estimator in get_models().items():

            print(f"\nTraining {model_name}...")

            preprocessor = create_preprocessor(X_train)

            pipeline = Pipeline(
                steps=[
                    ("preprocessor", preprocessor),
                    ("model", estimator)
                ]
            )

            # Fit using training data only
            pipeline.fit(X_train, y_train)

            # Evaluate using validation data
            predictions = pipeline.predict(X_validation)

            result = evaluate_model(
                model_name,
                y_validation,
                predictions,
                target_name
            )

            results.append(result)

            print(
                f"{model_name} | "
                f"MAE: {result['MAE']:.4f} | "
                f"RMSE: {result['RMSE']:.4f} | "
                f"R2: {result['R2']:.4f}"
            )

            # Save trained model
            model_filename = (
                f"{target_name}_{model_name.lower().replace(' ', '_')}.joblib"
            )

            joblib.dump(
                pipeline,
                MODEL_DIR / model_filename
            )

            print(f"Saved: {model_filename}")

    # Step 6: Save comparison report
    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        by=["target", "MAE"]
    ).reset_index(drop=True)

    result_file = RESULT_DIR / "validation_model_comparison.csv"

    results_df.to_csv(
        result_file,
        index=False
    )

    # Step 7: Display comparison
    print("\n========== VALIDATION MODEL COMPARISON ==========\n")

    print(
        results_df.to_string(
            index=False,
            formatters={
                "MAE": "{:.4f}".format,
                "RMSE": "{:.4f}".format,
                "R2": "{:.4f}".format
            }
        )
    )

    # Step 8: Display best models
    print("\n========== BEST VALIDATION MODELS ==========\n")

    for target_name in TARGETS:

        target_results = results_df[
            (results_df["target"] == target_name)
            & (results_df["model"] != "Persistence Baseline")
        ]

        best_model = target_results.sort_values(
            "MAE"
        ).iloc[0]

        print(
            f"{target_name.title()}: {best_model['model']} "
            f"(MAE: {best_model['MAE']:.4f})"
        )

    print("\nSaved model directory:")
    print(MODEL_DIR)

    print("\nSaved comparison report:")
    print(result_file)

    print("\nWEATHERGPT MODEL TRAINING COMPLETED!")


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
