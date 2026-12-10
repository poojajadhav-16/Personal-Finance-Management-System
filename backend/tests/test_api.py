import asyncio
import os
import sys
from pathlib import Path

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def api_runner(tmp_path):
    db_file = tmp_path / "test_pfms.db"
    os.environ["PFMS_DB_PATH"] = str(db_file)
    from main import app
    from seed import seed_database_if_empty

    seed_database_if_empty()

    async def _run(coro_fn):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            return await coro_fn(client)

    return lambda fn: asyncio.run(_run(fn))


def test_demo_login_and_seeded_data(api_runner):
    async def scenario(client: httpx.AsyncClient):
        res = await client.post("/api/auth/demo")
        assert res.status_code == 200
        data = res.json()
        assert data["user"]["email"] == "demo@finance.in"
        headers = {"Authorization": f"Bearer {data['access_token']}"}

        # Dashboard summary
        summary = await client.get("/api/dashboard/summary", headers=headers)
        assert summary.status_code == 200
        s = summary.json()
        assert s["total_income"] == 45000.0
        assert s["anomaly_count"] >= 1
        assert any(b["alert"] for b in s["budget_progress"])

        # Transactions list includes seeded Food outlier
        txns = await client.get("/api/transactions", headers=headers)
        assert txns.status_code == 200
        rows = txns.json()
        outliers = [t for t in rows if t["is_anomaly"]]
        assert len(outliers) >= 1
        assert any("Restaurant Group Party" in t["description"] for t in outliers)

        # Predict category endpoint
        pred = await client.post(
            "/api/transactions/predict-category",
            json={"description": "Zomato Lunch Bowl"},
            headers=headers,
        )
        assert pred.status_code == 200
        assert pred.json()["category_name"] == "Food"

        # Add an unusually high Food transaction -> immediately flags anomaly
        created = await client.post(
            "/api/transactions",
            json={
                "amount": 5500,
                "txn_type": "Expense",
                "description": "Swiggy Party Catering",
                "txn_date": "2026-12-10",
            },
            headers=headers,
        )
        assert created.status_code == 201
        new_txn = created.json()
        assert new_txn["category_name"] == "Food"
        assert new_txn["is_anomaly"] is True
        assert new_txn["z_score"] > 2.0

        # Delete created transaction
        deleted = await client.delete(f"/api/transactions/{new_txn['txn_id']}", headers=headers)
        assert deleted.status_code == 200

        # Forecast endpoint
        forecast = await client.get("/api/analytics/forecast", headers=headers)
        assert forecast.status_code == 200
        f = forecast.json()
        assert len(f["history"]) == 4
        assert f["next_month"]["predicted"] > 0

        # Goals & simulator
        goals = await client.get("/api/goals", headers=headers)
        assert goals.status_code == 200
        assert len(goals.json()) >= 2

        sim = await client.post(
            "/api/goals/simulate",
            json={"target_amount": 500000, "current_saved": 50000, "years": 3, "annual_return_rate": 12},
            headers=headers,
        )
        assert sim.status_code == 200
        assert sim.json()["required_monthly_sip"] > 0
        assert len(sim.json()["timeline"]) > 1

    api_runner(scenario)


def test_register_and_login_flow(api_runner):
    async def scenario(client: httpx.AsyncClient):
        reg = await client.post(
            "/api/auth/register",
            json={
                "name": "Pooja Jadhav",
                "email": "pooja@example.in",
                "password": "StrongPassword123",
                "monthly_income": 60000,
            },
        )
        assert reg.status_code == 201
        assert "access_token" in reg.json()

        login = await client.post(
            "/api/auth/login",
            json={"email": "pooja@example.in", "password": "StrongPassword123"},
        )
        assert login.status_code == 200
        assert login.json()["user"]["name"] == "Pooja Jadhav"

    api_runner(scenario)
