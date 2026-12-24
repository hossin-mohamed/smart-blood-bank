import os
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")
H, TEST_DAYS = 7, 84
RAMADAN = [("2024-03-11", "2024-04-09"), ("2025-03-01", "2025-03-29")]
FIXED = ["01-07", "01-25", "04-25", "05-01", "06-30", "07-23", "10-06"]
EID = ["2024-04-10", "2024-04-11", "2024-04-12", "2024-06-16", "2024-06-17", "2024-06-18",
       "2025-03-30", "2025-03-31", "2025-04-01", "2025-06-06", "2025-06-07", "2025-06-08"]

def calendar_features(dates):
    d = pd.DatetimeIndex(dates)
    ramadan = np.zeros(len(d))
    for a, b in RAMADAN:
        ramadan[(d >= a) & (d <= b)] = 1
    holiday = (d.strftime("%m-%d").isin(FIXED) | d.strftime("%Y-%m-%d").isin(EID)).astype(float)
    return np.column_stack([np.arange(len(d)) / 365, np.eye(7)[d.day_of_week], np.eye(12)[d.month - 1], ramadan, holiday])

def forecast_week(y, X, start):
    hist = y[:start]
    naive = y[start - H:start]

    fit = ExponentialSmoothing(hist, trend="add", damped_trend=True, seasonal="add",
                               seasonal_periods=7, initialization_method="estimated").fit()
    hw = np.clip(fit.forecast(H), 0, None)

    rows = np.arange(14, start)
    A = np.column_stack([X[rows], y[rows - 7], y[rows - 14]])
    coef = np.linalg.lstsq(A, y[rows], rcond=None)[0]
    fut = np.arange(start, start + H)
    lr = np.clip(np.column_stack([X[fut], y[fut - 7], y[fut - 14]]) @ coef, 0, None)

    return {"Naive": naive, "HoltWinters": hw, "LinearRegression": lr}

def scores(a, p):
    err = np.abs(a - p)
    nz = a > 0
    return err.mean(), (err[nz] / a[nz]).mean() * 100, err.sum() / a.sum() * 100

def run_pipeline():
    path = os.path.join(os.path.dirname(__file__), "..", "output", "demand_dataset.csv")
    df = pd.read_csv(path, parse_dates=["usage_date"])
    table = df.pivot_table(index="usage_date", columns=["hospital_id", "blood_type"],
                           values="units_used", aggfunc="sum").sort_index()
    X = calendar_features(table.index)
    actual, preds = [], {"Naive": [], "HoltWinters": [], "LinearRegression": []}

    for col in table.columns:
        y = table[col].to_numpy(dtype=float)
        for start in range(len(y) - TEST_DAYS, len(y), H):
            actual.append(y[start:start + H])
            for name, p in forecast_week(y, X, start).items():
                preds[name].append(p)

    actual = np.array(actual)
    print("Test samples:", actual.size)
    for name, p in preds.items():
        p = np.array(p)
        for label, a, f in [("Daily ", actual, p), ("Weekly", actual.sum(1), p.sum(1))]:
            mae, mape, wape = scores(a, f)
            print(f"{name:17s} {label} MAE: {mae:.3f}  MAPE: {mape:.2f}%  WAPE: {wape:.2f}%")

if __name__ == "__main__":
    run_pipeline()

