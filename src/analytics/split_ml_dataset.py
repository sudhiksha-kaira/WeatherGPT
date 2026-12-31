
from pathlib import Path

import pandas as pd


# ==========================================
# CONFIGURATION
# ==========================================

INPUT_FILE = Path(
    "data/processed/ml/weather_forecasting_dataset.csv"
)

OUTPUT_DIR = Path("data/processed/ml/splits")

TRAIN_START = "2021-01-01"
TRAIN_END = "2023-12-31"

VAL_START = "2024-01-01"
VAL_END = "2024-12-31"

TEST_START = "2025-01-01"
TEST_END = "2025-12-31"


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():

    print("\n========== WEATHERGPT CHRONOLOGICAL SPLITTING ==========\n")

    # Step 1: Load dataset
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE)

    df["date"] = pd.to_datetime(df["date"])

    print(f"Total records loaded: {len(df)}")

    # Step 2: Create forecast target date
    # The row's date is the observation date.
    # The target date is the following day.

    df["target_date"] = df["date"] + pd.Timedelta(days=1)

    # Step 3: Define chronological periods

    train = df[
        (df["target_date"] >= TRAIN_START)
        & (df["target_date"] <= TRAIN_END)
    ].copy()

    validation = df[
        (df["target_date"] >= VAL_START)
        & (df["target_date"] <= VAL_END)
    ].copy()

    test = df[
        (df["target_date"] >= TEST_START)
        & (df["target_date"] <= TEST_END)
    ].copy()

    # Step 4: Validate split records

    if train.empty or validation.empty or test.empty:
        raise ValueError("One or more dataset splits are empty")

    assert train["target_date"].max() < validation["target_date"].min()
    assert validation["target_date"].max() < test["target_date"].min()

    # Step 5: Check city representation

    expected_cities = set(df["city"].unique())

    for name, split in [
        ("Training", train),
        ("Validation", validation),
        ("Testing", test)
    ]:

        actual_cities = set(split["city"].unique())

        if actual_cities != expected_cities:
            raise ValueError(f"City mismatch in {name} dataset")

    # Step 6: Save datasets

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    train.to_csv(OUTPUT_DIR / "train.csv", index=False)
    validation.to_csv(OUTPUT_DIR / "validation.csv", index=False)
    test.to_csv(OUTPUT_DIR / "test.csv", index=False)

    # Step 7: Display report

    print("\n========== SPLITTING REPORT ==========\n")

    print(f"Training records: {len(train)}")
    print(f"Validation records: {len(validation)}")
    print(f"Testing records: {len(test)}")

    print(f"\nTraining target dates: {train['target_date'].min().date()} to {train['target_date'].max().date()}")
    print(f"Validation target dates: {validation['target_date'].min().date()} to {validation['target_date'].max().date()}")
    print(f"Testing target dates: {test['target_date'].min().date()} to {test['target_date'].max().date()}")

    print("\nCities in each split:")
    print(f"Training: {train['city'].nunique()}")
    print(f"Validation: {validation['city'].nunique()}")
    print(f"Testing: {test['city'].nunique()}")

    total_records = len(train) + len(validation) + len(test)

    assert total_records == len(df), "Some records were lost or duplicated"

    print(f"\nTotal split records: {total_records}")
    print(f"Original records: {len(df)}")

    print("\nOutput directory:")
    print(OUTPUT_DIR)

    print("\nCHRONOLOGICAL DATA SPLITTING COMPLETED SUCCESSFULLY!")


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
