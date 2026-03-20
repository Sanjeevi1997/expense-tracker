"""
report_generator.py - Modern redesigned PDF expense report.

Design highlights:
  - Dark-slate header with orange accent line
  - KPI metric cards (4 per row, coloured top stripes)
  - Side-by-side donut + gradient bar chart
  - Clean category table with subtle alternating rows
  - Key-insights grid
  - Priority-coloured recommendation cards with left border
"""

from __future__ import annotations

import io
import os
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, KeepTogether,
    PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle,
)
from reportlab.platypus.flowables import HRFlowable

import config

# ── Colour palette ────────────────────────────────────────────────────────────
PRIMARY   = HexColor("#1B3A6B")
DARK_BG   = HexColor("#0F172A")
ACCENT    = HexColor("#F97316")
SUCCESS   = HexColor("#059669")
DANGER    = HexColor("#DC2626")
TEAL      = HexColor("#0284C7")
PURPLE    = HexColor("#7C3AED")
AMBER     = HexColor("#D97706")
ROSE      = HexColor("#E11D48")
CARD_BG   = HexColor("#F8FAFC")
STRIPE_BG = HexColor("#EFF6FF")
WHITE     = colors.white
DARK_TEXT = HexColor("#1E293B")
MUTED     = HexColor("#64748B")
BORDER    = HexColor("#E2E8F0")
LGREY     = HexColor("#CBD5E1")

# KPI card top-stripe accent colours (8 cards, 4 per row)
_ACCENTS = [ACCENT, TEAL, SUCCESS, PRIMARY, PURPLE, AMBER, DANGER, ROSE]

# Chart colour palette
_PALETTE = [
    "#1B3A6B", "#F97316", "#059669", "#0284C7",
    "#7C3AED", "#D97706", "#DC2626", "#E11D48",
    "#0F766E", "#92400E",
]


# ── Style sheet ───────────────────────────────────────────────────────────────

def _build_styles() -> dict:
    ff = "Helvetica"
    B  = ff + "-Bold"

    def ps(name, **kw) -> ParagraphStyle:
        kw.setdefault("fontName", ff)
        return ParagraphStyle(name, **kw)

    return {
        # Header
        "h_title":     ps("HT",  fontSize=22, textColor=WHITE,
                          alignment=TA_CENTER, fontName=B, leading=28),
        "h_sub":       ps("HS",  fontSize=9.5, textColor=HexColor("#94A3B8"),
                          alignment=TA_CENTER, leading=14),
        "h_date":      ps("HD",  fontSize=8,   textColor=HexColor("#64748B"),
                          alignment=TA_CENTER, leading=12),
        # KPI cards
        "kpi_lbl":     ps("KL",  fontSize=7.5, textColor=MUTED,
                          leading=10, spaceAfter=0),
        "kpi_val":     ps("KV",  fontSize=16,  textColor=DARK_TEXT,
                          fontName=B, leading=20, spaceAfter=0),
        "kpi_val_sm":  ps("KVS", fontSize=13,  textColor=DARK_TEXT,
                          fontName=B, leading=16, spaceAfter=0),
        "kpi_pos":     ps("KP",  fontSize=16,  textColor=SUCCESS,
                          fontName=B, leading=20, spaceAfter=0),
        "kpi_neg":     ps("KN",  fontSize=16,  textColor=DANGER,
                          fontName=B, leading=20, spaceAfter=0),
        # Sections
        "section":     ps("SC",  fontSize=11,  textColor=PRIMARY,
                          fontName=B, spaceBefore=4, spaceAfter=2, leading=15),
        # Body
        "body":        ps("BD",  fontSize=9,   textColor=DARK_TEXT,
                          spaceAfter=4, leading=14),
        # Table
        "th":          ps("TH",  fontSize=8,   textColor=WHITE,
                          fontName=B, leading=12),
        "td":          ps("TD",  fontSize=8.5, textColor=DARK_TEXT, leading=12),
        "td_r":        ps("TDR", fontSize=8.5, textColor=DARK_TEXT,
                          alignment=TA_RIGHT, leading=12),
        "td_m":        ps("TDM", fontSize=7.5, textColor=MUTED, leading=11),
        "td_pct":      ps("TDP", fontSize=8.5, textColor=PRIMARY,
                          fontName=B, alignment=TA_RIGHT, leading=12),
        # Insights
        "ins_lbl":     ps("IL",  fontSize=7.5, textColor=MUTED, leading=10),
        "ins_val":     ps("IV",  fontSize=9.5, textColor=DARK_TEXT,
                          fontName=B, leading=13),
        # Recommendations
        "rec_cat":     ps("RC",  fontSize=10,  textColor=DARK_TEXT,
                          fontName=B, leading=14),
        "rec_badge":   ps("RB",  fontSize=7,   textColor=WHITE,
                          fontName=B, alignment=TA_CENTER, leading=10),
        "rec_saving":  ps("RS",  fontSize=9,   textColor=SUCCESS,
                          fontName=B, alignment=TA_RIGHT, leading=13),
        "rec_body":    ps("RBD", fontSize=8.5, textColor=DARK_TEXT, leading=13),
        # Footer
        "footer":      ps("FT",  fontSize=7.5, textColor=MUTED,
                          alignment=TA_CENTER),
    }


