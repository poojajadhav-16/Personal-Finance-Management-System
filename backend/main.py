"""
FastAPI REST API for the Personal Finance Management System (PFMS).
Auto-initializes and pre-seeds SQLite on startup for zero-friction execution.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from algorithms import (
    CATEGORIZER,
    calculate_goal_sip,
    detect_anomaly,
    forecast_expenses_ema,
    simulate_wealth,
)
from auth import create_access_token, get_current_user, hash_password, verify_password
from database import db_session
from schemas import (
    GoalCreate,
    GoalSimulateRequest,
    LoginRequest,
    PredictCategoryRequest,
    RegisterRequest,
    TransactionCreate,
)
from seed import seed_database_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    seed_database_if_empty()
    yield


app = FastAPI(
    title="Personal Finance Management System API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _months_until(deadline_str: str) -> int:
    today = date.today()
    target_date = datetime.strptime(deadline_str, "%Y-%m-%d").date()
    months = (target_date.year - today.year) * 12 + (target_date.month - today.month)
    return max(1, months)


def _get_category_map(conn) -> dict[str, dict]:
    rows = conn.execute(
        "SELECT category_id, name, type, default_budget_limit FROM categories ORDER BY category_id"
    ).fetchall()
    return {row["name"]: dict(row) for row in rows}


def _get_category_by_id(conn) -> dict[int, dict]:
    rows = conn.execute(
        "SELECT category_id, name, type, default_budget_limit FROM categories ORDER BY category_id"
    ).fetchall()
    return {int(row["category_id"]): dict(row) for row in rows}


def _get_budget_limit(conn, user_id: int, category_id: int, month_year: str, default_limit: float) -> float:
    row = conn.execute(
        """
        SELECT limit_amount FROM monthly_budgets
        WHERE user_id = ? AND category_id = ? AND month_year = ?
        """,
        (user_id, category_id, month_year),
    ).fetchone()
    return float(row["limit_amount"]) if row else float(default_limit)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "pfms-api"}


# ---------------------------------------------------------------------------
# Auth Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest):
    email = req.email.strip().lower()
    with db_session() as conn:
        existing = conn.execute(
            "SELECT user_id FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        cur = conn.execute(
            """
            INSERT INTO users (name, email, password_hash, monthly_income)
            VALUES (?, ?, ?, ?)
            """,
            (req.name.strip(), email, hash_password(req.password), req.monthly_income),
        )
        user_id = cur.lastrowid
        user = dict(
            conn.execute(
                "SELECT user_id, name, email, monthly_income, created_at FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        )

    token = create_access_token(user["user_id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/api/auth/login")
def login(req: LoginRequest):
    email = req.email.strip().lower()
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id, name, email, password_hash, monthly_income, created_at FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    if row is None or not verify_password(req.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user = {
        "user_id": row["user_id"],
        "name": row["name"],
        "email": row["email"],
        "monthly_income": row["monthly_income"],
        "created_at": row["created_at"],
    }
    token = create_access_token(user["user_id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/api/auth/demo")
def demo_quick_login():
    """1-click Demo Quick-Login for Review 1 presentation."""
    seed_database_if_empty()
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id, name, email, monthly_income, created_at FROM users WHERE email = ?",
            ("demo@finance.in",),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Demo user not seeded.")
    user = dict(row)
    token = create_access_token(user["user_id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.get("/api/categories")
def list_categories(_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute(
            "SELECT category_id, name, type, default_budget_limit FROM categories ORDER BY category_id"
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Transactions Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/transactions/predict-category")
def predict_category(
    req: PredictCategoryRequest,
    _user: dict = Depends(get_current_user),
):
    prediction = CATEGORIZER.predict(req.description)
    with db_session() as conn:
        cat_map = _get_category_map(conn)
    cat = cat_map.get(prediction["category"], cat_map["Other"])
    return {
        "category_id": cat["category_id"],
        "category_name": cat["name"],
        "method": prediction["method"],
        "confidence": prediction["confidence"],
    }


@app.get("/api/transactions")
def list_transactions(
    search: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    txn_type: Optional[str] = Query(default=None),
    month_year: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
):
    clauses = ["t.user_id = ?"]
    params: list[object] = [user["user_id"]]

    if search:
        clauses.append("LOWER(t.description) LIKE ?")
        params.append(f"%{search.strip().lower()}%")
    if category_id is not None:
        clauses.append("t.category_id = ?")
        params.append(category_id)
    if txn_type in ("Income", "Expense"):
        clauses.append("t.txn_type = ?")
        params.append(txn_type)
    if month_year:
        clauses.append("substr(t.txn_date, 1, 7) = ?")
        params.append(month_year)

    where_sql = " AND ".join(clauses)
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT
                t.txn_id, t.user_id, t.category_id, c.name AS category_name,
                c.type AS category_type, t.amount, t.txn_type, t.description,
                t.txn_date, t.is_anomaly, t.z_score, t.anomaly_reason
            FROM transactions t
            JOIN categories c ON c.category_id = t.category_id
            WHERE {where_sql}
            ORDER BY t.txn_date DESC, t.txn_id DESC
            """,
            params,
        ).fetchall()

    result = []
    for r in rows:
        item = dict(r)
        item["is_anomaly"] = bool(item["is_anomaly"])
        result.append(item)
    return result


