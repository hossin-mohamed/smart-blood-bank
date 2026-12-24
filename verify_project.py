import os
import csv
import traceback

output_dir = "synthetic_blood_bank/output"
expected_files = ["demand_dataset.csv", "supply_dataset.csv", "inventory_dataset.csv", "ai_report.csv"]

report = []
for f in expected_files:
    fpath = os.path.join(output_dir, f)
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            row_count = sum(1 for row in reader) - 1
        report.append(f"✓ {f}: موجود، عدد الصفوف = {row_count}")
    else:
        report.append(f"✗ {f}: غير موجود!")

try:
    import pytest
    ret = pytest.main(["synthetic_blood_bank/tests"])
except Exception:
    ret = traceback.format_exc()

with open("verification_summary.txt", "w", encoding="utf-8") as out:
    out.write("=== تقرير فحص المشروع ===\n")
    for r in report:
        out.write(r + "\n")
    out.write(f"\nPytest returncode: {ret}\n")
print("Done direct pytest import")