# ── Chart helpers ─────────────────────────────────────────────────────────────

def _donut_chart_image(cat_df: pd.DataFrame, width_pt: float) -> Image:
    """Modern donut chart — categories with percentage labels, no heavy legend."""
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
    total   = float(sum(amounts))

    legend_labels = [
        f"{r.category}  {r.percentage:.1f}%"
        for r in main.itertuples()
    ]

    fig, ax = plt.subplots(figsize=(5.2, 4.6), facecolor="white")
    wedges, _ = ax.pie(
        amounts,
        colors=clrs,
        startangle=90,
        wedgeprops=dict(width=0.50, edgecolor="white", linewidth=2.5),
        counterclock=False,
    )

    # Centre annotation
    ax.text(0,  0.14, "Total Spent", ha="center", va="center",
            fontsize=7.5, color="#64748B")
    ax.text(0, -0.14,
            f"{config.CURRENCY_SYMBOL}{total / 100_000:.1f}L",
            ha="center", va="center",
            fontsize=13, fontweight="bold", color="#1E293B")

    # Compact legend
    handles = [mpatches.Patch(facecolor=c, label=l)
               for c, l in zip(clrs, legend_labels)]
    ax.legend(handles=handles, loc="lower center",
              bbox_to_anchor=(0.5, -0.38),
              ncol=2, fontsize=7.2, frameon=False,
              handlelength=0.9, handletextpad=0.5, columnspacing=0.8)

    ax.set_title("Spending by Category", fontsize=11, fontweight="bold",
                 color="#1E293B", pad=8)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width_pt, height=width_pt * 0.88)


def _bar_chart_image(monthly_df: pd.DataFrame, width_pt: float) -> Image:
    """Clean gradient-blue bar chart of monthly spending."""
    if monthly_df.empty:
        fig, ax = plt.subplots(figsize=(5.5, 4), facecolor="white")
        ax.text(0.5, 0.5, "No monthly data", ha="center", va="center",
                transform=ax.transAxes, color="#64748B")
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        return Image(buf, width=width_pt, height=width_pt * 0.70)

    labels  = monthly_df["month_label"].tolist()
    amounts = monthly_df["total_amount"].tolist()
    n       = len(labels)
    max_a   = max(amounts)

    cmap       = plt.cm.Blues
    bar_colors = [cmap(0.35 + 0.55 * i / max(1, n - 1)) for i in range(n)]

    fig, ax = plt.subplots(figsize=(max(5.5, n * 0.80), 4.4), facecolor="white")
    ax.set_facecolor("#F8FAFC")

    bars = ax.bar(range(n), amounts, color=bar_colors,
                  edgecolor="none", width=0.62, zorder=3)

    for bar, val in zip(bars, amounts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max_a * 0.015,
            f"{config.CURRENCY_SYMBOL}{val / 1000:.0f}K",
            ha="center", va="bottom",
            fontsize=7, fontweight="bold", color="#1E293B",
        )

    ax.set_xticks(range(n))
    ax.set_xticklabels(labels, rotation=35, ha="right",
                       fontsize=7.5, color="#64748B")
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(
            lambda v, _: f"{config.CURRENCY_SYMBOL}{v / 1000:.0f}K"
        )
    )
    ax.tick_params(axis="y", colors="#64748B", labelsize=7.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#E2E8F0")
    ax.spines["bottom"].set_color("#E2E8F0")
    ax.grid(axis="y", alpha=0.5, linestyle="--", color="#E2E8F0", zorder=0)
    ax.set_title("Monthly Spending Trend", fontsize=11, fontweight="bold",
                 color="#1E293B", pad=10)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width_pt, height=width_pt * 0.72)


