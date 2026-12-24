import sys
import os
import traceback

sys.path.insert(0, os.path.abspath("synthetic_blood_bank/src"))

with open("pipeline_summary.txt", "w", encoding="utf-8") as f:
    f.write("Starting pipeline...\n")

try:
    import classify_risk
    print("Running classify_risk...")
    classify_risk.run()
    print("classify_risk done.")
except Exception as e:
    with open("pipeline_summary.txt", "a", encoding="utf-8") as f:
        f.write(f"Error in classify_risk: {traceback.format_exc()}\n")
    sys.exit(1)

try:
    import generate_dashboard
    print("Running generate_dashboard...")
    rows, high, med, low, mismatches = generate_dashboard.generate_dashboard()
    
    with open("pipeline_summary.txt", "w", encoding="utf-8") as f:
        f.write(f"RESULTS SUMMARY:\n")
        f.write(f"Total rows generated: {rows}\n")
        f.write(f"High risk: {high}\n")
        f.write(f"Medium risk: {med}\n")
        f.write(f"Low risk: {low}\n")
        f.write(f"Assert mismatches: {mismatches}\n")
    print("Pipeline successfully completed.")
except Exception as e:
    with open("pipeline_summary.txt", "a", encoding="utf-8") as f:
        f.write(f"Error in generate_dashboard: {traceback.format_exc()}\n")
    print("Error in generate_dashboard")


