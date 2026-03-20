"""
convert_bank_statement.py - Convert bank statement (Excel/CSV) to the
format required by the Expense Tracker.

Your bank columns  →  App columns
──────────────────────────────────
Date               →  date
Narration          →  description
Withdrawal Amt.    →  amount  (type = debit)
Deposit Amt.       →  amount  (type = credit)
Value Dt           →  (ignored)
                   →  category = "Other"  (auto-categorised later)

Usage:
  python convert_bank_statement.py                          # looks for statement.xlsx / statement.csv in data/
  python convert_bank_statement.py --file my_bank.xlsx
  python convert_bank_statement.py --file my_bank.csv
"""

from __future__ import annotations

import argparse
import os
import sys

import pandas as pd
import xlwt

DATA_DIR   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
OUTPUT_XLS = os.path.join(DATA_DIR, "transactions.xls")


# ── Column name variants your bank might use ────────────────────────────────

DATE_COLS       = ["date", "txn date", "transaction date", "trans date", "posting date"]
NARRATION_COLS  = ["narration", "description", "particulars", "remarks", "details",
                   "transaction details", "transaction remarks"]
WITHDRAWAL_COLS = ["withdrawal amt.", "withdrawal amt", "withdrawal", "debit",
                   "debit amt.", "debit amt", "dr amount", "dr amt", "dr"]
DEPOSIT_COLS    = ["deposit amt.", "deposit amt", "deposit", "credit",
                   "credit amt.", "credit amt", "cr amount", "cr amt", "cr"]


def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Return the first matching column name (case-insensitive)."""
    lower_map = {c.lower().strip(): c for c in df.columns}
    for name in candidates:
        if name.lower() in lower_map:
            return lower_map[name.lower()]
    return None


def _clean_amount(series: pd.Series) -> pd.Series:
    """Strip currency symbols / commas and convert to float."""
    return (
        series.astype(str)
        .str.replace(r"[^\d.\-]", "", regex=True)
        .replace("", "0")
        .pipe(pd.to_numeric, errors="coerce")
        .fillna(0)
    )


def find_input_file(filename: str | None) -> str:
    """Resolve the bank statement file path."""
    if filename:
        if os.path.isabs(filename) and os.path.isfile(filename):
            return filename
        candidate = os.path.join(DATA_DIR, filename)
        if os.path.isfile(candidate):
            return candidate
        raise FileNotFoundError(f"File not found: {filename}\n  Also tried: {candidate}")

    # Auto-discover
    for ext in (".xlsx", ".xls", ".csv"):
        for stem in ("statement", "bank_statement", "transactions"):
            path = os.path.join(DATA_DIR, stem + ext)
            if os.path.isfile(path):
                print(f"  Auto-detected: {path}")
                return path

    raise FileNotFoundError(
        f"No bank statement found in '{DATA_DIR}'.\n"
        "  Place your file there (e.g. statement.xlsx) or use --file."
    )


def read_file(filepath: str) -> pd.DataFrame:
    """Read Excel or CSV into a DataFrame."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".xlsx", ".xls"):
        # Try to find the header row (some bank exports have extra rows on top)
        for skip in range(0, 10):
            df = pd.read_excel(filepath, skiprows=skip, dtype=str)
            df.columns = [str(c).strip() for c in df.columns]
            if _find_col(df, DATE_COLS) and (
                _find_col(df, WITHDRAWAL_COLS) or _find_col(df, DEPOSIT_COLS)
            ):
                print(f"  Header found at row {skip + 1}.")
                return df
        raise ValueError("Could not find the expected columns in the Excel file.")
    else:
        for skip in range(0, 10):
            df = pd.read_csv(filepath, skiprows=skip, dtype=str)
            df.columns = [str(c).strip() for c in df.columns]
            if _find_col(df, DATE_COLS) and (
                _find_col(df, WITHDRAWAL_COLS) or _find_col(df, DEPOSIT_COLS)
            ):
                print(f"  Header found at row {skip + 1}.")
                return df
        raise ValueError("Could not find the expected columns in the CSV file.")


