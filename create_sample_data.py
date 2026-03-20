"""
create_sample_data.py - Generate a realistic sample transactions.xls for demo.

Run:
  python create_sample_data.py
"""

import os
import random
from datetime import date, timedelta

import xlwt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

random.seed(2025)

# (category, descriptions, (min_amount, max_amount), monthly_count)
DEBIT_TEMPLATES = [
    ("Rent", [
        "Monthly Rent Payment", "House Rent", "Apartment Rent",
    ], (18_000, 18_000), 1),

    ("Food", [
        "Zomato Order", "Swiggy Delivery", "BigBasket Grocery",
        "Restaurant Dining", "Cafe Coffee Day", "Blinkit Grocery",
        "Zepto Order", "Domino's Pizza", "McDonald's", "KFC",
    ], (120, 1_600), 16),

    ("Transportation", [
        "Uber Cab", "Ola Ride", "Metro Card Recharge",
        "Petrol Filling", "Rapido Bike", "Auto Fare",
        "BEST Bus Pass", "Toll Charge", "Parking Fee",
    ], (55, 650), 11),

    ("Entertainment", [
        "Netflix Subscription", "Spotify Premium", "BookMyShow",
        "Amazon Prime Renewal", "Hotstar Subscription",
        "PVR Cinemas", "YouTube Premium", "Gaming Credits",
    ], (199, 1_400), 4),

    ("Utilities", [
        "Electricity Bill", "Broadband Bill", "Mobile Recharge",
        "Water Bill", "Society Maintenance", "DTH Recharge",
    ], (450, 2_400), 4),

    ("Healthcare", [
        "Apollo Pharmacy", "Doctor Consultation", "Metropolis Lab Test",
        "Medical Store", "Lenskart Glasses", "Dental Clinic",
    ], (180, 3_200), 2),

    ("Shopping", [
        "Amazon Purchase", "Flipkart Order", "Myntra Fashion",
        "H&M Clothing", "Decathlon Sports", "Croma Electronics",
        "Lifestyle Store", "Nykaa Beauty",
    ], (700, 7_500), 3),

    ("Education", [
        "Udemy Course", "Books Purchase", "Coursera Subscription",
        "Workshop Registration Fee", "SkillShare",
    ], (350, 2_800), 1),

    ("Savings", [
        "Monthly SIP Investment", "PPF Contribution",
        "FD Deposit HDFC", "NPS Contribution",
    ], (5_000, 12_000), 1),
]


def _month_dates(year: int, month: int) -> list[date]:
    start = date(year, month, 1)
    end   = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


transactions: list[dict] = []

# 12 months: Apr 2025 → Mar 2026
MONTHS = [(2025 + (3 + i) // 12, (3 + i) % 12 + 1) for i in range(12)]

for m_idx, (year, month) in enumerate(MONTHS):
    dates = _month_dates(year, month)

    # ── Salary on 1st ───────────────────────────────────────────────────────
    transactions.append({
        "date":        date(year, month, 1).strftime("%Y-%m-%d"),
        "amount":      1_15_000,
        "category":    "Salary",
        "description": "Salary Credit",
        "type":        "credit",
    })

    # ── Freelance income (4 months out of 12) ───────────────────────────────
    if m_idx in (1, 4, 7, 10):
        transactions.append({
            "date":        random.choice(dates[10:20]).strftime("%Y-%m-%d"),
            "amount":      round(random.uniform(12_000, 28_000), 2),
            "category":    "Salary",
            "description": "Freelance Project Payment",
            "type":        "credit",
        })

    # ── Cashback / refund (3 months) ────────────────────────────────────────
    if m_idx in (2, 6, 9):
        transactions.append({
            "date":        random.choice(dates[5:25]).strftime("%Y-%m-%d"),
            "amount":      round(random.uniform(200, 1_500), 2),
            "category":    "Refund",
            "description": "Cashback Credit",
            "type":        "credit",
        })

    # ── Regular debits ──────────────────────────────────────────────────────
    for cat, descs, (lo, hi), base_count in DEBIT_TEMPLATES:
        count = random.randint(max(1, base_count - 2), base_count + 2)
        for _ in range(count):
            transactions.append({
                "date":        random.choice(dates).strftime("%Y-%m-%d"),
                "amount":      round(random.uniform(lo, hi), 2),
                "category":    cat,
                "description": random.choice(descs),
                "type":        "debit",
            })

transactions.sort(key=lambda x: x["date"])

# ── Write XLS ────────────────────────────────────────────────────────────────
os.makedirs(DATA_DIR, exist_ok=True)

wb = xlwt.Workbook()
ws = wb.add_sheet("transactions")
headers = ["date", "amount", "category", "description", "type"]

for col, h in enumerate(headers):
    ws.write(0, col, h)

for row_idx, txn in enumerate(transactions, 1):
    for col, h in enumerate(headers):
        ws.write(row_idx, col, txn[h])

output = os.path.join(DATA_DIR, "transactions.xls")
wb.save(output)

print(f"Created {len(transactions):,} transactions -> {output}")
debit_count  = sum(1 for t in transactions if t["type"] == "debit")
credit_count = sum(1 for t in transactions if t["type"] == "credit")
print(f"  Debits : {debit_count}")
print(f"  Credits: {credit_count}")