# ── Flowable builders ─────────────────────────────────────────────────────────

def _header_flowable(styles: dict, summary: dict) -> Table:
    """Dark-slate banner: title · subtitle · generated date."""
    today    = date.today().strftime("%d %B %Y")
    d_range  = summary.get("date_range_days", 0)
    data = [
        [Paragraph("Personal Expense Report", styles["h_title"])],
        [Paragraph("Comprehensive Financial Analysis &amp; Insights",
                   styles["h_sub"])],
        [Paragraph(f"Generated {today}  ·  Data span: {d_range} days",
                   styles["h_date"])],
    ]
    t = Table(data, colWidths=["100%"])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), DARK_BG),
        ("TOPPADDING",    (0, 0), (0, 0),   18),
        ("TOPPADDING",    (0, 1), (0, 1),   4),
        ("TOPPADDING",    (0, 2), (0, 2),   4),
        ("BOTTOMPADDING", (0, 2), (0, 2),   14),
        ("BOTTOMPADDING", (0, 0), (0, 1),   0),
        ("LEFTPADDING",   (0, 0), (-1, -1), 20),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 20),
        ("LINEBELOW",     (0, 2), (-1, 2),  3, ACCENT),
    ]))
    return t


def _kpi_row(metrics: list, accents: list, styles: dict, col_w: float) -> Table:
    """
    4 KPI metric cards in a single row.

    metrics – list of (label_str, value_str)  or  (label_str, value_str, style)
    accents – list of 4 HexColor values for the top stripe
    """
    stripe = [Paragraph("", styles["td_m"])] * 4
    labels = [Paragraph(m[0].upper(), styles["kpi_lbl"]) for m in metrics]
    values = []
    for m in metrics:
        v      = m[1]
        vstyle = (m[2] if len(m) > 2 and m[2] is not None
                  else styles["kpi_val"] if len(v) <= 12
                  else styles["kpi_val_sm"])
        values.append(Paragraph(v, vstyle))

    t = Table([stripe, labels, values],
              colWidths=[col_w] * 4,
              rowHeights=[5, None, None])
    t.setStyle(TableStyle([
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ("TOPPADDING",    (0, 1), (-1, 1),  8),
        ("TOPPADDING",    (0, 2), (-1, 2),  3),
        ("BOTTOMPADDING", (0, 2), (-1, 2),  10),
        ("BACKGROUND",    (0, 1), (-1, -1), WHITE),
        # Individual accent stripes
        ("BACKGROUND", (0, 0), (0, 0), accents[0]),
        ("BACKGROUND", (1, 0), (1, 0), accents[1]),
        ("BACKGROUND", (2, 0), (2, 0), accents[2]),
        ("BACKGROUND", (3, 0), (3, 0), accents[3]),
        # Inter-card dividers
        ("LINEAFTER",  (0, 0), (0, -1), 0.6, BORDER),
        ("LINEAFTER",  (1, 0), (1, -1), 0.6, BORDER),
        ("LINEAFTER",  (2, 0), (2, -1), 0.6, BORDER),
        ("BOX",        (0, 0), (-1, -1), 0.5, BORDER),
    ]))
    return t


