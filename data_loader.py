"""
data_loader.py - Load and validate transaction XLS files.

Responsibilities:
  - Auto-discover transactions.xls inside the data/ directory
  - Validate that all required columns are present
  - Parse date and amount columns to the correct Python types
  - Return a clean pandas DataFrame ready for processing
"""

import os
import pandas as pd

import config


def find_xls_file(filename: str | None = None) -> str:
    """
    Resolve the absolute path to an XLS file.

    If *filename* is given it is looked up:
      1. As an absolute path (returned as-is if it exists)
      2. Inside the data/ directory

    If *filename* is None the function looks for the default
    ``transactions.xls`` in the data/ directory.

    Args:
        filename: Optional filename or path.

    Returns:
        Absolute path to an existing XLS file.

    Raises:
        FileNotFoundError: When no suitable XLS file can be located.
    """
    if filename:
        # Treat absolute / relative paths
        if os.path.isabs(filename) and os.path.isfile(filename):
            return filename
        candidate = os.path.join(config.DATA_DIR, filename)
        if os.path.isfile(candidate):
            return candidate
        raise FileNotFoundError(
            f"❌  XLS file not found.\n"
            f"   Looked at: {filename}\n"
            f"   Also tried: {candidate}\n"
            f"   Please place your XLS inside the data/ folder."
        )

    # Auto-discover default filename
    default_path = os.path.join(config.DATA_DIR, config.DEFAULT_XLS_FILENAME)
    if os.path.isfile(default_path):
        return default_path

    # Last resort – list any XLS present in data/
    xls_files = [f for f in os.listdir(config.DATA_DIR) if f.endswith(".xls")]
    if xls_files:
        found = os.path.join(config.DATA_DIR, xls_files[0])
        print(f"⚠️   '{config.DEFAULT_XLS_FILENAME}' not found – using '{xls_files[0]}' instead.")
        return found

    raise FileNotFoundError(
        f"❌  No XLS file found in '{config.DATA_DIR}'.\n"
        f"   Please add '{config.DEFAULT_XLS_FILENAME}' (or any .xls file) to the data/ folder."
    )


def validate_columns(df: pd.DataFrame, filepath: str) -> None:
    """
    Ensure the DataFrame contains all columns required by *config.REQUIRED_COLUMNS*.

    Args:
        df:       DataFrame loaded from CSV.
        filepath: Path used for the error message.

    Raises:
        ValueError: If one or more required columns are missing.
    """
    # Normalise column names: lowercase and strip whitespace
    df.columns = [c.strip().lower() for c in df.columns]

    missing = [c for c in config.REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"❌  Missing required column(s) in '{filepath}': {missing}\n"
            f"   Expected columns: {config.REQUIRED_COLUMNS}\n"
            f"   Found columns   : {list(df.columns)}"
        )


def parse_date_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert the *date* column to ``pandas.Timestamp``.

    Tries the configured ``DATE_FORMAT`` first and falls back to
    ``pd.to_datetime`` with ``infer_datetime_format=True`` for flexibility.

    Args:
        df: DataFrame with a *date* column of type str/object.

    Returns:
        DataFrame with *date* column parsed to datetime64.
    """
    try:
        df["date"] = pd.to_datetime(df["date"], format=config.DATE_FORMAT)
    except Exception:
        # Fall back to automatic parsing (handles most common formats)
        df["date"] = pd.to_datetime(df["date"], infer_datetime_format=True)
    return df


def parse_amount_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert the *amount* column to float.

    Removes common currency symbols and comma separators before conversion
    so that values like ``"₹1,500.00"`` or ``"$200"`` are handled gracefully.

    Args:
        df: DataFrame with an *amount* column.

    Returns:
        DataFrame with *amount* column as float64.
    """
    df["amount"] = (
        df["amount"]
        .astype(str)
        .str.replace(r"[^\d.\-]", "", regex=True)   # keep digits, dot, minus
        .replace("", "0")
    )
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    return df


def load_transactions(filename: str | None = None) -> pd.DataFrame:
    """
    Public entry-point: load, validate, and type-cast a transactions XLS file.

    Steps:
      1. Resolve the file path
      2. Read XLS into a DataFrame
      3. Validate required columns
      4. Parse date and amount columns
      5. Normalise string columns

    Args:
        filename: Optional XLS filename or path. Pass ``None`` to auto-discover.

    Returns:
        A pandas DataFrame with correctly typed columns.

    Raises:
        FileNotFoundError: If the XLS cannot be found.
        ValueError:        If required columns are missing.
        RuntimeError:      If the XLS is empty or cannot be parsed.
    """
    filepath = find_xls_file(filename)
    print(f"   📂  Reading: {filepath}")

    try:
        df = pd.read_excel(filepath, engine="xlrd")
    except Exception as exc:
        raise RuntimeError(f"❌  Failed to read XLS '{filepath}': {exc}") from exc

    if df.empty:
        raise RuntimeError(f"❌  The XLS file '{filepath}' is empty.")

    # Normalise column names (in-place)
    df.columns = [c.strip().lower() for c in df.columns]
    validate_columns(df, filepath)

    # Type conversions
    df = parse_date_column(df)
    df = parse_amount_column(df)

    # Normalise text columns
    for col in ("category", "description", "type"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    print(f"   ✅  Loaded {len(df):,} rows from '{os.path.basename(filepath)}'.")
    return df
