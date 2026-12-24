import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from train_models import calendar_features, forecast_week

def test_no_data_leakage():
    X = calendar_features(pd.date_range("2024-01-01", periods=120))
    y = np.random.default_rng(42).poisson(5, 120).astype(float)
    changed = y.copy()
    changed[100:] = 999
    a, b = forecast_week(y, X, 100), forecast_week(changed, X, 100)
    for name in a:
        assert np.allclose(a[name], b[name])

