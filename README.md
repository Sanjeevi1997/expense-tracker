# 💰 Personal Expense Tracker

A production-ready Python application that analyses personal expenses from CSV files,
generates beautiful PDF reports, and provides actionable cost-reduction recommendations.
Everything runs **100 % offline** — no database, no APIs, no internet required.

---

## Features

- **CSV ingestion** — loads any CSV with date / amount / category / description / type columns
- **Auto-categorisation** — keyword-based matching assigns canonical categories automatically
- **Spending analysis** — totals, averages, trends, day-of-week and month-over-month breakdown
- **PDF report** — professional multi-section report with pie chart, bar chart, and tables
- **Smart recommendations** — prioritised (High / Medium / Low) cost-reduction suggestions
- **Configurable** — currency, date format, categories, and thresholds all live in `config.py`

---

## Project Structure

```
expense-tracker/
├── main.py              # Entry point (run this)
├── config.py            # All settings and constants
├── data_loader.py       # CSV loading and validation
├── data_processor.py    # Cleaning, categorisation, enrichment
├── analyzer.py          # Analysis engine and recommendations
├── report_generator.py  # PDF report builder
├── requirements.txt     # Python dependencies
├── data/
│   └── transactions.csv # Place your CSV files here
└── output/              # Generated PDF reports saved here
```

---

## Installation

### 1. Prerequisites

- Python 3.8 or later
- pip

### 2. Clone / download the project

```bash
git clone <repo-url>
cd expense-tracker
```

### 3. Create a virtual environment (recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Usage

### Basic run (auto-discovers `data/transactions.csv`)

```bash
python main.py
```

### Specify a custom CSV file

```bash
python main.py --file my_bank_export.csv
```

### Override the currency symbol

```bash
python main.py --currency $
python main.py --currency €
```

### All options

```bash
python main.py --help
```

---

## CSV Format

Your CSV must contain these five columns (header names are case-insensitive):

| Column        | Type   | Description                                  | Example                |
|---------------|--------|----------------------------------------------|------------------------|
| `date`        | string | Transaction date in `YYYY-MM-DD` format      | `2024-03-15`           |
| `amount`      | number | Transaction amount (positive value)          | `1500.00`              |
| `category`    | string | Broad category hint (used for auto-matching) | `Food`                 |
| `description` | string | Detailed description of the transaction      | `Groceries from store` |
| `type`        | string | `debit` (expense) or `credit` (income)       | `debit`                |

Example CSV:

```csv
date,amount,category,description,type
2024-01-15,12000,Rent,Monthly rent payment,debit
2024-01-20,25000,Salary,Monthly salary,credit
2024-01-22,1800,Food,Groceries from BigBasket,debit
```

---

## Configuration (`config.py`)

| Setting                    | Default   | Description                              |
|----------------------------|-----------|------------------------------------------|
| `CURRENCY_SYMBOL`          | `₹`       | Symbol prepended to all amounts          |
| `DATE_FORMAT`              | `%Y-%m-%d`| Expected date format in the CSV          |
| `CATEGORY_KEYWORDS`        | dict      | Keyword → category mapping               |
| `HIGH_SPEND_THRESHOLD_PCT` | `30`      | % share that triggers a High priority    |
| `PIE_MIN_PCT`              | `2`       | Minimum % to show as a separate pie slice|

---

## Output

- **Console** — formatted summary, category breakdown, monthly trend, and recommendations
- **PDF** — saved to `output/expense_report_YYYY-MM-DD.pdf`

---

## Troubleshooting

| Problem                          | Solution                                                  |
|----------------------------------|-----------------------------------------------------------|
| `FileNotFoundError`              | Ensure your CSV is inside the `data/` folder             |
| `Missing required column`        | Check your CSV has all five required columns             |
| PDF not generated                | Run `pip install reportlab matplotlib` and try again     |
| Wrong currency symbol            | Edit `CURRENCY_SYMBOL` in `config.py` or use `--currency`|
| Dates not parsed                 | Update `DATE_FORMAT` in `config.py` to match your format |

---

## Privacy

All processing is done locally on your machine. No data is sent anywhere.
