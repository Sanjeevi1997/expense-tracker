"""
main.py - Entry point for the Personal Expense Tracker.

Run with:
  python main.py                        # auto-discovers data/transactions.xls
  python main.py --file my_data.xls     # specify a custom XLS file
  python main.py --currency $           # override currency symbol at runtime
"""

from __future__ import annotations

import argparse
import os
import sys

import config
import data_loader
import data_processor
import analyzer
import report_generator

# ─── Console formatting helpers ──────────────────────────────────────────────
WIDTH = 65


def _hr(char: str = "─") -> str:
    return char * WIDTH


def _header() -> None:
    print()
    print("╔" + "═" * (WIDTH - 2) + "╗")
    print("║" + " 💰  PERSONAL EXPENSE TRACKER ".center(WIDTH - 2) + "║")
    print("║" + " Analyse · Visualise · Save ".center(WIDTH - 2) + "║")
    print("╚" + "═" * (WIDTH - 2) + "╝")
    print()


def _section(title: str) -> None:
    print()
    print(_hr())
    print(f"  {title}")
    print(_hr())


def _fmt(value: float) -> str:
    """Format a monetary amount with the configured currency symbol."""
    return f"{config.CURRENCY_SYMBOL}{value:,.2f}"


# ─── Display functions ───────────────────────────────────────────────────────

def display_summary(summary: dict) -> None:
    _section("📊  FINANCIAL SUMMARY")
    items = [
        ("Total Expenses",       _fmt(summary["total_expenses"])),
        ("Total Income",         _fmt(summary["total_income"])),
        ("Net Balance",          _fmt(summary["net_balance"])),
        ("Daily Avg Spending",   _fmt(summary["daily_avg_spending"])),
        ("Avg Transaction",      _fmt(summary["avg_transaction"])),
        ("Expense Ratio",        f"{summary['expense_ratio']:.1f}%"),
        ("Total Transactions",   str(summary["total_transactions"])),
        ("Date Range",           f"{summary['date_range_days']} days"),
    ]
    for label, value in items:
        print(f"  {label:<25}  {value}")


def display_category_breakdown(cat_df, top_n: int = 10) -> None:
    _section("📂  CATEGORY BREAKDOWN")
    if cat_df.empty:
        print("  No expense data.")
        return

    header = f"  {'Category':<18}  {'Amount':>12}  {'Txns':>5}  {'Share':>7}"
    print(header)
    print("  " + "─" * (len(header) - 2))

    for _, row in cat_df.head(top_n).iterrows():
        bar_len = max(1, int(row["percentage"] / 2))
        bar     = "█" * bar_len
        print(
            f"  {row['category']:<18}  "
            f"{_fmt(row['total_amount']):>12}  "
            f"{int(row['transaction_count']):>5}  "
            f"{row['percentage']:>6.1f}%  {bar}"
        )


def display_monthly_trend(monthly_df, trend: str) -> None:
    _section("📅  MONTHLY TREND")
    if monthly_df.empty:
        print("  No monthly data.")
        return

    print(f"  Overall trend: {trend.upper()}")
    print()
    for _, row in monthly_df.iterrows():
        bar_len = max(1, int(row["total_amount"] / monthly_df["total_amount"].max() * 30))
        bar     = "█" * bar_len
        print(
            f"  {row['month_label']:<12}  "
            f"{_fmt(row['total_amount']):>12}  "
            f"{row['transaction_count']:>3} txns  {bar}"
        )


def display_recommendations(recs: list[dict]) -> None:
    _section("💡  COST-REDUCTION RECOMMENDATIONS")
    if not recs:
        print("  ✅  Your spending looks well-balanced — no major concerns!")
        return

    icons = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}

    for i, rec in enumerate(recs, 1):
        icon = icons.get(rec["priority"], "•")
        print(
            f"\n  {icon} [{rec['priority']}] {i}. {rec['category']}"
        )
        print(f"     Current spend  : {_fmt(rec['current_amount'])}"
              f"  ({rec['pct_of_total']:.1f}% of expenses)")
        print(f"     Potential saving: {_fmt(rec['potential_savings'])}")
        # Wrap long suggestion text
        suggestion = rec["suggestion"]
        words, line = [], ""
        for word in suggestion.split():
            if len(line) + len(word) + 1 > 58:
                print(f"     {line}")
                line = word
            else:
                line = (line + " " + word).strip()
        if line:
            print(f"     {line}")


