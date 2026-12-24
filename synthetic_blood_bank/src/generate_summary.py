import os
import pandas as pd

def generate_summary():
    output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
    inv_path = os.path.join(output_dir, "inventory_dataset.csv")
    demand_path = os.path.join(output_dir, "demand_dataset.csv")

    if not os.path.exists(inv_path) or not os.path.exists(demand_path):
        print("Required datasets not found.")
        return

    inv_df = pd.read_csv(inv_path)
    demand_df = pd.read_csv(demand_path)

    merged = pd.merge(inv_df, demand_df, left_on=["hospital_id", "blood_type", "component", "inventory_date"],
                      right_on=["hospital_id", "blood_type", "component", "usage_date"])

    print("=== SUMMARY METRICS BY COMPONENT ===")
    for comp, group in merged.groupby("component"):
        total_demand = group["units_used"].sum()
        total_shortage = group["shortage_units"].sum()
        unmet_pct = (total_shortage / total_demand * 100) if total_demand > 0 else 0.0

        zero_stock_days = (group["closing_stock"] == 0).mean() * 100
        
        total_donated = group["units_donated"].sum()
        total_expired = group["units_expired"].sum()
        expired_pct = (total_expired / total_donated * 100) if total_donated > 0 else 0.0

        print(f"\nComponent: {comp}")
        print(f"  - Unmet Demand Rate: {unmet_pct:.2f}%")
        print(f"  - Zero Stock Days Rate: {zero_stock_days:.2f}%")
        print(f"  - Expired / Donated Rate: {expired_pct:.2f}%")

if __name__ == "__main__":
    generate_summary()
