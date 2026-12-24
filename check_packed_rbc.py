import pandas as pd

df = pd.read_csv("blood_facility_monthly.csv")

df = df[df["product_name"] == "packed_RBC"]

groups = df.groupby(["facility_id", "blood_group"])

months = groups["month"].count()

print("Total records:", len(df))
print("Total facilities:", df["facility_id"].nunique())
print("Blood groups:", df["blood_group"].nunique())

print("\nMonths distribution:")
print(months.describe())

print("\nLess than 6 months:", (months < 6).sum())
print("6 to 11 months:", ((months >= 6) & (months < 12)).sum())
print("12 months or more:", (months >= 12).sum())