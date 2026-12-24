"""Week-by-week forecasts for the dashboard.

Step k forecasts one week using ONLY the actual data before that week (a forecast is never built
on top of another forecast). The last step is the real next week.
Output: output/ai_forecast_weeks.csv
"""
import os
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "output")
BACK = 8        # past weeks that are re-forecast one by one (plus the real next week)
MIN_WEEKS = 3   # never forecast from fewer actual weeks than this


def main():
    df = pd.read_csv(os.path.join(OUT, "demand_dataset.csv"), parse_dates=["usage_date"])
    demand = df.pivot_table(index="usage_date", columns=["hospital_id", "blood_type", "component"],
                            values="units_used", aggfunc="sum").sort_index()
    dates = demand.index
    n = len(dates)
    if n - 7 * BACK < 7 * MIN_WEEKS:
        raise SystemExit(f"Not enough history: need at least {MIN_WEEKS} weeks before the first step.")
    pairs = sorted({(c[0], c[1]) for c in demand.columns})
    full = {p: demand[p] for p in pairs}
    rows = []
    for step in range(BACK + 1):
        cut = n - 7 * (BACK - step)
        days = pd.date_range(dates[0] + pd.Timedelta(days=cut), periods=7, freq="D")
        for hospital, blood in pairs:
            f = full[(hospital, blood)]
            d = f.iloc[:cut]
            fit = ExponentialSmoothing(d.sum(axis=1).to_numpy(float), trend="add", damped_trend=True,
                                       seasonal="add", seasonal_periods=7,
                                       initialization_method="estimated").fit()
            fc = np.clip(fit.forecast(7), 0, None)
            recent = d.tail(28).sum()
            share = recent / max(recent.sum(), 1)
            for comp in f.columns:
                pred = fc * share[comp]
                act = f[comp].to_numpy()[cut:cut + 7]
                for i in range(7):
                    known = i < len(act) and not pd.isna(act[i])
                    rows.append({"step": step, "hospital_id": hospital, "blood_type": blood,
                                 "component": comp, "date": days[i].strftime("%Y-%m-%d"),
                                 "predicted_demand": round(float(pred[i]), 2),
                                 "actual_demand": int(act[i]) if known else None})
        print("step", step + 1, "of", BACK + 1, "done", flush=True)
    result = pd.DataFrame(rows)
    result.to_csv(os.path.join(OUT, "ai_forecast_weeks.csv"), index=False)
    print("Written ai_forecast_weeks.csv | rows:", len(result))


if __name__ == "__main__":
    main()