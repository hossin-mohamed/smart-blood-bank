
"""Sequential model evaluation with checkpoint/resume for Smart Blood Bank."""

import json
import math
import os
import warnings
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from train_models import calendar_features

warnings.filterwarnings("ignore")

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "output")

DEMAND_FILE = os.path.join(OUT, "demand_dataset.csv")
RISK_FILE = os.path.join(OUT, "ai_report.csv")
COMP_FILE = os.path.join(OUT, "ai_report_components.csv")

METRICS_FILE = os.path.join(OUT, "model_evaluation_metrics.json")
CHECKPOINT_FILE = os.path.join(OUT, "model_evaluation_checkpoint.json")

H = 7
TEST_DAYS = 84

COMPONENTS = ["RedCells", "Platelets", "Plasma"]
MODELS = ["Naive", "HoltWinters", "LinearRegression"]


# --------------------------------------------------
# Forecasting: one model at a time
# --------------------------------------------------

def forecast_one_model(y, X, start, model_name):
    hist = y[:start]

    if model_name == "Naive":
        return y[start - H:start]

    if model_name == "HoltWinters":
        fit = ExponentialSmoothing(
            hist,
            trend="add",
            damped_trend=True,
            seasonal="add",
            seasonal_periods=7,
            initialization_method="estimated"
        ).fit()

        return np.clip(fit.forecast(H), 0, None)

    if model_name == "LinearRegression":
        rows = np.arange(14, start)

        A = np.column_stack([
            X[rows],
            y[rows - 7],
            y[rows - 14]
        ])

        coef = np.linalg.lstsq(A, y[rows], rcond=None)[0]

        fut = np.arange(start, start + H)

        return np.clip(
            np.column_stack([
                X[fut],
                y[fut - 7],
                y[fut - 14]
            ]) @ coef,
            0,
            None
        )

    raise ValueError(f"Unknown model: {model_name}")


# --------------------------------------------------
# Metrics
# --------------------------------------------------

def _json_safe(x):
    if x is None:
        return None

    if isinstance(x, (np.integer,)):
        return int(x)

    if isinstance(x, (np.floating,)):
        x = float(x)

    if isinstance(x, float):
        return x if math.isfinite(x) else None

    return x


def _round(x, d=4):
    return _json_safe(round(float(x), d)) if x is not None else None


def mae(a, p):
    return float(np.mean(np.abs(a - p)))


def rmse(a, p):
    return float(np.sqrt(np.mean((a - p) ** 2)))


def mape(a, p):
    nz = a > 0

    if not np.any(nz):
        return None, int(len(a))

    return (
        float(np.mean(np.abs(a[nz] - p[nz]) / a[nz]) * 100),
        int(np.sum(~nz))
    )


def wape(a, p):
    total = float(a.sum())

    if total <= 0:
        return None

    return float(np.abs(a - p).sum() / total * 100)


def r2_score(a, p):
    mean = float(a.mean())

    ss_res = float(((a - p) ** 2).sum())
    ss_tot = float(((a - mean) ** 2).sum())

    if ss_tot <= 0:
        return None

    return float(1 - ss_res / ss_tot)


def calculate_metrics(a, p):
    mp, mp_zero = mape(a, p)

    return {
        "MAE": _round(mae(a, p)),
        "RMSE": _round(rmse(a, p)),
        "MAPE": _round(mp),
        "R2": _round(r2_score(a, p)),
        "WAPE": _round(wape(a, p)),
        "MAPE_zero_actuals_excluded": mp_zero,
        "samples": int(len(a))
    }


# --------------------------------------------------
# Evaluation helpers
# --------------------------------------------------

def rolling_windows(y):
    n = len(y)

    if n < TEST_DAYS + H:
        return []

    return list(range(n - TEST_DAYS, n, H))


def empty_metrics():
    return {
        "MAE": None,
        "RMSE": None,
        "MAPE": None,
        "R2": None,
        "WAPE": None,
        "MAPE_zero_actuals_excluded": 0,
        "samples": 0
    }


