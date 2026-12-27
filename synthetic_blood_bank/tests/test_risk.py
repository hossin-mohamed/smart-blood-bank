import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from classify_risk import risk_level, expected_stock

def test_risk_boundaries():
    assert risk_level(9, 10) == "High"
    assert risk_level(10, 10) == "Medium"
    assert risk_level(15, 10) == "Low"
    assert risk_level(0, 0) == "Low"

def test_expected_stock_normal_consumption():
    last_day = pd.Timestamp("2024-01-01")
    batches = [[last_day + pd.Timedelta(days=30), 30]]
    daily_demand = [5] * 7
    assert expected_stock(batches, last_day, daily_demand) == 0.0

def test_expected_stock_partial_consumption():
    last_day = pd.Timestamp("2024-01-01")
    batches = [[last_day + pd.Timedelta(days=30), 50]]
    daily_demand = [5] * 7
    assert expected_stock(batches, last_day, daily_demand) == 15.0

def test_expected_stock_expiry():
    last_day = pd.Timestamp("2024-01-01")
    batches = [[last_day + pd.Timedelta(days=1), 50]]
    daily_demand = [5] * 7
    assert expected_stock(batches, last_day, daily_demand) == 0.0

def test_expected_stock_multiple_batches():
    last_day = pd.Timestamp("2024-01-01")
    batches = [
        [last_day + pd.Timedelta(days=1), 20],
        [last_day + pd.Timedelta(days=10), 30],
        [last_day + pd.Timedelta(days=20), 40]
    ]
    daily_demand = [5, 0, 0, 0, 0, 0, 0]
    assert expected_stock(batches, last_day, daily_demand) == 65.0

def test_expected_stock_incoming_supply():
    last_day = pd.Timestamp("2024-01-01")
    batches = [[last_day + pd.Timedelta(days=30), 10]]
    daily_demand = [5] * 7
    assert expected_stock(batches, last_day, daily_demand, incoming=10, shelf=10) == 45.0

def test_expected_stock_zero_demand():
    last_day = pd.Timestamp("2024-01-01")
    batches = [[last_day + pd.Timedelta(days=30), 40]]
    daily_demand = [0, 0, 0, 0, 0, 0, 0]
    assert expected_stock(batches, last_day, daily_demand) == 40.0
