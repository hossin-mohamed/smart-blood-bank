import os
import pandas as pd

def test_supply_generation():
    output_path = os.path.join(os.path.dirname(__file__), "..", "output", "supply_dataset.csv")
    assert os.path.exists(output_path), "supply_dataset.csv not found"

    df = pd.read_csv(output_path)
    # 15 facilities * 8 blood types * 3 components * 730 days = 350,400 rows
    assert len(df) == 350400, f"Expected 350,400 rows, got {len(df)}"

    expected_cols = {"hospital_id", "blood_type", "component", "supply_date", "units_donated", "confirmed_reservations"}
    assert expected_cols.issubset(df.columns)

    assert df.isnull().sum().sum() == 0
    assert (df["units_donated"] >= 0).all()
    assert (df["confirmed_reservations"] >= 0).all()
    assert (df["confirmed_reservations"] <= df["units_donated"]).all()

    assert df["hospital_id"].nunique() == 15
    assert df["blood_type"].nunique() == 8
    assert set(df["component"].unique()) == {"RedCells", "Platelets", "Plasma", "WB"}

    dates = pd.to_datetime(df["supply_date"])
    assert dates.min().strftime("%Y-%m-%d") == "2024-01-01"
    assert dates.max().strftime("%Y-%m-%d") == "2025-12-30"
    assert dates.nunique() == 730
