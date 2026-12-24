import pandas as pd

# Read prepared dataset
df = pd.read_csv("blood_facility_monthly.csv")

# Create a date column
df["date"] = pd.to_datetime(
    df["year"].astype(str) + "-" +
    df["month"].astype(str) + "-01"
)

# Identify each prediction series
groups = df.groupby(
    ["facility_id", "blood_group", "product_name"]
)

# Count available months for each series
months_count = groups["date"].nunique()

print("===== DATASET REPORT =====")

print("\nTotal records:", len(df))

print(
    "Total facilities:",
    df["facility_id"].nunique()
)

print(
    "Total blood groups:",
    df["blood_group"].nunique()
)

print(
    "Total products:",
    df["product_name"].nunique()
)

print("\n===== MONTHS PER SERIES =====")

print(months_count.describe())

print("\nSeries with fewer than 6 months:")
print((months_count < 6).sum())

print("\nSeries with 12 months or more:")
print((months_count >= 12).sum())

print("\nSeries with 24 months or more:")
print((months_count >= 24).sum())

# Save report
months_count.to_csv("series_report.csv")

print("\nReport saved successfully!")