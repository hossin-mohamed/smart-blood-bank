import pandas as pd

# Read original dataset
df = pd.read_csv("original_data.csv")

# Select required columns
df = df[
    [
        "facility_id",
        "year",
        "month",
        "blood_group",
        "product_name",
        "units_requested_month",
        "units_collected_month"
    ]
].copy()

# Convert blood group names
blood_mapping = {
    "A_pos": "A+",
    "A_neg": "A-",
    "B_pos": "B+",
    "B_neg": "B-",
    "AB_pos": "AB+",
    "AB_neg": "AB-",
    "O_pos": "O+",
    "O_neg": "O-"
}

df["blood_group"] = df["blood_group"].replace(
    blood_mapping
)

# Group each facility separately
monthly_data = df.groupby(
    [
        "facility_id",
        "year",
        "month",
        "blood_group",
        "product_name"
    ],
    as_index=False
).agg(
    units_requested_month=(
        "units_requested_month", "sum"
    ),
    units_donated_month=(
        "units_collected_month", "sum"
    )
)

# Sort records
monthly_data = monthly_data.sort_values(
    [
        "facility_id",
        "year",
        "month",
        "blood_group",
        "product_name"
    ]
)

# Save new dataset
monthly_data.to_csv(
    "blood_facility_monthly.csv",
    index=False
)

print("Dataset prepared successfully!")

print("\nFirst 20 records:")
print(monthly_data.head(20))

print("\nNumber of facilities:")
print(monthly_data["facility_id"].nunique())

print("\nTotal records:")
print(len(monthly_data))