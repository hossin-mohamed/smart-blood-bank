import os
import warnings
import numpy as np
import pandas as pd
import yaml
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")
ROOT = os.path.join(os.path.dirname(__file__), "..")
HIGH, MEDIUM, H = 1.0, 1.5, 7

def risk_level(stock, demand):
    if demand <= 0:
        return "Low"
    ratio = stock / demand
    return "High" if ratio < HIGH else "Medium" if ratio < MEDIUM else "Low"

def consume(batches, need):
    for b in batches:
        used = min(b[1], need)
        b[1] -= used
        need -= used

def current_batches(dates, demand, supply, shelf, initial):
    batches = [[dates[0] + pd.Timedelta(days=shelf), initial]] if initial > 0 else []
    for d, need, donated in zip(dates, demand, supply):
        batches = [b for b in batches if d < b[0] and b[1] > 0]
        if donated > 0:
            batches.append([d + pd.Timedelta(days=shelf), donated])
        consume(batches, need)
    return batches

def expected_stock(batches, last_day, daily_demand, incoming=0, shelf=0):
    batches = [b[:] for b in batches]
    available = sum(b[1] for b in batches)
    waste = 0
    total_incoming = 0
    for i, need in enumerate(daily_demand):
        day = last_day + pd.Timedelta(days=i + 1)
        if incoming > 0 and shelf > 0:
            total_incoming += incoming
            batches.append([day + pd.Timedelta(days=shelf), incoming])
        waste += sum(b[1] for b in batches if day >= b[0])
        batches = [b for b in batches if day < b[0]]
        consume(batches, need)
    return available + total_incoming - waste

def run():
    with open(os.path.join(ROOT, "config", "inventory_parameters.yaml"), encoding="utf-8") as f:
        params = yaml.safe_load(f)
    shelf = params.get("shelf_life_days", {"RedCells": 42, "Platelets": 5, "Plasma": 365})
    initial = params.get("initial_stock_days", 7) * 2
    out = os.path.join(ROOT, "output")

    def load(name, date_col, value):
        df = pd.read_csv(os.path.join(out, name), parse_dates=[date_col])
        return df.pivot_table(index=date_col, columns=["hospital_id", "blood_type", "component"],
                              values=value, aggfunc="sum").sort_index()

    demand = load("demand_dataset.csv", "usage_date", "units_used")
    supply = load("supply_dataset.csv", "supply_date", "units_donated")
    closing = load("inventory_dataset.csv", "inventory_date", "closing_stock").iloc[-1]
    dates, now = demand.index, pd.Timestamp.now().isoformat(timespec="seconds")
    rows, mismatches = [], 0
    comp_rows = []

    for hospital, blood in sorted({(c[0], c[1]) for c in demand.columns}):
        d = demand[(hospital, blood)]
        total = d.sum(axis=1).to_numpy(float)
        fit = ExponentialSmoothing(total, trend="add", damped_trend=True, seasonal="add",
                                   seasonal_periods=7, initialization_method="estimated").fit()
        forecast = np.clip(fit.forecast(H), 0, None)
        recent = d.tail(28).sum()
        share = recent / max(recent.sum(), 1)
        stock, coverage = 0, {}
        for comp in d.columns:
            key = (hospital, blood, comp)
            incoming_val = supply[key].tail(28).mean()
            shelf_val = shelf[comp]
            batches = current_batches(dates, d[comp], supply[key], shelf_val, initial)
            mismatches += int(sum(b[1] for b in batches) != closing[key])
            expected = expected_stock(batches, dates[-1], forecast * share[comp], incoming=incoming_val, shelf=shelf_val)
            stock += expected
            need = forecast.sum() * share[comp]
            comp_rows.append({
                "hospital_id": hospital, "blood_type": blood, "component": comp,
                "current_stock": round(sum(b[1] for b in batches), 2),
                "expected_stock": round(expected, 2),
                "predicted_demand": round(need, 2),
                "coverage": round(expected / need, 2) if need > 0 else None,
                "shortage_risk": risk_level(expected, need),
            })
            if need > 0:
                coverage[comp] = expected / need
        weakest = min(coverage, key=coverage.get) if coverage else ""
        weakest_cov = coverage.get(weakest, 0) if weakest else 0
        r_level = risk_level(weakest_cov, 1 if weakest else 0)
        rows.append({"hospital_id": hospital, "blood_type": blood,
                     "predicted_demand": round(forecast.sum(), 2), "expected_stock": round(stock, 2),
                     "shortage_risk": r_level, "generated_at": now,
                     "weakest_component": weakest,
                     "weakest_coverage": round(weakest_cov, 2)})

    report = pd.DataFrame(rows)
    report.to_csv(os.path.join(out, "ai_report.csv"), index=False)
    pd.DataFrame(comp_rows).to_csv(os.path.join(out, "ai_report_components.csv"), index=False)
    print("Rows:", len(report), "| Stock mismatches:", mismatches)
    print(report["shortage_risk"].value_counts().to_string())
    print("Component coverage < 1:", int((report["weakest_coverage"] < 1).sum()))

if __name__ == "__main__":
    run()
