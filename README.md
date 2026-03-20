# Personal Expense Tracker

A Python tool that reads your transaction data, analyses your spending, and generates a professional PDF report with charts and cost-reduction recommendations.

Everything runs **100 % offline** — no database, no APIs, no internet required.

---

## Data Format

Your input file must have these five columns:

| Column        | Description                             | Example                |
|---------------|-----------------------------------------|------------------------|
| `date`        | Transaction date (`YYYY-MM-DD`)         | `2024-03-15`           |
| `amount`      | Positive number                         | `1500.00`              |
| `category`    | Broad category hint                     | `Food`                 |
| `description` | Short description of the transaction    | `Groceries from store` |
| `type`        | `debit` (expense) or `credit` (income)  | `debit`                |

Example:

```csv
date,amount,category,description,type
2024-01-15,12000,Rent,Monthly rent payment,debit
2024-01-20,25000,Salary,Monthly salary,credit
2024-01-22,1800,Food,Groceries from BigBasket,debit
```

Place your file inside the `data/` folder and run:

```bash
python main.py
```

The PDF report is saved to `output/expense_report_YYYY-MM-DD.pdf`.

---

## PDF Report

**Page 1 — Header, Financial Snapshot & Charts**
![Page 1](docs/screenshot_page_1.png)

**Page 2 — Category Breakdown & Key Insights**
![Page 2](docs/screenshot_page_2.png)

**Page 3 — Cost-Reduction Recommendations**
![Page 3](docs/screenshot_page_3.png)