def evaluate_table_one_model(table, label, model_name):
    """Evaluate one model across every series in a table."""

    X = calendar_features(table.index)

    all_actual = []
    all_pred = []

    all_weekly_actual = []
    all_weekly_pred = []

    result = {
        "label": label,
        "series": len(table.columns),
        "evaluated_series": 0,
        "skipped_series": 0,
        "failed_series": 0,
        "failed_series_details": [],
        "test_samples": 0
    }

    for col in table.columns:
        y = table[col].to_numpy(dtype=float)

        if np.all(y == 0) or len(y) < TEST_DAYS + H:
            result["skipped_series"] += 1
            continue

        starts = rolling_windows(y)

        if not starts:
            result["skipped_series"] += 1
            continue

        series_actual = []
        series_pred = []

        series_weekly_actual = []
        series_weekly_pred = []

        try:
            for start in starts:
                actual_window = y[start:start + H]

                prediction = forecast_one_model(
                    y, X, start, model_name
                )

                if len(prediction) != H:
                    raise ValueError(
                        f"Expected {H} predictions, got {len(prediction)}"
                    )

                if not np.all(np.isfinite(prediction)):
                    raise ValueError("Prediction contains non-finite values")

                series_actual.extend(actual_window)
                series_pred.extend(prediction)

                series_weekly_actual.append(float(actual_window.sum()))
                series_weekly_pred.append(float(prediction.sum()))

        except Exception as exc:
            result["failed_series"] += 1
            result["failed_series_details"].append({
                "series": str(col),
                "error": str(exc)
            })
            continue

        all_actual.extend(series_actual)
        all_pred.extend(series_pred)

        all_weekly_actual.extend(series_weekly_actual)
        all_weekly_pred.extend(series_weekly_pred)

        result["evaluated_series"] += 1
        result["test_samples"] += len(series_actual)

    if not all_actual:
        daily = empty_metrics()
        weekly = empty_metrics()
    else:
        a = np.asarray(all_actual, dtype=float)
        p = np.asarray(all_pred, dtype=float)

        wa = np.asarray(all_weekly_actual, dtype=float)
        wp = np.asarray(all_weekly_pred, dtype=float)

        daily = calculate_metrics(a, p)
        weekly = calculate_metrics(wa, wp)

    return {
        "daily": daily,
        "weekly": weekly
    }, result


# --------------------------------------------------
# Model selection
# --------------------------------------------------

def select_model(weekly_metrics):
    hw = weekly_metrics["HoltWinters"]["MAE"]
    lr = weekly_metrics["LinearRegression"]["MAE"]

    if hw is None and lr is None:
        return None

    if hw is None:
        return "LinearRegression"

    if lr is None:
        return "HoltWinters"

    return "HoltWinters" if lr >= hw else "LinearRegression"


# --------------------------------------------------
# Summaries
# --------------------------------------------------

def platelets_summary():
    if not os.path.exists(COMP_FILE):
        return {
            "available": False,
            "reason": "ai_report_components.csv not found"
        }

    df = pd.read_csv(COMP_FILE)
    plat = df[df["component"] == "Platelets"]

    coverage = pd.to_numeric(
        plat["coverage"], errors="coerce"
    )

    return {
        "available": True,
        "source": "output/ai_report_components.csv",
        "rows": int(len(plat)),
        "facilities": int(plat["hospital_id"].nunique()),
        "blood_types": int(plat["blood_type"].nunique()),
        "risk_counts": {
            k: int(v)
            for k, v in plat["shortage_risk"].value_counts().to_dict().items()
        },
        "coverage_min": (
            _round(coverage.min(), 2)
            if coverage.notna().any() else None
        ),
        "coverage_mean": (
            _round(coverage.mean(), 2)
            if coverage.notna().any() else None
        ),
        "coverage_median": (
            _round(coverage.median(), 2)
            if coverage.notna().any() else None
        ),
        "zero_coverage_rows": int(
            (coverage.fillna(0) == 0).sum()
        ),
        "high_risk_rows": int(
            (plat["shortage_risk"] == "High").sum()
        ),
        "thresholds": {
            "High": "< 1.0",
            "Medium": "1.0 <= c < 1.5",
            "Low": ">= 1.5"
        }
    }