def display_insights(results: dict) -> None:
    """Print a few quick-win insights derived from the analysis."""
    _section("🔍  KEY INSIGHTS")
    s    = results["summary"]
    cur  = config.CURRENCY_SYMBOL
    print(f"  • Top spending category : {results['top_category']}")
    print(f"  • Busiest spending day  : {results['busiest_day']}")
    print(f"  • Spending trend        : {results['trend'].capitalize()}")
    print(f"  • Max single expense    : {_fmt(s['max_transaction'])}")
    print(f"  • Min single expense    : {_fmt(s['min_transaction'])}")
    if results["total_potential_savings"] > 0:
        print(
            f"  • Total potential savings if all recommendations followed: "
            f"{cur}{results['total_potential_savings']:,.0f}"
        )


# ─── Main pipeline ───────────────────────────────────────────────────────────

def run(xls_filename: str | None = None,
        currency: str | None = None) -> None:
    """
    Execute the full pipeline.

    Args:
        xls_filename: Optional XLS path/filename to process.
        currency:     Optional currency symbol override.
    """
    # Apply runtime overrides before importing anything that uses config
    if currency:
        config.CURRENCY_SYMBOL = currency

    _header()

    # ── Step 1: Load ────────────────────────────────────────────────────
    _section("📥  STEP 1: LOADING DATA")
    try:
        raw_df = data_loader.load_transactions(xls_filename)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"\n{exc}")
        sys.exit(1)

    # ── Step 2: Process ─────────────────────────────────────────────────
    _section("⚙️   STEP 2: PROCESSING DATA")
    try:
        full_df, expenses_df, income_df = data_processor.process(raw_df)
        summary = data_processor.summary_stats(full_df, expenses_df, income_df)
    except Exception as exc:
        print(f"\n❌  Processing failed: {exc}")
        sys.exit(1)

    if expenses_df.empty:
        print("\n⚠️   No expense transactions found after processing. Exiting.")
        sys.exit(0)

    # ── Step 3: Analyse ─────────────────────────────────────────────────
    _section("🔬  STEP 3: ANALYSING")
    try:
        results = analyzer.analyse(expenses_df, income_df, summary)
        print("   ✅  Analysis complete.")
    except Exception as exc:
        print(f"\n❌  Analysis failed: {exc}")
        sys.exit(1)

    # ── Step 4: Display ─────────────────────────────────────────────────
    display_summary(summary)
    display_category_breakdown(results["category_df"])
    display_monthly_trend(results["monthly_df"], results["trend"])
    display_insights(results)
    display_recommendations(results["recommendations"])

    # ── Step 5: Generate PDF ────────────────────────────────────────────
    _section("📄  STEP 4: GENERATING PDF REPORT")
    try:
        pdf_path = report_generator.generate_report(results)
        print(f"   ✅  PDF saved to: {pdf_path}")
    except Exception as exc:
        print(f"   ❌  PDF generation failed: {exc}")
        pdf_path = None

    # ── Done ────────────────────────────────────────────────────────────
    print()
    print("╔" + "═" * (WIDTH - 2) + "╗")
    print("║" + " ✅  ALL DONE! ".center(WIDTH - 2) + "║")
    if pdf_path:
        print("║" + f" Report: {os.path.basename(pdf_path)} ".center(WIDTH - 2) + "║")
    print("╚" + "═" * (WIDTH - 2) + "╝")
    print()


# ─── CLI entry ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Personal Expense Tracker – analyse XLS transactions and "
                    "generate a PDF report.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py\n"
            "  python main.py --file my_bank_export.xls\n"
            "  python main.py --currency $\n"
        ),
    )
    parser.add_argument(
        "--file", "-f",
        metavar="FILENAME",
        default=None,
        help="XLS filename (or path) to process. "
             "Defaults to data/transactions.xls.",
    )
    parser.add_argument(
        "--currency", "-c",
        metavar="SYMBOL",
        default=None,
        help=f"Currency symbol (default: {config.CURRENCY_SYMBOL}).",
    )
    args = parser.parse_args()
    run(xls_filename=args.file, currency=args.currency)
