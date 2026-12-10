import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from algorithms import (
    CATEGORIZER,
    calculate_goal_sip,
    detect_anomaly,
    forecast_expenses_ema,
    simulate_wealth,
)


def test_hybrid_categorizer_tier1_keywords():
    assert CATEGORIZER.predict("Zomato Weekend Biryani")["category"] == "Food"
    assert CATEGORIZER.predict("Pune Metro Card Recharge")["category"] == "Travel"
    assert CATEGORIZER.predict("SPPU Final Year Exam Fee")["category"] == "Education"
    assert CATEGORIZER.predict("Apollo Pharmacy Blood Test")["category"] == "Health Checkup"
    assert CATEGORIZER.predict("Zerodha Nifty 50 Index SIP")["category"] == "Investment"
    assert CATEGORIZER.predict("Myntra Formal Shirt")["category"] == "Shopping"


def test_hybrid_categorizer_tier2_and_fallback():
    res = CATEGORIZER.predict("Restaurant Group Party")
    assert res["category"] == "Food"
    assert res["method"] == "tier2_nb"

    unknown = CATEGORIZER.predict("xyzzy qwerty obscure token")
    assert unknown["category"] == "Other"
    assert unknown["method"] == "fallback"


def test_zscore_anomaly_detection():
    # Cold-start (< 5 historical entries): 40% of 6000 = 2400
    cold_ok = detect_anomaly([1800, 420], new_amount=1900, category_budget_limit=6000)
    assert cold_ok.is_anomaly is False
    cold_high = detect_anomaly([1800, 420], new_amount=2800, category_budget_limit=6000)
    assert cold_high.is_anomaly is True

    # Z-score (>= 5 historical entries)
    food_history = [1800, 420, 1900, 380, 1850, 450, 1900, 490]
    normal = detect_anomaly(food_history, new_amount=1500, category_budget_limit=6000)
    assert normal.is_anomaly is False
    outlier = detect_anomaly(food_history, new_amount=4800, category_budget_limit=6000)
    assert outlier.is_anomaly is True
    assert outlier.z_score is not None and outlier.z_score > 2.0


def test_ema_forecast():
    series = [
        ("2026-09", 13770),
        ("2026-10", 14430),
        ("2026-11", 17250),
        ("2026-12", 18490),
    ]
    res = forecast_expenses_ema(series, alpha=0.4)
    assert len(res["history"]) == 4
    assert res["next_month"]["month_year"] == "2027-01"
    assert res["next_month"]["predicted"] > 0


def test_sip_and_wealth_simulator():
    sip = calculate_goal_sip(target_amount=150000, current_saved=42000, months=12, annual_return_rate=7.0)
    assert sip > 0
    sim = simulate_wealth(lump_sum=42000, monthly_sip=sip, annual_return_rate=7.0, months=12)
    assert abs(sim["projected_corpus"] - 150000) < 50