def risk_summary():
    if not os.path.exists(RISK_FILE):
        return {"available": False}

    df = pd.read_csv(RISK_FILE)

    return {
        "available": True,
        "source": "output/ai_report.csv",
        "rows": int(len(df)),
        "facilities": int(df["hospital_id"].nunique()),
        "blood_types": int(df["blood_type"].nunique()),
        "total_predicted_demand": _round(
            float(df["predicted_demand"].sum()), 2
        ),
        "risk_counts": {
            k: int(v)
            for k, v in df["shortage_risk"].value_counts().to_dict().items()
        },
        "generated_at": (
            str(df["generated_at"].iloc[0])
            if "generated_at" in df and len(df)
            else None
        )
    }


# --------------------------------------------------
# Checkpoint handling
# --------------------------------------------------

def save_checkpoint(checkpoint):
    os.makedirs(OUT, exist_ok=True)

    temp_file = CHECKPOINT_FILE + ".tmp"

    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(
            checkpoint,
            f,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        )

    os.replace(temp_file, CHECKPOINT_FILE)


def load_checkpoint(dataset_period):
    if not os.path.exists(CHECKPOINT_FILE):
        return {
            "schema": "1.0",
            "dataset_period": dataset_period,
            "completed_models": {}
        }

    try:
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            checkpoint = json.load(f)

        if checkpoint.get("schema") != "1.0":
            raise ValueError("Unsupported checkpoint schema")

        if checkpoint.get("dataset_period") != dataset_period:
            raise ValueError("Dataset period changed")

        if not isinstance(checkpoint.get("completed_models"), dict):
            raise ValueError("Invalid completed_models structure")

        return checkpoint

    except Exception as exc:
        raise RuntimeError(
            f"Cannot safely resume checkpoint: {exc}. "
            "Move or rename the checkpoint file before starting a fresh run."
        ) from exc


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    if not os.path.exists(DEMAND_FILE):
        raise SystemExit(
            f"demand_dataset.csv not found: {DEMAND_FILE}"
        )

    print("Loading demand dataset...", flush=True)

    df = pd.read_csv(
        DEMAND_FILE,
        parse_dates=["usage_date"]
    )

    date_min = str(df["usage_date"].min().date())
    date_max = str(df["usage_date"].max().date())

    dataset_period = f"{date_min} to {date_max}"

    # Overall table: all components pooled, matching train_models.py.
    overall_table = df.pivot_table(
        index="usage_date",
        columns=["hospital_id", "blood_type"],
        values="units_used",
        aggfunc="sum"
    ).sort_index()

    # Component tables.
    component_tables = {}

    for comp in COMPONENTS:
        sub = df[df["component"] == comp]

        component_tables[comp] = sub.pivot_table(
            index="usage_date",
            columns=["hospital_id", "blood_type"],
            values="units_used",
            aggfunc="sum"
        ).sort_index()

    tables = {
        "overall": overall_table,
        **component_tables
    }

    checkpoint = load_checkpoint(dataset_period)
    completed = checkpoint["completed_models"]

    # Sequential evaluation.
    for model_index, model_name in enumerate(MODELS, start=1):

        if model_name in completed:
            print(
                f"[{model_index}/3] {model_name}: already completed. Skipping.",
                flush=True
            )
            continue

        print(
            f"\n[{model_index}/3] Starting {model_name}...",
            flush=True
        )

        model_result = {
            "overall": None,
            "by_component": {},
            "info": {}
        }

        for table_name, table in tables.items():
            print(
                f"  Evaluating {model_name} on {table_name}...",
                flush=True
            )

            metrics, info = evaluate_table_one_model(
                table,
                table_name,
                model_name
            )

            if table_name == "overall":
                model_result["overall"] = metrics

            else:
                model_result["by_component"][table_name] = metrics

            model_result["info"][table_name] = info

            print(
                f"    Evaluated: {info['evaluated_series']}/{info['series']} | "
                f"Skipped: {info['skipped_series']} | "
                f"Failed: {info['failed_series']}",
                flush=True
            )

        # A model is checkpointed only after all tables finish.
        completed[model_name] = model_result
        checkpoint["completed_models"] = completed

        save_checkpoint(checkpoint)

        print(
            f"{model_name} completed and checkpoint saved.",
            flush=True
        )

    # --------------------------------------------------
    # Assemble final report
    # --------------------------------------------------

    print("\nAll models completed. Building final report...", flush=True)

    overall = {
        "daily": {},
        "weekly": {}
    }

    by_component = {
        comp: {
            "daily": {},
            "weekly": {}
        }
        for comp in COMPONENTS
    }

    for model_name in MODELS:
        result = completed[model_name]

        overall["daily"][model_name] = (
            result["overall"]["daily"]
        )

        overall["weekly"][model_name] = (
            result["overall"]["weekly"]
        )

        for comp in COMPONENTS:
            by_component[comp]["daily"][model_name] = (
                result["by_component"][comp]["daily"]
            )

            by_component[comp]["weekly"][model_name] = (
                result["by_component"][comp]["weekly"]
            )

    selected = select_model(overall["weekly"])

    for comp in COMPONENTS:
        by_component[comp]["selected_model_comp"] = (
            select_model(by_component[comp]["weekly"])
        )

    # Use the first model's counts; series counts are shared across models.
    info = completed[MODELS[0]]["info"]

    overall_info = info["overall"]

    for comp in COMPONENTS:
        if comp in info:
            pass

    n_windows = (
        len(range(len(overall_table) - TEST_DAYS, len(overall_table), H))
        if len(overall_table) >= TEST_DAYS + H
        else 0
    )

    report = {
        "schema": "1.0",
        "evaluation_date": datetime.now(
            timezone.utc
        ).isoformat().replace("+00:00", "Z"),

        "status": "COMPLETED",
        "evaluation_script": "src/evaluate_models.py",

        "selection_rule": (
            "Lowest weekly MAE between Holt-Winters and LinearRegression "
            "(PLAN.md stage 5). Naive is reported as baseline only."
        ),

        "selected_model": selected,
        "models": MODELS,

        "data_source": {
            "actual_values": "output/demand_dataset.csv",
            "predictions": (
                "Sequential rolling-window re-evaluation using "
                "src/train_models.py forecasting logic."
            ),
            "test_dataset": "output/demand_dataset.csv",
            "dataset_period": dataset_period,
            "evaluation_period": (
                f"{(pd.to_datetime(date_max) - pd.Timedelta(days=TEST_DAYS - 1)).date()} "
                f"to {date_max} (last {TEST_DAYS} days)"
            ),
            "rolling_window": (
                f"{TEST_DAYS} days, step {H} day(s) = "
                f"{n_windows} windows per series"
            )
        },

        "test_samples_overall": overall_info["test_samples"],

        "metrics_available": [
            "MAE", "RMSE", "MAPE", "WAPE", "R2"
        ],

        "note_on_r2": (
            "R^2 is supplementary (PLAN.md stage 5 requires MAE/MAPE). "
            "It is undefined (null) for series with zero variance."
        ),

        "note_on_mape": (
            "MAPE excludes actual values equal to 0; excluded count reported."
        ),

        "overall": overall,
        "by_component": by_component,

        "platelets_summary": platelets_summary(),
        "risk_summary": risk_summary(),

        "info": {
            "overall": overall_info,
            **{
                comp: info[comp]
                for comp in COMPONENTS
                if comp in info
            }
        }
    }

    temp_file = METRICS_FILE + ".tmp"

    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        )

    os.replace(temp_file, METRICS_FILE)

    print("\n=== MODEL EVALUATION COMPLETED ===", flush=True)
    print(f"Selected model: {selected}", flush=True)

    if selected:
        daily = overall["daily"][selected]
        weekly = overall["weekly"][selected]

        print(
            f"Daily MAE={daily['MAE']} "
            f"RMSE={daily['RMSE']} "
            f"MAPE={daily['MAPE']}% "
            f"R2={daily['R2']}",
            flush=True
        )

        print(
            f"Weekly MAE={weekly['MAE']} "
            f"RMSE={weekly['RMSE']} "
            f"MAPE={weekly['MAPE']}% "
            f"R2={weekly['R2']}",
            flush=True
        )

    print(f"Final report: {os.path.abspath(METRICS_FILE)}", flush=True)
    print(f"Checkpoint: {os.path.abspath(CHECKPOINT_FILE)}", flush=True)


if __name__ == "__main__":
    main()
