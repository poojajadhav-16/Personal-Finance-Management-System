"""
Database seeder that pre-populates categories, demo user, 4 months of realistic
INR transactions (running Z-score anomaly detection chronologically), and goals.
"""

from __future__ import annotations

import json
from pathlib import Path

from algorithms import detect_anomaly
from auth import hash_password
from database import db_session, init_db

ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_seed_payload() -> dict:
    """Load seed data from seed_data.json or gemini-code-1796804766000.json."""
    for candidate in ("seed_data.json", "gemini-code-1796804766000.json"):
        path = ROOT_DIR / candidate
        if path.exists():
            with path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
    raise FileNotFoundError("Seed data JSON file not found in workspace root.")


def _shift_month_forward_by_one(date_str: str) -> str:
    """
    Shift seed dates from 2026-08..2026-11 forward by 1 month to 2026-09..2026-12
    so the 4-month demo window lands cleanly on the Dec 2026 presentation month.
    """
    year, month, day = map(int, date_str.split("-"))
    if month == 12:
        year += 1
        month = 1
    else:
        month += 1
    # Keep Dec dates <= Dec 09 so all seeded activity precedes Dec 10 demo date
    if year == 2026 and month == 12 and day > 9:
        day = 9
    return f"{year:04d}-{month:02d}-{day:02d}"


def seed_database_if_empty() -> None:
    """Idempotently seed categories, demo user, transactions, and goals on startup."""
    init_db()
    payload = _load_seed_payload()

    with db_session() as conn:
        # 1. Seed categories if missing
        for cat in payload["categories"]:
            conn.execute(
                """
                INSERT OR IGNORE INTO categories (category_id, name, type, default_budget_limit)
                VALUES (?, ?, ?, ?)
                """,
                (cat["category_id"], cat["name"], cat["type"], cat["default_budget_limit"]),
            )

        # 2. Check if demo user already exists
        demo = payload["demo_user"]
        existing_user = conn.execute(
            "SELECT user_id FROM users WHERE email = ?",
            (demo["email"],),
        ).fetchone()
        if existing_user is not None:
            return

        cursor = conn.execute(
            """
            INSERT INTO users (name, email, password_hash, monthly_income)
            VALUES (?, ?, ?, ?)
            """,
            (
                demo["name"],
                demo["email"],
                hash_password(demo["password"]),
                demo["monthly_income"],
            ),
        )
        user_id = cursor.lastrowid

        cat_limits = {
            cat["category_id"]: float(cat["default_budget_limit"])
            for cat in payload["categories"]
        }

        # 3. Sort transactions chronologically and run anomaly detector sequentially
        sorted_txns = sorted(payload["transactions"], key=lambda t: t["txn_date"])
        for txn in sorted_txns:
            shifted_date = _shift_month_forward_by_one(txn["txn_date"])
            cat_id = int(txn["category_id"])
            amount = float(txn["amount"])
            txn_type = txn["txn_type"]
            desc = txn["description"]
            if "Large Group Restaurant Dinner Party" in desc:
                desc = "Restaurant Group Party"

            is_anomaly = 0
            z_score = None
            reason = ""

            if txn_type == "Expense":
                hist_rows = conn.execute(
                    """
                    SELECT amount FROM transactions
                    WHERE user_id = ? AND category_id = ? AND txn_type = 'Expense'
                    ORDER BY txn_date ASC, txn_id ASC
                    """,
                    (user_id, cat_id),
                ).fetchall()
                hist_amounts = [float(r["amount"]) for r in hist_rows]
                result = detect_anomaly(
                    historical_amounts=hist_amounts,
                    new_amount=amount,
                    category_budget_limit=cat_limits.get(cat_id, 2000.0),
                )
                is_anomaly = 1 if result.is_anomaly else 0
                z_score = result.z_score
                reason = result.reason

            conn.execute(
                """
                INSERT INTO transactions (
                    user_id, category_id, amount, txn_type, description,
                    txn_date, is_anomaly, z_score, anomaly_reason
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, cat_id, amount, txn_type, desc, shifted_date, is_anomaly, z_score, reason),
            )

        # 4. Seed Goals
        for goal in payload["goals"]:
            title = "Emergency Fund" if goal["title"] == "Emergency Reserve Fund" else goal["title"]
            if "Developer Laptop" in title:
                title = "Developer Laptop"
            conn.execute(
                """
                INSERT INTO goals (
                    user_id, title, target_amount, current_saved, deadline, expected_return_rate
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    title,
                    goal["target_amount"],
                    goal["current_saved"],
                    goal["deadline"],
                    goal["expected_return_rate"],
                ),
            )


if __name__ == "__main__":
    seed_database_if_empty()
    print("Database initialized and seeded successfully.")
