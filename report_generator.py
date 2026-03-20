"""
report_generator.py - Premium dark-themed PDF expense report.
Every section is rendered as a matplotlib image for full visual control.
"""
from __future__ import annotations

import io
import os
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, Circle

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, PageBreak,
    PageTemplate, Spacer, Table, TableStyle,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

import config

# ── Fonts ─────────────────────────────────────────────────────────────────────
_FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
pdfmetrics.registerFont(TTFont("DVS",  os.path.join(_FONTS_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVSB", os.path.join(_FONTS_DIR, "DejaVuSans-Bold.ttf")))

# ── Design tokens  (light base theme) ────────────────────────────────────────
C_NAVY     = "#1B3A5C"   # dark navy  — banners, header bg, table headers
C_CARD     = "#FFFFFF"   # card background — white
C_BLUE     = "#2A5298"   # medium blue accent
C_SKY      = "#2980B9"   # sky blue
C_GOLD     = "#E8A020"   # gold accent
C_GREEN    = "#1E8449"   # positive / savings
C_RED      = "#C0392B"   # danger / high priority
C_AMBER    = "#D68910"   # warning / medium priority
C_WHITE    = "#FFFFFF"
C_OFFWHITE = "#F5F8FB"   # page / section background
C_MUTED    = "#64748B"   # muted text
C_BORDER   = "#C5D3E0"   # borders
C_LIGHT    = "#DCE9F5"   # alternating row tint
C_TEXT     = "#1E2A38"   # primary dark text

PAGE_W, PAGE_H = A4
MARGIN = 1.5 * cm

_PALETTE = [
    "#4FACDE", "#F5B731", "#2ECC71", "#E74C3C",
    "#9B59B6", "#F39C12", "#1ABC9C", "#E67E22",
    "#3498DB", "#E91E63",
]

FONT      = "DejaVu Sans"
C_SHADOW  = "#00000014"
BS_ROUND  = "round,pad=0.07"
BS_ROUND2 = "round,pad=0.08"


def _to_img(fig, width_pt: float, aspect: float) -> Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width_pt, height=width_pt * aspect)


# ── 1. Header ─────────────────────────────────────────────────────────────────
def _header_image(summary: dict) -> Image:
    today   = date.today().strftime("%d %B %Y")
    d_range = summary.get("date_range_days", 0)
    W, H    = 11.0, 2.4

    fig, ax = plt.subplots(figsize=(W, H), facecolor=C_NAVY)
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.set_facecolor(C_NAVY)

    # Background geometry – right side only
    ax.add_patch(Circle((9.8, 1.2), 2.1, color=C_BLUE,  alpha=0.45, zorder=1))
    ax.add_patch(Circle((8.4, 2.6), 1.4, color="#0A1628", alpha=0.80, zorder=1))
    ax.add_patch(Circle((10.8, 0.1), 1.0, color=C_SKY,  alpha=0.10, zorder=1))
    for k in range(6):
        ax.plot([5.8, W + 0.2], [0.35 + k * 0.35, 0.35 + k * 0.35],
                color=C_SKY, alpha=0.04 + k * 0.015, lw=0.7, zorder=2)

    # Hard clip: cover x=0..5.7 so geometry never bleeds into text zone
    ax.add_patch(Rectangle((0, 0), 5.75, H, color=C_NAVY, zorder=10))

    # Gold left accent bar
    ax.add_patch(Rectangle((0, 0), 0.20, H, color=C_GOLD, zorder=11))

    # Text
    ax.text(0.42, 1.55, "PERSONAL EXPENSE",
            fontsize=28, fontweight="bold", color=C_WHITE,
            va="center", ha="left", zorder=12, fontfamily=FONT)
    ax.text(0.42, 0.96, "REPORT",
            fontsize=28, fontweight="bold", color=C_GOLD,
            va="center", ha="left", zorder=12, fontfamily=FONT)
    ax.text(0.42, 0.36,
            f"Comprehensive Financial Analysis  ·  Generated {today}  ·  {d_range}-day period",
            fontsize=8.5, color=C_MUTED,
            va="center", ha="left", zorder=12, fontfamily=FONT)

    ax.axhline(y=0.07, xmin=0, xmax=1, color=C_GOLD, lw=3, zorder=13)

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    usable = PAGE_W - 2 * MARGIN
    return _to_img(fig, usable, H / W)


# ── 2. KPI Dashboard ──────────────────────────────────────────────────────────
def _kpi_image(summary: dict) -> Image:
    cur = config.CURRENCY_SYMBOL
    nc  = summary.get("net_balance", 0)

    cards = [
        ("TOTAL EXPENSES",  f"{cur}{summary['total_expenses']:,.0f}",     C_SKY),
        ("TOTAL INCOME",    f"{cur}{summary['total_income']:,.0f}",        C_GREEN),
        ("NET BALANCE",     f"{cur}{nc:,.0f}",
         C_GREEN if nc >= 0 else C_RED),
        ("EXPENSE RATIO",   f"{summary['expense_ratio']:.1f}%",            C_AMBER),
        ("DAILY AVG SPEND", f"{cur}{summary['daily_avg_spending']:,.0f}",  C_SKY),
        ("AVG TRANSACTION", f"{cur}{summary['avg_transaction']:,.0f}",     C_GOLD),
        ("TRANSACTIONS",    str(summary["total_transactions"]),             C_SKY),
        ("DATE RANGE",      f"{summary['date_range_days']} days",          C_MUTED),
    ]

    COLS, ROWS = 4, 2
    CW, CH = 2.9, 1.40
    PAD    = 0.14
    FW     = COLS * CW + (COLS + 1) * PAD
    FH     = ROWS * CH + (ROWS + 1) * PAD

    fig, ax = plt.subplots(figsize=(FW, FH), facecolor=C_OFFWHITE)
    ax.set_xlim(0, FW); ax.set_ylim(0, FH); ax.axis("off")

    for i, (label, value, accent) in enumerate(cards):
        col = i % COLS
        row = ROWS - 1 - (i // COLS)
        x   = PAD + col * (CW + PAD)
        y   = PAD + row * (CH + PAD)

        # Drop shadow
        ax.add_patch(FancyBboxPatch(
            (x + 0.05, y - 0.05), CW, CH,
            boxstyle=BS_ROUND2,
            facecolor=C_SHADOW, edgecolor="none", zorder=1))
        # Card — white background
        ax.add_patch(FancyBboxPatch(
            (x, y), CW, CH,
            boxstyle=BS_ROUND2,
            facecolor=C_CARD, edgecolor=C_BORDER,
            linewidth=1.0, zorder=2))
        # Top accent stripe (navy)
        ax.add_patch(FancyBboxPatch(
            (x, y + CH - 0.22), CW, 0.26,
            boxstyle="round,pad=0.04",
            facecolor=C_NAVY, edgecolor="none",
            alpha=1.0, zorder=3))
        # Colored bottom border line
        ax.add_patch(Rectangle((x + 0.08, y), CW - 0.16, 0.06,
                                color=accent, zorder=3))

        ax.text(x + 0.16, y + CH - 0.11, label,
                fontsize=6.5, fontweight="bold", color=C_WHITE,
                va="center", ha="left", zorder=4, fontfamily=FONT)

        if label == "NET BALANCE":
            val_color = C_GREEN if nc >= 0 else C_RED
        else:
            val_color = C_TEXT
        if len(value) <= 10:
            fs = 17
        elif len(value) <= 14:
            fs = 13
        else:
            fs = 11
        ax.text(x + CW / 2, y + CH / 2 - 0.06, value,
                fontsize=fs, fontweight="bold", color=val_color,
                va="center", ha="center", zorder=4, fontfamily=FONT)

    plt.tight_layout(pad=0.1)
    usable = PAGE_W - 2 * MARGIN
    return _to_img(fig, usable, FH / FW)


# ── 3. 3D Pie chart ───────────────────────────────────────────────────────────
def _pie_image(cat_df: pd.DataFrame, width_pt: float) -> Image:
    import matplotlib.colors as mcolors

    df      = cat_df.copy()
    mask    = df["percentage"] >= config.PIE_MIN_PCT
    main    = df[mask].copy()
    other_s = df[~mask]["total_amount"].sum()
    if other_s > 0:
        pct = other_s / df["total_amount"].sum() * 100
        main = pd.concat([main, pd.DataFrame([{
            "category": "Other", "total_amount": other_s, "percentage": pct,
        }])], ignore_index=True)

    amounts = main["total_amount"].values
    clrs    = _PALETTE[:len(amounts)]
    total   = float(amounts.sum())
    SCALE_Y = 0.55; DEPTH = 0.17; N = 300

    fig, ax = plt.subplots(figsize=(5.8, 5.2), facecolor=C_OFFWHITE)
    ax.set_facecolor(C_OFFWHITE); ax.set_aspect("auto"); ax.axis("off")

    start_deg = 90.0
    slices = []
    for amt in amounts:
        sweep = amt / total * 360
        slices.append((np.radians(start_deg), np.radians(start_deg - sweep)))
        start_deg -= sweep

    def _darker(hex_c, f=0.42):
        r, g, b = mcolors.to_rgb(hex_c)
        return (r * f, g * f, b * f)

    order = sorted(range(len(slices)),
                   key=lambda i: -np.sin((slices[i][0] + slices[i][1]) / 2))
    for i in order:
        t1, t2 = slices[i]
        theta  = np.linspace(t1, t2, N)
        vis    = theta[np.sin(theta) < 0.05]
        if len(vis) < 2:
            continue
        xw, yw = np.cos(vis), np.sin(vis) * SCALE_Y
        ax.fill(np.concatenate([xw, xw[::-1]]),
                np.concatenate([yw, yw[::-1] - DEPTH]),
                color=_darker(clrs[i]), zorder=1, linewidth=0)

    ax.add_patch(Ellipse((0, -DEPTH - 0.03), 2.15, 2.15 * SCALE_Y,
                         color="#C8D8E8", zorder=0, alpha=0.9))

    for i, (t1, t2) in enumerate(slices):
        theta = np.linspace(t1, t2, N)
        ax.fill(np.concatenate([[0], np.cos(theta), [0]]),
                np.concatenate([[0], np.sin(theta) * SCALE_Y, [0]]),
                color=clrs[i], edgecolor=C_NAVY, linewidth=1.8, zorder=3)

    bbox_p = {"boxstyle": "round,pad=0.30", "fc": C_WHITE, "ec": C_BORDER,
              "alpha": 0.96, "lw": 0.6}
    for i, (t1, t2) in enumerate(slices):
        mid = (t1 + t2) / 2
        mx, my = np.cos(mid), np.sin(mid) * SCALE_Y
        lx, ly = 1.32 * np.cos(mid), 1.32 * np.sin(mid) * SCALE_Y
        row = main.iloc[i]
        ax.annotate(
            f"{row['category']}\n{row['percentage']:.1f}%",
            xy=(0.76 * mx, 0.76 * my), xytext=(lx, ly),
            ha="left" if mx >= 0 else "right", va="center",
            fontsize=6.5, color=C_TEXT, bbox=bbox_p,
            arrowprops={"arrowstyle": "-", "color": C_MUTED, "lw": 0.7}, zorder=5)

    ax.set_xlim(-1.9, 1.9); ax.set_ylim(-0.95, 1.35)
    ax.set_title("Spending by Category", fontsize=10, fontweight="bold",
                 color=C_TEXT, pad=6, fontfamily=FONT)
    return _to_img(fig, width_pt, 0.90)


# ── 4. Bar chart ──────────────────────────────────────────────────────────────
def _bar_image(monthly_df: pd.DataFrame, width_pt: float) -> Image:
    if monthly_df.empty:
        fig, ax = plt.subplots(figsize=(5.5, 4.7), facecolor=C_OFFWHITE)
        ax.text(0.5, 0.5, "No monthly data",
                ha="center", va="center", transform=ax.transAxes, color=C_MUTED)
        return _to_img(fig, width_pt, 0.72)

    labels  = monthly_df["month_label"].tolist()
    amounts = monthly_df["total_amount"].tolist()
    n       = len(amounts)
    max_a   = max(amounts) if amounts else 1
    bar_clrs = [plt.cm.Blues(0.38 + 0.57 * i / max(n - 1, 1)) for i in range(n)]

    fig, ax = plt.subplots(figsize=(max(5.5, n * 0.78), 4.7), facecolor=C_OFFWHITE)
    ax.set_facecolor(C_OFFWHITE)

    bars = ax.bar(range(n), amounts, color=bar_clrs,
                  edgecolor="none", width=0.65, zorder=3)

    for bar, val in zip(bars, amounts):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + max_a * 0.015,
                f"{config.CURRENCY_SYMBOL}{val / 1000:.0f}K",
                ha="center", va="bottom", fontsize=6.8,
                fontweight="bold", color=C_TEXT)

    ax.set_xticks(range(n))
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=7, color=C_MUTED)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{config.CURRENCY_SYMBOL}{v / 1000:.0f}K"))
    ax.tick_params(axis="y", colors=C_MUTED, labelsize=7)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis="y", alpha=0.25, linestyle="--", color=C_BORDER, zorder=0)
    ax.set_title("Monthly Spending Trend", fontsize=10, fontweight="bold",
                 color=C_TEXT, pad=8, fontfamily=FONT)
    plt.tight_layout()
    return _to_img(fig, width_pt, 0.72)


