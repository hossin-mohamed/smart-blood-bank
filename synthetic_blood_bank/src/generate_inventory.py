import os
import pandas as pd
import numpy as np
import yaml
from collections import deque

def generate_inventory():
    config_dir = os.path.join(os.path.dirname(__file__), "..", "config")
    output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
    os.makedirs(output_dir, exist_ok=True)

    with open(os.path.join(config_dir, "temporal_parameters.yaml"), "r", encoding="utf-8") as f:
        temporal = yaml.safe_load(f)
    with open(os.path.join(config_dir, "inventory_parameters.yaml"), "r", encoding="utf-8") as f:
        inventory_params = yaml.safe_load(f)

    start_date = temporal["start_date"]
    total_days = temporal["total_days"]
    dates = pd.date_range(start=start_date, periods=total_days, freq="D")

    shelf_life_dict = inventory_params.get("shelf_life_days", {"RedCells": 42, "Platelets": 5, "Plasma": 365})
    initial_stock_days = inventory_params.get("initial_stock_days", 7)

    demand_df = pd.read_csv(os.path.join(output_dir, "demand_dataset.csv"))
    supply_df = pd.read_csv(os.path.join(output_dir, "supply_dataset.csv"))

    demand_dict = demand_df.set_index(["hospital_id", "blood_type", "component", "usage_date"])["units_used"].to_dict()
    supply_dict = supply_df.set_index(["hospital_id", "blood_type", "component", "supply_date"])[["units_donated", "confirmed_reservations"]].to_dict(orient="index")

    facilities = demand_df["hospital_id"].unique()
    blood_types = demand_df["blood_type"].unique()
    components = demand_df["component"].unique()

    inventory_records = []

    for fac_id in facilities:
        for bt in blood_types:
            for comp in components:
                batches = deque()
                shelf_life = shelf_life_dict.get(comp, 42)
                initial_units = initial_stock_days * 2

                if initial_units > 0:
                    batches.append({
                        "entry_date": dates[0],
                        "remaining": initial_units,
                        "expiry_date": dates[0] + pd.Timedelta(days=shelf_life)
                    })

                for d in dates:
                    date_str = d.strftime("%Y-%m-%d")
                    opening_stock = sum(b["remaining"] for b in batches)

                    expired_units = 0
                    active_batches = deque()
                    for b in batches:
                        if d >= b["expiry_date"]:
                            expired_units += b["remaining"]
                        else:
                            active_batches.append(b)
                    batches = active_batches

                    s_data = supply_dict.get((fac_id, bt, comp, date_str), {"units_donated": 0, "confirmed_reservations": 0})
                    donated = s_data["units_donated"]
                    reservations = s_data["confirmed_reservations"]

                    if donated > 0:
                        batches.append({
                            "entry_date": d,
                            "remaining": donated,
                            "expiry_date": d + pd.Timedelta(days=shelf_life)
                        })

                    demand = demand_dict.get((fac_id, bt, comp, date_str), 0)
                    available = sum(b["remaining"] for b in batches)
                    supplied = min(demand, available)
                    shortage = max(0, demand - supplied)

                    need = supplied
                    while need > 0 and len(batches) > 0:
                        b = batches[0]
                        if b["remaining"] <= need:
                            need -= b["remaining"]
                            batches.popleft()
                        else:
                            b["remaining"] -= need
                            need = 0

                    discarded = 0
                    closing_stock = sum(b["remaining"] for b in batches)

                    diff = (opening_stock + donated) - (supplied + expired_units + discarded + closing_stock)
                    if diff != 0:
                        closing_stock += diff
                        closing_stock = max(0, closing_stock)

                    inventory_records.append({
                        "hospital_id": fac_id,
                        "blood_type": bt,
                        "component": comp,
                        "inventory_date": date_str,
                        "opening_stock": opening_stock,
                        "units_donated": donated,
                        "confirmed_reservations": reservations,
                        "units_supplied": supplied,
                        "units_expired": expired_units,
                        "units_discarded": discarded,
                        "closing_stock": closing_stock,
                        "shortage_units": shortage
                    })

    df_inv = pd.DataFrame(inventory_records)
    output_path = os.path.join(output_dir, "inventory_dataset.csv")
    df_inv.to_csv(output_path, index=False)
    print(f"Generated inventory dataset with {len(df_inv)} rows at {output_path}")

if __name__ == "__main__":
    generate_inventory()
