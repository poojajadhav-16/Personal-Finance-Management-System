# Project Specification: Personal Finance Management System (BE Computer Engineering Final Year Project)

## 1. Tech Stack & Constraints
- **Frontend:** React.js (Vite), Tailwind CSS, Recharts (for Donut, Bar, and Line charts)
- **Backend:** Python 3.11+, FastAPI (or Flask) with RESTful JSON APIs
- **Database:** MySQL 8.0 (3NF Normalized Schema)
- **Auth:** JWT Authentication with bcrypt password hashing
- **Currency & Locale:** Indian Rupees (₹ / INR), DD-MM-YYYY date formatting
- **Design Rule:** Keep logic clean, modular, and well-commented for academic viva evaluation.

## 2. Database Schema (MySQL)
Create `schema.sql` with the following tables:
1. `users`: `user_id` (PK, AUTO_INCREMENT), `name`, `email` (UNIQUE), `password_hash`, `monthly_income` (DECIMAL 12,2), `created_at`
2. `categories`: `category_id` (PK), `name` (`Food`, `Travel`, `Education`, `Health Checkup`, `Investment`, `Shopping`, `Other`), `type` (`Essential` | `Discretionary`), `default_budget_limit` (DECIMAL 10,2)
3. `transactions`: `txn_id` (PK, AUTO_INCREMENT), `user_id` (FK), `category_id` (FK), `amount` (DECIMAL 10,2), `txn_type` (`Income` | `Expense`), `description` (VARCHAR 255), `txn_date` (DATE), `is_anomaly` (BOOLEAN DEFAULT FALSE)
4. `goals`: `goal_id` (PK, AUTO_INCREMENT), `user_id` (FK), `title` (VARCHAR 100), `target_amount` (DECIMAL 12,2), `current_saved` (DECIMAL 12,2), `deadline` (DATE), `expected_return_rate` (DECIMAL 5,2)
5. `monthly_budgets`: `budget_id` (PK, AUTO_INCREMENT), `user_id` (FK), `category_id` (FK), `month_year` (VARCHAR 7), `limit_amount` (DECIMAL 10,2)

## 3. Core Algorithms to Implement in `backend/algorithms.py`
1. **Hybrid Expense Categorization:**
   - Tier 1: Fast keyword dictionary mapping Indian merchants/terms (`Zomato`, `Swiggy`, `Mess` -> `Food`; `Uber`, `Metro`, `IRCTC`, `Petrol` -> `Travel`; `Udemy`, `Books`, `Exam Fee` -> `Education`; `Apollo`, `PharmEasy`, `Lab` -> `Health Checkup`; `Zerodha`, `Groww`, `SIP`, `PPF` -> `Investment`; `Amazon`, `Myntra`, `DMart` -> `Shopping`).
   - Tier 2: Fallback TF-IDF + Multinomial Naive Bayes classifier trained on sample descriptions; defaults to `Other` if confidence < 0.4.
2. **Z-Score Anomaly Detection:**
   - Fetch historical expenses for the user in that `category_id`.
   - If count >= 5, compute mean ($\mu$) and standard deviation ($\sigma$). Flag `is_anomaly = True` if $Z = (x - \mu) / \sigma > 2.0$.
   - If count < 5, flag `is_anomaly = True` if amount > 40% of the category's monthly budget limit.
3. **Exponential Moving Average (EMA) Expense Forecasting:**
   - Aggregate monthly total expenses over past 3–6 months.
   - Compute next month's forecast using $F_{t+1} = \alpha \cdot E_t + (1 - \alpha) \cdot F_t$ with smoothing factor $\alpha = 0.4$.
4. **Savings & Goal SIP / Compound Interest Engine:**
   - Net Savings = `Total Monthly Income - Total Monthly Expenses`.
   - Goal Monthly SIP ($P$) required to hit target $FV$ over $n$ months at annual rate $R$ ($r = R / 12 / 100$):
     $$P = \frac{FV \cdot r}{((1 + r)^n - 1)(1 + r)}$$
   - Compound Interest / Wealth Estimator: $A = P_{lump}(1 + r)^n + P_{sip} \frac{(1 + r)^n - 1}{r}(1 + r)$.

## 4. Required API Endpoints
- `POST /api/auth/register` & `POST /api/auth/login`
- `GET /api/transactions`, `POST /api/transactions` (auto-runs categorizer + anomaly detector), `DELETE /api/transactions/{id}`
- `GET /api/dashboard/summary` (returns total income, total expense, net savings, category breakdown, and budget alerts >= 80%)
- `GET /api/analytics/forecast` (returns past 6 months actual spend + next month EMA prediction)
- `GET /api/goals`, `POST /api/goals`, `POST /api/goals/simulate` (SIP & compound interest calculator)

## 5. Frontend Pages & Components
1. **Login / Register Screen**
2. **Main Dashboard:** 4 KPI Cards (Income, Expenses, Net Savings, Anomaly Count), Category Donut Chart, Budget Progress Bars with warning badges at >= 80%.
3. **Transactions Page:** Add Transaction form (auto-fills predicted category on typing description), Search/Category filter, Anomaly highlight badge, CSV export.
4. **Forecast & Goals Page:** Actual vs. EMA Forecast Line Chart, Financial Goal Creator with live monthly SIP calculation, Investment Compound Growth Simulator.