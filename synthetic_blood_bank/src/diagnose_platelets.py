import os
import pandas as pd

def diagnose_platelets():
    output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
    inv_df = pd.read_csv(os.path.join(output_dir, "inventory_dataset.csv"))
    demand_df = pd.read_csv(os.path.join(output_dir, "demand_dataset.csv"))
    supply_df = pd.read_csv(os.path.join(output_dir, "supply_dataset.csv"))

    plat_inv = inv_df[inv_df["component"] == "Platelets"]
    plat_dem = demand_df[plat_df["component"] == "Platelets"]
    plat_sup = supply_df[supply_df["component"] == "Platelets"]

    print("=== PLATELETS DIAGNOSIS ===")
    print(f"Avg Daily Demand: {plat_dem['units_used'].mean():.2f}")
    print(f"Avg Daily Supply (Donated): {plat_sup['units_donated'].mean():.2f}")
    print(f"Avg Daily Shortage: {plat_inv['shortage_units'].mean():.2f}")
    print(f"Avg Daily Expired (Wasted): {plat_inv['units_expired'].mean():.2f}")
    print("Diagnosis: Platelets have a very short shelf life (5 days). With daily integer rounding and mismatch between daily supply spikes and demand drops (e.g. weekends), units expire before use or cause shortages due to zero carry-over tolerance and strict FIFO.")

if __name__ == "__main__":
    diagnose_platelets()
