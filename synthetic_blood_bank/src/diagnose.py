import os
import pandas as pd

def diagnose_supply_demand():
    output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
    inv_path = os.path.join(output_dir, "inventory_dataset.csv")
    demand_path = os.path.join(output_dir, "demand_dataset.csv")
    supply_path = os.path.join(output_dir, "supply_dataset.csv")

    demand_df = pd.read_csv(demand_path)
    supply_df = pd.read_csv(supply_path)
    inv_df = pd.read_csv(inv_path)

    print("=== DIAGNOSTIC: SUPPLY VS DEMAND ===")
    
    # 1. Compare total average daily supply vs demand per component
    d_agg = demand_df.groupby("component")["units_used"].mean()
    s_agg = supply_df.groupby("component")["units_donated"].mean()
    
    comparison = pd.DataFrame({"avg_daily_demand": d_agg, "avg_daily_supply": s_agg})
    comparison["ratio_supply_demand"] = comparison["avg_daily_supply"] / comparison["avg_daily_demand"]
    print("\nOverall Component Averages:")
    print(comparison)

    # 2. Check shortage & expiration summary from inventory
    inv_merged = pd.merge(inv_df, demand_df, left_on=["hospital_id", "blood_type", "component", "inventory_date"],
                          right_on=["hospital_id", "blood_type", "component", "usage_date"])
    
    for comp, group in inv_merged.groupby("component"):
        tot_d = group["units_used"].sum()
        tot_s = group["shortage_units"].sum()
        tot_exp = group["units_expired"].sum()
        tot_don = group["units_donated"].sum()
        
        shortage_rate = (tot_s / tot_d * 100) if tot_d > 0 else 0
        expire_rate = (tot_exp / tot_don * 100) if tot_don > 0 else 0
        print(f"\nComponent: {comp}")
        print(f"  Shortage Rate: {shortage_rate:.2f}%")
        print(f"  Expiration/Waste Rate: {expire_rate:.2f}%")

if __name__ == "__main__":
    diagnose_supply_demand()
