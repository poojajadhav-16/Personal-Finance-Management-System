"""
Core Financial & Machine Learning Algorithms for Personal Finance Management System.

Implements 4 modular algorithms designed for clarity and academic viva walkthroughs:
1. Hybrid Expense Categorization (Tier 1 Keyword Dictionary + Tier 2 TF-IDF & Multinomial Naive Bayes)
2. Z-Score Statistical Anomaly Detection (with cold-start budget-limit fallback)
3. Exponential Moving Average (EMA) Expense Forecasting (alpha = 0.4)
4. Savings, Goal Monthly SIP, and Compound Interest Wealth Simulator
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable

import numpy as np


# ---------------------------------------------------------------------------
# Algorithm 1: Hybrid Expense Categorization
# ---------------------------------------------------------------------------

# Tier 1: Fast deterministic Indian merchant/term keyword dictionary
TIER1_KEYWORDS: dict[str, list[str]] = {
    "Food": [
        "zomato", "swiggy", "mess", "tiffin", "blinkit", "zepto",
        "canteen", "biryani", "biriyani", "tea", "chai", "breakfast",
    ],
    "Travel": [
        "uber", "ola", "rapido", "metro", "irctc", "petrol",
        "diesel", "bus pass", "train", "flight", "toll", "fastag",
    ],
    "Education": [
        "udemy", "coursera", "books", "book", "exam fee", "tuition",
        "college", "library", "gate", "stationery", "notebook", "nptel",
    ],
    "Health Checkup": [
        "apollo", "pharmeasy", "1mg", "lab", "hospital", "clinic",
        "doctor", "medicine", "pharmacy", "dental", "diagnostic",
    ],
    "Investment": [
        "zerodha", "groww", "sip", "ppf", "nps", "mutual fund",
        "nifty", "fd", "fixed deposit", "stocks", "etf", "upstox",
    ],
    "Shopping": [
        "amazon", "flipkart", "myntra", "dmart", "ajio", "meesho",
        "reliance digital", "croma", "clothes", "shoes", "mall",
    ],
}

# Curated Indian personal-finance training corpus for Tier 2 TF-IDF + MultinomialNB
TIER2_TRAINING_CORPUS: list[tuple[str, str]] = [
    # Food
    ("cafe coffee and snacks", "Food"),
    ("large group restaurant dinner party", "Food"),
    ("restaurant group party", "Food"),
    ("lunch at college canteen", "Food"),
    ("dinner with friends at restaurant", "Food"),
    ("bakery pastries and cold coffee", "Food"),
    ("south indian masala dosa breakfast", "Food"),
    ("fresh fruits vegetables and milk", "Food"),
    ("weekend pizza and burger meal", "Food"),
    ("hostel mess monthly food bill", "Food"),
    # Travel
    ("auto rickshaw ride to station", "Travel"),
    ("cab booking to airport", "Travel"),
    ("monthly local train pass", "Travel"),
    ("bike servicing and fuel refill", "Travel"),
    ("intercity sleeper bus ticket", "Travel"),
    ("parking charges at railway station", "Travel"),
    ("weekend highway petrol expense", "Travel"),
    ("city commute cab fare", "Travel"),
    # Education
    ("sppu final year exam fee", "Education"),
    ("semester certification course enrollment", "Education"),
    ("reference textbooks and printouts", "Education"),
    ("project binding and thesis printing", "Education"),
    ("online coding bootcamp subscription", "Education"),
    ("university seminar registration fee", "Education"),
    ("scientific calculator and stationery", "Education"),
    # Health Checkup
    ("annual full body blood test", "Health Checkup"),
    ("apollo pharmacy blood test", "Health Checkup"),
    ("dental checkup and consultation", "Health Checkup"),
    ("prescription tablets and vitamins", "Health Checkup"),
    ("eye specialist clinic visit", "Health Checkup"),
    ("diagnostic x-ray and lab report", "Health Checkup"),
    ("health checkup package booking", "Health Checkup"),
    # Investment
    ("monthly equity index fund investment", "Investment"),
    ("elss tax saver mutual fund", "Investment"),
    ("public provident fund deposit", "Investment"),
    ("sovereign gold bond investment", "Investment"),
    ("systematic investment plan installment", "Investment"),
    ("bluechip stock portfolio purchase", "Investment"),
    # Shopping
    ("office formal shirt and trousers", "Shopping"),
    ("desk lamp and usb keyboard", "Shopping"),
    ("festive groceries and household items", "Shopping"),
    ("running shoes and backpack", "Shopping"),
    ("wireless earphones online order", "Shopping"),
    ("home kitchen utensils purchase", "Shopping"),
    # Other
    ("mobile prepaid recharge plan", "Other"),
    ("broadband wifi monthly bill", "Other"),
    ("electricity bill payment", "Other"),
    ("haircut and salon grooming", "Other"),
    ("gift envelope for family function", "Other"),
    ("monthly stipend and salary", "Other"),
]


class HybridCategorizer:
    """
    Two-tier expense categorizer:
      - Tier 1: Exact/substring keyword dictionary lookup (O(K) deterministic).
      - Tier 2: TF-IDF vectorization + Multinomial Naive Bayes classifier.
                Falls back to 'Other' when top posterior probability < 0.40.
    """

    def __init__(self, confidence_threshold: float = 0.40) -> None:
        self.confidence_threshold = confidence_threshold
        self._vocab: dict[str, int] = {}
        self._idf: np.ndarray = np.array([])
        self._classes: list[str] = []
        self._class_log_prior: np.ndarray = np.array([])
        self._feature_log_prob: np.ndarray = np.array([])
        self._fit_tier2(TIER2_TRAINING_CORPUS)

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def _fit_tier2(self, corpus: list[tuple[str, str]]) -> None:
        docs_tokens = [self._tokenize(text) for text, _ in corpus]
        labels = [label for _, label in corpus]

        # Build vocabulary and document frequencies
        vocab_set = sorted({tok for tokens in docs_tokens for tok in tokens})
        self._vocab = {tok: idx for idx, tok in enumerate(vocab_set)}
        n_docs = len(docs_tokens)
        n_features = len(vocab_set)

        df = np.zeros(n_features, dtype=np.float64)
        tf_matrix = np.zeros((n_docs, n_features), dtype=np.float64)
        for row_idx, tokens in enumerate(docs_tokens):
            seen = set()
            for tok in tokens:
                col_idx = self._vocab[tok]
                tf_matrix[row_idx, col_idx] += 1.0
                seen.add(col_idx)
            for col_idx in seen:
                df[col_idx] += 1.0

        # Smooth IDF: log((1 + N) / (1 + df)) + 1 (matches scikit-learn smooth_idf=True)
        self._idf = np.log((1.0 + n_docs) / (1.0 + df)) + 1.0
        tfidf = tf_matrix * self._idf
        norms = np.linalg.norm(tfidf, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        tfidf = tfidf / norms

        # Multinomial Naive Bayes with Laplace smoothing (alpha = 1.0)
        self._classes = sorted(set(labels))
        n_classes = len(self._classes)
        class_counts = np.zeros(n_classes, dtype=np.float64)
        feature_counts = np.zeros((n_classes, n_features), dtype=np.float64)

        for row_idx, label in enumerate(labels):
            c_idx = self._classes.index(label)
            class_counts[c_idx] += 1.0
            feature_counts[c_idx] += tfidf[row_idx]

        self._class_log_prior = np.log(class_counts / n_docs)
        smoothed = feature_counts + 1.0
        self._feature_log_prob = np.log(smoothed / smoothed.sum(axis=1, keepdims=True))

    def _vectorize(self, text: str) -> np.ndarray:
        vec = np.zeros(len(self._vocab), dtype=np.float64)
        for tok in self._tokenize(text):
            if tok in self._vocab:
                vec[self._vocab[tok]] += 1.0
        vec *= self._idf
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec

    def predict(self, description: str) -> dict[str, object]:
        """Predict category name, tier used, and confidence score in [0, 1]."""
        cleaned = (description or "").strip()
        if not cleaned:
            return {"category": "Other", "method": "fallback", "confidence": 0.0}

        lowered = cleaned.lower()

        # Tier 1: Fast keyword matching (word boundary for short words, substring for phrases)
        for category, keywords in TIER1_KEYWORDS.items():
            for kw in keywords:
                if " " in kw:
                    if kw in lowered:
                        return {"category": category, "method": "tier1_keyword", "confidence": 1.0}
                else:
                    if re.search(rf"\b{re.escape(kw)}\b", lowered) or kw in lowered:
                        return {"category": category, "method": "tier1_keyword", "confidence": 1.0}

        # Tier 2: TF-IDF + Multinomial Naive Bayes
        vec = self._vectorize(cleaned)
        if np.sum(vec) == 0:
            return {"category": "Other", "method": "fallback", "confidence": 0.0}

        joint_log_likelihood = self._class_log_prior + vec @ self._feature_log_prob.T
        # Log-sum-exp for numerically stable posterior probabilities
        max_ll = np.max(joint_log_likelihood)
        probs = np.exp(joint_log_likelihood - max_ll)
        probs /= np.sum(probs)

        best_idx = int(np.argmax(probs))
        best_prob = float(probs[best_idx])
        best_class = self._classes[best_idx]

        if best_prob < self.confidence_threshold:
            return {
                "category": "Other",
                "method": "fallback",
                "confidence": round(best_prob, 3),
            }

        return {
            "category": best_class,
            "method": "tier2_nb",
            "confidence": round(best_prob, 3),
        }


# Shared singleton categorizer instance
CATEGORIZER = HybridCategorizer()


# ---------------------------------------------------------------------------
# Algorithm 2: Z-Score Statistical Anomaly Detection
# ---------------------------------------------------------------------------

@dataclass
class AnomalyResult:
    is_anomaly: bool
    z_score: float | None
    method: str
    reason: str


def detect_anomaly(
    historical_amounts: Iterable[float],
    new_amount: float,
    category_budget_limit: float,
    z_threshold: float = 2.0,
) -> AnomalyResult:
    """
    Evaluate whether a new expense amount is statistically anomalous.

    - If count >= 5: compute mean (mu) and std dev (sigma) of historical expenses
      in that category. Flag True when Z = (x - mu) / sigma > 2.0.
    - If count < 5: cold-start rule flags True when amount > 40% of monthly budget limit.
    """
    history = [float(a) for a in historical_amounts if a is not None and a > 0]
    amount = float(new_amount)
    budget = float(category_budget_limit)

    if len(history) >= 5:
        arr = np.array(history, dtype=np.float64)
        mean = float(np.mean(arr))
        std = float(np.std(arr, ddof=0))

        if std > 0:
            z = (amount - mean) / std
            is_anom = z > z_threshold
            reason = (
                f"Unusual Spend (Z = {z:.2f} > {z_threshold:.1f}; category avg ₹{mean:,.0f})"
                if is_anom
                else f"Within normal range (Z = {z:.2f})"
            )
            return AnomalyResult(
                is_anomaly=is_anom,
                z_score=round(z, 2),
                method="z_score",
                reason=reason,
            )

        # Degenerate zero-variance history (all identical past amounts)
        is_anom = amount > mean and (budget <= 0 or amount > 0.40 * budget)
        return AnomalyResult(
            is_anomaly=is_anom,
            z_score=None,
            method="zero_variance_fallback",
            reason="Exceeds uniform historical spend & 40% budget threshold" if is_anom else "Matches historical spend",
        )

    # Cold-start branch (count < 5)
    threshold_amount = 0.40 * budget
    is_anom = budget > 0 and amount > threshold_amount
    return AnomalyResult(
        is_anomaly=is_anom,
        z_score=None,
        method="budget_threshold",
        reason=(
            f"Exceeds 40% of ₹{budget:,.0f} category budget (₹{threshold_amount:,.0f})"
            if is_anom
            else f"Within 40% cold-start budget limit (₹{threshold_amount:,.0f})"
        ),
    )


# ---------------------------------------------------------------------------
# Algorithm 3: Exponential Moving Average (EMA) Expense Forecasting
# ---------------------------------------------------------------------------

def forecast_expenses_ema(
    monthly_totals: list[tuple[str, float]],
    alpha: float = 0.4,
) -> dict[str, object]:
    """
    Compute EMA expense trajectory and next-month forecast.

    Formula: F_{t+1} = alpha * E_t + (1 - alpha) * F_t, with alpha = 0.4.
    Expects `monthly_totals` sorted chronologically as [(YYYY-MM, total_expense), ...].
    """
    if not monthly_totals:
        return {"alpha": alpha, "history": [], "next_month": None}

    history_series: list[dict[str, object]] = []
    ema_value = float(monthly_totals[0][1])

    for idx, (month_year, actual_spend) in enumerate(monthly_totals):
        actual = float(actual_spend)
        if idx == 0:
            ema_for_month = actual
        else:
            ema_value = alpha * float(monthly_totals[idx - 1][1]) + (1.0 - alpha) * ema_value
            ema_for_month = ema_value

        history_series.append({
            "month_year": month_year,
            "actual": round(actual, 2),
            "ema": round(ema_for_month, 2),
        })

    # Compute F_{t+1} from the last observed month E_t and last F_t
    last_month, last_actual = monthly_totals[-1]
    next_forecast = alpha * float(last_actual) + (1.0 - alpha) * ema_value

    year, month = map(int, last_month.split("-"))
    next_year = year + (1 if month == 12 else 0)
    next_month_num = 1 if month == 12 else month + 1
    next_month_key = f"{next_year:04d}-{next_month_num:02d}"

    return {
        "alpha": alpha,
        "history": history_series,
        "next_month": {
            "month_year": next_month_key,
            "predicted": round(next_forecast, 2),
        },
    }


# ---------------------------------------------------------------------------
# Algorithm 4: Savings, Goal Monthly SIP & Compound Interest Wealth Engine
# ---------------------------------------------------------------------------

def calculate_goal_sip(
    target_amount: float,
    current_saved: float,
    months: int,
    annual_return_rate: float,
) -> float:
    """
    Calculate required monthly SIP (P) to achieve target FV over n months
    at annual rate R (monthly rate r = R / 12 / 100):

        P = (FV_needed * r) / (((1 + r)^n - 1) * (1 + r))
    """
    n = max(1, int(months))
    r = float(annual_return_rate) / 12.0 / 100.0
    lump = max(0.0, float(current_saved))
    target = max(0.0, float(target_amount))

    if r <= 0:
        remaining = max(0.0, target - lump)
        return round(remaining / n, 2)

    grown_lump = lump * ((1.0 + r) ** n)
    fv_needed = max(0.0, target - grown_lump)
    if fv_needed == 0:
        return 0.0

    denominator = (((1.0 + r) ** n) - 1.0) * (1.0 + r)
    sip = (fv_needed * r) / denominator
    return round(max(0.0, sip), 2)


def simulate_wealth(
    lump_sum: float,
    monthly_sip: float,
    annual_return_rate: float,
    months: int,
) -> dict[str, object]:
    """
    Compound Interest / Wealth Estimator:
        A = P_lump * (1 + r)^n + P_sip * (((1 + r)^n - 1) / r) * (1 + r)
    Also produces a growth timeline for plotting in Recharts.
    """
    n = max(1, int(months))
    p_lump = max(0.0, float(lump_sum))
    p_sip = max(0.0, float(monthly_sip))
    r = float(annual_return_rate) / 12.0 / 100.0

    timeline: list[dict[str, object]] = []
    # Record step points (every month if <= 24 months, else yearly + final month)
    step = 1 if n <= 24 else 12
    checkpoints = list(range(0, n + 1, step))
    if checkpoints[-1] != n:
        checkpoints.append(n)

    for m in checkpoints:
        invested = p_lump + p_sip * m
        if m == 0:
            corpus = p_lump
        elif r <= 0:
            corpus = invested
        else:
            factor = (1.0 + r) ** m
            corpus = p_lump * factor + p_sip * ((factor - 1.0) / r) * (1.0 + r)

        label = f"Yr {m // 12}" if (n > 24 and m % 12 == 0) else f"M{m}"
        timeline.append({
            "month": m,
            "label": label,
            "invested": round(invested, 2),
            "projected_value": round(corpus, 2),
            "wealth_gain": round(max(0.0, corpus - invested), 2),
        })

    final_point = timeline[-1]
    return {
        "months": n,
        "annual_return_rate": annual_return_rate,
        "total_invested": final_point["invested"],
        "projected_corpus": final_point["projected_value"],
        "wealth_gained": final_point["wealth_gain"],
        "timeline": timeline,
    }
