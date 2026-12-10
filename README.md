# FinPulse — Personal Finance Management System (BE Computer Engineering Project)

A full-stack **Personal Finance Management System** built with **React (Vite + Tailwind CSS + Recharts)** and **Python FastAPI**, featuring Indian Rupee (`₹`) formatting, `DD-MM-YYYY` dates, hybrid NLP expense categorization, Z-score anomaly detection, Exponential Moving Average (`α = 0.4`) expense forecasting, and compound-interest SIP goal simulation.

## Key Features
- **Zero-Friction Startup:** Automatically initializes and pre-seeds SQLite (`backend/pfms.db`) on backend startup with 4 months of realistic INR data (`Sep–Dec 2026`), 5+ normal Food transactions, 1 statistical outlier (`Restaurant Group Party - ₹4,800`), and 2 pre-loaded goals (`Emergency Fund` and `Developer Laptop`). *(A 3NF MySQL 8.0 reference schema is also included in [schema.sql](schema.sql).)*
- **1-Click Demo Quick-Login:** Instant viva presentation entry (`demo@finance.in` / `Password@123`) plus full JWT + `bcrypt` register/login.
- **Overview Dashboard:** 4 KPI cards (Monthly Income, Total Expenses, Net Savings, Anomaly Alerts), interactive Recharts Donut Chart, and Category Budget Progress Bars with amber/red alerts at `>= 80%` / `>= 100%`.
- **Smart Transaction Ledger:** Live auto-categorization while typing (`Zomato`, `Metro`, `Zerodha`, `Apollo`, `Exam Fee`, etc.), Z-score anomaly flagging (`Z > 2.0`), search/category filters, and CSV export.
- **Forecast & Goal Planner:** Actual vs. EMA (`α = 0.4`) expense forecast Line Chart, active goal progress cards, and interactive SIP + Compound Interest wealth simulator.

