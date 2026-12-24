import os
import numpy as np
import pandas as pd
import yaml

def generate_supply():
    config_dir = os.path.join(os.path.dirname(__file__), "..", "config")
    output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
    os.makedirs(output_dir, exist_ok=True)

    with open(os.path.join(config_dir, "temporal_parameters.yaml"), "r", encoding="utf-8") as f:
        temporal = yaml.safe_load(f)
    with open(os.path.join(config_dir, "supply_parameters.yaml"), "r", encoding="utf-8") as f:
        supply_params = yaml.safe_load(f)

    start_date = temporal["start_date"]
    total_days = temporal["total_days"]
    dates = pd.date_range(start=start_date, periods=total_days, freq="D")

    facilities_df = pd.read_csv(os.path.join(config_dir, "facility_profiles.csv"))
    blood_groups_df = pd.read_csv(os.path.join(config_dir, "blood_groups.csv"))
    products_df = pd.read_csv(os.path.join(config_dir, "blood_products.csv"))
    demand_df = pd.read_csv(os.path.join(output_dir, "demand_dataset.csv"))

    mean_demand = demand_df.groupby(["hospital_id", "blood_type", "component"])["units_used"].mean().reset_index()
    demand_dict = mean_demand.set_index(["hospital_id", "blood_type", "component"])["units_used"].to_dict()

    seed = supply_params.get("random_seed", 42)
    np.random.seed(seed)

    records = []

    for _, fac in facilities_df.iterrows():
        fac_id = fac["facility_id"]
        capacity_monthly = fac["collection_capacity_monthly"]
        capacity_daily = capacity_monthly / 30.0

        for _, bg in blood_groups_df.iterrows():
            blood_type = bg["blood_group"]

            for _, prod in products_df.iterrows():
                component = prod["product_name"]
                base_mean_demand = demand_dict.get((fac_id, blood_type, component), 1.0)

                for d in dates:
                    month = d.month
                    seasonal = 1.0 + supply_params.get("seasonal_amplitude", 0.15) * np.sin(2.0 * np.pi * (month - supply_params.get("seasonal_peak_month", 6)) / 12.0)
                    
                    campaign_mult = 1.0
                    if month in supply_params.get("campaign_months", [1, 6, 9, 12]) and d.day <= 7:
                        campaign_mult = supply_params.get("campaign_multiplier", 1.3)

                    sigma = supply_params.get("lognormal_sigma", 0.12)
                    noise = np.random.lognormal(mean=0.0, sigma=sigma)

                    factor = 1.20 if component == "Platelets" else 1.08
                    target_supply = base_mean_demand * factor * seasonal * campaign_mult * noise
                    units_donated = int(min(np.random.poisson(target_supply), capacity_daily * 2))

                    confirmed_reservations = int(np.random.binomial(units_donated, 0.94))

                    records.append({
                        "hospital_id": fac_id,
                        "blood_type": blood_type,
                        "component": component,
                        "supply_date": d.strftime("%Y-%m-%d"),
                        "units_donated": units_donated,
                        "confirmed_reservations": confirmed_reservations
                    })

    df_supply = pd.DataFrame(records)
    output_path = os.path.join(output_dir, "supply_dataset.csv")
    df_supply.to_csv(output_path, index=False)
    print(f"Generated balanced supply dataset with {len(df_supply)} rows at {output_path}")

if __name__ == "__main__":
    generate_supply()

