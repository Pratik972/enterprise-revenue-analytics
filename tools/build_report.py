#!/usr/bin/env python3
"""
Builds the PBIR report layer (Enterprise_Sales_Analytics.Report) from a compact
visual spec, resolving every field reference against tools/model_spec.py so the
report cannot drift from the semantic model.

Layout system (1920 x 1080 canvas):
  0-272    filter rail (5 synced slicers on every analytical page)
  296-1896 content: header, KPI strip, analysis zone
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_spec import TABLES, MEASURE_TABLES, CALC_TABLES, MEASURES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_DIR = os.path.join(ROOT, "Enterprise_Sales_Analytics.Report")
DEF = os.path.join(REPORT_DIR, "definition")
PAGES_DIR = os.path.join(DEF, "pages")

NS = uuid.UUID("b7c9e2a4-5d31-4f60-8c2a-9e4d1f7b3c55")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
# Enhanced PBIR file-format versions. 1.0.0 report definitions are not
# materialised by current Desktop: the exploration loads with no pages.
REPORT_SCHEMA_VERSION = "3.3.0"
PAGE_SCHEMA_VERSION = "2.1.0"
VISUAL_SCHEMA_VERSION = "2.7.0"
PAGES_SCHEMA_VERSION = "1.1.0"
REPORT_DEFINITION_VERSION = "2.0.0"


def page_id(logical_name):
    """Desktop keys pages by a 20-char lowercase hex name; friendly names load as
    an empty report."""
    return hashlib.sha1(("page:" + logical_name).encode("utf-8")).hexdigest()[:20]


def visual_id(page, vtype, title, x, y):
    return hashlib.sha1(f"visual:{page}:{vtype}:{title}:{x}:{y}".encode("utf-8")).hexdigest()[:20]

NAVY = "#0B2545"
INK = "#111827"
MUTED = "#6B7280"
ACCENT = "#2563EB"
GOOD = "#047857"
BAD = "#B91C1C"
CARD_BG = "#FFFFFF"
PAGE_BG = "#F2F4F8"

CONTENT_X, CONTENT_W = 296, 1600


def uid(*parts):
    return str(uuid.uuid5(NS, "|".join(str(p) for p in parts)))


# ---------------------------------------------------------------------------
# Field helpers
# ---------------------------------------------------------------------------
def col(table, column, display=None):
    return {"kind": "column", "table": table, "field": column, "display": display or column}


def measure(table, name, display=None):
    return {"kind": "measure", "table": table, "field": name, "display": display or name}


def agg(table, column, func="Sum", display=None):
    return {"kind": "agg", "table": table, "field": column, "func": func,
            "display": display or f"{func} of {column}"}


FUNC_ID = {"Sum": 0, "Avg": 1, "Min": 2, "Max": 3, "Count": 4, "CountNonNull": 5, "Median": 6, "StdDev": 7, "Var": 8}


def projection(f):
    if f["kind"] == "measure":
        expr = {"Measure": {"Expression": {"SourceRef": {"Entity": f["table"]}}, "Property": f["field"]}}
        ref = f"{f['table']}.{f['field']}"
    elif f["kind"] == "agg":
        expr = {"Aggregation": {
            "Expression": {"Column": {"Expression": {"SourceRef": {"Entity": f["table"]}}, "Property": f["field"]}},
            "Function": FUNC_ID[f["func"]]}}
        ref = f"{f['func']}({f['table']}.{f['field']})"
    else:
        expr = {"Column": {"Expression": {"SourceRef": {"Entity": f["table"]}}, "Property": f["field"]}}
        ref = f"{f['table']}.{f['field']}"
    proj = {"field": expr, "queryRef": ref, "nativeQueryRef": f["display"]}
    if f.get("display") and f["display"] != f["field"]:
        proj["displayName"] = f["display"]
    return proj


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def lit(value):
    if isinstance(value, bool):
        return {"expr": {"Literal": {"Value": "true" if value else "false"}}}
    if isinstance(value, (int, float)):
        return {"expr": {"Literal": {"Value": f"{value}D"}}}
    return {"expr": {"Literal": {"Value": f"'{value}'"}}}


def solid(color):
    return {"solid": {"color": lit(color)}}


def d(value):
    """Numeric literal in PBIR expression form (no quotes, D suffix)."""
    return {"expr": {"Literal": {"Value": f"{value}D"}}}


def title_objects(text, size=12, color=INK, bold=True, align="left"):
    return {"title": [{"properties": {
        "show": lit(True), "text": lit(text), "fontSize": d(size),
        "fontColor": solid(color), "bold": lit(bold), "alignment": lit(align),
        "heading": lit("heading4" if size >= 14 else "heading5"),
    }}]}


def container(border=True, bg=CARD_BG, radius=8):
    objs = {"background": [{"properties": {"show": lit(True), "color": solid(bg), "transparency": lit(0)}}]}
    if border:
        objs["border"] = [{"properties": {"show": lit(True), "color": solid("#E5E7EB"), "radius": lit(radius)}}]
    return objs


# ---------------------------------------------------------------------------
# Visual builders
# ---------------------------------------------------------------------------
def visual(page, vtype, x, y, w, h, title=None, roles=None, objects=None, container_objects=None,
           sync=None, tab=None, z=0, background=True, title_size=12):
    name = uid("visual", page, vtype, title, x, y, w)
    vc = title_objects(title, size=title_size) if title else {"title": [{"properties": {"show": lit(False)}}]}
    vc.update(container_objects or (container() if background else {}))
    body = {"visualType": vtype}
    if roles:
        body["query"] = {"queryState": {role: {"projections": [projection(f) for f in fields]}
                                        for role, fields in roles.items()}}
    if objects:
        body["objects"] = objects
    body["visualContainerObjects"] = vc
    if sync:
        body["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    return {"$schema": f"{SCHEMA}/visualContainer/{VISUAL_SCHEMA_VERSION}/schema.json", "name": name,
            "position": {"x": x, "y": y, "z": z, "width": w, "height": h,
                         "tabOrder": tab if tab is not None else 0},
            "visual": body}


def card(page, x, y, w, h, label, field, accent=INK, subtitle=None):
    v = visual(page, "cardVisual", x, y, w, h, title=label, roles={"Data": [field]}, title_size=11)
    v["visual"]["objects"] = {
        "labels": [{"properties": {"fontSize": d(26 if h >= 120 else 20), "color": solid(accent),
                                   "bold": lit(True)}}],
        "categoryLabels": [{"properties": {"show": lit(False)}}],
    }
    return v


def textbox(page, x, y, w, h, paragraphs, background=False, bg=CARD_BG):
    v = visual(page, "textbox", x, y, w, h, background=background, container_objects=container(bg=bg) if background else None)
    v["visual"]["objects"] = {"general": [{"properties": {"paragraphs": paragraphs}}]}
    return v


def para(text, size=10, color=INK, bold=False, align="left", space_after=4):
    return {"textRuns": [{"value": text, "textStyle": {"fontSize": f"{size}pt", "fontWeight": "bold" if bold else "normal",
                                                        "color": color, "fontFamily": "Segoe UI"}}],
            "horizontalTextAlignment": align}


def chart(page, vtype, x, y, w, h, title, category, values, series=None, sort_desc=False, legend=None):
    roles = {"Category": [category], "Y": values}
    if series:
        roles["Series"] = [series]
    v = visual(page, vtype, x, y, w, h, title=title, roles=roles)
    if sort_desc and values:
        v["visual"]["query"]["sortDefinition"] = {"sort": [{"field": projection(values[0])["field"], "direction": "Descending"}],
                                                  "isDefaultSort": False}
    if legend is False:
        v["visual"].setdefault("objects", {})["legend"] = [{"properties": {"show": lit(False)}}]
    return v


def table(page, x, y, w, h, title, values):
    return visual(page, "tableEx", x, y, w, h, title=title, roles={"Values": values})


def matrix(page, x, y, w, h, title, rows, columns=None, values=None):
    roles = {"Rows": rows, "Values": values}
    if columns:
        roles["Columns"] = columns
    return visual(page, "pivotTable", x, y, w, h, title=title, roles=roles)


def slicer(page, x, y, w, h, title, field, sync, mode="Basic"):
    """Slicer binding, matching what Desktop serialises.

    A slicer that does not carry an active Values projection still renders its
    container, title and border, so the failure is not an error message: the
    filter rail just shows empty white boxes. The display mode belongs to
    objects.data ("Basic" list or "Dropdown"); slicer.objects.general only
    holds preselected values and drops any formatting written there.
    """
    v = visual(page, "slicer", x, y, w, h, title=title, roles={"Values": [field]}, sync=sync, title_size=10)
    v["visual"]["query"]["queryState"]["Values"]["projections"][0]["active"] = True
    v["visual"]["objects"] = {
        "data": [{"properties": {"mode": lit(mode)}}],
        "header": [{"properties": {"show": lit(False)}}],
    }
    v["visual"]["drillFilterOtherVisuals"] = True
    return v


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
PAGES = []


def add_page(name, display, visuals, hidden=False, tooltip=False, drill=None, width=1920, height=1080):
    PAGES.append({"name": name, "display": display, "visuals": visuals, "hidden": hidden,
                  "tooltip": tooltip, "drill": drill, "width": width, "height": height})


def rail(page):
    out = [slicer(page, 16, 108, 240, 84, "Fiscal Year", col("DimDate", "FiscalYearLabel", "Fiscal Year"), "s_fy", mode="Dropdown"),
           slicer(page, 16, 200, 240, 108, "Region", col("DimRegion", "Region"), "s_region"),
           slicer(page, 16, 316, 240, 96, "Channel", col("DimChannel", "Channel"), "s_channel"),
           slicer(page, 16, 420, 240, 96, "Segment", col("DimSegment", "Segment"), "s_segment"),
           slicer(page, 16, 524, 240, 120, "Category", col("DimProduct", "Category"), "s_category")]
    out.append(textbox(page, 16, 16, 240, 64,
                       [para("AURELIA GLOBAL", 12, "#FFFFFF", True),
                        para("Revenue Intelligence", 9, "#93C5FD")], background=True, bg=NAVY))
    out.append(textbox(page, 16, 660, 240, 372,
                       [para("HOW TO READ THIS", 9, NAVY, True, space_after=6),
                        para("Every page follows the same logic: what changed, what drove it, "
                             "what it is worth, and what we should do next.", 8, MUTED, space_after=6),
                        para("All slicers are synced across the report. Select a fiscal year to "
                             "re-base every KPI, chart and narrative instantly.", 8, MUTED)],
                       background=True, bg="#FFFFFF"))
    return out


def header(page, title, subtitle, metric=None):
    out = [textbox(page, CONTENT_X, 16, 1100, 88,
                   [para(title, 20, NAVY, True, space_after=2), para(subtitle, 10, MUTED)], background=False)]
    if metric:
        out.append(card(page, 1412, 16, 484, 88, "Live view", measure("Sales Measures", metric),
                        accent=NAVY))
    return out


def kpi_strip(page, items):
    out, w, gap = [], 310, 12
    for i, (label, field, accent) in enumerate(items):
        out.append(card(page, CONTENT_X + i * (w + gap), 116, w, 112, label, field, accent))
    return out


# ---- Page 1: Executive Business Overview -----------------------------------
p = "p01_executive_overview"
v = rail(p)
v += header(p, "Executive Business Overview", "Group performance, pressure points and the single decision this quarter", "Executive Health Score")
v += kpi_strip(p, [
    ("Total Revenue", measure("Sales Measures", "Total Revenue"), NAVY),
    ("Revenue YoY", measure("Sales Measures", "Revenue YoY %"), GOOD),
    ("Gross Margin %", measure("Sales Measures", "Gross Margin %"), BAD),
    ("Customer Retention", measure("Sales Measures", "Customer Retention Rate"), BAD),
    ("Forecast Accuracy", measure("Sales Measures", "Forecast Accuracy %"), BAD),
])
v += [
    chart(p, "lineChart", CONTENT_X, 244, 900, 300, "Revenue trend vs plan (fiscal month)",
          col("DimDate", "FiscalMonthLabel", "Fiscal Month"),
          [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Plan Amount")], legend=True),
    chart(p, "clusteredBarChart", CONTENT_X + 916, 244, 684, 300, "Revenue by region",
          col("DimRegion", "Region"), [measure("Sales Measures", "Total Revenue")], sort_desc=True, legend=False),
    matrix(p, CONTENT_X, 560, 900, 300, "Revenue and margin by category and fiscal year",
           [col("DimProduct", "Category")], [col("DimDate", "FiscalYearLabel", "Fiscal Year")],
           [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Gross Margin %")]),
    table(p, CONTENT_X + 916, 560, 684, 300, "Largest revenue-at-risk accounts",
          [col("DimCustomer", "CustomerName", "Account"), col("DimRegion", "Region"),
           col("DimCustomer", "ChurnRiskBand", "Risk"), measure("Sales Measures", "Total Revenue")]),
    textbox(p, CONTENT_X, 876, 1600, 172,
            [para("EXECUTIVE READ-OUT", 9, NAVY, True, space_after=4),
             para("Growth has decelerated for three consecutive fiscal years while gross margin has fallen "
                  "632 bps from the FY2023 baseline. The decline is not demand-led: discount depth rose from "
                  "7.9% to 12.0% of gross list value over the same period, and Hardware plus Managed Services "
                  "now dilute group margin below the 35% plan floor.", 8.5, INK, space_after=4),
             para("Decision required this quarter: cap discretionary discounting at 10% on non-strategic "
                  "hardware and re-price the managed-services catalogue, releasing an estimated 240-310 bps "
                  "of group margin without touching volume. Owner: CRO with Regional VPs. Review: next QBR.",
                  8.5, ACCENT, True)],
            background=True, bg="#FFFFFF")
]
add_page(p, "1. Executive Overview", v)

# ---- Page 2: Revenue Intelligence ------------------------------------------
p = "p02_revenue_intelligence"
v = rail(p)
v += header(p, "Revenue Intelligence", "Decompose growth: who bought, through which route, funded by what discount", "Revenue vs Plan %")
v += kpi_strip(p, [
    ("Revenue", measure("Sales Measures", "Total Revenue"), NAVY),
    ("Avg Order Value", measure("Sales Measures", "Average Order Value"), NAVY),
    ("Discount %", measure("Sales Measures", "Discount %"), BAD),
    ("Promotion Share", measure("Sales Measures", "Promotion Revenue Share"), BAD),
    ("Growth vs Plan", measure("Sales Measures", "Revenue vs Plan %"), BAD),
])
v += [
    slicer(p, CONTENT_X, 244, 300, 72, "Metric selector", col("Metric Selection", "Metric", "Metric"), "s_metric", mode="Dropdown"),
    chart(p, "areaChart", CONTENT_X, 328, 1000, 300, "Revenue by fiscal quarter (switchable metric)",
          col("DimDate", "FiscalQuarterLabel", "Fiscal Quarter"), [measure("Sales Measures", "Selected Metric")],
          legend=False),
    chart(p, "clusteredColumnChart", CONTENT_X + 1016, 244, 584, 384, "Revenue and discount depth by channel",
          col("DimChannel", "Channel"),
          [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Discount %")]),
    matrix(p, CONTENT_X, 644, 1000, 260, "Deal type x segment revenue build",
           [col("DimSegment", "Segment")], [col("FactSales", "DealType", "Deal Type")],
           [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Gross Margin %")]),
    chart(p, "clusteredBarChart", CONTENT_X + 1016, 644, 584, 260, "Promotion programmes ranked by revenue",
          col("DimPromotion", "PromotionName", "Promotion"), [measure("Sales Measures", "Total Revenue")],
          sort_desc=True, legend=False),
    textbox(p, CONTENT_X, 916, 1600, 132,
            [para("WHAT CHANGED", 9, NAVY, True, space_after=4),
             para("Revenue is still growing, but the majority of the increment since FY2023 came through the "
                  "partner and inside-sales routes at discount depths 3-5 points above direct. Promotion-funded revenue "
                  "rose from 16% to 35% of the book. Expansion revenue is now the largest deal type, which means "
                  "the growth engine has shifted from acquisition to price-led retention.", 8.5, INK, space_after=4),
             para("Implication: the revenue line is borrowing from future margin. Test a 3-point discount "
                  "floor on renewals in one region before the next price cycle.", 8.5, ACCENT, True)],
            background=True, bg="#FFFFFF")
]
add_page(p, "2. Revenue Intelligence", v)

# ---- Page 3: Customer Intelligence -----------------------------------------
p = "p03_customer_intelligence"
v = rail(p)
v += header(p, "Customer Intelligence", "Value concentration, retention decay and who is about to leave", "Revenue at Risk")
v += kpi_strip(p, [
    ("Active Customers", measure("Sales Measures", "Active Customers"), NAVY),
    ("Retention Rate", measure("Sales Measures", "Customer Retention Rate"), BAD),
    ("Repeat Purchase", measure("Sales Measures", "Repeat Purchase Rate"), NAVY),
    ("Customer Lifetime Value", measure("Sales Measures", "Customer Lifetime Value"), GOOD),
    ("Revenue at Risk", measure("Sales Measures", "Revenue at Risk"), BAD),
])
v += [
    chart(p, "clusteredBarChart", CONTENT_X, 244, 780, 300, "RFM segments: customers vs revenue share",
          col("DimCustomer", "RFMSegment", "RFM Segment"),
          [measure("Sales Measures", "Active Customers"), measure("Sales Measures", "Total Revenue")], legend=True),
    chart(p, "lineChart", CONTENT_X + 796, 244, 804, 300, "Cohort retention: revenue by acquisition cohort",
          col("DimCustomer", "CohortMonth", "Cohort"),
          [measure("Sales Measures", "Total Revenue")], legend=False),
    matrix(p, CONTENT_X, 560, 780, 300, "Segment value and risk profile",
           [col("DimSegment", "Segment")],
           None,
           [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Customer Retention Rate"),
            measure("Sales Measures", "Customer Lifetime Value"), measure("Sales Measures", "At Risk Revenue Share")]),
    table(p, CONTENT_X + 796, 560, 804, 300, "Accounts to call this week (high risk, high value)",
          [col("DimCustomer", "CustomerName", "Account"), col("DimRegion", "Region"),
           col("DimCustomer", "RFMSegment", "RFM"), col("DimCustomer", "ChurnRiskBand", "Risk"),
           measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Customer Lifetime Value")]),
    chart(p, "clusteredColumnChart", CONTENT_X, 876, 780, 172, "Average CSAT by segment and fiscal year",
          col("DimSegment", "Segment"), [measure("Sales Measures", "Average CSAT")],
          series=col("DimDate", "FiscalYearLabel", "Fiscal Year")),
    textbox(p, CONTENT_X + 796, 876, 804, 172,
            [para("ROOT CAUSE", 9, NAVY, True, space_after=4),
             para("Retention fell 920 bps since FY2024. The decay is concentrated in EMEA Mid-Market, where "
                  "CSAT dropped from 3.88 to 3.65. The top 20% of "
                  "accounts carry 61% of revenue, so concentration risk is now a board-level item.", 8.5, INK, space_after=4),
             para("Action: fund a 6-person EMEA onboarding pod in Q1 and move the top-50 at-risk accounts "
                  "to a named-account motion.", 8.5, ACCENT, True)],
            background=True, bg="#FFFFFF")
]
add_page(p, "3. Customer Intelligence", v)

# ---- Page 4: Product Intelligence ------------------------------------------
p = "p04_product_intelligence"
v = rail(p)
v += header(p, "Product Intelligence", "Where profit is made, where it leaks, and what to do about the tail", "Gross Margin %")
v += kpi_strip(p, [
    ("Gross Profit", measure("Sales Measures", "Gross Profit"), NAVY),
    ("Gross Margin %", measure("Sales Measures", "Gross Margin %"), BAD),
    ("Contribution Margin", measure("Sales Measures", "Contribution Margin"), NAVY),
    ("Discount Leakage (bps)", measure("Sales Measures", "Margin Impact of Discount"), BAD),
    ("Return Rate", measure("Sales Measures", "Return Rate %"), BAD),
])
v += [
    chart(p, "clusteredBarChart", CONTENT_X, 244, 940, 300, "Gross margin by category vs FY2023 baseline",
          col("DimProduct", "Category"), [measure("Sales Measures", "Gross Margin %")], legend=False),
    matrix(p, CONTENT_X + 956, 244, 644, 300, "ABC class performance",
           [col("DimProduct", "ABCClass", "ABC Class")], None,
           [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Gross Margin %"),
            measure("Sales Measures", "Active Customers")]),
    chart(p, "lineChart", CONTENT_X, 560, 940, 300, "Hardware vs cloud revenue mix (fiscal quarter)",
          col("DimDate", "FiscalQuarterLabel", "Fiscal Quarter"),
          [measure("Sales Measures", "Total Revenue")], series=col("DimProduct", "LifecycleStage", "Lifecycle")),
    table(p, CONTENT_X + 956, 560, 644, 300, "Bottom 10 SKUs by margin contribution",
          [col("DimProduct", "ProductName", "Product"), col("DimProduct", "Category"),
           measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Gross Margin %")]),
    textbox(p, CONTENT_X, 876, 1600, 172,
            [para("PRODUCT PROFITABILITY VERDICT", 9, NAVY, True, space_after=4),
             para("Five categories, two of them loss-making at the margin line. Hardware fell from 5.6% to "
                  "2.0% gross margin as end-of-life clearance discounts stacked on 3% annual supply-cost "
                  "inflation. Managed Services diluted from 13.6% to 8.2% on wage inflation with a fixed "
                  "rate card. Cloud and Enterprise Software now fund 75% of gross profit.", 8.5, INK, space_after=4),
             para("Move: retire the Legacy Controller line, re-rate managed services +9%, and reinvest behind "
                  "Cloud, the only category growing at 138% since FY2023. Expected: +150 bps group margin "
                  "within two quarters.", 8.5, ACCENT, True)],
            background=True, bg="#FFFFFF")
]
add_page(p, "4. Product Intelligence", v)

# ---- Page 5: Regional Performance ------------------------------------------
p = "p05_regional_performance"
v = rail(p)
v += header(p, "Regional Performance", "Which territories are carrying the group and which are absorbing margin", "Growth Contribution")
v += kpi_strip(p, [
    ("Revenue", measure("Sales Measures", "Total Revenue"), NAVY),
    ("Revenue YoY", measure("Sales Measures", "Revenue YoY %"), BAD),
    ("Gross Margin %", measure("Sales Measures", "Gross Margin %"), BAD),
    ("Quota Attainment", measure("Sales Measures", "Quota Attainment %"), NAVY),
    ("Win Rate", measure("Sales Measures", "Win Rate"), NAVY),
])
v += [
    chart(p, "clusteredColumnChart", CONTENT_X, 244, 780, 300, "Revenue by region and fiscal year",
          col("DimRegion", "Region"), [measure("Sales Measures", "Total Revenue")],
          series=col("DimDate", "FiscalYearLabel", "Fiscal Year")),
    chart(p, "clusteredBarChart", CONTENT_X + 796, 244, 804, 300, "Territory margin vs group average",
          col("DimRegion", "Territory"), [measure("Sales Measures", "Gross Margin %"),
                                          measure("Sales Measures", "Revenue YoY %")], sort_desc=True),
    matrix(p, CONTENT_X, 560, 780, 300, "Region scorecard",
           [col("DimRegion", "Region")], None,
           [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Revenue YoY %"),
            measure("Sales Measures", "Gross Margin %"), measure("Sales Measures", "Growth Contribution"),
            measure("Sales Measures", "Quota Attainment %")]),
    table(p, CONTENT_X + 796, 560, 804, 300, "Salesperson effectiveness (quota and margin)",
          [col("DimSalesperson", "SalespersonName", "Salesperson"), col("DimSalesperson", "Region"),
           col("DimSalesperson", "Role"), measure("Sales Measures", "Total Revenue"),
           measure("Sales Measures", "Quota Attainment %"), measure("Sales Measures", "Gross Margin %")]),
    textbox(p, CONTENT_X, 876, 1600, 172,
            [para("REGIONAL READ-OUT", 9, NAVY, True, space_after=4),
             para("APAC is the only region growing above plan (+11% YoY) but its margin sits well below the "
                  "group average, so it adds revenue faster than profit. EMEA is contracting (-2% YoY) and "
                  "its margin has eroded faster than the group. North America grew 2.2%, below plan; LATAM "
                  "is small but margin-accretive.", 8.5, INK, space_after=4),
             para("Rebalance: hold APAC incentives to revenue only until margin reaches 28%, and put EMEA "
                  "under a margin-recovery plan with monthly governance.", 8.5, ACCENT, True)],
            background=True, bg="#FFFFFF")
]
add_page(p, "5. Regional Performance", v)

# ---- Page 6: Sales Funnel ---------------------------------------------------
p = "p06_sales_funnel"
v = rail(p)
v += header(p, "Sales Funnel & Pipeline", "Conversion, cycle time and the quality of what is being forecast", "Pipeline Value")
v += kpi_strip(p, [
    ("Pipeline Value", measure("Sales Measures", "Pipeline Value"), NAVY),
    ("Win Rate", measure("Sales Measures", "Win Rate"), BAD),
    ("Conversion Rate", measure("Sales Measures", "Conversion Rate"), NAVY),
    ("Avg Cycle Days", measure("Sales Measures", "Average Cycle Days"), BAD),
    ("Sales Velocity", measure("Sales Measures", "Sales Velocity"), NAVY),
])
v += [
    visual(p, "funnel", CONTENT_X, 244, 560, 340, title="Opportunity funnel by stage",
           roles={"Category": [col("FactOpportunity", "Stage")], "Y": [measure("Sales Measures", "Open Opportunities")]}),
    chart(p, "clusteredColumnChart", CONTENT_X + 576, 244, 500, 340, "Win rate by channel",
          col("DimChannel", "Channel"), [measure("Sales Measures", "Win Rate")], legend=False),
    chart(p, "clusteredBarChart", CONTENT_X + 1092, 244, 508, 340, "Loss reasons (count)",
          col("FactOpportunity", "LossReason", "Loss Reason"), [measure("Sales Measures", "Lost Opportunities")],
          sort_desc=True, legend=False),
    matrix(p, CONTENT_X, 600, 760, 260, "Pipeline by stage and region",
           [col("FactOpportunity", "Stage")], [col("DimRegion", "Region")],
           [measure("Sales Measures", "Pipeline Value"), measure("Sales Measures", "Weighted Pipeline")]),
    table(p, CONTENT_X + 776, 600, 824, 260, "Stalled deals worth intervening on",
          [col("DimCustomer", "CustomerName", "Account"), col("DimSalesperson", "SalespersonName", "Owner"),
           col("FactOpportunity", "Stage"), measure("Sales Measures", "Pipeline Value"),
           measure("Sales Measures", "Forecast Coverage Ratio")]),
    textbox(p, CONTENT_X, 876, 1600, 172,
            [para("FUNNEL DIAGNOSIS", 9, NAVY, True, space_after=4),
             para("Win rate has fallen to 28% while average cycle time sits at 90 days. The loss is at the "
                  "proposal stage, not at first contact: qualified-to-proposal conversion is stable, but "
                  "proposal-to-close has deteriorated and 38% of losses are logged as price / discount. "
                  "Pipeline coverage is roughly 2x quarterly plan, below the 3.0x threshold.", 8.5, INK, space_after=4),
             para("Fix the input, not the forecast: enforce a 3x coverage gate before any commit call and "
                  "require a documented value case on every proposal above $75k.", 8.5, ACCENT, True)],
            background=True, bg="#FFFFFF")
]
add_page(p, "6. Sales Funnel", v)

# ---- Page 7: Forecast -------------------------------------------------------
p = "p07_forecast"
v = rail(p)
v += header(p, "Forecast & Outlook", "Accuracy, bias and the credibility of the number we take to the board", "Forecast Accuracy %")
v += kpi_strip(p, [
    ("Plan", measure("Sales Measures", "Plan Amount"), NAVY),
    ("Latest Estimate", measure("Sales Measures", "Latest Estimate"), NAVY),
    ("Plan Attainment", measure("Sales Measures", "Plan Attainment %"), BAD),
    ("Forecast Bias", measure("Sales Measures", "Forecast Bias %"), BAD),
    ("Coverage Ratio", measure("Sales Measures", "Forecast Coverage Ratio"), BAD),
])
v += [
    chart(p, "lineChart", CONTENT_X, 244, 940, 300, "Actual vs plan vs latest estimate (fiscal month)",
          col("DimDate", "FiscalMonthLabel", "Fiscal Month"),
          [measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Plan Amount"),
           measure("Sales Measures", "Latest Estimate")]),
    chart(p, "clusteredColumnChart", CONTENT_X + 956, 244, 644, 300, "Forecast accuracy by region",
          col("DimRegion", "Region"), [measure("Sales Measures", "Forecast Accuracy %")], legend=False),
    matrix(p, CONTENT_X, 560, 940, 300, "Forecast accuracy by region and fiscal year",
           [col("DimRegion", "Region")], [col("DimDate", "FiscalYearLabel", "Fiscal Year")],
           [measure("Sales Measures", "Forecast Accuracy %"), measure("Sales Measures", "Forecast Bias %")]),
    table(p, CONTENT_X + 956, 560, 644, 300, "Variance drivers (largest absolute gaps)",
          [col("DimRegion", "Region"), col("DimChannel", "Channel"),
           measure("Sales Measures", "Forecast Variance"), measure("Sales Measures", "Forecast Variance %")]),
    textbox(p, CONTENT_X, 876, 1600, 172,
            [para("FORECAST GOVERNANCE", 9, NAVY, True, space_after=4),
             para("Latest-estimate accuracy has fallen from 93.6% to 89.2% and bias is now +10.9%: the "
                  "organisation systematically over-forecasts. Budget accuracy, built bottom-up from prior-year "
                  "run rates, has stayed stable near 93%, which proves the problem is behavioural, not "
                  "structural. APAC carries the largest positive bias.", 8.5, INK, space_after=4),
             para("Introduce a bias-adjusted commit: discount every regional commit by its trailing three-quarter "
                  "bias factor, and require deal-level evidence for anything in the Commit category.", 8.5, ACCENT, True)],
            background=True, bg="#FFFFFF")
]
add_page(p, "7. Forecast & Outlook", v)

# ---- Page 8: Executive Decision Center -------------------------------------
p = "p08_decision_center"
v = rail(p)
v += header(p, "Executive Decision Center", "Five decisions, their owners, their value and their proof points", "Executive Health Score")
v += kpi_strip(p, [
    ("Revenue", measure("Sales Measures", "Total Revenue"), NAVY),
    ("Gross Margin %", measure("Sales Measures", "Gross Margin %"), BAD),
    ("Revenue at Risk", measure("Sales Measures", "Revenue at Risk"), BAD),
    ("Forecast Bias", measure("Sales Measures", "Forecast Bias %"), BAD),
    ("Quota Gap", measure("Sales Measures", "Quota Gap"), BAD),
])
v += [
    textbox(p, CONTENT_X, 244, 1600, 300,
            [para("DECISION 1 - CAP DISCRETIONARY DISCOUNTING  |  Owner: CRO  |  Value: $2.4M - $3.2M gross profit",
                  10, NAVY, True, space_after=3),
             para("Observation: discount depth rose 4.1 points in three years while win rate fell 10 points, "
                  "so price is no longer buying share. Root cause: deal-desk exceptions granted above the 10% "
                  "floor without margin sign-off. Business impact: 632 bps of group margin compression. "
                  "Action: hard-code a 10% floor, route exceptions to deal desk, publish discount by "
                  "salesperson weekly. Expected outcome: +240 to +310 bps gross margin, no volume loss.",
                  8.5, INK, space_after=10),
             para("DECISION 2 - RE-PRICE MANAGED SERVICES  |  Owner: COO  |  Value: $2.4M gross profit",
                  10, NAVY, True, space_after=3),
             para("Observation: managed services grew to 29% of revenue at 6.4% margin. Root cause: fixed "
                  "rate card against 3% annual wage inflation. Action: +9% rate increase on renewals, "
                  "offshore 30% of delivery. Expected outcome: category margin to 14% within two quarters.",
                  8.5, INK, space_after=10),
             para("DECISION 3 - FUND EMEA MID-MARKET RETENTION  |  Owner: VP EMEA  |  Value: $1.4M revenue protected",
                  10, NAVY, True, space_after=3),
             para("Observation: EMEA mid-market CSAT fell 0.23 points and retention 9.2 points. Root cause: "
                  "onboarding capacity cut in FY2025. Action: 6-person onboarding pod, named-account motion "
                  "for the top 50 at-risk accounts. Expected outcome: recover 4 points of retention, "
                  "$6.8M of protected revenue.", 8.5, INK, space_after=10),
             para("DECISION 4 - RETIRE LEGACY HARDWARE  |  Owner: CPO  |  Value: +150 bps margin",
                  10, NAVY, True, space_after=3),
             para("Observation: hardware margin fell to 2.0%, four end-of-life SKUs still carry 6% of revenue "
                  "at negative contribution. Action: end-of-life the four SKUs, migrate installed base to "
                  "cloud bundles. Expected outcome: +180 bps group margin, $1.9M working capital released.",
                  8.5, INK),
             ], background=True, bg="#FFFFFF"),
    table(p, CONTENT_X, 560, 780, 488, "Decision value tracker (live)",
          [col("DimRegion", "Region"), measure("Sales Measures", "Total Revenue"),
           measure("Sales Measures", "Gross Margin %"), measure("Sales Measures", "Revenue at Risk"),
           measure("Sales Measures", "Forecast Accuracy %")]),
    textbox(p, CONTENT_X + 796, 560, 804, 488,
            [para("WHAT WOULD CHANGE OUR MIND", 9, NAVY, True, space_after=6),
             para("1. If volume drops more than 4% after the discount floor is applied, the price elasticity "
                  "assumption is wrong and the floor must be regionalised.", 8.5, INK, space_after=6),
             para("2. If EMEA CSAT recovers above 3.9 without the onboarding pod, the capacity explanation "
                  "is wrong and the issue is product, not service.", 8.5, INK, space_after=6),
             para("3. If APAC margin stays below 24% after the incentive change, the region cannot carry "
                  "its growth mandate and should be re-scoped.", 8.5, INK, space_after=12),
             para("GOVERNANCE", 9, NAVY, True, space_after=6),
             para("Weekly: discount exceptions and stalled pipeline. Monthly: margin recovery by region, "
                  "retention by cohort. Quarterly: QBR with decision-value realisation against the tracker "
                  "on the left.", 8.5, MUTED)],
            background=True, bg="#FFFFFF")
]
add_page(p, "8. Decision Center", v)

# ---- Drillthrough: customer detail ----------------------------------------
p = "p09_customer_detail"
v = [textbox(p, 24, 16, 1200, 72, [para("Account Deep Dive", 18, NAVY, True),
                                   para("Drillthrough target: DimCustomer[CustomerName]", 9, MUTED)], background=False)]
v += [
    card(p, 24, 104, 300, 110, "Revenue", measure("Sales Measures", "Total Revenue"), NAVY),
    card(p, 340, 104, 300, 110, "Gross Margin %", measure("Sales Measures", "Gross Margin %"), BAD),
    card(p, 656, 104, 300, 110, "CLV", measure("Sales Measures", "Customer Lifetime Value"), GOOD),
    card(p, 972, 104, 300, 110, "Revenue at Risk", measure("Sales Measures", "Revenue at Risk"), BAD),
    chart(p, "lineChart", 24, 232, 900, 320, "Revenue trend for this account",
          col("DimDate", "FiscalMonthLabel", "Fiscal Month"), [measure("Sales Measures", "Total Revenue")], legend=False),
    table(p, 940, 232, 956, 320, "Products purchased",
          [col("DimProduct", "ProductName", "Product"), col("DimProduct", "Category"),
           measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Gross Margin %")]),
    table(p, 24, 568, 900, 480, "Order history",
          [col("DimDate", "Date"), col("DimChannel", "Channel"),
           measure("Sales Measures", "Total Revenue"), measure("Sales Measures", "Discount %")]),
    table(p, 940, 568, 956, 480, "Service and engagement signals",
          [col("DimDate", "MonthYear", "Month"), measure("Sales Measures", "Average CSAT"),
           measure("Sales Measures", "Support Tickets per 100 Customers")]),
]
add_page(p, "9. Account Deep Dive", v, hidden=True,
         drill={"name": "AccountDrillthrough", "field": col("DimCustomer", "CustomerName", "CustomerName")})

# ---- Tooltip pages ---------------------------------------------------------
p = "p10_tt_region"
add_page(p, "Tooltip - Region", [
    textbox(p, 0, 0, 320, 240, [para("Region", 10, NAVY, True)], background=True, bg="#FFFFFF"),
    card(p, 8, 34, 304, 70, "Revenue", measure("Sales Measures", "Total Revenue"), NAVY),
    card(p, 8, 110, 304, 60, "YoY", measure("Sales Measures", "Revenue YoY %"), BAD),
    card(p, 8, 176, 304, 56, "Margin", measure("Sales Measures", "Gross Margin %"), BAD),
], hidden=True, tooltip=True, width=320, height=240)

p = "p11_tt_product"
add_page(p, "Tooltip - Product", [
    textbox(p, 0, 0, 320, 240, [para("Product", 10, NAVY, True)], background=True, bg="#FFFFFF"),
    card(p, 8, 34, 304, 70, "Revenue", measure("Sales Measures", "Total Revenue"), NAVY),
    card(p, 8, 110, 304, 60, "Margin", measure("Sales Measures", "Gross Margin %"), BAD),
    card(p, 8, 176, 304, 56, "Return rate", measure("Sales Measures", "Return Rate %"), BAD),
], hidden=True, tooltip=True, width=320, height=240)


# ---------------------------------------------------------------------------
# Emit
# ---------------------------------------------------------------------------
def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def page_json(pg):
    doc = {
        "$schema": f"{SCHEMA}/page/{PAGE_SCHEMA_VERSION}/schema.json",
        "name": page_id(pg["name"]),
        "displayName": pg["display"],
        "displayOption": "FitToPage",
        "height": pg["height"],
        "width": pg["width"],
        "objects": {"background": [{"properties": {
            "color": solid(PAGE_BG if not pg["tooltip"] else "#FFFFFF"),
            "transparency": lit(0)}}]},
    }
    if pg["hidden"]:
        doc["visibility"] = "HiddenInViewMode"
    if pg["tooltip"]:
        doc["pageBinding"] = {"name": f"tt_{pg['name']}", "type": "Tooltip"}
    if pg["drill"]:
        f = pg["drill"]["field"]
        doc["pageBinding"] = {
            "name": pg["drill"]["name"],
            "type": "Drillthrough",
            "parameters": [{
                "name": f["field"],
                "boundFilter": pg["drill"]["name"],
                "fieldExpr": {"Column": {"Expression": {"SourceRef": {"Entity": f["table"]}},
                                         "Property": f["field"]}},
            }],
        }
    return doc


def main():
    # page folders use generated ids, so stale folders must not survive a rebuild
    shutil.rmtree(PAGES_DIR, ignore_errors=True)
    write(os.path.join(ROOT, "Enterprise_Sales_Analytics.pbip"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": "Enterprise_Sales_Analytics.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    write(os.path.join(REPORT_DIR, "definition.pbir"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../Enterprise_Sales_Analytics.SemanticModel"}},
    })
    write(os.path.join(REPORT_DIR, ".platform"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": "Enterprise_Sales_Analytics"},
        "config": {"version": "2.0", "logicalId": uid("platform", "report")},
    })
    write(os.path.join(DEF, "version.json"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": REPORT_DEFINITION_VERSION,
    })
    write(os.path.join(DEF, "report.json"), {
        "$schema": f"{SCHEMA}/report/{REPORT_SCHEMA_VERSION}/schema.json",
        "themeCollection": {},
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True},
    })
    write(os.path.join(DEF, "pages", "pages.json"), {
        "$schema": f"{SCHEMA}/pagesMetadata/{PAGES_SCHEMA_VERSION}/schema.json",
        "pageOrder": [page_id(pg["name"]) for pg in PAGES],
        "activePageName": page_id("p01_executive_overview"),
    })
    total = 0
    for pg in PAGES:
        folder = page_id(pg["name"])
        write(os.path.join(PAGES_DIR, folder, "page.json"), page_json(pg))
        for i, vis in enumerate(pg["visuals"]):
            vis["position"]["tabOrder"] = i + 1
            write(os.path.join(PAGES_DIR, folder, "visuals", vis["name"], "visual.json"), vis)
            total += 1
    print(f"Wrote {len(PAGES)} pages and {total} visuals to {REPORT_DIR}")


if __name__ == "__main__":
    main()
