"""
analyzer.py - Spending pattern analysis and recommendations engine.

Responsibilities:
  - Aggregate expenses by category, month, and day-of-week
  - Calculate trends and month-over-month changes
  - Generate prioritised cost-reduction recommendations
  - Return rich dictionaries consumed by report_generator and main
"""

from __future__ import annotations

import pandas as pd

import config


# ─── Core Aggregations ───────────────────────────────────────────────────────

def category_breakdown(expenses: pd.DataFrame) -> pd.DataFrame:
    """
    Summarise expenses by category.

    Returns a DataFrame with columns:
      category | total_amount | transaction_count | avg_per_transaction | percentage
    """
    if expenses.empty:
        return pd.DataFrame(columns=[
            "category", "total_amount", "transaction_count",
            "avg_per_transaction", "percentage",
        ])

    total = expenses["amount"].sum()
    grp = (
        expenses.groupby("category")["amount"]
        .agg(total_amount="sum", transaction_count="count")
        .reset_index()
    )
    grp["avg_per_transaction"] = grp["total_amount"] / grp["transaction_count"]
    grp["percentage"]          = grp["total_amount"] / total * 100
    grp = grp.sort_values("total_amount", ascending=False).reset_index(drop=True)
    return grp


def monthly_breakdown(expenses: pd.DataFrame) -> pd.DataFrame:
    """
    Summarise expenses by calendar month (YYYY-MM).

    Returns a DataFrame with columns:
      year_month | month_label | total_amount | transaction_count
    """
    if expenses.empty:
        return pd.DataFrame(columns=[
            "year_month", "month_label", "total_amount", "transaction_count",
        ])

    grp = (
        expenses.groupby("year_month")["amount"]
        .agg(total_amount="sum", transaction_count="count")
        .reset_index()
        .sort_values("year_month")
    )
    # Human-readable label like "Jan 2024"
    grp["month_label"] = pd.to_datetime(grp["year_month"]).dt.strftime("%b %Y")
    return grp.reset_index(drop=True)


def day_of_week_breakdown(expenses: pd.DataFrame) -> pd.DataFrame:
    """
    Summarise expenses by day-of-week (Monday … Sunday).

    Returns a DataFrame with columns:
      day_of_week | total_amount | transaction_count | avg_amount
    """
    if expenses.empty:
        return pd.DataFrame(columns=[
            "day_of_week", "total_amount", "transaction_count", "avg_amount",
        ])

    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
             "Saturday", "Sunday"]
    grp = (
        expenses.groupby("day_of_week")["amount"]
        .agg(total_amount="sum", transaction_count="count")
        .reindex(order)
        .dropna()
        .reset_index()
    )
    grp["avg_amount"] = grp["total_amount"] / grp["transaction_count"]
    return grp


def month_over_month(monthly: pd.DataFrame) -> pd.DataFrame:
    """
    Add month-over-month change columns to a monthly breakdown DataFrame.

    New columns added:
      prev_amount | change_amount | change_pct
    """
    if monthly.empty or len(monthly) < 2:
        return monthly

    df = monthly.copy()
    df["prev_amount"]   = df["total_amount"].shift(1)
    df["change_amount"] = df["total_amount"] - df["prev_amount"]
    df["change_pct"]    = df["change_amount"] / df["prev_amount"] * 100
    return df


def spending_trend(monthly: pd.DataFrame) -> str:
    """
    Describe the overall spending trend as a human-readable string.

    Args:
        monthly: Monthly breakdown DataFrame (must include ``total_amount``).

    Returns:
        One of: "increasing", "decreasing", "stable", "insufficient data".
    """
    if monthly.empty or len(monthly) < 2:
        return "insufficient data"

    amounts = monthly["total_amount"].values
    # Simple linear regression slope via numpy-free calculation
    n = len(amounts)
    mean_x = (n - 1) / 2
    mean_y = sum(amounts) / n
    num   = sum((i - mean_x) * (v - mean_y) for i, v in enumerate(amounts))
    denom = sum((i - mean_x) ** 2 for i in range(n))

    if denom == 0:
        return "stable"

    slope = num / denom
    threshold = mean_y * 0.05   # 5 % of average treated as noise

    if slope > threshold:
        return "increasing"
    if slope < -threshold:
        return "decreasing"
    return "stable"


# ─── Recommendations ─────────────────────────────────────────────────────────