def convert(filepath: str) -> pd.DataFrame:
    """Convert bank statement DataFrame to the app's required format."""
    print(f"\n  Reading: {filepath}")
    raw = read_file(filepath)
    print(f"  Columns detected: {list(raw.columns)}")

    # ── Locate required columns ──────────────────────────────────────────
    date_col  = _find_col(raw, DATE_COLS)
    narr_col  = _find_col(raw, NARRATION_COLS)
    with_col  = _find_col(raw, WITHDRAWAL_COLS)
    dep_col   = _find_col(raw, DEPOSIT_COLS)

    if not date_col:
        raise ValueError(f"Date column not found. Available: {list(raw.columns)}")
    if not narr_col:
        print("  ⚠  No description column found – using 'Transaction' as default.")
    if not with_col and not dep_col:
        raise ValueError(f"No Withdrawal or Deposit column found. Available: {list(raw.columns)}")

    print(f"\n  Mapped columns:")
    print(f"    date        ← '{date_col}'")
    print(f"    description ← '{narr_col}'" if narr_col else "    description ← (none, defaulting to 'Transaction')")
    if with_col: print(f"    withdrawal  ← '{with_col}'")
    if dep_col:  print(f"    deposit     ← '{dep_col}'")

    # ── Build working DataFrame ──────────────────────────────────────────
    df = pd.DataFrame()
    df["_date"]        = raw[date_col]
    df["_description"] = raw[narr_col].astype(str).str.strip() if narr_col else "Transaction"
    df["_withdrawal"]  = _clean_amount(raw[with_col]) if with_col else 0.0
    df["_deposit"]     = _clean_amount(raw[dep_col])  if dep_col  else 0.0

    # Drop rows where both amounts are 0 or date is blank
    df = df[df["_date"].notna() & (df["_date"].astype(str).str.strip() != "")]
    df = df[(df["_withdrawal"] > 0) | (df["_deposit"] > 0)]
    df = df.reset_index(drop=True)

    # ── Parse dates ──────────────────────────────────────────────────────
    df["_date"] = pd.to_datetime(df["_date"], dayfirst=True, errors="coerce")
    invalid_dates = df["_date"].isna().sum()
    if invalid_dates:
        print(f"  ⚠  Dropping {invalid_dates} row(s) with unparseable dates.")
    df = df.dropna(subset=["_date"])

    # ── Explode into one row per transaction ─────────────────────────────
    debits = df[df["_withdrawal"] > 0].copy()
    debits["amount"] = debits["_withdrawal"]
    debits["type"]   = "debit"

    credits = df[df["_deposit"] > 0].copy()
    credits["amount"] = credits["_deposit"]
    credits["type"]   = "credit"

    combined = pd.concat([debits, credits], ignore_index=True)
    combined = combined.sort_values("_date").reset_index(drop=True)

    # ── Build final output ───────────────────────────────────────────────
    out = pd.DataFrame({
        "date":        combined["_date"].dt.strftime("%Y-%m-%d"),
        "amount":      combined["amount"].round(2),
        "category":    "Other",       # app will auto-categorise from description
        "description": combined["_description"],
        "type":        combined["type"],
    })

    return out


def main():
    parser = argparse.ArgumentParser(
        description="Convert a bank statement (Excel/CSV) to transactions.xls"
    )
    parser.add_argument(
        "--file", "-f",
        metavar="FILENAME",
        default=None,
        help="Bank statement filename inside data/ (Excel or CSV). "
             "Defaults to auto-detect statement.xlsx / statement.csv.",
    )
    args = parser.parse_args()

    try:
        filepath = find_input_file(args.file)
        out_df   = convert(filepath)
    except (FileNotFoundError, ValueError) as exc:
        print(f"\n❌  {exc}")
        sys.exit(1)

    os.makedirs(DATA_DIR, exist_ok=True)
    wb = xlwt.Workbook()
    ws = wb.add_sheet("transactions")
    for col_idx, col_name in enumerate(out_df.columns):
        ws.write(0, col_idx, col_name)
    for row_idx, row in enumerate(out_df.itertuples(index=False), start=1):
        for col_idx, value in enumerate(row):
            ws.write(row_idx, col_idx, value)
    wb.save(OUTPUT_XLS)

    print(f"\n  ✅  Converted {len(out_df):,} transactions.")
    print(f"      Debits  : {(out_df['type'] == 'debit').sum()}")
    print(f"      Credits : {(out_df['type'] == 'credit').sum()}")
    print(f"\n  Saved to: {OUTPUT_XLS}")
    print("\n  Now run:  python -X utf8 main.py")


if __name__ == "__main__":
    main()