@app.post("/api/transactions", status_code=status.HTTP_201_CREATED)
def create_transaction(
    req: TransactionCreate,
    user: dict = Depends(get_current_user),
):
    with db_session() as conn:
        cat_by_name = _get_category_map(conn)
        cat_by_id = _get_category_by_id(conn)

        # Auto-categorize when category_id is omitted
        if req.category_id is None:
            pred = CATEGORIZER.predict(req.description)
            chosen_cat = cat_by_name.get(pred["category"], cat_by_name["Other"])
        else:
            if req.category_id not in cat_by_id:
                raise HTTPException(status_code=400, detail="Invalid category_id")
            chosen_cat = cat_by_id[req.category_id]

        category_id = int(chosen_cat["category_id"])
        is_anomaly = False
        z_score = None
        anomaly_reason = ""

        if req.txn_type == "Expense":
            hist_rows = conn.execute(
                """
                SELECT amount FROM transactions
                WHERE user_id = ? AND category_id = ? AND txn_type = 'Expense'
                ORDER BY txn_date ASC, txn_id ASC
                """,
                (user["user_id"], category_id),
            ).fetchall()
            hist_amounts = [float(r["amount"]) for r in hist_rows]
            month_year = req.txn_date[:7]
            budget_limit = _get_budget_limit(
                conn,
                user["user_id"],
                category_id,
                month_year,
                float(chosen_cat["default_budget_limit"]),
            )
            anomaly = detect_anomaly(
                historical_amounts=hist_amounts,
                new_amount=req.amount,
                category_budget_limit=budget_limit,
            )
            is_anomaly = anomaly.is_anomaly
            z_score = anomaly.z_score
            anomaly_reason = anomaly.reason

        cur = conn.execute(
            """
            INSERT INTO transactions (
                user_id, category_id, amount, txn_type, description,
                txn_date, is_anomaly, z_score, anomaly_reason
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["user_id"],
                category_id,
                req.amount,
                req.txn_type,
                req.description.strip(),
                req.txn_date,
                1 if is_anomaly else 0,
                z_score,
                anomaly_reason,
            ),
        )
        txn_id = cur.lastrowid
        row = conn.execute(
            """
            SELECT
                t.txn_id, t.user_id, t.category_id, c.name AS category_name,
                c.type AS category_type, t.amount, t.txn_type, t.description,
                t.txn_date, t.is_anomaly, t.z_score, t.anomaly_reason
            FROM transactions t
            JOIN categories c ON c.category_id = t.category_id
            WHERE t.txn_id = ?
            """,
            (txn_id,),
        ).fetchone()

    item = dict(row)
    item["is_anomaly"] = bool(item["is_anomaly"])
    return item


@app.delete("/api/transactions/{txn_id}")
def delete_transaction(txn_id: int, user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "DELETE FROM transactions WHERE txn_id = ? AND user_id = ?",
            (txn_id, user["user_id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Transaction not found.")
    return {"deleted": True, "txn_id": txn_id}


# ---------------------------------------------------------------------------
# Dashboard Summary & Forecast Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/dashboard/summary")
def dashboard_summary(
    month_year: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
):
    with db_session() as conn:
        month_rows = conn.execute(
            """
            SELECT DISTINCT substr(txn_date, 1, 7) AS ym
            FROM transactions
            WHERE user_id = ?
            ORDER BY ym DESC
            """,
            (user["user_id"],),
        ).fetchall()
        available_months = [r["ym"] for r in month_rows]

        active_month = month_year or (available_months[0] if available_months else date.today().strftime("%Y-%m"))

        totals = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN txn_type = 'Income' THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN txn_type = 'Expense' THEN amount ELSE 0 END), 0) AS total_expense,
                COALESCE(SUM(CASE WHEN txn_type = 'Expense' AND is_anomaly = 1 THEN 1 ELSE 0 END), 0) AS anomaly_count
            FROM transactions
            WHERE user_id = ? AND substr(txn_date, 1, 7) = ?
            """,
            (user["user_id"], active_month),
        ).fetchone()

        categories = conn.execute(
            "SELECT category_id, name, type, default_budget_limit FROM categories ORDER BY category_id"
        ).fetchall()

        spent_rows = conn.execute(
            """
            SELECT category_id, COALESCE(SUM(amount), 0) AS spent
            FROM transactions
            WHERE user_id = ? AND txn_type = 'Expense' AND substr(txn_date, 1, 7) = ?
            GROUP BY category_id
            """,
            (user["user_id"], active_month),
        ).fetchall()
        spent_by_cat = {int(r["category_id"]): float(r["spent"]) for r in spent_rows}

        budget_progress = []
        category_breakdown = []
        for cat in categories:
            cid = int(cat["category_id"])
            spent = spent_by_cat.get(cid, 0.0)
            limit_amount = _get_budget_limit(
                conn, user["user_id"], cid, active_month, float(cat["default_budget_limit"])
            )
            pct = round((spent / limit_amount) * 100.0, 1) if limit_amount > 0 else 0.0
            status_level = "exceeded" if pct >= 100 else ("warning" if pct >= 80 else "normal")
            budget_progress.append({
                "category_id": cid,
                "category_name": cat["name"],
                "type": cat["type"],
                "spent": round(spent, 2),
                "limit_amount": round(limit_amount, 2),
                "percentage": pct,
                "alert": pct >= 80.0,
                "status": status_level,
            })
            if spent > 0:
                category_breakdown.append({
                    "category_id": cid,
                    "name": cat["name"],
                    "value": round(spent, 2),
                })

    total_income = round(float(totals["total_income"]), 2)
    total_expense = round(float(totals["total_expense"]), 2)
    net_savings = round(total_income - total_expense, 2)

    return {
        "month_year": active_month,
        "available_months": available_months,
        "total_income": total_income,
        "total_expense": total_expense,
        "net_savings": net_savings,
        "anomaly_count": int(totals["anomaly_count"]),
        "category_breakdown": category_breakdown,
        "budget_progress": budget_progress,
        "alerts": [b for b in budget_progress if b["alert"]],
    }


