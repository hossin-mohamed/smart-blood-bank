import os
import pandas as pd

def test_demand_generation():
    output_path = os.path.join(os.path.dirname(__file__), "..", "output", "demand_dataset.csv")
    
    # 1. Check file exists
    assert os.path.exists(output_path), "demand_dataset.csv not found in output/"

    df = pd.read_csv(output_path)

    # 2. Row count check: 15 facilities * 8 blood types * 3 components * 730 days = 350,400 rows
    assert len(df) == 350400, f"Expected 350,400 rows, got {len(df)}"

    # 3. Required columns check
    expected_cols = {"hospital_id", "blood_type", "component", "usage_date", "units_used"}
    assert expected_cols.issubset(df.columns), f"Missing columns. Got {df.columns.tolist()}"

    # 4. No missing values or negative values
    assert df.isnull().sum().sum() == 0, "Found missing values in demand dataset"
    assert (df["units_used"] >= 0).all(), "Found negative units_used values"

    # 5. Check cardinality & dimensions
    assert df["hospital_id"].nunique() == 15, f"Expected 15 facilities, got {df['hospital_id'].nunique()}"
    assert df["blood_type"].nunique() == 8, f"Expected 8 blood types, got {df['blood_type'].nunique()}"
    assert set(df["component"].unique()) == {"RedCells", "Platelets", "Plasma", "WB"}, f"Unexpected components: {df['component'].unique()}"

    # 6. Check date range: 730 days starting from 2024-01-01
    dates = pd.to_datetime(df["usage_date"])
    assert dates.min().strftime("%Y-%m-%d") == "2024-01-01"
    assert dates.max().strftime("%Y-%m-%d") == "2025-12-30"
    assert dates.nunique() == 730, f"Expected 730 unique dates, got {dates.nunique()}"
