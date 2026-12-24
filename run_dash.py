import sys
import os
import traceback

sys.path.insert(0, os.path.abspath("synthetic_blood_bank/src"))

with open("dash_out.txt", "w", encoding="utf-8") as f:
    try:
        import generate_dashboard
        rows, high, med, low, mismatches = generate_dashboard.generate_dashboard()
        f.write(f"SUCCESS\nRows: {rows}\nHigh: {high}\nMedium: {med}\nLow: {low}\nMismatches: {mismatches}\n")
    except Exception:
        f.write(f"ERROR: {traceback.format_exc()}\n")
print("Finished running run_dash.py")