# Category-specific advice templates
_CATEGORY_ADVICE: dict[str, str] = {
    "Food": (
        "Plan weekly meals, cook at home more often, and use grocery "
        "lists to avoid impulse buys. Consider batch cooking."
    ),
    "Entertainment": (
        "Audit streaming subscriptions — cancel ones used less than "
        "twice a month. Look for free or discounted alternatives."
    ),
    "Shopping": (
        "Adopt a 24-hour cooling-off rule before online purchases. "
        "Use price-tracking tools and buy during sales."
    ),
    "Transportation": (
        "Combine errands into single trips, use public transport or "
        "carpooling, and compare fuel prices."
    ),
    "Utilities": (
        "Switch off appliances at the socket when not in use, "
        "negotiate better broadband/mobile plans, and monitor usage."
    ),
    "Healthcare": (
        "Schedule preventive check-ups to avoid costly emergency "
        "treatment. Compare pharmacy prices or use generics."
    ),
    "Education": (
        "Look for free/open-source learning resources (MIT OpenCourseWare, "
        "YouTube, library memberships) before buying courses."
    ),
}

_DEFAULT_ADVICE = (
    "Review recent transactions in this category and identify "
    "discretionary items that can be reduced or eliminated."
)


def generate_recommendations(cat_df: pd.DataFrame,
                             total_expenses: float) -> list[dict]:
    """
    Produce a list of prioritised cost-reduction recommendations.

    Priority levels:
      - High   : category share > ``config.HIGH_SPEND_THRESHOLD_PCT``
      - Medium : category share > ``config.MEDIUM_SPEND_THRESHOLD_PCT``
      - Low    : all other expense categories

    Args:
        cat_df:         Category breakdown DataFrame.
        total_expenses: Total expense amount.

    Returns:
        List of dicts with keys:
          category | priority | current_amount | reduction_pct |
          potential_savings | suggestion
    """
    if cat_df.empty or total_expenses == 0:
        return []

    recommendations = []

    for _, row in cat_df.iterrows():
        category  = row["category"]
        amount    = row["total_amount"]
        pct_share = row["percentage"]

        # Skip income-like categories
        if category in ("Savings",):
            continue

        # Determine priority and reduction target
        if pct_share >= config.HIGH_SPEND_THRESHOLD_PCT:
            priority      = "High"
            reduction_pct = config.HIGH_REDUCTION_PCT
        elif pct_share >= config.MEDIUM_SPEND_THRESHOLD_PCT:
            priority      = "Medium"
            reduction_pct = config.MEDIUM_REDUCTION_PCT
        else:
            priority      = "Low"
            reduction_pct = config.LOW_REDUCTION_PCT

        potential_savings = amount * reduction_pct / 100
        advice            = _CATEGORY_ADVICE.get(category, _DEFAULT_ADVICE)

        suggestion = (
            f"Reduce {category} spending by {reduction_pct}% "
            f"({config.CURRENCY_SYMBOL}{potential_savings:,.0f}/period). "
            f"{advice}"
        )

        recommendations.append({
            "category":          category,
            "priority":          priority,
            "current_amount":    amount,
            "pct_of_total":      pct_share,
            "reduction_pct":     reduction_pct,
            "potential_savings": potential_savings,
            "suggestion":        suggestion,
        })

    # Sort by priority then by potential savings (largest first)
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    recommendations.sort(
        key=lambda r: (priority_order[r["priority"]], -r["potential_savings"])
    )
    return recommendations


# ─── Master Analyse Function ─────────────────────────────────────────────────

def analyse(expenses: pd.DataFrame,
            income:   pd.DataFrame,
            summary:  dict) -> dict:
    """
    Run the full analysis pipeline and return a results dictionary.

    Args:
        expenses: Expense-only DataFrame from data_processor.
        income:   Income-only DataFrame from data_processor.
        summary:  Pre-computed summary stats dict from data_processor.

    Returns:
        A dict with keys:
          summary | category_df | monthly_df | day_of_week_df |
          monthly_mom_df | trend | recommendations | top_category |
          busiest_day
    """
    cat_df        = category_breakdown(expenses)
    monthly_df    = monthly_breakdown(expenses)
    dow_df        = day_of_week_breakdown(expenses)
    monthly_mom   = month_over_month(monthly_df)
    trend         = spending_trend(monthly_df)
    recommendations = generate_recommendations(cat_df, summary["total_expenses"])

    # Convenience derived values
    top_category = (
        cat_df.iloc[0]["category"] if not cat_df.empty else "N/A"
    )
    busiest_day = (
        dow_df.loc[dow_df["total_amount"].idxmax(), "day_of_week"]
        if not dow_df.empty else "N/A"
    )
    total_potential_savings = sum(r["potential_savings"] for r in recommendations)

    return {
        "summary":                  summary,
        "category_df":              cat_df,
        "monthly_df":               monthly_df,
        "day_of_week_df":           dow_df,
        "monthly_mom_df":           monthly_mom,
        "trend":                    trend,
        "recommendations":          recommendations,
        "top_category":             top_category,
        "busiest_day":              busiest_day,
        "total_potential_savings":  total_potential_savings,
    }