def _category_table(cat_df: pd.DataFrame, styles: dict) -> Table:
    """Clean category breakdown table."""
    cur    = config.CURRENCY_SYMBOL
    header = ["#", "Category", "Total Amount", "Transactions",
              "Avg / Txn", "% Share"]
    data   = [[Paragraph(h, styles["th"]) for h in header]]

    for idx, row in cat_df.iterrows():
        data.append([
            Paragraph(str(idx + 1),                          styles["td_m"]),
            Paragraph(row["category"],                       styles["td"]),
            Paragraph(f"{cur}{row['total_amount']:,.2f}",    styles["td_r"]),
            Paragraph(str(int(row["transaction_count"])),    styles["td_r"]),
            Paragraph(f"{cur}{row['avg_per_transaction']:,.2f}", styles["td_r"]),
            Paragraph(f"{row['percentage']:.1f}%",           styles["td_pct"]),
        ])

    col_w = [0.9*cm, 4.0*cm, 3.8*cm, 3.0*cm, 3.2*cm, 2.5*cm]
    t = Table(data, colWidths=col_w, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0),  DARK_BG),
        ("TOPPADDING",     (0, 0), (-1, 0),  7),
        ("BOTTOMPADDING",  (0, 0), (-1, 0),  7),
        ("LEFTPADDING",    (0, 0), (-1, 0),  8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, CARD_BG]),
        ("TOPPADDING",     (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING",  (0, 1), (-1, -1), 6),
        ("LEFTPADDING",    (0, 1), (-1, -1), 8),
        ("RIGHTPADDING",   (0, 0), (-1, -1), 8),
        ("ALIGN",          (2, 1), (-1, -1), "RIGHT"),
        ("LINEBELOW",      (0, 0), (-1, -1), 0.3, BORDER),
        ("BOX",            (0, 0), (-1, -1), 0.5, LGREY),
    ]))
    return t


def _insights_table(results: dict, styles: dict, usable_w: float) -> Table:
    """2 × 3 grid of key quick-facts in a highlighted box."""
    cur   = config.CURRENCY_SYMBOL
    s     = results["summary"]
    facts = [
        ("Top Category",  results["top_category"]),
        ("Max Expense",   f"{cur}{s['max_transaction']:,.2f}"),
        ("Busiest Day",   results["busiest_day"]),
        ("Min Expense",   f"{cur}{s['min_transaction']:,.2f}"),
        ("Spending Trend", results["trend"].capitalize()),
        ("Savings Rate",  f"{max(0.0, 100 - s['expense_ratio']):.1f}%"),
    ]

    def _cell(label: str, value: str) -> Paragraph:
        return Paragraph(
            f"<font size='7.5' color='#64748B'>{label.upper()}</font>"
            f"<br/><font size='10' face='Helvetica-Bold'>{value}</font>",
            styles["body"],
        )

    # Build 3 rows × 2 cols
    half = usable_w / 2
    data = [
        [_cell(facts[0][0], facts[0][1]), _cell(facts[1][0], facts[1][1])],
        [_cell(facts[2][0], facts[2][1]), _cell(facts[3][0], facts[3][1])],
        [_cell(facts[4][0], facts[4][1]), _cell(facts[5][0], facts[5][1])],
    ]
    t = Table(data, colWidths=[half, half])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), STRIPE_BG),
        ("BOX",           (0, 0), (-1, -1), 0.5, BORDER),
        ("LINEBELOW",     (0, 0), (-1, -1), 0.3, BORDER),
        ("LINEAFTER",     (0, 0), (0, -1),  0.3, BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
    ]))
    return t


