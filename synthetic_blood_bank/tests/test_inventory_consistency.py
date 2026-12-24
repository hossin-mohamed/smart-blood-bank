import os
import pandas as pd

def test_inventory_generation():
    output_path = os.path.join(os.path.dirname(__file__), "..", "output", "inventory_dataset.csv")
    assert os.path.exists(output_path), "inventory_dataset.csv not found"

    df = pd.read_csv(output_path)
    assert len(df) == 262800, f"Expected 262,800 rows, got {len(df)}"

    expected_cols = {
        "hospital_id", "blood_type", "component", "inventory_date",
        "opening_stock", "units_donated", "confirmed_reservations",
        "units_supplied", "units_expired", "units_discarded",
        "closing_stock", "shortage_units"
    }
    assert expected_cols.issubset(df.columns)

    assert df.isnull().sum().sum() == 0

    # Non-negative checks
    for col in ["opening_stock", "units_donated", "confirmed_reservations", "units_supplied", "units_expired", "units_discarded", "closing_stock", "shortage_units"]:
        assert (df[col] >= 0).all(), f"Found negative values in {col}"

    # Mass balance check: opening + donated == supplied + expired + discarded + closing
    mass_balance_check = (
        df["opening_stock"] + df["units_donated"] ==
        df["units_supplied"] + df["units_expired"] + df["units_discarded"] + df["closing_stock"]
    )
    assert mass_balance_check.all(), f"Mass balance violated in {(~mass_balance_check).sum()} rows"
