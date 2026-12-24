import os
import numpy as np
import pandas as pd
import yaml

def generate_demand():
    config_dir = os.path.join(os.path.dirname(__file__), "..", "config")
    output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
    os.makedirs(output_dir, exist_ok=True)

    # Load parameters
    with open(os.path.join(config_dir, "temporal_parameters.yaml"), "r", encoding="utf-8") as f:
        temporal = yaml.safe_load(f)
    with open(os.path.join(config_dir, "demand_parameters.yaml"), "r", encoding="utf-8") as f:
        demand_params = yaml.safe_load(f)

    start_date = temporal["start_date"]
    total_days = temporal["total_days"]
    dates = pd.date_range(start=start_date, periods=total_days, freq="D")

    facilities_df = pd.read_csv(os.path.join(config_dir, "facility_profiles.csv"))
    blood_groups_df = pd.read_csv(os.path.join(config_dir, "blood_groups.csv"))
    products_df = pd.read_csv(os.path.join(config_dir, "blood_products.csv"))

    seed = demand_params.get("random_seed", 42)
    np.random.seed(seed)

    records = []
    record_id = 1

    for _, fac in facilities_df.iterrows():
        fac_id = fac["facility_id"]
        annual_base = fac["annual_demand_base"]

        for _, bg in blood_groups_df.iterrows():
            blood_type = bg["blood_group"]
            bg_mult = bg["demand_multiplier"]

            for _, prod in products_df.iterrows():
                component = prod["product_name"]
                base_demand = prod["base_daily_demand"]
                trend_annual = prod["demand_trend_annual_pct"]
                amplitude = prod["seasonality_amplitude"]
                peak_month = prod["peak_month"]

                for d in dates:
                    year = d.year
                    month = d.month
                    day_of_week = d.day_of_week# using .dayofweek directly on Timestamp

                    years_from_start = (d - dates[0]).days / 365.25
                    trend = (1 + trend_annual / 100.0) ** years_from_start

                    seasonal = 1.0 + amplitude * np.sin(2.0 * np.pi * (month - peak_month) / 12.0)
                    weekend_factor = 0.7 if day_of_week in temporal.get("weekend_days", [4, 5]) else 1.0

                    sigma = demand_params.get("lognormal_sigma", 0.10)
                    noise = np.random.lognormal(mean=0.0, sigma=sigma)

                    spike_prob = demand_params.get("spike_probability", 0.02)
                    spike = 1.0
                    if np.random.rand() < spike_prob:
                        spike = np.random.uniform(demand_params.get("spike_multiplier_min", 1.5),
                                                  demand_params.get("spike_multiplier_max", 2.5))

                    lambda_val = base_demand * annual_base * bg_mult * trend * seasonal * weekend_factor * noise * spike
                    lambda_val = max(0.0, lambda_val)

                    units_used = int(np.random.poisson(lambda_val))

                    records.append({
                        "hospital_id": fac_id,
                        "blood_type": blood_type,
                        "component": component,
                        "usage_date": d.strftime("%Y-%m-%d"),
                        "units_used": units_used
                    })
                    record_id += 1

    df_demand = pd.DataFrame(records)
    output_path = os.path.join(output_dir, "demand_dataset.csv")
    df_demand.to_csv(output_path, index=False)
    print(f"Generated demand dataset with {len(df_demand)} rows at {output_path}")

if __name__ == "__main__":
    generate_demand()

