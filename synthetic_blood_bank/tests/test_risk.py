import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from classify_risk import risk_level

def test_risk_boundaries():
    assert risk_level(9, 10) == "High"
    assert risk_level(10, 10) == "Medium"
    assert risk_level(15, 10) == "Low"
    assert risk_level(0, 0) == "Low"
    