@app.get("/api/analytics/forecast")
def analytics_forecast(user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT substr(txn_date, 1, 7) AS ym, COALESCE(SUM(amount), 0) AS total_expense
            FROM transactions
            WHERE user_id = ? AND txn_type = 'Expense'
            GROUP BY ym
            ORDER BY ym ASC
            """,
            (user["user_id"],),
        ).fetchall()

    monthly_totals = [(r["ym"], float(r["total_expense"])) for r in rows][-6:]
    return forecast_expenses_ema(monthly_totals, alpha=0.4)


# ---------------------------------------------------------------------------
# Goals & Compound Interest Simulator Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/goals")
def list_goals(user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT goal_id, user_id, title, target_amount, current_saved, deadline, expected_return_rate
            FROM goals
            WHERE user_id = ?
            ORDER BY deadline ASC, goal_id ASC
            """,
            (user["user_id"],),
        ).fetchall()

    goals = []
    for r in rows:
        item = dict(r)
        months = _months_until(item["deadline"])
        item["months_remaining"] = months
        item["progress_pct"] = round(
            min(100.0, (float(item["current_saved"]) / float(item["target_amount"])) * 100.0), 1
        )
        item["required_monthly_sip"] = calculate_goal_sip(
            target_amount=float(item["target_amount"]),
            current_saved=float(item["current_saved"]),
            months=months,
            annual_return_rate=float(item["expected_return_rate"]),
        )
        goals.append(item)
    return goals


@app.post("/api/goals", status_code=status.HTTP_201_CREATED)
def create_goal(req: GoalCreate, user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO goals (
                user_id, title, target_amount, current_saved, deadline, expected_return_rate
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user["user_id"],
                req.title.strip(),
                req.target_amount,
                req.current_saved,
                req.deadline,
                req.expected_return_rate,
            ),
        )
        goal_id = cur.lastrowid
        row = conn.execute(
            """
            SELECT goal_id, user_id, title, target_amount, current_saved, deadline, expected_return_rate
            FROM goals WHERE goal_id = ?
            """,
            (goal_id,),
        ).fetchone()

    item = dict(row)
    months = _months_until(item["deadline"])
    item["months_remaining"] = months
    item["progress_pct"] = round(
        min(100.0, (float(item["current_saved"]) / float(item["target_amount"])) * 100.0), 1
    )
    item["required_monthly_sip"] = calculate_goal_sip(
        target_amount=float(item["target_amount"]),
        current_saved=float(item["current_saved"]),
        months=months,
        annual_return_rate=float(item["expected_return_rate"]),
    )
    return item


@app.delete("/api/goals/{goal_id}")
def delete_goal(goal_id: int, user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "DELETE FROM goals WHERE goal_id = ? AND user_id = ?",
            (goal_id, user["user_id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Goal not found.")
    return {"deleted": True, "goal_id": goal_id}


@app.post("/api/goals/simulate")
def simulate_goal_wealth(
    req: GoalSimulateRequest,
    _user: dict = Depends(get_current_user),
):
    months = max(1, int(round(req.years * 12)))
    lump = req.lump_sum if req.lump_sum is not None else req.current_saved
    required_sip = calculate_goal_sip(
        target_amount=req.target_amount,
        current_saved=lump,
        months=months,
        annual_return_rate=req.annual_return_rate,
    )
    sip_to_simulate = req.monthly_sip if req.monthly_sip is not None else required_sip
    simulation = simulate_wealth(
        lump_sum=lump,
        monthly_sip=sip_to_simulate,
        annual_return_rate=req.annual_return_rate,
        months=months,
    )
    return {
        "target_amount": round(req.target_amount, 2),
        "current_saved": round(lump, 2),
        "years": req.years,
        "months": months,
        "annual_return_rate": req.annual_return_rate,
        "required_monthly_sip": required_sip,
        "simulated_monthly_sip": round(sip_to_simulate, 2),
        **simulation,
    }