def _rec_card(rec: dict, idx: int, styles: dict, usable_w: float) -> KeepTogether:
    """
    Recommendation card with a priority-coloured left border.

    Layout:
      ┌──┬──────────────────────────────────────┐
      │  │ [BADGE]  Category name    Save ₹xxx  │
      │  ├──────────────────────────────────────┤
      │  │ Suggestion text …                    │
      └──┴──────────────────────────────────────┘
    """
    cur       = config.CURRENCY_SYMBOL
    pri_color = {"High": DANGER, "Medium": AMBER, "Low": SUCCESS}[rec["priority"]]
    content_w = usable_w - 0.35 * cm

    # Badge cell
    badge_t = Table(
        [[Paragraph(rec["priority"].upper(), styles["rec_badge"])]],
        colWidths=[1.5 * cm], rowHeights=[14],
    )
    badge_t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), pri_color),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING",   (0, 0), (-1, -1), 4),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
    ]))

    cat_w  = content_w - 1.7 * cm - 4.6 * cm
    hdr_t  = Table(
        [[badge_t,
          Paragraph(f"{idx}. {rec['category']}", styles["rec_cat"]),
          Paragraph(f"Save {cur}{rec['potential_savings']:,.0f}",
                    styles["rec_saving"])]],
        colWidths=[1.7 * cm, cat_w, 4.6 * cm],
    )
    hdr_t.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND",    (0, 0), (-1, -1), CARD_BG),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ("ALIGN",         (2, 0), (2, 0),   "RIGHT"),
    ]))

    body_t = Table(
        [[Paragraph(rec["suggestion"], styles["rec_body"])]],
        colWidths=[content_w],
    )
    body_t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), WHITE),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
    ]))

    # Wrap with coloured left bar
    card = Table(
        [[Paragraph("", styles["td_m"]), hdr_t],
         [Paragraph("", styles["td_m"]), body_t]],
        colWidths=[0.35 * cm, content_w],
    )
    card.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, -1), pri_color),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("BOX",           (0, 0), (-1, -1), 0.5, BORDER),
    ]))
    return KeepTogether([card, Spacer(1, 0.3 * cm)])


# ── Document assembly ─────────────────────────────────────────────────────────

