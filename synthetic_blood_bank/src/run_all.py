"""Run the whole chain with one command:  python run_all.py

forecast + stock simulation + risk (classify_risk.py)
  -> output/ai_report.csv + output/ai_report_components.csv
  -> output/dashboard.html (generate_dashboard.py)
Stops at the first failing step so the dashboard is never built from stale data.
"""
import os
import subprocess
import sys

SRC = os.path.dirname(os.path.abspath(__file__))
STEPS = ["classify_risk.py", "generate_dashboard.py"]

for step in STEPS:
    print(f"\n=== {step} ===")
    code = subprocess.run([sys.executable, os.path.join(SRC, step)], cwd=SRC).returncode
    if code != 0:
        sys.exit(f"FAILED at {step} (exit code {code}). Dashboard was not updated.")

print("\nDone. Open output/dashboard.html")
