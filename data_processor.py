"""
data_processor.py - Clean, enrich, and summarise raw transaction data.

Responsibilities:
  - Drop invalid / incomplete rows
  - Auto-categorise transactions using keyword matching from config.py
  - Add derived helper columns (month, day_of_week, year_month)
  - Return separate DataFrames for expenses and income
  - Provide a human-readable summary of cleaning actions
"""

import pandas as pd

import config


# ─── Internal helpers ────────────────────────────────────────────────────────

def _normalise_type(df: pd.DataFrame) -> pd.DataFrame:
    """
    Ensure the *type* column only contains "debit" or "credit".

    Values like "expense", "income", "dr", "cr" are mapped to the canonical
    form.  Anything unrecognised defaults to "debit".
    """
    mapping = {
        "debit": "debit", "dr": "debit", "expense": "debit", "expenses": "debit",
        "credit": "credit", "cr": "credit", "income": "credit",
    }
    df["type"] = df["type"].str.lower().str.strip().map(mapping).fillna("debit")
    return df


def _auto_categorise(row: pd.Series) -> str:
    """
    Infer a canonical category for a single transaction row.

    Matching order:
      1. Combine the *description* and *category* fields into one search string
      2. Check each configured category's keyword list (case-insensitive)
      3. Return the first match, otherwise return ``"Other"``

    Args:
        row: A pandas Series representing one transaction.

    Returns:
        A category string from ``config.CATEGORY_KEYWORDS`` or ``"Other"``.
    """
    search_text = f"{row.get('description', '')} {row.get('category', '')}".lower()

    for category, keywords in config.CATEGORY_KEYWORDS.items():
        if any(kw in search_text for kw in keywords):
            return category

    return "Other"


def _add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add time-based columns useful for trend analysis.

    New columns added:
      - ``year``       : integer year
      - ``month``      : integer month (1–12)
      - ``month_name`` : abbreviated month name (e.g. "Jan")
      - ``year_month`` : string "YYYY-MM" for grouping
      - ``day_of_week``: full weekday name (e.g. "Monday")
      - ``week``       : ISO week number
    """
    df["year"]        = df["date"].dt.year
    df["month"]       = df["date"].dt.month
    df["month_name"]  = df["date"].dt.strftime("%b")
    df["year_month"]  = df["date"].dt.strftime("%Y-%m")
    df["day_of_week"] = df["date"].dt.day_name()
    df["week"]        = df["date"].dt.isocalendar().week.astype(int)
    return df


# ─── Public API ──────────────────────────────────────────────────────────────

def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove rows that cannot be analysed.

    Rules:
      - Drop rows where *date* or *amount* is NaT / NaN
      - Drop rows where *amount* ≤ 0
      - Drop rows where *description* is empty / null

    Prints a summary of rows removed at each step.

    Args:
        df: Raw DataFrame from :func:`data_loader.load_transactions`.

    Returns:
        Cleaned DataFrame (copy, original unchanged).
    """
    initial_count = len(df)
    df = df.copy()

    # Drop rows with missing dates
    before = len(df)
    df = df.dropna(subset=["date"])
    removed = before - len(df)
    if removed:
        print(f"   ⚠️   Removed {removed} row(s) with invalid dates.")

    # Drop rows with missing or zero/negative amounts
    before = len(df)
    df = df.dropna(subset=["amount"])
    df = df[df["amount"] > 0]
    removed = before - len(df)
    if removed:
        print(f"   ⚠️   Removed {removed} row(s) with missing or non-positive amounts.")

    # Drop rows with completely empty descriptions (keep NaN-free but allow short)
    before = len(df)
    df = df.dropna(subset=["description"])
    df = df[df["description"].str.strip() != ""]
    removed = before - len(df)
    if removed:
        print(f"   ⚠️   Removed {removed} row(s) with empty descriptions.")

    total_removed = initial_count - len(df)
    print(f"   ✅  Cleaned data: {len(df):,} valid rows retained "
          f"({total_removed} removed).")
    return df.reset_index(drop=True)


def categorise_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply auto-categorisation to every transaction.

    Overwrites the *category* column with the canonical category names
    defined in ``config.CATEGORY_KEYWORDS``.

    Args:
        df: Cleaned DataFrame.

    Returns:
        DataFrame with updated *category* column (copy).
    """
    df = df.copy()
    df = _normalise_type(df)
    df["category"] = df.apply(_auto_categorise, axis=1)
    print(f"   ✅  Categorised {len(df):,} transactions into "
          f"{df['category'].nunique()} categories.")
    return df


def enrich_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add derived columns and split into expense / income subsets.

    Args:
        df: Categorised DataFrame.

    Returns:
        Enriched DataFrame with additional time-based columns.
    """
    df = df.copy()
    df = _add_derived_columns(df)
    return df


def get_expenses(df: pd.DataFrame) -> pd.DataFrame:
    """Return only debit (expense) rows."""
    return df[df["type"] == "debit"].copy()


def get_income(df: pd.DataFrame) -> pd.DataFrame:
    """Return only credit (income) rows."""
    return df[df["type"] == "credit"].copy()


def process(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    High-level pipeline: clean → categorise → enrich → split.

    Args:
        df: Raw DataFrame from the data loader.

    Returns:
        Tuple of (full_df, expenses_df, income_df).
    """
    df = clean_data(df)
    df = categorise_transactions(df)
    df = enrich_data(df)

    expenses = get_expenses(df)
    income   = get_income(df)

    print(f"   📊  Expenses: {len(expenses):,} transactions | "
          f"Income: {len(income):,} transactions")
    return df, expenses, income


def summary_stats(df: pd.DataFrame, expenses: pd.DataFrame,
                  income: pd.DataFrame) -> dict:
    """
    Compute quick summary statistics for console display.

    Args:
        df:       Full enriched DataFrame.
        expenses: Expense rows only.
        income:   Income rows only.

    Returns:
        Dictionary of key metrics.
    """
    total_exp = expenses["amount"].sum()
    total_inc = income["amount"].sum()

    # Date range
    date_range_days = max(
        (df["date"].max() - df["date"].min()).days, 1
    )

    return {
        "total_expenses":      total_exp,
        "total_income":        total_inc,
        "net_balance":         total_inc - total_exp,
        "total_transactions":  len(df),
        "expense_transactions": len(expenses),
        "income_transactions": len(income),
        "date_range_days":     date_range_days,
        "daily_avg_spending":  total_exp / date_range_days,
        "avg_transaction":     expenses["amount"].mean() if len(expenses) else 0,
        "max_transaction":     expenses["amount"].max()  if len(expenses) else 0,
        "min_transaction":     expenses["amount"].min()  if len(expenses) else 0,
        "expense_ratio":       (total_exp / total_inc * 100) if total_inc > 0 else 0,
        "categories":          sorted(expenses["category"].unique().tolist()),
    }