def generate_report(results: dict, output_path: str | None = None) -> str:
    """Build the full PDF and return its absolute path."""
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    if output_path is None:
        output_path = os.path.join(
            config.OUTPUT_DIR,
            f"expense_report_{date.today().isoformat()}.pdf",
        )

    styles  = _build_styles()
    summary = results["summary"]
    cat_df  = results["category_df"]
    m_df    = results["monthly_df"]
    recs    = results["recommendations"]

    PAGE_W, PAGE_H = A4
    margin   = 1.6 * cm
    usable_w = PAGE_W - 2 * margin

    def _draw_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawCentredString(
            PAGE_W / 2, 0.72 * cm,
            f"Personal Expense Report  ·  Page {doc.page}  ·  "
            f"Generated {date.today().strftime('%d %B %Y')}",
        )
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.4)
        canvas.line(margin, 1.0 * cm, PAGE_W - margin, 1.0 * cm)
        canvas.restoreState()

    doc = BaseDocTemplate(
        output_path, pagesize=A4,
        leftMargin=margin, rightMargin=margin,
        topMargin=margin, bottomMargin=1.35 * cm,
    )
    frame    = Frame(margin, 1.35 * cm, usable_w, PAGE_H - margin - 1.35 * cm)
    template = PageTemplate(id="main", frames=[frame], onPage=_draw_footer)
    doc.addPageTemplates([template])

    story = []
    cur   = config.CURRENCY_SYMBOL

    # ── Page 1: Header ───────────────────────────────────────────────────
    story.append(_header_flowable(styles, summary))
    story.append(Spacer(1, 0.4 * cm))

    # ── Page 1: KPI Cards ────────────────────────────────────────────────
    story.append(Paragraph("1.  Financial Snapshot", styles["section"]))
    story.append(HRFlowable(width="100%", thickness=1,
                             color=BORDER, spaceAfter=5))

    nc   = summary.get("net_balance", 0)
    nc_s = styles["kpi_pos"] if nc >= 0 else styles["kpi_neg"]
    col_w = (usable_w - 0.9 * cm) / 4

    story.append(_kpi_row([
        ("Total Expenses",  f"{cur}{summary['total_expenses']:,.0f}"),
        ("Total Income",    f"{cur}{summary['total_income']:,.0f}"),
        ("Net Balance",     f"{cur}{nc:,.0f}", nc_s),
        ("Expense Ratio",   f"{summary['expense_ratio']:.1f}%"),
    ], _ACCENTS[0:4], styles, col_w))

    story.append(Spacer(1, 0.22 * cm))

    story.append(_kpi_row([
        ("Daily Avg Spend",  f"{cur}{summary['daily_avg_spending']:,.0f}"),
        ("Avg Transaction",  f"{cur}{summary['avg_transaction']:,.0f}"),
        ("Transactions",     str(summary["total_transactions"])),
        ("Date Range",       f"{summary['date_range_days']} days"),
    ], _ACCENTS[4:8], styles, col_w))

    story.append(Spacer(1, 0.4 * cm))

    # ── Page 1: Charts ───────────────────────────────────────────────────
    story.append(Paragraph("2.  Visual Analysis", styles["section"]))
    story.append(HRFlowable(width="100%", thickness=1,
                             color=BORDER, spaceAfter=5))

    chart_w = (usable_w - 0.5 * cm) / 2
    if not cat_df.empty and not m_df.empty:
        charts = Table(
            [[_donut_chart_image(cat_df, chart_w),
              _bar_chart_image(m_df, chart_w)]],
            colWidths=[chart_w + 0.25 * cm, chart_w + 0.25 * cm],
        )
        charts.setStyle(TableStyle([
            ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING",  (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(charts)
    elif not cat_df.empty:
        story.append(_donut_chart_image(cat_df, usable_w * 0.65))
    elif not m_df.empty:
        story.append(_bar_chart_image(m_df, usable_w))

    # ── Page 2 ───────────────────────────────────────────────────────────
    story.append(PageBreak())

    # Category breakdown
    story.append(Paragraph("3.  Detailed Category Breakdown", styles["section"]))
    story.append(HRFlowable(width="100%", thickness=1,
                             color=BORDER, spaceAfter=5))
    if not cat_df.empty:
        story.append(_category_table(cat_df, styles))
    else:
        story.append(Paragraph("No expense data available.", styles["body"]))

    story.append(Spacer(1, 0.45 * cm))

    # Key insights
    story.append(Paragraph("4.  Key Insights", styles["section"]))
    story.append(HRFlowable(width="100%", thickness=1,
                             color=BORDER, spaceAfter=5))
    story.append(_insights_table(results, styles, usable_w))

    story.append(Spacer(1, 0.45 * cm))

    # Recommendations
    story.append(Paragraph("5.  Cost-Reduction Recommendations", styles["section"]))
    story.append(HRFlowable(width="100%", thickness=1,
                             color=BORDER, spaceAfter=5))

    if recs:
        for i, rec in enumerate(recs, 1):
            story.append(_rec_card(rec, i, styles, usable_w))

        total_sav = results["total_potential_savings"]
        sum_row   = Table(
            [[Paragraph(
                f"Combined potential savings across all recommendations: "
                f"<b>{cur}{total_sav:,.0f}</b>",
                styles["body"],
            )]],
            colWidths=[usable_w],
        )
        sum_row.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), STRIPE_BG),
            ("BOX",           (0, 0), (-1, -1), 0.5, BORDER),
            ("LEFTPADDING",   (0, 0), (-1, -1), 14),
            ("TOPPADDING",    (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ]))
        story.append(Spacer(1, 0.1 * cm))
        story.append(sum_row)
    else:
        ok_row = Table(
            [[Paragraph(
                "Excellent financial discipline — no significant "
                "spending concerns detected.",
                styles["body"],
            )]],
            colWidths=[usable_w],
        )
        ok_row.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), HexColor("#ECFDF5")),
            ("BOX",           (0, 0), (-1, -1), 0.8, SUCCESS),
            ("LEFTPADDING",   (0, 0), (-1, -1), 14),
            ("TOPPADDING",    (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ]))
        story.append(ok_row)

    doc.build(story)
    return os.path.abspath(output_path)
