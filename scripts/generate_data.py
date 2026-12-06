#!/usr/bin/env python3
"""
Aurelia Global Technologies - Synthetic Enterprise Data Generator
=================================================================
Deterministic, dependency-free generator for the source extracts behind the
Enterprise Revenue & Sales Analytics Platform.

Simulates a ~$118M (FY2025) multinational B2B technology company across
4 regions, 18 territories / 14 countries, 4 channels, 4 customer segments,
420 SKUs and 140 quota-carrying sellers for FY2023 - FY2027 YTD (Nov-26).

It deliberately encodes the six conditions the platform exists to diagnose
(discount-led growth, retention decay, margin compression, regional
under-performance, product profitability drag, forecast degradation) so DAX,
SQL and the executive narrative all reconcile to one reproducible dataset.

Run:  python scripts/generate_data.py
Out:  data/*.csv  +  docs/generated/data_facts.json
"""

from __future__ import annotations

import csv
import json
import os
import random
import datetime as dt
from collections import defaultdict
from itertools import combinations

SEED = 20261206
rng = random.Random(SEED)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
DOC_DIR = os.path.join(ROOT, "docs", "generated")

ACTUALS_START = dt.date(2022, 2, 1)
ACTUALS_END = dt.date(2026, 11, 30)
CALENDAR_END = dt.date(2027, 3, 31)

# Board plan (not actuals). FY2027 = 10-month plan to Nov-26.
FY_TARGET = {2023: 96_200_000, 2024: 110_100_000, 2025: 118_400_000,
             2026: 121_900_000, 2027: 101_500_000}
FY_TARGET_GM = {2023: 0.412, 2024: 0.398, 2025: 0.379, 2026: 0.360, 2027: 0.348}

# Fiscal month 1..12 = Feb..Jan. Fiscal year ends 31 January.
SEASONALITY = [0.95, 0.97, 1.00, 1.02, 1.01, 0.96, 0.97, 1.02, 1.00, 1.05, 1.10, 1.15]

REGION_SHARE = {
    "North America": [0.460, 0.455, 0.450, 0.447, 0.445],
    "EMEA":          [0.300, 0.295, 0.285, 0.272, 0.262],
    "APAC":          [0.163, 0.175, 0.190, 0.205, 0.218],
    "LATAM":         [0.077, 0.075, 0.075, 0.076, 0.075],
}

TERRITORIES = [
    ("North America", "Northeast", "United States", "US", "D. Whitfield", "na.vp@aureliaglobal.com", 0.27),
    ("North America", "Southeast", "United States", "US", "D. Whitfield", "na.vp@aureliaglobal.com", 0.21),
    ("North America", "Midwest", "United States", "US", "D. Whitfield", "na.vp@aureliaglobal.com", 0.19),
    ("North America", "West", "United States", "US", "D. Whitfield", "na.vp@aureliaglobal.com", 0.21),
    ("North America", "Canada East", "Canada", "CA", "D. Whitfield", "na.vp@aureliaglobal.com", 0.07),
    ("North America", "Canada West", "Canada", "CA", "D. Whitfield", "na.vp@aureliaglobal.com", 0.05),
    ("EMEA", "UKI", "United Kingdom", "GB", "S. Okafor", "emea.vp@aureliaglobal.com", 0.26),
    ("EMEA", "DACH", "Germany", "DE", "S. Okafor", "emea.vp@aureliaglobal.com", 0.24),
    ("EMEA", "France", "France", "FR", "S. Okafor", "emea.vp@aureliaglobal.com", 0.17),
    ("EMEA", "Benelux", "Netherlands", "NL", "S. Okafor", "emea.vp@aureliaglobal.com", 0.12),
    ("EMEA", "MEA", "United Arab Emirates", "AE", "S. Okafor", "emea.vp@aureliaglobal.com", 0.13),
    ("EMEA", "Africa", "South Africa", "ZA", "S. Okafor", "emea.vp@aureliaglobal.com", 0.08),
    ("APAC", "Japan", "Japan", "JP", "H. Tanabe", "apac.vp@aureliaglobal.com", 0.34),
    ("APAC", "ANZ", "Australia", "AU", "H. Tanabe", "apac.vp@aureliaglobal.com", 0.24),
    ("APAC", "India", "India", "IN", "H. Tanabe", "apac.vp@aureliaglobal.com", 0.26),
    ("APAC", "SEA", "Singapore", "SG", "H. Tanabe", "apac.vp@aureliaglobal.com", 0.16),
    ("LATAM", "Brazil", "Brazil", "BR", "M. Duarte", "latam.vp@aureliaglobal.com", 0.62),
    ("LATAM", "Mexico", "Mexico", "MX", "M. Duarte", "latam.vp@aureliaglobal.com", 0.38),
]

# segment, tier, target margin, revenue share, customers, affiliation, channel weights
SEGMENTS = [
    ("Enterprise", "Strategic", 0.44, 0.46, 300, 7.0,
     {"Direct Enterprise": 0.55, "Partner Reseller": 0.33, "Inside Sales": 0.10, "Digital Self-Serve": 0.02}),
    ("Mid-Market", "Growth", 0.40, 0.27, 780, 3.4,
     {"Direct Enterprise": 0.31, "Partner Reseller": 0.34, "Inside Sales": 0.26, "Digital Self-Serve": 0.09}),
    ("SMB", "Volume", 0.33, 0.15, 1380, 1.6,
     {"Direct Enterprise": 0.09, "Partner Reseller": 0.24, "Inside Sales": 0.25, "Digital Self-Serve": 0.42}),
    ("Public Sector", "Strategic", 0.30, 0.12, 430, 4.4,
     {"Direct Enterprise": 0.44, "Partner Reseller": 0.40, "Inside Sales": 0.13, "Digital Self-Serve": 0.03}),
]
SEG_BASE_ORDER = {"Enterprise": 21_000, "Mid-Market": 8_500, "SMB": 2_300, "Public Sector": 12_000}

CHANNELS = [
    ("Direct Enterprise", "Direct", 1, 0.34),
    ("Partner Reseller", "Indirect", 0, 0.36),
    ("Inside Sales", "Direct", 1, 0.16),
    ("Digital Self-Serve", "Indirect", 0, 0.14),
]

PROMOTIONS = [
    ("None", "No Promotion", "None", 0.00),
    ("PCT10", "Percentage Discount 10%", "Discount", 0.10),
    ("PCT15", "Percentage Discount 15%", "Discount", 0.15),
    ("PCT20", "Percentage Discount 20%", "Discount", 0.20),
    ("VOLREB", "Volume Rebate Program", "Rebate", 0.08),
    ("BUNDLE", "Bundle Offer", "Bundle", 0.12),
    ("SEASON", "Seasonal Campaign", "Campaign", 0.09),
    ("NEWLOGO", "New Logo Incentive", "Incentive", 0.16),
    ("RENEWC", "Renewal Credit", "Credit", 0.07),
    ("CHANSUP", "Channel Margin Support", "Channel Support", 0.11),
    ("ENDSALE", "End-of-Life Clearance", "Clearance", 0.28),
    ("QTRPUSH", "Quarter-End Push", "Campaign", 0.13),
    ("EXPANSION", "Expansion Credit", "Credit", 0.10),
    ("MULTIYR", "Multi-Year Prepay", "Prepay", 0.14),
]

COST_INFLATION = {"Hardware": 0.030, "Managed Services": 0.030, "Support & Maintenance": 0.015,
                  "Enterprise Software": 0.008, "Cloud Subscriptions": 0.004}

