import pandas as pd

df = pd.read_csv("blood_facility_monthly.csv")

df["date"] = pd.to_datetime(
    df["year"].astype(str) + "-" +
    df["month"].astype(str) + "-01"
)

groups = df.groupby(
    ["facility_id", "blood_group", "product_name"]
)

months_count = groups["date"].nunique()

print("===== SERIES DISTRIBUTION =====")

print("Total series:", len(months_count))
print("Less than 6 months:", (months_count < 6).sum())
print("6 to 11 months:", ((months_count >= 6) & (months_count < 12)).sum())
print("12 to 23 months:", ((months_count >= 12) & (months_count < 24)).sum())
print("24 months or more:", (months_count >= 24).sum())

print("\n===== BLOOD GROUPS =====")
print(df["blood_group"].value_counts())

print("\n===== PRODUCTS =====")
print(df["product_name"].value_counts())

print("\n===== MONTHS PER YEAR =====")
print(df.groupby("year")["month"].nunique())

print("\n===== TOP 10 LONGEST SERIES =====")
print(months_count.sort_values(ascending=False).head(10))

print("\n===== SAMPLE SERIES =====")
print(months_count.head(20))

months_count.to_csv("series_report.csv")

print("\nReport saved!")