def _col_tx(cx: float, cw: float, align: str) -> float:
    """Return the text x-anchor for a column given its alignment."""
    if align == "center":
        return cx + cw / 2
    if align == "right":
        return cx + cw - 0.10
    return cx + 0.15


def _pct_color(pct: float) -> str:
    if pct < 15:
        return C_GREEN
    if pct < 30:
        return C_AMBER
    return C_RED


# ── 5. Category table ─────────────────────────────────────────────────────────
_CAT_COLS = [
    ("#",             0.00, 0.55, "center"),
    ("Category",      0.55, 2.30, "left"),
    ("Total Amount",  2.85, 2.20, "right"),
    ("Transactions",  5.05, 1.55, "center"),
    ("Avg / Txn",     6.60, 1.80, "right"),
    ("% Share",       8.40, 1.60, "right"),
]


def _cell_color(j: int, pct_color: str) -> str:
    if j == 1:
        return C_NAVY
    if j == 5:
        return pct_color
    return "#374151"


def _draw_cat_row(ax, idx: int, row, y: float, row_h: float,
                  max_amt: float, cur: str) -> None:
    bg = C_OFFWHITE if idx % 2 == 0 else C_LIGHT
    ax.add_patch(Rectangle((0, y), 10.0, row_h, color=bg, zorder=1))
    bar_w = (row["total_amount"] / max_amt) * 2.0
    ax.add_patch(Rectangle((2.85, y + row_h * 0.18), bar_w, row_h * 0.64,
                            color=C_SKY, alpha=0.18, zorder=2))
    pct       = row["percentage"]
    pct_color = _pct_color(pct)
    values = [
        str(idx + 1), row["category"],
        f"{cur}{row['total_amount']:,.0f}",
        str(int(row["transaction_count"])),
        f"{cur}{row['avg_per_transaction']:,.0f}",
        f"{pct:.1f}%",
    ]
    for j, (val, (_, cx, cw, align)) in enumerate(zip(values, _CAT_COLS)):
        ax.text(_col_tx(cx, cw, align), y + row_h / 2, val,
                fontsize=8, color=_cell_color(j, pct_color),
                fontweight="bold" if j in (1, 5) else "normal",
                ha=align, va="center", zorder=3, fontfamily=FONT)
    ax.axhline(y, color=C_BORDER, lw=0.4, zorder=2)


