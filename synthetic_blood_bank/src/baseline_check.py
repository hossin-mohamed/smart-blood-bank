"""Baseline snapshot + regression check for synthetic_blood_bank.

Place in synthetic_blood_bank/src/ and run:
    python baseline_check.py save      # BEFORE any modification
    python baseline_check.py compare   # AFTER the modifications
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import pandas as pd

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(SRC, "..")
OUT = os.path.join(ROOT, "output")
BASE = os.path.join(OUT, "baseline")
REPORT = os.path.join(OUT, "ai_report.csv")
BASE_REPORT = os.path.join(BASE, "ai_report_baseline.csv")
META = os.path.join(BASE, "baseline_meta.json")

HIGH, MEDIUM = 1.0, 1.5
KEYS = ["hospital_id", "blood_type"]
COLS = ["predicted_demand", "expected_stock", "shortage_risk",
        "weakest_component", "weakest_coverage"]
COMPONENTS = {"RedCells", "Platelets", "Plasma"}
TOL = 0.005  # coverage is rounded to 2 decimals


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_pipeline():
    """Run classify_risk.py and return (stdout, stock_mismatches)."""
    p = subprocess.run([sys.executable, os.path.join(SRC, "classify_risk.py")],
                       capture_output=True, text=True, cwd=SRC)
    if p.returncode != 0:
        print(p.stdout, p.stderr)
        sys.exit("FAIL: classify_risk.py crashed")
    m = re.search(r"Stock mismatches:\s*(\d+)", p.stdout)
    return p.stdout, int(m.group(1)) if m else None


def expected_risk(cov):
    return "High" if cov < HIGH else "Medium" if cov < MEDIUM else "Low"


def invariants(df):
    """Internal-consistency checks. Returns a list of problems."""
    bad = []
    if df.duplicated(KEYS).any():
        bad.append("duplicate (hospital_id, blood_type) rows")
    if df[COLS].isna().any().any():
        bad.append("NaN values in report columns")
    if (df["predicted_demand"] < 0).any() or (df["expected_stock"] < 0).any():
        bad.append("negative demand or stock")
    unknown = set(df["weakest_component"].dropna()) - COMPONENTS
    if unknown:
        bad.append(f"unknown components: {unknown}")
    n_wrong = 0
    for r in df.itertuples():
        exp = expected_risk(r.weakest_coverage)
        near_edge = min(abs(r.weakest_coverage - HIGH), abs(r.weakest_coverage - MEDIUM)) <= TOL
        if r.shortage_risk != exp and not near_edge:
            n_wrong += 1
    if n_wrong:
        bad.append(f"{n_wrong} rows where shortage_risk != threshold(weakest_coverage)")
    return bad


def summary(df):
    return {"rows": len(df),
            "facilities": int(df["hospital_id"].nunique()),
            "blood_types": int(df["blood_type"].nunique()),
            "total_demand": round(float(df["predicted_demand"].sum()), 2),
            "risk_counts": df["shortage_risk"].value_counts().to_dict()}


def save():
    os.makedirs(BASE, exist_ok=True)
    _, mism1 = run_pipeline()
    first = pd.read_csv(REPORT)
    _, mism2 = run_pipeline()
    second = pd.read_csv(REPORT)

    print("== Determinism (two consecutive runs) ==")
    a = first.sort_values(KEYS).reset_index(drop=True)[KEYS + COLS]
    b = second.sort_values(KEYS).reset_index(drop=True)[KEYS + COLS]
    deterministic = a.equals(b)
    print("OK: identical" if deterministic else "WARNING: runs differ, comparison will be noisy")

    print("== Invariants on current output ==")
    problems = invariants(second)
    print("OK: no problems" if not problems else "\n".join("PROBLEM: " + p for p in problems))
    print("Stock mismatches reported by classify_risk.py:", mism2)

    shutil.copy(REPORT, BASE_REPORT)
    dash = os.path.join(OUT, "dashboard.html")
    if os.path.exists(dash):
        shutil.copy(dash, os.path.join(BASE, "dashboard_baseline.html"))
    meta = {"classify_risk_sha": sha(os.path.join(SRC, "classify_risk.py")),
            "stock_mismatches": mism2, "deterministic": deterministic,
            "summary": summary(second)}
    with open(META, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("== Baseline saved ==")
    print(json.dumps(meta["summary"], ensure_ascii=False, indent=2))
    print("Saved in:", os.path.abspath(BASE))


def compare():
    if not os.path.exists(BASE_REPORT):
        sys.exit("No baseline found. Run: python baseline_check.py save (before modifying)")
    with open(META, encoding="utf-8") as f:
        meta = json.load(f)
    _, mism = run_pipeline()
    new = pd.read_csv(REPORT)
    old = pd.read_csv(BASE_REPORT)
    ok = True

    print("== classify_risk.py changed? ==")
    changed = sha(os.path.join(SRC, "classify_risk.py")) != meta["classify_risk_sha"]
    print("YES (review the diff)" if changed else "NO (logic untouched)")

    print("== Invariants on new output ==")
    problems = invariants(new)
    if problems:
        ok = False
    print("OK" if not problems else "\n".join("PROBLEM: " + p for p in problems))

    print("== Same rows as baseline? ==")
    ko, kn = set(map(tuple, old[KEYS].values)), set(map(tuple, new[KEYS].values))
    if ko != kn:
        ok = False
        print("MISSING:", sorted(ko - kn)[:10], "| NEW:", sorted(kn - ko)[:10])
    else:
        print(f"OK: {len(ko)} rows")

    print("== Values vs baseline ==")
    m = old.merge(new, on=KEYS, suffixes=("_old", "_new"))
    diff_rows = pd.Series(False, index=m.index)
    for c in COLS:
        if c in ("shortage_risk", "weakest_component"):
            d = m[c + "_old"] != m[c + "_new"]
        else:
            d = (m[c + "_old"] - m[c + "_new"]).abs() > 1e-6
        if d.any():
            print(f"DIFF in {c}: {int(d.sum())} rows")
        diff_rows |= d
    if diff_rows.any():
        ok = False
        print(m[diff_rows][KEYS].head(10).to_string(index=False))
    else:
        print("OK: all values identical to baseline")

    print("== Stock mismatches ==")
    if mism != meta["stock_mismatches"]:
        ok = False
    print(f"baseline={meta['stock_mismatches']} now={mism}")

    print("\nRESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("save", "compare"):
        sys.exit("Usage: python baseline_check.py save|compare")
    save() if sys.argv[1] == "save" else compare()
