import os
import sys
import httpx

BASE = os.getenv("PFMS_TEST_BASE", "http://127.0.0.1:8010")

with httpx.Client(base_url=BASE, timeout=10.0) as client:
    health = client.get("/api/health")
    assert health.status_code == 200, health.text

    demo = client.post("/api/auth/demo")
    assert demo.status_code == 200, demo.text
    demo_data = demo.json()
    headers = {"Authorization": f"Bearer {demo_data['access_token']}"}

    summary = client.get("/api/dashboard/summary", headers=headers)
    assert summary.status_code == 200, summary.text
    s = summary.json()
    assert s["total_income"] == 45000.0
    assert s["anomaly_count"] >= 1
    assert any(b["alert"] for b in s["budget_progress"])

    txns = client.get("/api/transactions", headers=headers)
    assert txns.status_code == 200, txns.text
    outliers = [t for t in txns.json() if t["is_anomaly"]]
    assert any("Restaurant Group Party" in t["description"] for t in outliers)

    pred = client.post(
        "/api/transactions/predict-category",
        json={"description": "Zomato Lunch Bowl"},
        headers=headers,
    )
    assert pred.status_code == 200, pred.text
    assert pred.json()["category_name"] == "Food"

    created = client.post(
        "/api/transactions",
        json={
            "amount": 5500,
            "txn_type": "Expense",
            "description": "Swiggy Party Catering",
            "txn_date": "2026-12-10",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    txn = created.json()
    assert txn["category_name"] == "Food"
    assert txn["is_anomaly"] is True

    deleted = client.delete(f"/api/transactions/{txn['txn_id']}", headers=headers)
    assert deleted.status_code == 200, deleted.text

    forecast = client.get("/api/analytics/forecast", headers=headers)
    assert forecast.status_code == 200, forecast.text
    assert len(forecast.json()["history"]) == 4

    goals = client.get("/api/goals", headers=headers)
    assert goals.status_code == 200, goals.text
    assert len(goals.json()) >= 2

    sim = client.post(
        "/api/goals/simulate",
        json={"target_amount": 500000, "current_saved": 50000, "years": 3, "annual_return_rate": 12},
        headers=headers,
    )
    assert sim.status_code == 200, sim.text
    assert sim.json()["required_monthly_sip"] > 0

print("ALL_LIVE_API_CHECKS_PASSED")