def _category_image(cat_df: pd.DataFrame, width_pt: float) -> Image:
    cur   = config.CURRENCY_SYMBOL
    rows  = len(cat_df)
    W     = 10.0
    ROW_H = 0.46
    HDR_H = 0.58
    FH    = HDR_H + rows * ROW_H + 0.10

    fig, ax = plt.subplots(figsize=(W, FH), facecolor=C_OFFWHITE)
    ax.set_xlim(0, W); ax.set_ylim(0, FH); ax.axis("off")

    # Header
    ax.add_patch(Rectangle((0, FH - HDR_H), W, HDR_H, color=C_NAVY, zorder=2))
    for label, cx, cw, align in _CAT_COLS:
        tx = _col_tx(cx, cw, align)
        ax.text(tx, FH - HDR_H / 2, label,
                fontsize=8.5, fontweight="bold", color=C_WHITE,
                ha=align, va="center", zorder=3, fontfamily=FONT)
    ax.add_patch(Rectangle((0, FH - HDR_H - 0.05), W, 0.05, color=C_GOLD, zorder=4))

    max_amt = cat_df["total_amount"].max()
    for idx, (_, row) in enumerate(cat_df.iterrows()):
        y = FH - HDR_H - (idx + 1) * ROW_H
        _draw_cat_row(ax, idx, row, y, ROW_H, max_amt, cur)

    ax.add_patch(Rectangle((0, 0), W, FH, fill=False,
                            edgecolor="#C0CADA", lw=1.0, zorder=5))
    plt.tight_layout(pad=0)
    return _to_img(fig, width_pt, FH / W)



