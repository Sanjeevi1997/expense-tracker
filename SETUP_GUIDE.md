# 🛠️ Setup Guide — Personal Expense Tracker

Step-by-step instructions for getting the app running from scratch.

---

## Step 1 — Verify Python version

```bash
python --version   # must be 3.8 or later
```

If Python is not installed, download it from <https://www.python.org/downloads/>.

---

## Step 2 — Navigate to the project folder

```bash
cd expense-tracker
```

---

## Step 3 — Create a virtual environment

A virtual environment keeps the project's dependencies isolated from your
system Python installation.

**Windows:**
```cmd
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal prompt.

---

## Step 4 — Install dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `pandas` — data manipulation
- `matplotlib` — charts
- `seaborn` — enhanced chart styling
- `reportlab` — PDF generation
- `Pillow` — image handling
- `python-dateutil` — flexible date parsing

---

## Step 5 — Prepare your CSV data

1. Export transactions from your bank / finance app as a CSV.
2. Ensure it has the required columns: `date, amount, category, description, type`.
3. Copy the CSV to the `data/` folder.
4. Rename it to `transactions.csv` (or use `--file yourfile.csv` when running).

A sample file `data/transactions.csv` is provided for testing.

---

## Step 6 — Run the application

```bash
python main.py
```

Or with options:
```bash
python main.py --file my_export.csv --currency $
```

---

## Step 7 — View the PDF report

The report is saved in the `output/` folder:
```
output/expense_report_2024-03-20.pdf
```

Open it with any PDF viewer (Adobe Acrobat, Preview, Chrome, etc.).

---

## Customisation Options

### Change currency symbol

Edit `config.py`:
```python
CURRENCY_SYMBOL = "$"   # or "€", "£", "¥", etc.
```

### Change date format

Edit `config.py`:
```python
DATE_FORMAT = "%d/%m/%Y"   # for DD/MM/YYYY
```

### Add or modify categories

Edit `CATEGORY_KEYWORDS` in `config.py`.  Each key is a category name; the
value is a list of substrings matched against the description and category
columns (case-insensitive).

```python
CATEGORY_KEYWORDS = {
    "Food": ["food", "restaurant", "zomato", "swiggy", "cafe"],
    "My New Category": ["keyword1", "keyword2"],
    # ...
}
```

### Change recommendation thresholds

```python
HIGH_SPEND_THRESHOLD_PCT  = 30   # % share to trigger High priority
MEDIUM_SPEND_THRESHOLD_PCT = 15  # % share to trigger Medium priority
HIGH_REDUCTION_PCT         = 15  # Suggested % reduction for High
```

### Change the output folder

```python
OUTPUT_DIR = "/path/to/your/preferred/folder"
```

---

## File Organisation Tips

```
expense-tracker/
├── data/
│   ├── transactions.csv        ← current month
│   ├── 2023_transactions.csv   ← archive by year
│   └── business_expenses.csv  ← separate files for different accounts
└── output/
    ├── expense_report_2024-01-31.pdf
    └── expense_report_2024-02-29.pdf
```

Run for a specific file:
```bash
python main.py --file 2023_transactions.csv
```

---

## Deactivate the virtual environment (when done)

```bash
deactivate
```