CATEGORIES = {
    "Cloud Subscriptions": {"margin": 0.62, "price": (9_000, 78_000), "qty": (1, 12),
                            "sub": ["Platform Licenses", "Add-on Modules", "Usage Overage"],
                            "share": [0.16, 0.21, 0.27, 0.32, 0.38]},
    "Enterprise Software": {"margin": 0.74, "price": (14_000, 120_000), "qty": (1, 10),
                            "sub": ["Perpetual Licenses", "Development Tools", "Security Suite"],
                            "share": [0.31, 0.29, 0.25, 0.21, 0.18]},
    "Support & Maintenance": {"margin": 0.68, "price": (4_500, 46_000), "qty": (1, 4),
                              "sub": ["Premium Support", "Standard Support", "Extended Warranty"],
                              "share": [0.22, 0.22, 0.21, 0.20, 0.19]},
    "Managed Services": {"margin": 0.30, "price": (18_000, 140_000), "qty": (1, 6),
                         "sub": ["Implementation", "Managed Hosting", "Training"],
                         "share": [0.17, 0.18, 0.18, 0.19, 0.19]},
    "Hardware": {"margin": 0.22, "price": (6_000, 64_000), "qty": (1, 40),
                 "sub": ["Edge Appliances", "Networking", "Endpoint Devices", "Legacy Controllers"],
                 "share": [0.14, 0.10, 0.09, 0.08, 0.06]},
}
LEGACY_SUB = "Legacy Controllers"

FIRST_NAMES = ["Alex", "Priya", "Marcus", "Elena", "Tomas", "Yuki", "Nadia", "Daniel", "Aisha", "Ravi",
               "Sofia", "Liam", "Ingrid", "Kwame", "Mei", "Omar", "Clara", "Jonas", "Fatima", "Ethan",
               "Hiro", "Anika", "Diego", "Sarah", "Noah", "Leila", "Victor", "Grace", "Mateo", "Hana"]
LAST_NAMES = ["Okafor", "Lindqvist", "Moreau", "Tanaka", "Silva", "Fischer", "Haddad", "Nakamura",
              "Petrov", "Kaur", "Rossi", "Dubois", "Meyer", "Nguyen", "Costa", "Ibrahim", "Keller",
              "Santos", "Zhang", "Andersen", "Marchetti", "Diallo", "Reyes", "Kowalski", "Berger"]
COMPANY_A = ["Norfield", "Ardent", "Cobalt", "Meridian", "Halcyon", "Vantage", "Ironbridge", "Solstice",
             "Northgate", "Kestrel", "Lumen", "Pinnacle", "Altura", "Bastion", "Crestline", "Everest",
             "Granite", "Helix", "Indigo", "Junction", "Keystone", "Latitude", "Monarch", "Nimbus",
             "Orchid", "Paragon", "Quarry", "Redwood", "Sable", "Trellis", "Umbra", "Vertex", "Westfield",
             "Apex", "Bluepeak", "Cardinal", "Delta", "Ember", "Foundry", "Gateway"]
COMPANY_B = ["Logistics", "Manufacturing", "Health Systems", "Financial Group", "Retail Group",
             "Energy", "Telecom", "Media", "Industries", "Holdings", "Technologies", "Partners",
             "Labs", "Networks", "Foods", "Airlines", "Pharma", "Insurance", "Utilities", "Robotics"]
INDUSTRIES = ["Manufacturing", "Financial Services", "Healthcare", "Retail & CPG", "Technology",
              "Telecom", "Logistics", "Energy & Utilities", "Public Sector", "Media"]
PRODUCT_NOUN = ["Atlas", "Vega", "Orion", "Nova", "Titan", "Zenith", "Pulse", "Nimbus", "Aegis", "Quanta",
                "Cipher", "Helix", "Forge", "Bridge", "Signal", "Matrix", "Prism", "Vector", "Lattice", "Core"]
PRODUCT_KIND = ["Gateway", "Engine", "Suite", "Controller", "Node", "Cluster", "Hub", "Console", "Appliance", "Fabric"]
FY_ORDER = [2023, 2024, 2025, 2026, 2027]
FY_IDX = {fy: i for i, fy in enumerate(FY_ORDER)}


# ---------------------------------------------------------------------------
def fiscal_year(d):
    return d.year + 1 if d.month >= 2 else d.year


def fiscal_quarter(d):
    return ((d.month - 2) % 12) // 3 + 1


def fiscal_month_number(d):
    return (d.month - 2) % 12 + 1


def month_iter(start, end):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield dt.date(y, m, 1)
        m += 1
        if m == 13:
            m, y = 1, y + 1


def month_end(d):
    if d.month == 12:
        return dt.date(d.year, 12, 31)
    return dt.date(d.year, d.month + 1, 1) - dt.timedelta(days=1)


def date_key(d):
    return d.year * 10000 + d.month * 100 + d.day