# ── 6. Insights grid ──────────────────────────────────────────────────────────
def _insights_image(results: dict, width_pt: float) -> Image:
    cur = config.CURRENCY_SYMBOL
    s   = results["summary"]
    facts = [
        ("TOP CATEGORY",   results["top_category"],                    C_SKY),
        ("MAX EXPENSE",    f"{cur}{s['max_transaction']:,.0f}",        C_RED),
        ("BUSIEST DAY",    results["busiest_day"],                     C_GOLD),
        ("MIN EXPENSE",    f"{cur}{s['min_transaction']:,.0f}",        C_GREEN),
        ("SPENDING TREND", results["trend"].upper(),                   C_AMBER),
        ("SAVINGS RATE",   f"{max(0.0, 100 - s['expense_ratio']):.1f}%", C_GREEN),
    ]

    COLS, ROWS = 3, 2
    CW, CH = 3.3, 1.30
    PAD    = 0.14
    FW = COLS * CW + (COLS + 1) * PAD
    FH = ROWS * CH + (ROWS + 1) * PAD

    fig, ax = plt.subplots(figsize=(FW, FH), facecolor=C_OFFWHITE)
    ax.set_xlim(0, FW); ax.set_ylim(0, FH); ax.axis("off")

    for i, (label, value, accent) in enumerate(facts):
        col = i % COLS
        row = ROWS - 1 - (i // COLS)
        x   = PAD + col * (CW + PAD)
        y   = PAD + row * (CH + PAD)

        ax.add_patch(FancyBboxPatch(
            (x + 0.04, y - 0.04), CW, CH,
            boxstyle=BS_ROUND,
            facecolor=C_SHADOW, edgecolor="none", zorder=1))
        ax.add_patch(FancyBboxPatch(
            (x, y), CW, CH,
            boxstyle=BS_ROUND,
            facecolor=C_CARD, edgecolor=accent,
            linewidth=1.3, zorder=2))

        # Left accent bar
        ax.add_patch(Rectangle((x, y), 0.11, CH, color=accent, zorder=3))

        ax.text(x + 0.24, y + CH * 0.72, label,
                fontsize=6.5, color=C_MUTED, fontweight="bold",
                va="center", ha="left", zorder=4, fontfamily=FONT)
        ax.text(x + 0.24, y + CH * 0.30, value,
                fontsize=12, color=C_TEXT, fontweight="bold",
                va="center", ha="left", zorder=4, fontfamily=FONT)

    plt.tight_layout(pad=0.1)
    return _to_img(fig, width_pt, FH / FW)


# ── 7. Recommendation cards ───────────────────────────────────────────────────
def _rec_image(recs: list, total_savings: float, width_pt: float) -> Image:
    cur  = config.CURRENCY_SYMBOL
    PMAP = {"High": C_RED, "Medium": C_AMBER, "Low": C_GREEN}

    CW  = 10.0
    RH  = 1.20
    PAD = 0.13
    FH  = len(recs) * (RH + PAD) + PAD + 0.58

    fig, ax = plt.subplots(figsize=(CW, FH), facecolor=C_OFFWHITE)
    ax.set_xlim(0, CW); ax.set_ylim(0, FH); ax.axis("off")

    for i, rec in enumerate(recs):
        y      = FH - 0.10 - (i + 1) * (RH + PAD)
        accent = PMAP.get(rec["priority"], C_SKY)

        # Shadow + card
        ax.add_patch(FancyBboxPatch(
            (0.05, y - 0.05), CW - 0.10, RH,
            boxstyle=BS_ROUND,
            facecolor=C_SHADOW, edgecolor="none", zorder=1))
        ax.add_patch(FancyBboxPatch(
            (0, y), CW - 0.10, RH,
            boxstyle=BS_ROUND,
            facecolor=C_CARD, edgecolor="none", zorder=2))

        # Left priority bar
        ax.add_patch(Rectangle((0, y), 0.24, RH, color=accent, zorder=3))

        # Priority badge
        ax.add_patch(FancyBboxPatch(
            (0.36, y + RH - 0.33), 1.05, 0.26,
            boxstyle="round,pad=0.04",
            facecolor=accent, edgecolor="none", alpha=0.92, zorder=4))
        ax.text(0.885, y + RH - 0.20,
                rec["priority"].upper(),
                fontsize=6.5, fontweight="bold", color=C_WHITE,
                ha="center", va="center", zorder=5, fontfamily=FONT)

        # Category name + savings
        ax.text(1.55, y + RH - 0.20,
                f"{i + 1}.  {rec['category']}",
                fontsize=10, fontweight="bold", color=C_TEXT,
                va="center", ha="left", zorder=5, fontfamily=FONT)
        ax.text(CW - 0.24, y + RH - 0.20,
                f"Save  {cur}{rec['potential_savings']:,.0f}",
                fontsize=9.5, fontweight="bold", color=C_GREEN,
                va="center", ha="right", zorder=5, fontfamily=FONT)

        # Divider
        ax.axhline(y + RH - 0.40, xmin=0.035, xmax=0.97,
                   color=C_BORDER, lw=0.5, zorder=4)

        # Suggestion text (truncate to fit)
        suggestion = rec["suggestion"]
        if len(suggestion) > 115:
            suggestion = suggestion[:112] + "..."
        ax.text(0.36, y + RH * 0.33, suggestion,
                fontsize=7.5, color=C_MUTED,
                va="center", ha="left", zorder=5, fontfamily=FONT)

    # Total savings footer
    fy = 0.02
    ax.add_patch(FancyBboxPatch(
        (0, fy), CW - 0.10, 0.50,
        boxstyle="round,pad=0.06",
        facecolor=C_LIGHT, edgecolor=C_GREEN, linewidth=1.2, zorder=2))
    ax.add_patch(Rectangle((0, fy), 0.24, 0.50, color=C_GREEN, zorder=3))
    ax.text(0.36, fy + 0.25,
            f"Total potential savings across all {len(recs)} recommendations:   "
            f"{cur}{total_savings:,.0f}",
            fontsize=9, fontweight="bold", color=C_GREEN,
            va="center", ha="left", zorder=4, fontfamily=FONT)

    plt.tight_layout(pad=0)
    return _to_img(fig, width_pt, FH / CW)


# ── Section title banner ──────────────────────────────────────────────────────
def _section_title(text: str) -> Image:
    W, H = 10.0, 0.55
    fig, ax = plt.subplots(figsize=(W, H), facecolor=C_OFFWHITE)
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), W, H, color=C_OFFWHITE))
    ax.add_patch(Rectangle((0, H * 0.12), 0.10, H * 0.76, color=C_GOLD, zorder=2))
    ax.text(0.24, H / 2, text,
            fontsize=11.5, fontweight="bold", color=C_NAVY,
            va="center", ha="left", zorder=3, fontfamily=FONT)
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    usable = PAGE_W - 2 * MARGIN
    return _to_img(fig, usable, H / W)


