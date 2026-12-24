import pandas as pd
import numpy as np

np.random.seed(42)

# Read original prepared data
df = pd.read_csv("blood_facility_monthly.csv")

# Keep packed RBC only
df = df[df["product_name"] == "packed_RBC"].copy()

# Keep required columns
df = df[
    [
        "facility_id",
        "year",
        "month",
        "blood_group",
        "product_name",
        "units_requested_month",
        "units_donated_month"
    ]
]

# Remove duplicate records if any
df = df.drop_duplicates(
    subset=["facility_id", "year", "month", "blood_group"]
)

# Get all facilities and blood groups
facilities = sorted(df["facility_id"].unique())

blood_groups = [
    "A+", "A-", "B+", "B-",
    "AB+", "AB-", "O+", "O-"
]

# Global averages by blood group
group_request = df.groupby("blood_group")[
    "units_requested_month"
].median()

group_donation_ratio = (
    df["units_donated_month"] /
    df["units_requested_month"].clip(lower=1)
)

df["donation_ratio"] = group_donation_ratio

group_ratio = df.groupby("blood_group")[
    "donation_ratio"
].median()

# Facility and blood group averages
facility_stats = df.groupby(
    ["facility_id", "blood_group"]
).agg(
    request_median=("units_requested_month", "median"),
    donation_ratio=("donation_ratio", "median")
)

# Create complete monthly records
records = []

for facility in facilities:
    for blood in blood_groups:

        actual = df[
            (df["facility_id"] == facility) &
            (df["blood_group"] == blood)
        ]

        if len(actual) > 0:
            request_base = actual["units_requested_month"].median()
            ratio_base = actual["donation_ratio"].median()

            # Blend sparse facility data with group average
            weight = min(len(actual) / 6, 1)

            request_base = (
                weight * request_base
                + (1 - weight) * group_request[blood]
            )

            ratio_base = (
                weight * ratio_base
                + (1 - weight) * group_ratio[blood]
            )
        else:
            request_base = group_request[blood]
            ratio_base = group_ratio[blood]

        # Actual months
        actual_months = set(
            zip(actual["year"], actual["month"])
        )

        for year in range(2021, 2025):
            for month in range(1, 13):

                if (year, month) in actual_months:
                    row = actual[
                        (actual["year"] == year) &
                        (actual["month"] == month)
                    ].iloc[0]

                    records.append({
                        "facility_id": facility,
                        "year": year,
                        "month": month,
                        "blood_group": blood,
                        "product_name": "packed_RBC",
                        "units_requested_month": int(
                            row["units_requested_month"]
                        ),
                        "units_donated_month": int(
                            row["units_donated_month"]
                        ),
                        "data_type": "real"
                    })

                else:
                    # Generate simulated values
                    variation = np.random.normal(1, 0.12)

                    request = max(
                        1,
                        round(request_base * variation)
                    )

                    donation = max(
                        0,
                        round(
                            request * ratio_base *
                            np.random.normal(1, 0.08)
                        )
                    )

                    records.append({
                        "facility_id": facility,
                        "year": year,
                        "month": month,
                        "blood_group": blood,
                        "product_name": "packed_RBC",
                        "units_requested_month": request,
                        "units_donated_month": donation,
                        "data_type": "synthetic"
                    })

# Save new dataset
result = pd.DataFrame(records)

result.to_csv(
    "blood_bank_augmented.csv",
    index=False
)

print("===== GENERATION REPORT =====")
print("Total records:", len(result))
print("Facilities:", result["facility_id"].nunique())
print("Blood groups:", result["blood_group"].nunique())
print("\nData types:")
print(result["data_type"].value_counts())
print("\nSaved: blood_bank_augmented.csv")