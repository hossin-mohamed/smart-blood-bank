import os
import yaml
import pandas as pd

def test_config_files_exist_and_valid():
    config_dir = os.path.join(os.path.dirname(__file__), "..", "config")
    
    # 1. Check CSV files exist
    assert os.path.exists(os.path.join(config_dir, "blood_groups.csv"))
    assert os.path.exists(os.path.join(config_dir, "blood_products.csv"))
    assert os.path.exists(os.path.join(config_dir, "facility_profiles.csv"))

    # 2. Exactly 15 facilities in facility_profiles.csv
    fac_df = pd.read_csv(os.path.join(config_dir, "facility_profiles.csv"))
    assert len(fac_df) == 15, f"Expected 15 facilities, got {len(fac_df)}"

    # 3. Exactly 3 components: RedCells, Platelets, Plasma
    prod_df = pd.read_csv(os.path.join(config_dir, "blood_products.csv"))
    assert len(prod_df) == 4, f"Expected 4 components, got {len(prod_df)}"
    assert set(prod_df["product_name"]) == {"RedCells", "Platelets", "Plasma", "WB"}

    # Shelf life in days per BR-06: RedCells 42, Platelets 5, Plasma 365
    shelf_map = dict(zip(prod_df["product_name"], prod_df["shelf_life_days"]))
    assert shelf_map["RedCells"] == 42
    assert shelf_map["Platelets"] == 5
    assert shelf_map["Plasma"] == 365
    assert shelf_map["WB"] == 35

    # 4. Check YAML files exist and can be loaded
    yaml_files = [
        "demand_parameters.yaml",
        "supply_parameters.yaml",
        "inventory_parameters.yaml",
        "temporal_parameters.yaml"
    ]
    for yf in yaml_files:
        path = os.path.join(config_dir, yf)
        assert os.path.exists(path), f"Missing {yf}"
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            assert data is not None, f"Failed to parse {yf}"

    # 5. Check daily temporal parameters (728 days from 2024-01-07)
    with open(os.path.join(config_dir, "temporal_parameters.yaml"), "r", encoding="utf-8") as f:
        temp_params = yaml.safe_load(f)
        assert temp_params["total_days"] == 728
        assert temp_params["start_date"] == "2024-01-07"
        assert temp_params["forecast_horizon_days"] == 7

    # 6. Check README_COMPATIBILITY.md exists
    readme_path = os.path.join(config_dir, "README_COMPATIBILITY.md")
    assert os.path.exists(readme_path)