# ── Document assembly ─────────────────────────────────────────────────────────
def generate_report(results: dict, output_path: str | None = None) -> str:
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    if output_path is None:
        output_path = os.path.join(
            config.OUTPUT_DIR,
            f"expense_report_{date.today().isoformat()}.pdf",
        )

    summary  = results["summary"]
    cat_df   = results["category_df"]
    m_df     = results["monthly_df"]
    recs     = results["recommendations"]
    usable_w = PAGE_W - 2 * MARGIN

    def _draw_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("DVS", 7)
        canvas.setFillColorRGB(0.58, 0.64, 0.72)
        canvas.drawCentredString(
            PAGE_W / 2, 0.60 * cm,
            f"Personal Expense Report  ·  Page {doc.page}  ·  "
            f"Generated {date.today().strftime('%d %B %Y')}",
        )
        canvas.setStrokeColorRGB(0.80, 0.85, 0.90)
        canvas.setLineWidth(0.4)
        canvas.line(MARGIN, 0.88 * cm, PAGE_W - MARGIN, 0.88 * cm)
        canvas.restoreState()

    doc = BaseDocTemplate(
        output_path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=1.1 * cm,
    )
    frame    = Frame(MARGIN, 1.1 * cm, usable_w, PAGE_H - MARGIN - 1.1 * cm)
    template = PageTemplate(id="main", frames=[frame], onPage=_draw_footer)
    doc.addPageTemplates([template])

    story = []

    # ── Page 1: Header + KPI + Charts ────────────────────────────────────
    story.append(_header_image(summary))
    story.append(Spacer(1, 0.28 * cm))
    story.append(_section_title("1.  Financial Snapshot"))
    story.append(Spacer(1, 0.12 * cm))
    story.append(_kpi_image(summary))
    story.append(Spacer(1, 0.30 * cm))
    story.append(_section_title("2.  Visual Analysis"))
    story.append(Spacer(1, 0.12 * cm))

    chart_w = (usable_w - 0.4 * cm) / 2
    if not cat_df.empty and not m_df.empty:
        charts = Table(
            [[_pie_image(cat_df, chart_w), _bar_image(m_df, chart_w)]],
            colWidths=[chart_w + 0.2 * cm, chart_w + 0.2 * cm],
        )
        charts.setStyle(TableStyle([
            ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING",  (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(charts)
    elif not cat_df.empty:
        story.append(_pie_image(cat_df, usable_w * 0.65))
    elif not m_df.empty:
        story.append(_bar_image(m_df, usable_w))

    # ── Page 2: Category table + Insights ────────────────────────────────
    story.append(PageBreak())
    story.append(_section_title("3.  Detailed Category Breakdown"))
    story.append(Spacer(1, 0.14 * cm))
    if not cat_df.empty:
        story.append(_category_image(cat_df, usable_w))
    story.append(Spacer(1, 0.36 * cm))
    story.append(_section_title("4.  Key Insights"))
    story.append(Spacer(1, 0.14 * cm))
    story.append(_insights_image(results, usable_w))

    # ── Page 3: Recommendations ───────────────────────────────────────────
    story.append(PageBreak())
    story.append(_section_title("5.  Cost-Reduction Recommendations"))
    story.append(Spacer(1, 0.14 * cm))
    if recs:
        story.append(_rec_image(recs, results["total_potential_savings"], usable_w))

    doc.build(story)
    return os.path.abspath(output_path)
