"""
config.py - Configuration settings for the Expense Tracker application.
All constants, file paths, and customizable settings are defined here.
"""

import os

# ─── Directory Paths ────────────────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
DATA_DIR    = os.path.join(BASE_DIR, "data")
OUTPUT_DIR  = os.path.join(BASE_DIR, "output")

# Default XLS filename to look for automatically
DEFAULT_XLS_FILENAME = "transactions.xls"

# ─── Display / Locale ────────────────────────────────────────────────────────
CURRENCY_SYMBOL = "₹"   # Change to "$", "€", "£" etc. as needed
DATE_FORMAT     = "%Y-%m-%d"

# ─── Required CSV Columns ────────────────────────────────────────────────────
REQUIRED_COLUMNS = ["date", "amount", "category", "description", "type"]

# ─── Category Keywords ───────────────────────────────────────────────────────
# Each key is the canonical category name.
# The list contains substrings (case-insensitive) matched against description
# and the raw category field in the CSV.
CATEGORY_KEYWORDS = {
    "Rent": [
        "rent", "mortgage", "housing", "lease", "landlord", "flat",
        "apartment", "pg", "paying guest",
    ],
    "Food": [
        "food", "groceries", "grocery", "restaurant", "dining", "cafe",
        "coffee", "tea", "lunch", "dinner", "breakfast", "snack",
        "swiggy", "zomato", "bigbasket", "blinkit", "zepto", "dunzo",
    ],
    "Transportation": [
        "transport", "fuel", "petrol", "diesel", "taxi", "uber", "ola",
        "metro", "bus", "train", "flight", "cab", "auto", "rickshaw",
        "rapido", "parking", "toll",
    ],
    "Entertainment": [
        "movie", "entertainment", "games", "gaming", "music", "concert",
        "netflix", "spotify", "hotstar", "prime", "youtube", "disney",
        "subscription", "theatre", "cinema", "event", "ticket",
    ],
    "Utilities": [
        "electricity", "water", "gas", "internet", "wifi", "broadband",
        "phone", "mobile", "recharge", "bill", "dth", "cable",
        "maintenance", "society",
    ],
    "Healthcare": [
        "doctor", "medicine", "pharmacy", "medical", "health", "dental",
        "hospital", "clinic", "lab", "test", "prescription", "insurance",
        "chemist",
    ],
    "Shopping": [
        "shopping", "clothes", "clothing", "fashion", "shoes", "footwear",
        "online", "amazon", "flipkart", "myntra", "mall", "retail",
        "store", "market", "accessories", "jewellery",
    ],
    "Education": [
        "education", "course", "book", "books", "tuition", "school",
        "college", "university", "udemy", "coursera", "fees",
    ],
    "Savings": [
        "saving", "savings", "investment", "mutual fund", "sip", "fd",
        "fixed deposit", "ppf", "nps",
    ],
}

# ─── Analysis Thresholds ─────────────────────────────────────────────────────
# Category spending > this % of total triggers a "High" priority recommendation
HIGH_SPEND_THRESHOLD_PCT  = 30.0
# Category spending > this % triggers a "Medium" priority recommendation
MEDIUM_SPEND_THRESHOLD_PCT = 15.0
# Suggested reduction percentages
HIGH_REDUCTION_PCT    = 15
MEDIUM_REDUCTION_PCT  = 10
LOW_REDUCTION_PCT     = 5

# ─── Chart / Report Styling ──────────────────────────────────────────────────
# Minimum category share to include in the pie chart (smaller slices are grouped)
PIE_MIN_PCT = 2.0

# Colour palette used for charts and PDF accents
CHART_COLORS = [
    "#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F",
    "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#BAB0AC",
]

# PDF page styling
PDF_PRIMARY_COLOR   = (0.18, 0.32, 0.56)   # Dark blue  (R, G, B  0-1)
PDF_ACCENT_COLOR    = (0.95, 0.60, 0.10)   # Orange
PDF_SUCCESS_COLOR   = (0.20, 0.63, 0.17)   # Green
PDF_DANGER_COLOR    = (0.80, 0.15, 0.15)   # Red
PDF_LIGHT_BG        = (0.96, 0.96, 0.98)   # Near-white background row
PDF_FONT_FAMILY     = "Helvetica"           # Built-in ReportLab font

# ─── Salary / Income Keyword ─────────────────────────────────────────────────
INCOME_KEYWORDS = [
    "salary", "income", "credit", "freelance", "bonus",
    "dividend", "interest", "refund", "cashback",
]