def dkey_to_date(k):
    return dt.date(k // 10000, (k // 100) % 100, k % 100)


def shift_month(d, delta):
    idx = d.year * 12 + (d.month - 1) + delta
    return dt.date(idx // 12, idx % 12 + 1, 1)


def money(x):
    return int(round(x))


# ---------------------------------------------------------------------------
# DimDate
# ---------------------------------------------------------------------------
dim_date = []
_d = dt.date(2022, 2, 1)
while _d <= CALENDAR_END:
    fy = fiscal_year(_d)
    is_actual = _d <= ACTUALS_END
    dim_date.append({
        "DateKey": date_key(_d), "Date": _d.isoformat(), "Year": _d.year,
        "Quarter": f"Q{(_d.month - 1) // 3 + 1}", "MonthNumber": _d.month,
        "MonthName": _d.strftime("%B"), "MonthShort": _d.strftime("%b"),
        "MonthYear": _d.strftime("%b %Y"), "YearMonthSort": _d.year * 100 + _d.month,
        "DayOfWeek": _d.isoweekday(), "DayName": _d.strftime("%A"),
        "IsWeekend": 1 if _d.isoweekday() >= 6 else 0,
        "FiscalYear": fy, "FiscalYearLabel": f"FY{fy}",
        "FiscalQuarter": fiscal_quarter(_d), "FiscalQuarterLabel": f"FY{fy} Q{fiscal_quarter(_d)}",
        "FiscalMonthNumber": fiscal_month_number(_d), "FiscalMonthLabel": _d.strftime("%b %Y"),
        "FiscalWeek": int(_d.strftime("%W")) + 1,
        "IsInActualsScope": 1 if is_actual else 0,
        "IsForecastPeriod": 0 if is_actual else 1,
        "IsCurrentFiscalYear": 1 if (fy == 2027 and is_actual) else 0,
        "IsLastCompleteFiscalYear": 1 if fy == 2026 else 0,
    })
    _d += dt.timedelta(days=1)

dim_region = []
for i, (region, terr, country, iso, vp, rls, w) in enumerate(TERRITORIES, start=1):
    dim_region.append({"RegionKey": i, "Region": region,
                       "RegionSort": ["North America", "EMEA", "APAC", "LATAM"].index(region) + 1,
                       "Territory": terr, "Country": country, "CountryCode": iso,
                       "RegionalVp": vp, "RlsPrincipal": rls, "TerritoryWeight": round(w, 4)})

dim_channel = [{"ChannelKey": i, "Channel": n, "ChannelType": t, "IsDirect": d_, "ChannelSort": i}
               for i, (n, t, d_, _w) in enumerate(CHANNELS, start=1)]

dim_segment = [{"SegmentKey": i, "Segment": n, "SegmentTier": tier, "TargetMarginPct": tgt, "SegmentSort": i}
               for i, (n, tier, tgt, _s, _c, _a, _cw) in enumerate(SEGMENTS, start=1)]

dim_promotion = [{"PromotionKey": i, "PromotionCode": c, "PromotionName": n, "PromotionType": t,
                  "PromotionDepthPct": depth, "PromotionSort": i}
                 for i, (c, n, t, depth) in enumerate(PROMOTIONS, start=1)]

# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------
dim_product = []
pid = 0
for cat, cfg in CATEGORIES.items():
    for sub in cfg["sub"]:
        n = 22 if sub == LEGACY_SUB else rng.randint(24, 30)
        for _ in range(n):
            pid += 1
            lo, hi = cfg["price"]
            list_price = round(rng.uniform(lo, hi), -2)
            if sub == LEGACY_SUB:
                stage, cost = "End of Life", list_price * (1 - 0.15)
            else:
                stage = rng.choices(["Growth", "Mature", "Launch"], [0.30, 0.55, 0.15])[0]
                cost = list_price * (1 - cfg["margin"] * rng.uniform(0.95, 1.05))
            cost *= 0.93  # net-of-expected-discount cost basis -> listed margin is realised on net revenue
            dim_product.append({
                "ProductKey": pid, "SKU": f"{cat[:2].upper()}-{sub[:3].upper()}-{pid:04d}",
                "ProductName": f"{rng.choice(PRODUCT_NOUN)} {rng.choice(PRODUCT_KIND)} {rng.randint(100, 990)}",
                "Category": cat, "SubCategory": sub, "ProductFamily": f"{cat} - {sub}",
                "LifecycleStage": stage, "ListPrice": money(list_price), "StandardCost": money(cost),
                "LaunchDate": (dt.date(2019, 1, 1) + dt.timedelta(days=rng.randint(0, 2400))).isoformat(),
                "IsActive": 1, "StrategicFlag": 1 if cat == "Cloud Subscriptions" else 0,
            })
prod_by_cat = defaultdict(list)
for p in dim_product:
    prod_by_cat[p["Category"]].append(p)
prod_all_by_price = sorted(dim_product, key=lambda p: p["ListPrice"])
cat_by_pk = {p["ProductKey"]: p["Category"] for p in dim_product}


def cost_inflation(fy):
    idx = FY_IDX[fy]
    return {c: (1 + r) ** idx for c, r in COST_INFLATION.items()}
legacy_products = [p for p in dim_product if p["SubCategory"] == LEGACY_SUB]
categories_list = list(CATEGORIES.keys())

# ---------------------------------------------------------------------------
# Salespeople
# ---------------------------------------------------------------------------
rep_names = rng.sample([f"{f} {l}" for f in FIRST_NAMES for l in LAST_NAMES], 140)
dim_salesperson, rep_by_region = [], defaultdict(list)
for i, name in enumerate(rep_names, start=1):
    region = rng.choices(TERRITORIES, weights=[t[6] for t in TERRITORIES])[0][0]
    role = rng.choices(["Account Executive", "Senior Account Executive", "Account Manager", "Sales Engineer"],
                       [0.52, 0.24, 0.18, 0.06])[0]
    hire = dt.date(2016, 1, 1) + dt.timedelta(days=rng.randint(0, 3300))
    rec = {"SalespersonKey": i, "EmployeeID": f"AE{1000 + i}", "SalespersonName": name, "Role": role,
           "ManagerName": rng.choice(["D. Whitfield", "S. Okafor", "H. Tanabe", "M. Duarte"]),
           "HomeTerritory": rng.choice([t for t in TERRITORIES if t[0] == region])[1],
           "Region": region, "HireDate": hire.isoformat(),
           "AnnualQuota": money(rng.uniform(650_000, 1_650_000) * (1.15 if region == "North America" else 1.0)),
           "UPN": f"{name.split()[0].lower()}.{name.split()[1].lower()}@aureliaglobal.com", "IsActive": 1}
    dim_salesperson.append(rec)
    rep_by_region[region].append(rec)

# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------
acq_start = dt.date(2020, 2, 1)
acq_span = (dt.date(2026, 10, 1) - acq_start).days
dim_customer = []
for i in range(1, sum(s[4] for s in SEGMENTS) + 1):
    seg = rng.choices([s[0] for s in SEGMENTS], weights=[s[3] for s in SEGMENTS])[0]
    region = rng.choices(list(REGION_SHARE), weights=[REGION_SHARE[r][2] for r in REGION_SHARE])[0]
    terr = rng.choices([t for t in TERRITORIES if t[0] == region],
                       weights=[t[6] for t in TERRITORIES if t[0] == region])[0]
    acq = acq_start + dt.timedelta(days=int(acq_span * (rng.random() ** 0.85)))
    name = f"{rng.choice(COMPANY_A)} {rng.choice(COMPANY_B)}"
    affinity = rng.lognormvariate(0, 0.85)
    dim_customer.append({
        "CustomerKey": i, "CustomerID": f"C{100000 + i}", "CustomerName": name, "AccountName": name,
        "Segment": seg, "SegmentKey": next(k for k, s in enumerate(SEGMENTS, start=1) if s[0] == seg),
        "Industry": rng.choice(INDUSTRIES), "AcquisitionDate": acq.isoformat(),
        "CustomerType": rng.choices(["New Logo", "Expansion", "Reactivated"], [0.58, 0.34, 0.08])[0],
        "AcquisitionChannel": rng.choices([c[0] for c in CHANNELS], weights=[c[3] for c in CHANNELS])[0],
        "EmployeeBand": {"Enterprise": "10,000+", "Mid-Market": "1,000-9,999",
                         "SMB": "1-249", "Public Sector": "1,000-9,999"}[seg],
        "IsStrategic": 1 if (seg == "Enterprise" and rng.random() < 0.35) else 0,
        "HomeCountry": terr[2], "HomeRegion": region, "HomeTerritory": terr[1],
        "AccountOwner": rng.choice(rep_by_region[region])["SalespersonName"],
        "_acq": acq, "_affinity": affinity,
    })

# Dormancy process (annual hazard) drives the retention narrative
DORMANCY = {2023: 0.050, 2024: 0.070, 2025: 0.095, 2026: 0.120, 2027: 0.140}
for c in dim_customer:
    med_aff = c["_affinity"] < 0.55
    dormant = None
    for fy in (2023, 2024, 2025, 2026, 2027):
        hazard = DORMANCY[fy] * (1.55 if c["Segment"] == "Mid-Market" else 1.0) * (1.5 if med_aff else 1.0)
        if rng.random() < min(0.9, hazard):
            dormant = dt.date(fy if fy < 2027 else 2027, 2, 1)
            break
    c["_dormant"] = dormant

seg_affinity = {s[0]: s[5] for s in SEGMENTS}
region_customers = defaultdict(list)
for c in dim_customer:
    region_customers[c["HomeRegion"]].append(c)

# ---------------------------------------------------------------------------
# Sales simulation (fill-to-plan per region / month)
# ---------------------------------------------------------------------------
line_rows, order_pool = [], []
order_key = 0
line_key = 0

for m in month_iter(ACTUALS_START, ACTUALS_END):
    fy = fiscal_year(m)
    idx = FY_IDX[fy]
    season = SEASONALITY[fiscal_month_number(m) - 1]
    season_sum = sum(SEASONALITY[:10]) if fy == 2027 else sum(SEASONALITY)
    monthly_target = FY_TARGET[fy] * season / season_sum
    me = month_end(m)
    for region, share in REGION_SHARE.items():
        region_target = monthly_target * share[idx]
        eligible = [c for c in region_customers[region]
                    if c["_acq"] < m and (c["_dormant"] is None or c["_dormant"] > m)]
        if not eligible:
            continue
        weights = [c["_affinity"] * seg_affinity[c["Segment"]] for c in eligible]
        draws = rng.choices(eligible, weights=weights, k=max(50, len(eligible) // 2))
        revenue, di = 0.0, 0
        while revenue < region_target:
            if di >= len(draws):
                draws = rng.choices(eligible, weights=weights, k=50)
                di = 0
            cust = draws[di]
            di += 1
            seg_row = next(s for s in SEGMENTS if s[0] == cust["Segment"])
            channel = rng.choices(list(seg_row[6]), weights=list(seg_row[6].values()))[0]
            channel_key = next(i for i, ch in enumerate(CHANNELS, start=1) if ch[0] == channel)
            region_key = TERRITORIES.index(next(t for t in TERRITORIES if t[1] == cust["HomeTerritory"])) + 1
            rep = rng.choice(rep_by_region[region])
            need = region_target - revenue
            order_value = min(need, SEG_BASE_ORDER[cust["Segment"]] * rng.lognormvariate(0, 0.45))
            if order_value < 300:
                break
            order_key += 1
            order_no = f"AG-{fy}-{order_key:06d}"
            order_date = m + dt.timedelta(days=rng.randint(0, (me - m).days))
            deal_type = rng.choices(["New", "Expansion", "Renewal"], [0.27, 0.41, 0.32])[0]
            promo_p = [0.16, 0.20, 0.26, 0.31, 0.35][idx]
            promo = dim_promotion[0] if rng.random() > promo_p else rng.choice(dim_promotion[1:])
            n_lines = rng.randint(2, 6)
            inflation = cost_inflation(fy)
            remaining, order_revenue, seen = order_value, 0.0, set()
            for ln in range(n_lines):
                if remaining <= 250:
                    break
                # budget this line so the order lands on its target value
                budget = remaining * (rng.uniform(0.45, 0.95) if ln < n_lines - 1 else 1.0)
                # category mix follows the designed share curve; the SKU inside the
                # category is chosen closest to the line budget so the order lands near plan
                cat = rng.choices(categories_list,
                                  weights=[CATEGORIES[c]["share"][idx] for c in categories_list])[0]
                pool = prod_by_cat[cat]
                if cat == "Hardware" and rng.random() < 0.30:
                    pool = legacy_products
                nearest = sorted(pool, key=lambda p: abs(p["ListPrice"] - budget))[:5]
                prod = rng.choice(nearest)
                if prod["ProductKey"] in seen and len(seen) < 12:
                    continue
                seen.add(prod["ProductKey"])
                qty_lo, qty_hi = CATEGORIES[prod["Category"]]["qty"]
                qty = max(1, min(qty_hi, int(budget // max(1, prod["ListPrice"]))))
                gross = prod["ListPrice"] * qty
                base_disc = {"Direct Enterprise": 0.062, "Partner Reseller": 0.108,
                             "Inside Sales": 0.081, "Digital Self-Serve": 0.021}[channel]
                creep = [0.0, 0.011, 0.024, 0.036, 0.045][idx]
                dampen = 0.45 if prod["Category"] in ("Managed Services", "Support & Maintenance") else 1.0
                disc = (base_disc + creep + promo["PromotionDepthPct"] * 0.55 + rng.gauss(0, 0.012)) * dampen
                if cust["Segment"] == "Enterprise" and channel == "Direct Enterprise":
                    disc += 0.018
                if prod["LifecycleStage"] == "End of Life":
                    disc += 0.05
                disc = max(0.0, min(0.62, disc))
                discount_amt = gross * disc
                net = gross - discount_amt
                cost = prod["StandardCost"] * qty * inflation[prod["Category"]]
                line_key += 1
                line_rows.append({
                    "SalesLineKey": line_key, "OrderKey": order_key, "OrderNumber": order_no,
                    "OrderDateKey": date_key(order_date), "CustomerKey": cust["CustomerKey"],
                    "ProductKey": prod["ProductKey"], "SalespersonKey": rep["SalespersonKey"],
                    "RegionKey": region_key, "ChannelKey": channel_key,
                    "PromotionKey": promo["PromotionKey"], "Quantity": qty,
                    "UnitListPrice": prod["ListPrice"], "GrossListAmount": money(gross),
                    "DiscountAmount": money(discount_amt), "NetRevenue": money(net),
                    "ProductCost": money(cost),
                    "FreightCost": money(net * (0.024 if prod["Category"] == "Hardware" else 0.009)),
                    "PromoInvestment": money(net * (0.05 if promo["PromotionKey"] != 1 else 0.0)),
                    "DealType": deal_type, "FiscalYear": fy,
                })
                order_revenue += net
                remaining -= net
            if order_revenue <= 0:
                continue
            revenue += order_revenue
            order_pool.append({
                "OrderKey": order_key, "OrderNumber": order_no,
                "CreatedDateKey": date_key(max(ACTUALS_START, order_date - dt.timedelta(days=rng.randint(14, 120)))),
                "ClosedDateKey": date_key(order_date), "OrderDate": order_date,
                "CustomerKey": cust["CustomerKey"], "SalespersonKey": rep["SalespersonKey"],
                "RegionKey": region_key, "ChannelKey": channel_key,
                "Amount": money(order_revenue), "FiscalYear": fy,
            })

# ---------------------------------------------------------------------------
# Calibrate COGS to the planned gross-margin curve
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Margin calibration: reproduce the finance plan's blended GM path while keeping a
# realistic category spread (cost escalation + discount depth are what move it).
# ---------------------------------------------------------------------------
CAT_GM_OFFSET = {"Cloud Subscriptions": 0.14, "Enterprise Software": 0.27,
                 "Support & Maintenance": 0.21, "Managed Services": -0.20, "Hardware": -0.28}
cat_of_line = cat_by_pk
for fy in FY_ORDER:
    fy_rows = [r for r in line_rows if r["FiscalYear"] == fy]
    if not fy_rows:
        continue
    rev_by_cat = defaultdict(float)
    cost_by_cat = defaultdict(float)
    for r in fy_rows:
        c = cat_of_line[r["ProductKey"]]
        rev_by_cat[c] += r["NetRevenue"]
        cost_by_cat[c] += r["ProductCost"]
    total_rev = sum(rev_by_cat.values())
    if not total_rev:
        continue
    shares = {c: rev_by_cat[c] / total_rev for c in rev_by_cat}
    weighted_offset = sum(shares[c] * CAT_GM_OFFSET.get(c, 0.0) for c in shares)
    scale = {}
    for c, rev in rev_by_cat.items():
        realised = 1 - cost_by_cat[c] / rev if rev else 0
        target = FY_TARGET_GM[fy] + (CAT_GM_OFFSET.get(c, 0.0) - weighted_offset)
        target = max(0.02, min(0.9, target))
        scale[c] = (1 - target) / (1 - realised) if realised < 0.99 else 1.0
    for r in fy_rows:
        r["ProductCost"] = money(r["ProductCost"] * scale[cat_of_line[r["ProductKey"]]])

gp_by_fy, rev_by_fy = defaultdict(float), defaultdict(float)
for r in line_rows:
    rev_by_fy[r["FiscalYear"]] += r["NetRevenue"]
    gp_by_fy[r["FiscalYear"]] += r["NetRevenue"] - r["ProductCost"]
realised_gm = {fy: round(gp_by_fy[fy] / rev_by_fy[fy] * 100, 2) for fy in FY_ORDER if rev_by_fy[fy]}
print("\nRealised gross margin %:", realised_gm)
print("Plan gross margin %:    ", {fy: round(v * 100, 1) for fy, v in FY_TARGET_GM.items()})

# ---------------------------------------------------------------------------
# Opportunities (pipeline, funnel, win rate, velocity)
# ---------------------------------------------------------------------------
won_by_key = defaultdict(float)
won_cnt = defaultdict(int)
for o in order_pool:
    k = (o["OrderDate"].replace(day=1), o["RegionKey"], o["ChannelKey"])
    won_by_key[k] += o["Amount"]
    won_cnt[k] += 1

opportunity_rows = []
opp_key = 0
P_WON, P_LOST = 0.27, 0.51
for m in month_iter(dt.date(2024, 2, 1), ACTUALS_END):
    fy = fiscal_year(m)
    for region_key in range(1, len(dim_region) + 1):
        region = dim_region[region_key - 1]["Region"]
        for channel_key, ch in enumerate(CHANNELS, start=1):
            won_rev = won_by_key.get((m, region_key, channel_key), 0.0)
            n_won = won_cnt.get((m, region_key, channel_key), 0)
            if n_won == 0 and rng.random() > 0.2:
                continue
            for _ in range(max(1, int(round(n_won / P_WON)))):
                opp_key += 1
                roll = rng.random()
                is_won, is_lost = roll < P_WON, P_WON <= roll < P_WON + P_LOST
                base_amt = (won_rev / max(1, n_won)) if n_won else 22_000 * (1.4 if ch[0] == "Direct Enterprise" else 1.0)
                amt = base_amt * rng.lognormvariate(0, 0.45)
                created = m - dt.timedelta(days=rng.randint(1, 150))
                if is_won:
                    closed, status, stage = m + dt.timedelta(days=rng.randint(0, (month_end(m) - m).days)), "Won", "Closed Won"
                elif is_lost:
                    closed, status, stage = m + dt.timedelta(days=rng.randint(0, (month_end(m) - m).days)), "Lost", "Closed Lost"
                else:
                    closed, status = None, "Open"
                    stage = rng.choices(["Qualified", "Proposal", "Negotiation"], [0.42, 0.36, 0.22])[0]
                if closed and closed > ACTUALS_END:
                    closed = ACTUALS_END
                if status == "Open" and m < shift_month(ACTUALS_END, -5):
                    # aged out: an opportunity cannot stay open indefinitely
                    status, stage = "Lost", "Closed Lost"
                    closed = min(ACTUALS_END, m + dt.timedelta(days=rng.randint(60, 150)))
                expected = closed or min(CALENDAR_END, ACTUALS_END + dt.timedelta(days=rng.randint(5, 95)))
                cust_pool = region_customers[region]
                opportunity_rows.append({
                    "OpportunityKey": opp_key, "OpportunityNumber": f"OPP-{opp_key:06d}",
                    "CreatedDateKey": date_key(created),
                    "ClosedDateKey": date_key(closed) if closed else "",
                    "ExpectedCloseDateKey": date_key(expected),
                    "CustomerKey": rng.choice(cust_pool)["CustomerKey"],
                    "SalespersonKey": rng.choice(rep_by_region[region])["SalespersonKey"],
                    "RegionKey": region_key, "ChannelKey": channel_key,
                    "ProductKey": rng.choice(prod_by_cat[rng.choice(categories_list)])["ProductKey"],
                    "Stage": stage,
                    "StageOrder": {"Prospecting": 1, "Qualified": 2, "Proposal": 3, "Negotiation": 4,
                                   "Closed Won": 5, "Closed Lost": 0}[stage],
                    "Status": status, "Amount": money(amt),
                    "Probability": {"Qualified": 0.30, "Proposal": 0.50, "Negotiation": 0.72}.get(
                        stage, 1.0 if status == "Won" else 0.0),
                    "CycleDays": max(0, ((closed or ACTUALS_END) - created).days),
                    "LossReason": "" if status != "Lost" else rng.choices(
                        ["Price / Discount", "Competitor", "No Decision", "Budget Pulled", "Product Gap"],
                        [0.38, 0.26, 0.18, 0.11, 0.07])[0],
                    "ForecastCategory": ("Won" if status == "Won" else "Lost" if status == "Lost" else
                                         {"Qualified": "Pipeline", "Proposal": "Best Case",
                                          "Negotiation": "Commit"}[stage]),
                    "FiscalYear": fiscal_year(closed or expected),
                })

# ---------------------------------------------------------------------------
# Returns
# ---------------------------------------------------------------------------
return_rows = []
rid = 0
for r in line_rows:
    prob = {"Hardware": 0.075, "Managed Services": 0.045, "Enterprise Software": 0.022,
            "Cloud Subscriptions": 0.014, "Support & Maintenance": 0.019}[cat_by_pk[r["ProductKey"]]]
    if rng.random() > prob:
        continue
    rid += 1
    ret_date = min(ACTUALS_END, dkey_to_date(r["OrderDateKey"]) + dt.timedelta(days=rng.randint(5, 120)))
    pct = rng.choices([1.0, 0.5, 0.25], [0.55, 0.30, 0.15])[0]
    return_rows.append({
        "ReturnKey": rid, "ReturnDateKey": date_key(ret_date), "SalesLineKey": r["SalesLineKey"],
        "OrderNumber": r["OrderNumber"], "CustomerKey": r["CustomerKey"], "ProductKey": r["ProductKey"],
        "RegionKey": r["RegionKey"], "ChannelKey": r["ChannelKey"],
        "ReturnQuantity": max(1, int(round(r["Quantity"] * pct))),
        "ReturnAmount": money(r["NetRevenue"] * pct),
        "ReturnReason": rng.choice(["Defective Unit", "Wrong Configuration", "Late Delivery",
                                    "Order Error", "Contract Dispute", "Downgrade / Right-Size"]),
        "IsWarrantyClaim": 1 if rng.random() < 0.42 else 0,
        "FiscalYear": fiscal_year(ret_date),
    })

# ---------------------------------------------------------------------------
# Forecast (Budget vs Latest Estimate at territory x channel x month)
# ---------------------------------------------------------------------------
actual_by_key = defaultdict(float)
for o in order_pool:
    actual_by_key[(o["OrderDate"].replace(day=1), o["RegionKey"], o["ChannelKey"])] += o["Amount"]

forecast_rows = []
fid = 0
chan_w = {c[0]: c[3] for c in CHANNELS}
for m in month_iter(dt.date(2023, 2, 1), ACTUALS_END):
    fy = fiscal_year(m)
    idx = FY_IDX[fy]
    fm = fiscal_month_number(m)
    season_sum = sum(SEASONALITY[:10]) if fy == 2027 else sum(SEASONALITY)
    for region_key, reg_row in enumerate(dim_region, start=1):
        for channel_key, ch in enumerate(CHANNELS, start=1):
            # Budget: last year's actual for the same cell x planned growth (how budgets are really built)
            plan_cell = (FY_TARGET[fy] * SEASONALITY[fm - 1] / season_sum
                         * REGION_SHARE[reg_row["Region"]][idx] * reg_row["TerritoryWeight"]
                         * chan_w[ch[0]])
            prior_fy_actual = actual_by_key.get((dt.date(m.year - 1, m.month, 1), region_key, channel_key))
            growth_plan = {2023: 0.20, 2024: 0.145, 2025: 0.075, 2026: 0.030, 2027: 0.025}[fy]
            budget = ((prior_fy_actual * (1 + growth_plan)) if prior_fy_actual else plan_cell) * rng.gauss(1.0, 0.02)
            # Latest Estimate: issued pre-close from prior-year seasonality + 3-month run rate
            prior_year = actual_by_key.get((dt.date(m.year - 1, m.month, 1), region_key, channel_key))
            trail = [actual_by_key.get((shift_month(m, -k), region_key, channel_key)) for k in (1, 2, 3)]
            trail = [x for x in trail if x]
            lookback = prior_year if prior_year else (sum(trail) / len(trail) if trail else plan_cell)
            bias = {2023: 0.010, 2024: 0.025, 2025: 0.045, 2026: 0.070, 2027: 0.080}[fy]
            if reg_row["Region"] == "APAC":
                bias *= 1.9
            latest = lookback * (1 + bias) * rng.gauss(1.0, 0.11)
            for version, amt in (("Budget", budget), ("Latest Estimate", latest)):
                if amt <= 0:
                    continue
                fid += 1
                forecast_rows.append({"ForecastKey": fid, "FiscalMonthKey": date_key(m), "FiscalYear": fy,
                                      "Version": version, "RegionKey": region_key, "ChannelKey": channel_key,
                                      "ForecastAmount": money(max(0, amt))})

# ---------------------------------------------------------------------------
# Customer activity
# ---------------------------------------------------------------------------
activity_rows = []
aid = 0
orders_by_cust_month = defaultdict(int)
last_order_by_cust = {}
for o in order_pool:
    orders_by_cust_month[(o["CustomerKey"], o["OrderDate"].replace(day=1))] += 1
    last_order_by_cust[o["CustomerKey"]] = max(last_order_by_cust.get(o["CustomerKey"], dt.date(2000, 1, 1)),
                                               o["OrderDate"])

for c in dim_customer:
    end = c["_dormant"] - dt.timedelta(days=1) if c["_dormant"] else ACTUALS_END
    for m in month_iter(max(c["_acq"], ACTUALS_START), end):
        if rng.random() > 0.42:
            continue
        aid += 1
        fy = fiscal_year(m)
        orders = orders_by_cust_month.get((c["CustomerKey"], m), 0)
        csat_bias = 0.0
        if c["Segment"] == "Mid-Market" and c["HomeRegion"] == "EMEA" and fy >= 2025:
            csat_bias = -0.55 - 0.12 * (fy - 2025)
        if c["Segment"] == "SMB" and fy >= 2026:
            csat_bias -= 0.22
        csat = min(5.0, max(1.0, rng.gauss(4.18 + csat_bias - (0.35 if orders == 0 else 0), 0.55)))
        tickets = rng.choices([0, 1, 2, 3, 4, 6], [0.42, 0.27, 0.15, 0.08, 0.05, 0.03])[0]
        if csat_bias < -0.5:
            tickets += 1
        last = last_order_by_cust.get(c["CustomerKey"])
        days_since = (month_end(m) - last).days if last and last <= month_end(m) else 999
        activity_rows.append({
            "ActivityKey": aid, "MonthDateKey": date_key(m), "CustomerKey": c["CustomerKey"],
            "WebSessions": max(0, int(rng.gauss(14 if orders else 7, 6))),
            "SupportTickets": tickets,
            "AvgResolutionHours": round(max(1.0, rng.gauss(26 + (12 if csat_bias < -0.5 else 0), 8)), 1),
            "CSATScore": round(csat, 2), "DaysSinceLastOrder": min(days_since, 999),
            "IsChurnEvent": 1 if (c["_dormant"] and m == c["_dormant"]) else 0,
            "FiscalYear": fy,
        })

# ---------------------------------------------------------------------------
# Customer snapshots: RFM, CLV, churn risk
# ---------------------------------------------------------------------------
snap = defaultdict(lambda: {"rev": 0.0, "orders": 0, "last": None, "first": None, "gp": 0.0,
                            "sessions": 0, "tickets": 0, "csat": [], "fy_rev": defaultdict(float)})
for r in line_rows:
    od = dkey_to_date(r["OrderDateKey"])
    s = snap[r["CustomerKey"]]
    s["rev"] += r["NetRevenue"]
    s["gp"] += r["NetRevenue"] - r["ProductCost"]
    s["fy_rev"][fiscal_year(od)] += r["NetRevenue"]
for o in order_pool:
    s = snap[o["CustomerKey"]]
    s["orders"] += 1
    s["first"] = o["OrderDate"] if s["first"] is None else min(s["first"], o["OrderDate"])
    s["last"] = o["OrderDate"] if s["last"] is None else max(s["last"], o["OrderDate"])
for a in activity_rows:
    s = snap[a["CustomerKey"]]
    s["sessions"] += a["WebSessions"]
    s["tickets"] += a["SupportTickets"]
    s["csat"].append(a["CSATScore"])

active = [c for c in dim_customer if snap[c["CustomerKey"]]["rev"] > 0]
rev_sorted = sorted(snap[c["CustomerKey"]]["rev"] for c in active)
freq_sorted = sorted(snap[c["CustomerKey"]]["orders"] for c in active)
rec_sorted = sorted((ACTUALS_END - snap[c["CustomerKey"]]["last"]).days for c in active if snap[c["CustomerKey"]]["last"])


def quintile(value, sorted_vals, invert=False):
    if not sorted_vals:
        return 3
    pos = sum(1 for v in sorted_vals if v < value) / len(sorted_vals)
    score = min(5, max(1, int(pos * 5) + 1))
    return 6 - score if invert else score


for c in dim_customer:
    s = snap[c["CustomerKey"]]
    recency = (ACTUALS_END - s["last"]).days if s["last"] else 999
    tenure = max(1.0, (ACTUALS_END - c["_acq"]).days / 30.44)
    aov = s["rev"] / s["orders"] if s["orders"] else 0
    freq_per_year = s["orders"] / (tenure / 12) if s["orders"] else 0
    gm = s["gp"] / s["rev"] if s["rev"] else 0
    lifespan = min(8.0, max(1.5, 12.0 - recency / 90.0))
    csat_avg = sum(s["csat"]) / len(s["csat"]) if s["csat"] else 4.0
    risk = min(45.0, recency / 8.0) + (18 if csat_avg < 3.9 else 0)
    risk += min(18, s["tickets"] * 0.35)
    risk += 12 if s["fy_rev"].get(2026, 0) < s["fy_rev"].get(2025, 0) * 0.85 else 0
    c.update({
        "SnapshotRevenue": money(s["rev"]), "SnapshotOrders": s["orders"],
        "SnapshotGrossProfit": money(s["gp"]), "SnapshotAOV": money(aov),
        "SnapshotRecencyDays": recency, "SnapshotTenureMonths": round(tenure, 1),
        "SnapshotSessions": s["sessions"], "SnapshotTickets": s["tickets"],
        "SnapshotCSAT": round(csat_avg, 2),
        "RecencyScore": (5 if recency <= 30 else 4 if recency <= 90 else 3 if recency <= 180
                         else 2 if recency <= 365 else 1) if s["last"] else 1,
        "FrequencyScore": (5 if s["orders"] >= 15 else 4 if s["orders"] >= 9 else 3 if s["orders"] >= 5
                           else 2 if s["orders"] >= 2 else 1),
        "MonetaryScore": quintile(s["rev"], rev_sorted),
        "CLVHistoric": money(s["rev"] * gm),
        "CLVForecast": money(aov * max(0.4, freq_per_year) * lifespan * max(0.15, gm)),
        "ChurnRiskScore": round(min(99.0, risk), 1),
        "ChurnRiskBand": "Critical" if risk >= 70 else "High" if risk >= 50 else "Medium" if risk >= 30 else "Low",
        "CohortMonth": c["_acq"].replace(day=1).isoformat(),
        "FirstOrderDate": s["first"].isoformat() if s["first"] else "",
        "LastOrderDate": s["last"].isoformat() if s["last"] else "",
        "IsActiveAccount": 1 if recency <= 365 else 0,
    })

RFM_NAMES = {(5, 5, 5): "Champions", (4, 5, 4): "Champions", (5, 4, 5): "Champions",
             (4, 4, 4): "Loyal Customers", (4, 4, 5): "Loyal Customers", (5, 4, 4): "Loyal Customers",
             (3, 4, 4): "Potential Loyalist", (4, 3, 3): "Potential Loyalist", (3, 3, 3): "Need Attention",
             (5, 1, 1): "New Customers", (5, 2, 2): "New Customers", (5, 1, 2): "New Customers",
             (2, 5, 5): "Cannot Lose Them", (2, 4, 5): "Cannot Lose Them", (2, 5, 4): "Cannot Lose Them",
             (2, 3, 3): "At Risk", (2, 2, 2): "At Risk", (1, 5, 5): "Cannot Lose Them",
             (1, 3, 3): "Hibernating", (1, 2, 2): "Hibernating", (1, 1, 1): "Lost", (1, 1, 2): "Lost"}
def rfm_bucket(c):
    if c["SnapshotRevenue"] == 0:
        return "Prospect / No Revenue"
    r, f, m = c["RecencyScore"], c["FrequencyScore"], c["MonetaryScore"]
    if r >= 4 and f >= 4:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 2:
        return "New / Promising"
    if r <= 2 and m >= 4:
        return "Cannot Lose Them"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r <= 2:
        return "Hibernating"
    if f <= 2:
        return "Need Attention"
    return "Potential Loyalist"


for c in dim_customer:
    c["RFMSegment"] = rfm_bucket(c)
    c["RFMScore"] = f"{c['RecencyScore']}{c['FrequencyScore']}{c['MonetaryScore']}"

# ABC classification
prod_rev, prod_gp = defaultdict(float), defaultdict(float)
for r in line_rows:
    prod_rev[r["ProductKey"]] += r["NetRevenue"]
    prod_gp[r["ProductKey"]] += r["NetRevenue"] - r["ProductCost"]
total_prod_rev = sum(prod_rev.values()) or 1
cum = 0.0
for p in sorted(dim_product, key=lambda x: -prod_rev[x["ProductKey"]]):
    cum += prod_rev[p["ProductKey"]]
    share = cum / total_prod_rev
    p["ABCClass"] = "A" if share <= 0.80 else "B" if share <= 0.95 else "C"
    p["LifetimeRevenue"] = money(prod_rev[p["ProductKey"]])
    p["LifetimeGrossProfit"] = money(prod_gp[p["ProductKey"]])

# ---------------------------------------------------------------------------
# Write CSVs
# ---------------------------------------------------------------------------
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(DOC_DIR, exist_ok=True)


def write_csv(name, rows, fields):
    path = os.path.join(DATA_DIR, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"  {name:32s} {len(rows):>8,} rows  {os.path.getsize(path)/1e6:6.2f} MB")


print("Writing extracts:")
write_csv("DimDate.csv", dim_date, ["DateKey", "Date", "Year", "Quarter", "MonthNumber", "MonthName",
                                    "MonthShort", "MonthYear", "YearMonthSort", "DayOfWeek", "DayName",
                                    "IsWeekend", "FiscalYear", "FiscalYearLabel", "FiscalQuarter",
                                    "FiscalQuarterLabel", "FiscalMonthNumber", "FiscalMonthLabel",
                                    "FiscalWeek", "IsInActualsScope", "IsForecastPeriod",
                                    "IsCurrentFiscalYear", "IsLastCompleteFiscalYear"])
write_csv("DimRegion.csv", dim_region, ["RegionKey", "Region", "RegionSort", "Territory", "Country",
                                        "CountryCode", "RegionalVp", "RlsPrincipal", "TerritoryWeight"])
write_csv("DimChannel.csv", dim_channel, ["ChannelKey", "Channel", "ChannelType", "IsDirect", "ChannelSort"])
write_csv("DimSegment.csv", dim_segment, ["SegmentKey", "Segment", "SegmentTier", "TargetMarginPct", "SegmentSort"])
write_csv("DimPromotion.csv", dim_promotion, ["PromotionKey", "PromotionCode", "PromotionName",
                                              "PromotionType", "PromotionDepthPct", "PromotionSort"])
write_csv("DimProduct.csv", dim_product, ["ProductKey", "SKU", "ProductName", "Category", "SubCategory",
                                          "ProductFamily", "LifecycleStage", "ListPrice", "StandardCost",
                                          "LaunchDate", "IsActive", "StrategicFlag", "ABCClass",
                                          "LifetimeRevenue", "LifetimeGrossProfit"])
write_csv("DimCustomer.csv", [{k: v for k, v in c.items() if not k.startswith("_")} for c in dim_customer],
          ["CustomerKey", "CustomerID", "CustomerName", "AccountName", "Segment", "SegmentKey", "Industry",
           "AcquisitionDate", "CustomerType", "AcquisitionChannel", "EmployeeBand", "IsStrategic",
           "HomeCountry", "HomeRegion", "HomeTerritory", "AccountOwner", "SnapshotRevenue",
           "SnapshotOrders", "SnapshotGrossProfit", "SnapshotAOV", "SnapshotRecencyDays",
           "SnapshotTenureMonths", "SnapshotSessions", "SnapshotTickets", "SnapshotCSAT",
           "RecencyScore", "FrequencyScore", "MonetaryScore", "RFMScore", "RFMSegment",
           "CLVHistoric", "CLVForecast", "ChurnRiskScore", "ChurnRiskBand", "CohortMonth",
           "FirstOrderDate", "LastOrderDate", "IsActiveAccount"])
write_csv("DimSalesperson.csv", dim_salesperson, ["SalespersonKey", "EmployeeID", "SalespersonName", "Role",
                                                  "ManagerName", "HomeTerritory", "Region", "HireDate",
                                                  "AnnualQuota", "UPN", "IsActive"])
write_csv("FactSales.csv", line_rows, ["SalesLineKey", "OrderKey", "OrderNumber", "OrderDateKey",
                                       "CustomerKey", "ProductKey", "SalespersonKey", "RegionKey",
                                       "ChannelKey", "PromotionKey", "Quantity", "UnitListPrice",
                                       "GrossListAmount", "DiscountAmount", "NetRevenue", "ProductCost",
                                       "FreightCost", "PromoInvestment", "DealType", "FiscalYear"])
write_csv("FactOrders.csv", [{k: v for k, v in o.items() if k not in ("OrderDate",)} for o in order_pool],
          ["OrderKey", "OrderNumber", "CreatedDateKey", "ClosedDateKey", "CustomerKey", "SalespersonKey",
           "RegionKey", "ChannelKey", "Amount", "FiscalYear"])
write_csv("FactOpportunity.csv", opportunity_rows,
          ["OpportunityKey", "OpportunityNumber", "CreatedDateKey", "ClosedDateKey", "ExpectedCloseDateKey",
           "CustomerKey", "SalespersonKey", "RegionKey", "ChannelKey", "ProductKey", "Stage", "StageOrder",
           "Status", "Amount", "Probability", "CycleDays", "LossReason", "ForecastCategory", "FiscalYear"])
write_csv("FactReturns.csv", return_rows, ["ReturnKey", "ReturnDateKey", "SalesLineKey", "OrderNumber",
                                           "CustomerKey", "ProductKey", "RegionKey", "ChannelKey",
                                           "ReturnQuantity", "ReturnAmount", "ReturnReason",
                                           "IsWarrantyClaim", "FiscalYear"])
write_csv("FactForecast.csv", forecast_rows, ["ForecastKey", "FiscalMonthKey", "FiscalYear", "Version",
                                              "RegionKey", "ChannelKey", "ForecastAmount"])
write_csv("FactCustomerActivity.csv", activity_rows, ["ActivityKey", "MonthDateKey", "CustomerKey",
                                                      "WebSessions", "SupportTickets", "AvgResolutionHours",
                                                      "CSATScore", "DaysSinceLastOrder", "IsChurnEvent",
                                                      "FiscalYear"])

# ---------------------------------------------------------------------------
# Summary facts for documentation
# ---------------------------------------------------------------------------
fy_metrics = {}
for fy in FY_ORDER:
    rows = [r for r in line_rows if r["FiscalYear"] == fy]
    rev = sum(r["NetRevenue"] for r in rows) or 1
    gp = sum(r["NetRevenue"] - r["ProductCost"] for r in rows)
    disc = sum(r["DiscountAmount"] for r in rows)
    gross = sum(r["GrossListAmount"] for r in rows) or 1
    orders = sum(1 for o in order_pool if o["FiscalYear"] == fy)
    fy_metrics[fy] = {"revenue": money(rev), "gross_profit": money(gp),
                      "gm_pct": round(gp / rev * 100, 2), "discount_pct": round(disc / gross * 100, 2),
                      "orders": orders, "lines": len(rows),
                      "aov": money(rev / orders) if orders else 0,
                      "units": sum(r["Quantity"] for r in rows)}


def ytd_revenue(fy):
    """Revenue for the first 10 fiscal months (Feb-Nov) of a fiscal year."""
    return sum(o["Amount"] for o in order_pool
               if fiscal_year(o["OrderDate"]) == fy and fiscal_month_number(o["OrderDate"]) <= 10)


growth = {}
for i, f in enumerate(FY_ORDER[1:], start=1):
    prev = FY_ORDER[i - 1]
    if f == 2027:
        growth[f] = round((ytd_revenue(2027) / ytd_revenue(2026) - 1) * 100, 2)
    else:
        growth[f] = round((fy_metrics[f]["revenue"] / fy_metrics[prev]["revenue"] - 1) * 100, 2)

region_fy = defaultdict(lambda: defaultdict(float))
for r in line_rows:
    region_fy[dim_region[r["RegionKey"] - 1]["Region"]][r["FiscalYear"]] += r["NetRevenue"]
region_out = {reg: {f: money(v) for f, v in sorted(d.items())} for reg, d in region_fy.items()}
region_target_check = {reg: {fy: money(FY_TARGET[fy] * (10 / 12 if fy == 2027 else 1)
                                      * REGION_SHARE[reg][FY_IDX[fy]])
                             for fy in FY_ORDER} for reg in REGION_SHARE}

cat_fy = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
for r in line_rows:
    c = cat_by_pk[r["ProductKey"]]
    cat_fy[c][r["FiscalYear"]][0] += r["NetRevenue"]
    cat_fy[c][r["FiscalYear"]][1] += r["NetRevenue"] - r["ProductCost"]
cat_out = {c: {f: {"revenue": money(v[0]), "gm_pct": round(v[1] / v[0] * 100, 2) if v[0] else 0}
               for f, v in sorted(d.items())} for c, d in cat_fy.items()}

cust_rev_desc = sorted((snap[c["CustomerKey"]]["rev"] for c in active), reverse=True)
prod_rev_desc = sorted(prod_rev.values(), reverse=True)
pareto_cust = round(sum(cust_rev_desc[:max(1, len(cust_rev_desc) // 5)]) / sum(cust_rev_desc) * 100, 1)
pareto_prod = round(sum(prod_rev_desc[:max(1, len(prod_rev_desc) // 5)]) / sum(prod_rev_desc) * 100, 1)

active_by_fy = defaultdict(set)
for o in order_pool:
    active_by_fy[o["FiscalYear"]].add(o["CustomerKey"])
active_ytd = defaultdict(set)
for o in order_pool:
    if fiscal_month_number(o["OrderDate"]) <= 10:
        active_ytd[o["FiscalYear"]].add(o["CustomerKey"])
retention = {}
for f in FY_ORDER[1:]:
    if f == 2027:
        prev, cur = active_ytd[2026], active_ytd[2027]   # comparable 10-month windows
    else:
        prev, cur = active_by_fy[f - 1], active_by_fy[f]
    retention[f] = round(len(prev & cur) / len(prev) * 100, 2) if prev else 0

# Forecast accuracy is measured at the forecast-owner grain: region x fiscal month,
# reported as WAPE (volume weighted) with MAPE and bias as supporting diagnostics.
region_of_key = {r["RegionKey"]: r["Region"] for r in dim_region}
act_rm = defaultdict(float)
for (m, rk, _ck), v in actual_by_key.items():
    act_rm[(date_key(m), region_of_key[rk])] += v
fc_rm = defaultdict(float)
for f in forecast_rows:
    fc_rm[(f["FiscalMonthKey"], region_of_key[f["RegionKey"]], f["Version"])] += f["ForecastAmount"]
fc_err = defaultdict(lambda: {"ape": [], "abs": 0.0, "bias": 0.0, "act": 0.0})
for (fk, reg, ver), amt in fc_rm.items():
    act = act_rm.get((fk, reg), 0.0)
    if act <= 0:
        continue
    for key in ((fiscal_year(dkey_to_date(fk)), ver), (fiscal_year(dkey_to_date(fk)), ver, reg)):
        d = fc_err[key]
        d["ape"].append(abs(amt - act) / act)
        d["abs"] += abs(amt - act)
        d["bias"] += amt - act
        d["act"] += act
forecast_out = {(f"{k[0]}|{k[1]}" if len(k) == 2 else f"{k[0]}|{k[1]}|{k[2]}"):
                {"wape_pct": round(d["abs"] / d["act"] * 100, 2) if d["act"] else 0,
                 "accuracy_pct": round(100 - d["abs"] / d["act"] * 100, 2) if d["act"] else 0,
                 "mape_pct": round(sum(d["ape"]) / len(d["ape"]) * 100, 2) if d["ape"] else 0,
                 "bias_pct": round(d["bias"] / d["act"] * 100, 2) if d["act"] else 0}
                for k, d in sorted(fc_err.items())}

pipeline = {"open_value": money(sum(o["Amount"] for o in opportunity_rows if o["Status"] == "Open")),
            "won_value": money(sum(o["Amount"] for o in opportunity_rows if o["Status"] == "Won")),
            "lost_value": money(sum(o["Amount"] for o in opportunity_rows if o["Status"] == "Lost")),
            "won": sum(1 for o in opportunity_rows if o["Status"] == "Won"),
            "lost": sum(1 for o in opportunity_rows if o["Status"] == "Lost"),
            "open": sum(1 for o in opportunity_rows if o["Status"] == "Open")}
pipeline["avg_cycle_won"] = round(sum(o["CycleDays"] for o in opportunity_rows if o["Status"] == "Won")
                                 / max(1, pipeline["won"]), 1)
pipeline["win_rate_pct"] = round(pipeline["won"] / max(1, pipeline["won"] + pipeline["lost"]) * 100, 2)
pipeline["conversion_pct"] = round(pipeline["won"] / max(1, len(opportunity_rows)) * 100, 2)

rfm_dist = defaultdict(lambda: {"customers": 0, "revenue": 0})
for c in active:
    rfm_dist[c["RFMSegment"]]["customers"] += 1
    rfm_dist[c["RFMSegment"]]["revenue"] += snap[c["CustomerKey"]]["rev"]
rfm_out = {k: {"customers": v["customers"], "revenue": money(v["revenue"])}
           for k, v in sorted(rfm_dist.items(), key=lambda x: -x[1]["revenue"])}

risk_dist = defaultdict(int)
for c in active:
    risk_dist[c["ChurnRiskBand"]] += 1

basket = defaultdict(set)
for r in line_rows:
    basket[r["OrderKey"]].add(cat_by_pk[r["ProductKey"]])
pair_count = defaultdict(int)
for cats in basket.values():
    for a, b in combinations(sorted(cats), 2):
        pair_count[(a, b)] += 1
basket_top = [{"pair": f"{a} + {b}", "orders": n}
              for (a, b), n in sorted(pair_count.items(), key=lambda x: -x[1])[:10]]

rep_rev, rep_gp = defaultdict(float), defaultdict(float)
rep_rev_fy = defaultdict(float)
for r in line_rows:
    rep_rev[r["SalespersonKey"]] += r["NetRevenue"]
    rep_gp[r["SalespersonKey"]] += r["NetRevenue"] - r["ProductCost"]
    if r["FiscalYear"] == 2026:
        rep_rev_fy[r["SalespersonKey"]] += r["NetRevenue"]
rep_out = [{"name": s["SalespersonName"], "region": s["Region"], "quota": s["AnnualQuota"],
            "fy2026_revenue": money(rep_rev_fy[s["SalespersonKey"]]),
            "attainment_pct": round(rep_rev_fy[s["SalespersonKey"]] / (s["AnnualQuota"] or 1) * 100, 1),
            "gm_pct": round(rep_gp[s["SalespersonKey"]] / rep_rev[s["SalespersonKey"]] * 100, 1)
            if rep_rev[s["SalespersonKey"]] else 0} for s in dim_salesperson]
rep_out.sort(key=lambda x: -x["attainment_pct"])

csat_seg_fy = defaultdict(lambda: defaultdict(list))
seg_by_cust = {c["CustomerKey"]: c["Segment"] for c in dim_customer}
for a in activity_rows:
    csat_seg_fy[seg_by_cust[a["CustomerKey"]]][a["FiscalYear"]].append(a["CSATScore"])
csat_out = {s: {f: round(sum(v) / len(v), 2) for f, v in sorted(d.items())} for s, d in csat_seg_fy.items()}

facts = {
    "generated_from": {"seed": SEED, "actuals_window": [ACTUALS_START.isoformat(), ACTUALS_END.isoformat()],
                       "calendar_end": CALENDAR_END.isoformat(), "currency": "USD"},
    "row_counts": {"FactSales": len(line_rows), "FactOrders": len(order_pool),
                   "FactOpportunity": len(opportunity_rows), "FactReturns": len(return_rows),
                   "FactForecast": len(forecast_rows), "FactCustomerActivity": len(activity_rows),
                   "DimCustomer": len(dim_customer), "DimProduct": len(dim_product),
                   "DimSalesperson": len(dim_salesperson), "DimDate": len(dim_date),
                   "DimRegion": len(dim_region), "DimPromotion": len(dim_promotion)},
    "fiscal_year": fy_metrics, "growth_pct": growth, "region_fy_revenue": region_out,
    "region_plan_targets": region_target_check,
    "category_fy": cat_out, "retention_pct": retention, "forecast_accuracy": forecast_out,
    "pipeline": pipeline, "rfm": rfm_out, "churn_risk": dict(risk_dist),
    "cost_model": {"inflation_by_category": COST_INFLATION, "realised_gm_pct": realised_gm,
                   "plan_gm_pct": {fy: round(v * 100, 1) for fy, v in FY_TARGET_GM.items()}},
    "pareto": {"top20_customers_revenue_share_pct": pareto_cust,
               "top20_products_revenue_share_pct": pareto_prod},
    "market_basket_top": basket_top, "salespeople_top10": rep_out[:10],
    "salespeople_bottom5": rep_out[-5:], "csat_by_segment": csat_out,
    "returns": {"count": len(return_rows), "value": money(sum(r["ReturnAmount"] for r in return_rows)),
                "return_rate_pct": round(len(return_rows) / len(line_rows) * 100, 2)},
    "customers_with_revenue": len(active),
    "avg_deal": money(sum(o["Amount"] for o in order_pool) / len(order_pool)),
}
with open(os.path.join(DOC_DIR, "data_facts.json"), "w", encoding="utf-8") as fh:
    json.dump(facts, fh, indent=2)
print("\nSummary written to docs/generated/data_facts.json")
print(json.dumps({k: facts[k] for k in ("growth_pct", "retention_pct", "pipeline", "pareto", "returns")},
                 indent=2))
