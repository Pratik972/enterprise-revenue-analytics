"""
Metadata specification for the Enterprise Revenue & Sales Analytics semantic model.

One spec drives three artefacts, so they cannot drift apart:
  * definition/*.tmdl        (build_semantic_model.py)
  * the PBIR report layer    (build_report.py resolves every queryRef against this spec)
  * validation               (validate_project.py asserts the same referential integrity)

Conventions enforced here:
  * star schema, single-direction relationships, surrogate keys hidden
  * dedicated measure tables ('Sales Measures', 'Model Measures')
  * columns named for the business, technical keys hidden and namespaced
"""

# ---------------------------------------------------------------------------
# Tables: name -> (description, [(column, type, source, format, hidden, folder, sortBy)])
# type: int64 | double | string | dateTime | boolean
# ---------------------------------------------------------------------------
H = True
V = False

TABLES = {
    "DimDate": ("Conformed fiscal + calendar date dimension. Fiscal year starts 1 February.", [
        ("DateKey", "int64", "DateKey", "0", H, None, None),
        ("Date", "dateTime", "Date", "yyyy-MM-dd", V, None, None),
        ("Year", "int64", "Year", "0", V, "Calendar", None),
        ("Quarter", "string", "Quarter", None, V, "Calendar", None),
        ("MonthNumber", "int64", "MonthNumber", "0", H, "Calendar", None),
        ("MonthName", "string", "MonthName", None, V, "Calendar", "MonthNumber"),
        ("MonthShort", "string", "MonthShort", None, V, "Calendar", "MonthNumber"),
        ("MonthYear", "string", "MonthYear", None, V, "Calendar", "YearMonthSort"),
        ("YearMonthSort", "int64", "YearMonthSort", "0", H, "Calendar", None),
        ("DayOfWeek", "int64", "DayOfWeek", "0", H, "Calendar", None),
        ("DayName", "string", "DayName", None, V, "Calendar", "DayOfWeek"),
        ("IsWeekend", "int64", "IsWeekend", "0", H, "Calendar", None),
        ("FiscalYear", "int64", "FiscalYear", "0", V, "Fiscal", None),
        ("FiscalYearLabel", "string", "FiscalYearLabel", None, V, "Fiscal", "FiscalYear"),
        ("FiscalQuarter", "int64", "FiscalQuarter", "0", H, "Fiscal", None),
        ("FiscalQuarterLabel", "string", "FiscalQuarterLabel", None, V, "Fiscal", "FiscalQuarter"),
        ("FiscalMonthNumber", "int64", "FiscalMonthNumber", "0", H, "Fiscal", None),
        ("FiscalMonthLabel", "string", "FiscalMonthLabel", None, V, "Fiscal", "FiscalMonthNumber"),
        ("FiscalWeek", "int64", "FiscalWeek", "0", H, "Fiscal", None),
        ("IsInActualsScope", "int64", "IsInActualsScope", "0", H, "Flags", None),
        ("IsForecastPeriod", "int64", "IsForecastPeriod", "0", H, "Flags", None),
        ("IsCurrentFiscalYear", "int64", "IsCurrentFiscalYear", "0", H, "Flags", None),
        ("IsLastCompleteFiscalYear", "int64", "IsLastCompleteFiscalYear", "0", H, "Flags", None),
    ]),
    "DimRegion": ("Sales territory and geography hierarchy (Region > Territory > Country).", [
        ("RegionKey", "int64", "RegionKey", "0", H, None, None),
        ("Region", "string", "Region", None, V, None, "RegionSort"),
        ("RegionSort", "int64", "RegionSort", "0", H, None, None),
        ("Territory", "string", "Territory", None, V, None, None),
        ("Country", "string", "Country", None, V, None, None),
        ("CountryCode", "string", "CountryCode", None, V, None, None),
        ("RegionalVp", "string", "RegionalVp", None, V, "Ownership", None),
        ("TerritoryWeight", "double", "TerritoryWeight", "0.0%", H, None, None),
        ("RlsPrincipal", "string", "RlsPrincipal", None, H, "Security", None),
    ]),
    "DimCustomer": ("Customer master with refresh-time RFM, CLV and churn-risk snapshots.", [
        ("CustomerKey", "int64", "CustomerKey", "0", H, None, None),
        ("CustomerID", "string", "CustomerID", None, H, None, None),
        ("CustomerName", "string", "CustomerName", None, V, None, None),
        ("SegmentKey", "int64", "SegmentKey", "0", H, None, None),
        ("Industry", "string", "Industry", None, V, None, None),
        ("AcquisitionDate", "dateTime", "AcquisitionDate", "yyyy-MM-dd", V, "Lifecycle", None),
        ("CohortMonth", "string", "CohortMonth", None, V, "Lifecycle", None),
        ("CustomerType", "string", "CustomerType", None, V, "Lifecycle", None),
        ("AcquisitionChannel", "string", "AcquisitionChannel", None, V, "Lifecycle", None),
        ("EmployeeBand", "string", "EmployeeBand", None, V, "Firmographics", None),
        ("IsStrategic", "int64", "IsStrategic", "0", V, "Firmographics", None),
        ("HomeCountry", "string", "HomeCountry", None, V, "Firmographics", None),
        ("HomeRegion", "string", "HomeRegion", None, H, "Firmographics", None),
        ("HomeTerritory", "string", "HomeTerritory", None, H, "Firmographics", None),
        ("AccountOwner", "string", "AccountOwner", None, V, "Ownership", None),
        ("SnapshotRevenue", "int64", "SnapshotRevenue", "$#,0", H, "Snapshot", None),
        ("SnapshotOrders", "int64", "SnapshotOrders", "0", H, "Snapshot", None),
        ("SnapshotGrossProfit", "int64", "SnapshotGrossProfit", "$#,0", H, "Snapshot", None),
        ("SnapshotAOV", "int64", "SnapshotAOV", "$#,0", H, "Snapshot", None),
        ("SnapshotRecencyDays", "int64", "SnapshotRecencyDays", "0", H, "Snapshot", None),
        ("SnapshotTenureMonths", "double", "SnapshotTenureMonths", "0.0", H, "Snapshot", None),
        ("SnapshotSessions", "int64", "SnapshotSessions", "#,0", H, "Snapshot", None),
        ("SnapshotTickets", "int64", "SnapshotTickets", "#,0", H, "Snapshot", None),
        ("SnapshotCSAT", "double", "SnapshotCSAT", "0.00", V, "Snapshot", None),
        ("RecencyScore", "int64", "RecencyScore", "0", V, "RFM", None),
        ("FrequencyScore", "int64", "FrequencyScore", "0", V, "RFM", None),
        ("MonetaryScore", "int64", "MonetaryScore", "0", V, "RFM", None),
        ("RFMScore", "string", "RFMScore", None, H, "RFM", None),
        ("RFMSegment", "string", "RFMSegment", None, V, "RFM", None),
        ("CLVHistoric", "int64", "CLVHistoric", "$#,0", V, "Value", None),
        ("CLVForecast", "int64", "CLVForecast", "$#,0", V, "Value", None),
        ("ChurnRiskScore", "double", "ChurnRiskScore", "0.0", V, "Risk", None),
        ("ChurnRiskBand", "string", "ChurnRiskBand", None, V, "Risk", None),
        ("IsActiveAccount", "int64", "IsActiveAccount", "0", V, "Risk", None),
    ]),
    "DimProduct": ("Product catalogue (SKU grain) with category hierarchy and ABC class.", [
        ("ProductKey", "int64", "ProductKey", "0", H, None, None),
        ("SKU", "string", "SKU", None, H, None, None),
        ("ProductName", "string", "ProductName", None, V, None, None),
        ("Category", "string", "Category", None, V, None, None),
        ("SubCategory", "string", "SubCategory", None, V, None, None),
        ("ProductFamily", "string", "ProductFamily", None, H, None, None),
        ("LifecycleStage", "string", "LifecycleStage", None, V, "Lifecycle", None),
        ("ABCClass", "string", "ABCClass", None, V, "Portfolio", None),
        ("ListPrice", "int64", "ListPrice", "$#,0", V, "Pricing", None),
        ("StandardCost", "int64", "StandardCost", "$#,0", H, "Pricing", None),
        ("LaunchDate", "dateTime", "LaunchDate", "yyyy-MM-dd", V, "Lifecycle", None),
        ("IsActive", "int64", "IsActive", "0", H, None, None),
        ("StrategicFlag", "int64", "StrategicFlag", "0", V, "Portfolio", None),
        ("LifetimeRevenue", "int64", "LifetimeRevenue", "$#,0", H, "Portfolio", None),
        ("LifetimeGrossProfit", "int64", "LifetimeGrossProfit", "$#,0", H, "Portfolio", None),
    ]),
    "DimSalesperson": ("Quota-carrying sellers with role, manager and home territory.", [
        ("SalespersonKey", "int64", "SalespersonKey", "0", H, None, None),
        ("EmployeeID", "string", "EmployeeID", None, H, None, None),
        ("SalespersonName", "string", "SalespersonName", None, V, None, None),
        ("Role", "string", "Role", None, V, None, None),
        ("ManagerName", "string", "ManagerName", None, V, "Ownership", None),
        ("HomeTerritory", "string", "HomeTerritory", None, V, None, None),
        ("Region", "string", "Region", None, V, None, None),
        ("HireDate", "dateTime", "HireDate", "yyyy-MM-dd", V, "Lifecycle", None),
        ("AnnualQuota", "int64", "AnnualQuota", "$#,0", V, "Quota", None),
        ("UPN", "string", "UPN", None, H, "Security", None),
        ("IsActive", "int64", "IsActive", "0", H, None, None),
    ]),
    "DimChannel": ("Route to market (direct / indirect).", [
        ("ChannelKey", "int64", "ChannelKey", "0", H, None, None),
        ("Channel", "string", "Channel", None, V, None, "ChannelSort"),
        ("ChannelType", "string", "ChannelType", None, V, None, None),
        ("IsDirect", "int64", "IsDirect", "0", H, None, None),
        ("ChannelSort", "int64", "ChannelSort", "0", H, None, None),
    ]),
    "DimSegment": ("Customer segment with strategic tier and target margin.", [
        ("SegmentKey", "int64", "SegmentKey", "0", H, None, None),
        ("Segment", "string", "Segment", None, V, None, "SegmentSort"),
        ("SegmentTier", "string", "SegmentTier", None, V, None, None),
        ("TargetMarginPct", "double", "TargetMarginPct", "0.0%", V, None, None),
        ("SegmentSort", "int64", "SegmentSort", "0", H, None, None),
    ]),
    "DimPromotion": ("Promotion and discount programme catalogue.", [
        ("PromotionKey", "int64", "PromotionKey", "0", H, None, None),
        ("PromotionCode", "string", "PromotionCode", None, V, None, None),
        ("PromotionName", "string", "PromotionName", None, V, None, "PromotionSort"),
        ("PromotionType", "string", "PromotionType", None, V, None, None),
        ("PromotionDepthPct", "double", "PromotionDepthPct", "0.0%", V, None, None),
        ("PromotionSort", "int64", "PromotionSort", "0", H, None, None),
    ]),
    "FactSales": ("Sales order line grain: revenue, discount, cost and promotion investment.", [
        ("SalesLineKey", "int64", "SalesLineKey", "0", H, None, None),
        ("OrderKey", "int64", "OrderKey", "0", H, None, None),
        ("OrderNumber", "string", "OrderNumber", None, H, None, None),
        ("OrderDateKey", "int64", "OrderDateKey", "0", H, None, None),
        ("CustomerKey", "int64", "CustomerKey", "0", H, None, None),
        ("ProductKey", "int64", "ProductKey", "0", H, None, None),
        ("SalespersonKey", "int64", "SalespersonKey", "0", H, None, None),
        ("RegionKey", "int64", "RegionKey", "0", H, None, None),
        ("ChannelKey", "int64", "ChannelKey", "0", H, None, None),
        ("PromotionKey", "int64", "PromotionKey", "0", H, None, None),
        ("Quantity", "int64", "Quantity", "#,0", H, None, None),
        ("UnitListPrice", "int64", "UnitListPrice", "$#,0", H, None, None),
        ("GrossListAmount", "int64", "GrossListAmount", "$#,0", H, None, None),
        ("DiscountAmount", "int64", "DiscountAmount", "$#,0", H, None, None),
        ("NetRevenue", "int64", "NetRevenue", "$#,0", V, "Amounts", None),
        ("ProductCost", "int64", "ProductCost", "$#,0", V, "Amounts", None),
        ("FreightCost", "int64", "FreightCost", "$#,0", V, "Amounts", None),
        ("PromoInvestment", "int64", "PromoInvestment", "$#,0", V, "Amounts", None),
        ("DealType", "string", "DealType", None, V, None, None),
        ("FiscalYear", "int64", "FiscalYear", "0", H, None, None),
    ]),
    "FactOrders": ("Booked order header grain (one row per won order).", [
        ("OrderKey", "int64", "OrderKey", "0", H, None, None),
        ("OrderNumber", "string", "OrderNumber", None, H, None, None),
        ("CreatedDateKey", "int64", "CreatedDateKey", "0", H, None, None),
        ("ClosedDateKey", "int64", "ClosedDateKey", "0", H, None, None),
        ("CustomerKey", "int64", "CustomerKey", "0", H, None, None),
        ("SalespersonKey", "int64", "SalespersonKey", "0", H, None, None),
        ("RegionKey", "int64", "RegionKey", "0", H, None, None),
        ("ChannelKey", "int64", "ChannelKey", "0", H, None, None),
        ("Amount", "int64", "Amount", "$#,0", V, "Amounts", None),
        ("FiscalYear", "int64", "FiscalYear", "0", H, None, None),
    ]),
    "FactOpportunity": ("Pre-order pipeline grain: stage, probability, outcome and cycle time.", [
        ("OpportunityKey", "int64", "OpportunityKey", "0", H, None, None),
        ("OpportunityNumber", "string", "OpportunityNumber", None, H, None, None),
        ("CreatedDateKey", "int64", "CreatedDateKey", "0", H, None, None),
        ("ClosedDateKey", "int64", "ClosedDateKey", "0", H, None, None),
        ("ExpectedCloseDateKey", "int64", "ExpectedCloseDateKey", "0", H, None, None),
        ("CustomerKey", "int64", "CustomerKey", "0", H, None, None),
        ("SalespersonKey", "int64", "SalespersonKey", "0", H, None, None),
        ("RegionKey", "int64", "RegionKey", "0", H, None, None),
        ("ChannelKey", "int64", "ChannelKey", "0", H, None, None),
        ("ProductKey", "int64", "ProductKey", "0", H, None, None),
        ("Stage", "string", "Stage", None, V, "Pipeline", None),
        ("StageOrder", "int64", "StageOrder", "0", H, "Pipeline", None),
        ("Status", "string", "Status", None, V, "Pipeline", None),
        ("Amount", "int64", "Amount", "$#,0", V, "Amounts", None),
        ("Probability", "double", "Probability", "0%", H, "Pipeline", None),
        ("CycleDays", "int64", "CycleDays", "0", V, "Pipeline", None),
        ("LossReason", "string", "LossReason", None, V, "Pipeline", None),
        ("ForecastCategory", "string", "ForecastCategory", None, V, "Pipeline", None),
        ("FiscalYear", "int64", "FiscalYear", "0", H, None, None),
    ]),
    "FactReturns": ("Returned revenue by credit-note line (no fact-to-fact joins).", [
        ("ReturnKey", "int64", "ReturnKey", "0", H, None, None),
        ("ReturnDateKey", "int64", "ReturnDateKey", "0", H, None, None),
        ("SalesLineKey", "int64", "SalesLineKey", "0", H, None, None),
        ("OrderNumber", "string", "OrderNumber", None, H, None, None),
        ("CustomerKey", "int64", "CustomerKey", "0", H, None, None),
        ("ProductKey", "int64", "ProductKey", "0", H, None, None),
        ("RegionKey", "int64", "RegionKey", "0", H, None, None),
        ("ChannelKey", "int64", "ChannelKey", "0", H, None, None),
        ("ReturnQuantity", "int64", "ReturnQuantity", "#,0", H, None, None),
        ("ReturnAmount", "int64", "ReturnAmount", "$#,0", V, "Amounts", None),
        ("ReturnReason", "string", "ReturnReason", None, V, None, None),
        ("IsWarrantyClaim", "int64", "IsWarrantyClaim", "0", H, None, None),
        ("FiscalYear", "int64", "FiscalYear", "0", H, None, None),
    ]),
    "FactForecast": ("Budget and latest-estimate commitments at territory x channel x fiscal month.", [
        ("ForecastKey", "int64", "ForecastKey", "0", H, None, None),
        ("FiscalMonthKey", "int64", "FiscalMonthKey", "0", H, None, None),
        ("FiscalYear", "int64", "FiscalYear", "0", H, None, None),
        ("Version", "string", "Version", None, V, None, None),
        ("RegionKey", "int64", "RegionKey", "0", H, None, None),
        ("ChannelKey", "int64", "ChannelKey", "0", H, None, None),
        ("ForecastAmount", "int64", "ForecastAmount", "$#,0", V, "Amounts", None),
    ]),
    "FactCustomerActivity": ("Monthly customer engagement, service quality and churn events.", [
        ("ActivityKey", "int64", "ActivityKey", "0", H, None, None),
        ("MonthDateKey", "int64", "MonthDateKey", "0", H, None, None),
        ("CustomerKey", "int64", "CustomerKey", "0", H, None, None),
        ("WebSessions", "int64", "WebSessions", "#,0", V, "Engagement", None),
        ("SupportTickets", "int64", "SupportTickets", "#,0", V, "Service", None),
        ("AvgResolutionHours", "double", "AvgResolutionHours", "0.0", V, "Service", None),
        ("CSATScore", "double", "CSATScore", "0.00", V, "Service", None),
        ("DaysSinceLastOrder", "int64", "DaysSinceLastOrder", "#,0", V, "Engagement", None),
        ("IsChurnEvent", "int64", "IsChurnEvent", "0", V, "Engagement", None),
        ("FiscalYear", "int64", "FiscalYear", "0", H, None, None),
    ]),
}

MEASURE_TABLES = {
    "Sales Measures": "Dedicated business measure table (no data columns).",
    "Model Measures": "Data-quality, integrity and model-performance measures.",
}

# ---------------------------------------------------------------------------
# Relationships: (fact/dim from, from column, dim to, to column, active, description)
# ---------------------------------------------------------------------------
RELATIONSHIPS = [
    ("FactSales", "OrderDateKey", "DimDate", "DateKey", True, "Order date is the one active date role for sales."),
    ("FactOrders", "CreatedDateKey", "DimDate", "DateKey", True, "Order creation date."),
    ("FactOrders", "ClosedDateKey", "DimDate", "DateKey", False, "Inactive: booked date role, activated by measure."),
    ("FactOpportunity", "CreatedDateKey", "DimDate", "DateKey", True, "Pipeline creation date."),
    ("FactOpportunity", "ClosedDateKey", "DimDate", "DateKey", False, "Inactive: win/loss timing."),
    ("FactOpportunity", "ExpectedCloseDateKey", "DimDate", "DateKey", False, "Inactive: pipeline due-date analysis."),
    ("FactReturns", "ReturnDateKey", "DimDate", "DateKey", True, "Credit note date."),
    ("FactForecast", "FiscalMonthKey", "DimDate", "DateKey", True, "Forecast period (first day of fiscal month)."),
    ("FactCustomerActivity", "MonthDateKey", "DimDate", "DateKey", True, "Activity month."),
    ("FactSales", "CustomerKey", "DimCustomer", "CustomerKey", True, ""),
    ("FactOrders", "CustomerKey", "DimCustomer", "CustomerKey", True, ""),
    ("FactOpportunity", "CustomerKey", "DimCustomer", "CustomerKey", True, ""),
    ("FactReturns", "CustomerKey", "DimCustomer", "CustomerKey", True, ""),
    ("FactCustomerActivity", "CustomerKey", "DimCustomer", "CustomerKey", True, ""),
    ("FactSales", "ProductKey", "DimProduct", "ProductKey", True, ""),
    ("FactOpportunity", "ProductKey", "DimProduct", "ProductKey", True, "Primary product on the opportunity."),
    ("FactReturns", "ProductKey", "DimProduct", "ProductKey", True, ""),
    ("FactSales", "SalespersonKey", "DimSalesperson", "SalespersonKey", True, ""),
    ("FactOrders", "SalespersonKey", "DimSalesperson", "SalespersonKey", True, ""),
    ("FactOpportunity", "SalespersonKey", "DimSalesperson", "SalespersonKey", True, ""),
    ("FactSales", "RegionKey", "DimRegion", "RegionKey", True, "Territory of the transaction."),
    ("FactOrders", "RegionKey", "DimRegion", "RegionKey", True, ""),
    ("FactOpportunity", "RegionKey", "DimRegion", "RegionKey", True, ""),
    ("FactReturns", "RegionKey", "DimRegion", "RegionKey", True, ""),
    ("FactForecast", "RegionKey", "DimRegion", "RegionKey", True, ""),
    ("FactSales", "ChannelKey", "DimChannel", "ChannelKey", True, ""),
    ("FactOrders", "ChannelKey", "DimChannel", "ChannelKey", True, ""),
    ("FactOpportunity", "ChannelKey", "DimChannel", "ChannelKey", True, ""),
    ("FactReturns", "ChannelKey", "DimChannel", "ChannelKey", True, ""),
    ("FactForecast", "ChannelKey", "DimChannel", "ChannelKey", True, ""),
    ("FactSales", "PromotionKey", "DimPromotion", "PromotionKey", True, ""),
    ("DimCustomer", "SegmentKey", "DimSegment", "SegmentKey", True,
     "Segment is a customer attribute; facts inherit it through the customer, never duplicated on facts."),
]

# ---------------------------------------------------------------------------
# Roles (RLS)
# ---------------------------------------------------------------------------
ROLES = {
    "Executive Leadership": [],
    "Regional Sales VP": [("DimRegion", "[RlsPrincipal] = USERPRINCIPALNAME()")],
    "Salesperson Self-Service": [("DimSalesperson", "[UPN] = USERPRINCIPALNAME()")],
}

# ---------------------------------------------------------------------------
# DAX measure library
# ---------------------------------------------------------------------------
M = []


def m(name, folder, expr, fmt="$#,0", desc="", table="Sales Measures"):
    M.append({"table": table, "name": name, "folder": folder, "expr": expr.strip(), "fmt": fmt, "desc": desc})


# --- Executive KPIs ---------------------------------------------------------
m("Total Revenue", "00 Executive KPIs", "SUM ( FactSales[NetRevenue] )", "$#,0,,\"M\"",
  "Net revenue after discounts, order-line grain. Vectorised SUM - the base of every ratio.")
m("Gross Profit", "00 Executive KPIs", "[Total Revenue] - [COGS]", "$#,0,,\"M\"",
  "Net revenue less product cost of goods sold.")
m("Gross Margin %", "00 Executive KPIs", "DIVIDE ( [Gross Profit], [Total Revenue] )", "0.0%",
  "Ratio of sums, never an average of row-level margins.")
m("Net Profit", "00 Executive KPIs", "[Gross Profit] - [Operating Expense Allocation]", "$#,0,,\"M\"",
  "Gross profit less allocated operating expense (documented 28% of revenue assumption).")
m("Net Margin %", "00 Executive KPIs", "DIVIDE ( [Net Profit], [Total Revenue] )", "0.0%", "")
m("Operating Expense Allocation", "00 Executive KPIs", "[Total Revenue] * 0.28", "$#,0,,\"M\"",
  "Planning allocation for S&M, R&D and G&A at 28% of revenue. Replace with GL actuals when available.")
m("Revenue YoY %", "00 Executive KPIs", "DIVIDE ( [Total Revenue] - [Revenue LY], [Revenue LY] )", "+0.0%;-0.0%;0.0%",
  "Same-period-last-year comparison on the fiscal calendar.")
m("Revenue vs Plan %", "00 Executive KPIs", "DIVIDE ( [Total Revenue] - [Plan Amount], [Plan Amount] )",
  "+0.0%;-0.0%;0.0%", "Actual versus the committed plan at the same grain.")
m("Executive Health Score", "00 Executive KPIs", """VAR GrowthScore = MIN ( 100, MAX ( 0, 50 + [Revenue YoY %] * 250 ) )
VAR MarginScore = MIN ( 100, MAX ( 0, 50 + ( [Gross Margin %] - 0.40 ) * 400 ) )
VAR RetentionScore = MIN ( 100, MAX ( 0, [Customer Retention Rate] * 100 ) )
VAR ForecastScore = MIN ( 100, MAX ( 0, [Forecast Accuracy %] * 100 ) )
RETURN
    ROUND ( 0.30 * GrowthScore + 0.30 * MarginScore + 0.25 * RetentionScore + 0.15 * ForecastScore, 0 )""",
  "0", "Composite 0-100 health index: growth 30%, margin 30%, retention 25%, forecast 15%.")
m("Executive Narrative", "00 Executive KPIs", """VAR Rev = [Total Revenue]
VAR YoY = [Revenue YoY %]
VAR GM = [Gross Margin %]
VAR Bps = [Margin Bps vs FY2023]
VAR Ret = [Customer Retention Rate]
VAR Acc = [Forecast Accuracy %]
VAR Verdict = SWITCH ( TRUE (), [Executive Health Score] >= 65, "stable", [Executive Health Score] >= 50, "under pressure", "at risk" )
RETURN
    FORMAT ( Rev, "$#,##0,,\\M" ) & " revenue (" & FORMAT ( YoY, "+0.0%;-0.0%" ) & " YoY), margin "
        & FORMAT ( GM, "0.0%" ) & " (" & FORMAT ( Bps, "+0;-0" ) & " bps vs FY23), retention "
        & FORMAT ( Ret, "0.0%" ) & ", forecast accuracy " & FORMAT ( Acc, "0.0%" ) & ". Franchise is " & Verdict & "." """,
  "@", "Dynamic executive narrative used in the page-1 brief and page-8 decision centre.")
m("Revenue per Salesperson", "00 Executive KPIs",
  "DIVIDE ( [Total Revenue], CALCULATE ( DISTINCTCOUNT ( DimSalesperson[SalespersonKey] ), FactSales ) )", "$#,0",
  "")
m("Page Title", "00 Executive KPIs", """VAR FilteredRegion = SELECTEDVALUE ( DimRegion[Region], "All Regions" )
VAR FilteredYear = SELECTEDVALUE ( DimDate[FiscalYearLabel], "All Years" )
RETURN "Revenue Intelligence  |  " & FilteredRegion & "  |  " & FilteredYear""", "@",
  "Dynamic page title driven by the slicer context.")

# --- Revenue ----------------------------------------------------------------
m("COGS", "01 Revenue", "SUM ( FactSales[ProductCost] )", "$#,0,,",
  "Standard product cost, escalated by the FY cost curve.")
m("Order Count", "01 Revenue", "DISTINCTCOUNT ( FactSales[OrderNumber] )", "#,0", "")
m("Units Sold", "01 Revenue", "SUM ( FactSales[Quantity] )", "#,0", "")
m("Average Order Value", "01 Revenue", "DIVIDE ( [Total Revenue], [Order Count] )", "$#,0", "")
m("Average Selling Price", "01 Revenue", "DIVIDE ( [Total Revenue], [Units Sold] )", "$#,0", "")
m("Revenue MTD", "01 Revenue", "CALCULATE ( [Total Revenue], DATESMTD ( DimDate[Date] ) )", "$#,0,,", "")
m("Revenue QTD", "01 Revenue", "CALCULATE ( [Total Revenue], DATESQTD ( DimDate[Date] ) )", "$#,0,,", "")
m("Revenue YTD", "01 Revenue", "CALCULATE ( [Total Revenue], DATESYTD ( DimDate[Date] ) )", "$#,0,,",
  "Fiscal-year-to-date because DimDate is marked as the date table with a February year start.")
m("Revenue LY", "01 Revenue", "CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( DimDate[Date] ) )", "$#,0,,", "")
m("Revenue LM", "01 Revenue", "CALCULATE ( [Total Revenue], DATEADD ( DimDate[Date], -1, MONTH ) )", "$#,0,,", "")
m("Revenue per Customer", "01 Revenue", "DIVIDE ( [Total Revenue], [Active Customers] )", "$#,0", "")
m("Discount Amount", "01 Revenue", "SUM ( FactSales[DiscountAmount] )", "$#,0,,", "")
m("Discount %", "01 Revenue", "DIVIDE ( [Discount Amount], SUM ( FactSales[GrossListAmount] ) )", "0.0%",
  "Gross-to-net leakage: the single largest driver of the margin decline.")
m("Gross List Value", "01 Revenue", "SUM ( FactSales[GrossListAmount] )", "$#,0,,", "")
m("Promotion Revenue", "01 Revenue",
  "CALCULATE ( [Total Revenue], DimPromotion[PromotionType] <> \"None\" )", "$#,0,,", "")
m("Promotion Revenue Share", "01 Revenue", "DIVIDE ( [Promotion Revenue], [Total Revenue] )", "0.0%", "")
m("New Business Revenue", "01 Revenue", "CALCULATE ( [Total Revenue], FactSales[DealType] = \"New\" )", "$#,0,,", "")
m("Expansion Revenue", "01 Revenue", "CALCULATE ( [Total Revenue], FactSales[DealType] = \"Expansion\" )", "$#,0,,", "")
m("Renewal Revenue", "01 Revenue", "CALCULATE ( [Total Revenue], FactSales[DealType] = \"Renewal\" )", "$#,0,,", "")

# --- Growth -----------------------------------------------------------------
m("Revenue MoM %", "02 Growth", """VAR Current = [Total Revenue]
VAR Prior = CALCULATE ( [Total Revenue], DATEADD ( DimDate[Date], -1, MONTH ) )
RETURN DIVIDE ( Current - Prior, Prior )""", "+0.0%;-0.0%;0.0%", "")
m("Revenue QoQ %", "02 Growth", """VAR Current = [Total Revenue]
VAR Prior = CALCULATE ( [Total Revenue], DATEADD ( DimDate[Date], -1, QUARTER ) )
RETURN DIVIDE ( Current - Prior, Prior )""", "+0.0%;-0.0%;0.0%", "")
m("Revenue CAGR 3Y", "02 Growth", """VAR EndRevenue = [Total Revenue]
VAR StartDate = DATE ( YEAR ( MAX ( DimDate[Date] ) ) - 3, MONTH ( MAX ( DimDate[Date] ) ), 1 )
VAR StartRevenue = CALCULATE ( [Total Revenue], DimDate[Date] = StartDate )
RETURN IF ( StartRevenue > 0 && EndRevenue > 0, ( EndRevenue / StartRevenue ) ^ ( 1 / 3 ) - 1 )""",
  "0.0%", "Three-year compound annual growth at the selected grain.")
m("Growth Contribution", "02 Growth",
  "DIVIDE ( [Total Revenue] - [Revenue LY], CALCULATE ( [Total Revenue] - [Revenue LY], ALL ( DimRegion ) ) )",
  "0.0%", "Share of total YoY growth delivered by the selected region - the 'who drove growth' question.")
m("Revenue Growth per Discount Point", "02 Growth",
  "DIVIDE ( [Revenue YoY %], CALCULATE ( [Discount %] ) - CALCULATE ( [Discount %], SAMEPERIODLASTYEAR ( DimDate[Date] ) ) )",
  "0.0", "Growth bought per point of extra discount. Below 1.0 means discount is destroying value.")
m("Revenue Mix Shift", "02 Growth",
  "DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALL ( DimProduct[Category] ) ) )", "0.0%",
  "Category share of revenue at the current filter context.")

# --- Profitability ----------------------------------------------------------
m("Contribution Margin", "03 Profitability",
  "[Total Revenue] - [COGS] - SUM ( FactSales[FreightCost] ) - SUM ( FactSales[PromoInvestment] )", "$#,0,,",
  "Gross profit after freight and promotion investment.")
m("Contribution Margin %", "03 Profitability", "DIVIDE ( [Contribution Margin], [Total Revenue] )", "0.0%", "")
m("Freight Cost", "03 Profitability", "SUM ( FactSales[FreightCost] )", "$#,0,,", "")
m("Promotion Investment", "03 Profitability", "SUM ( FactSales[PromoInvestment] )", "$#,0,,", "")
m("Promotion ROI", "03 Profitability", "DIVIDE ( [Contribution Margin], [Promotion Investment] )", "0.0x",
  "Contribution margin generated per dollar of promotion spend.")
m("Margin Bps vs FY2023", "03 Profitability", """VAR Baseline = CALCULATE ( [Gross Margin %], ALL ( DimDate ), DimDate[FiscalYear] = 2023 )
RETURN ( [Gross Margin %] - Baseline ) * 10000""", "+0;-0;0",
  "Basis-point change against the FY2023 baseline margin - the compression ruler used in the executive pages.")
m("Margin Impact of Discount", "03 Profitability", """VAR GrossMarginPct = DIVIDE ( [Gross Profit] + [Discount Amount], [Gross List Value] )
RETURN ( [Gross Margin %] - GrossMarginPct ) * 10000""", "+0;-0;0",
  "Basis points of margin surrendered to discounting versus if every line had sold at list.")
m("Profit per Order", "03 Profitability", "DIVIDE ( [Gross Profit], [Order Count] )", "$#,0", "")
m("Return Rate %", "03 Profitability", "DIVIDE ( [Return Amount], [Total Revenue] )", "0.0%", "")
m("Return Amount", "03 Profitability", "SUM ( FactReturns[ReturnAmount] )", "$#,0,,", "")
m("Margin vs Segment Target", "03 Profitability",
  "[Gross Margin %] - AVERAGE ( DimSegment[TargetMarginPct] )", "+0.0%;-0.0%",
  "Margin delivered against the target margin for the selected segment.")

# --- Customers --------------------------------------------------------------
m("Active Customers", "04 Customers", "DISTINCTCOUNT ( FactSales[CustomerKey] )", "#,0",
  "Customers with revenue in the current filter context.")
m("New Customers", "04 Customers",
  "CALCULATE ( DISTINCTCOUNT ( FactSales[CustomerKey] ), FactSales[DealType] = \"New\" )", "#,0", "")
m("Customers 12M", "04 Customers", "CALCULATE ( DISTINCTCOUNT ( FactSales[CustomerKey] ), DATESINPERIOD ( DimDate[Date], MAX ( DimDate[Date] ), -12, MONTH ) )",
  "#,0", "")
m("Customer Retention Rate", "04 Customers", """VAR PriorCustomers = CALCULATETABLE ( VALUES ( FactSales[CustomerKey] ), SAMEPERIODLASTYEAR ( DimDate[Date] ) )
VAR CurrentCustomers = VALUES ( FactSales[CustomerKey] )
VAR Retained = COUNTROWS ( INTERSECT ( CurrentCustomers, PriorCustomers ) )
RETURN DIVIDE ( Retained, COUNTROWS ( PriorCustomers ) )""", "0.0%",
  "Logo retention: customers buying in the period who also bought in the same period last year.")
m("Customer Churn Rate", "04 Customers", "1 - [Customer Retention Rate]", "0.0%", "")
m("Repeat Purchase Rate", "04 Customers", """VAR RepeatCustomers = COUNTROWS ( FILTER ( VALUES ( FactSales[CustomerKey] ), CALCULATE ( [Order Count] ) >= 2 ) )
RETURN DIVIDE ( RepeatCustomers, [Active Customers] )""", "0.0%", "")
m("Order Frequency", "04 Customers", "DIVIDE ( [Order Count], [Active Customers] )", "0.00", "")
m("Customer Lifetime Value", "04 Customers", "[Revenue per Customer] * [Gross Margin %] * 3", "$#,0",
  "Three-year CLV at current revenue intensity and margin. Horizon is a documented assumption; the"
  " refresh-time modelled CLV sits on DimCustomer[CLVForecast].")
m("Avg Customer Tenure (Years)", "04 Customers", "DIVIDE ( AVERAGE ( DimCustomer[SnapshotTenureMonths] ), 12 )", "0.0", "")
m("Customers at Risk", "04 Customers",
  "CALCULATE ( DISTINCTCOUNT ( DimCustomer[CustomerKey] ), DimCustomer[ChurnRiskBand] IN { \"Critical\", \"High\" } )",
  "#,0", "Open accounts scored Critical/High by the churn model.")
m("Revenue at Risk", "04 Customers",
  "CALCULATE ( [Total Revenue], DimCustomer[ChurnRiskBand] IN { \"Critical\", \"High\" } )", "$#,0,,",
  "Revenue currently attached to Critical/High churn-risk accounts.")
m("At Risk Revenue Share", "04 Customers", "DIVIDE ( [Revenue at Risk], [Total Revenue] )", "0.0%", "")
m("Champions Revenue Share", "04 Customers",
  "DIVIDE ( CALCULATE ( [Total Revenue], DimCustomer[RFMSegment] = \"Champions\" ), [Total Revenue] )", "0.0%", "")
m("Revenue from Top 20% Customers", "04 Customers", """VAR TotalRev = [Total Revenue]
VAR CustomerRevenue = ADDCOLUMNS ( VALUES ( DimCustomer[CustomerKey] ), "@Rev", [Total Revenue] )
VAR Ranked = ADDCOLUMNS ( CustomerRevenue, "@Rank", RANKX ( CustomerRevenue, [@Rev], , DESC, DENSE ) )
VAR Threshold = ROUNDUP ( COUNTROWS ( CustomerRevenue ) * 0.2, 0 )
RETURN DIVIDE ( SUMX ( FILTER ( Ranked, [@Rank] <= Threshold ), [@Rev] ), TotalRev )""", "0.0%",
  "Pareto concentration test - above 55% means the book is dangerously dependent on a few accounts.")
m("CLV Total Book", "04 Customers", "SUMX ( DimCustomer, DimCustomer[CLVForecast] )", "$#,0,,",
  "Refresh-time modelled lifetime value across the open book.")
m("Average CSAT", "04 Customers", "AVERAGE ( FactCustomerActivity[CSATScore] )", "0.00", "")
m("Support Tickets per 100 Customers", "04 Customers",
  "DIVIDE ( SUM ( FactCustomerActivity[SupportTickets] ), [Active Customers] ) * 100", "0.0", "")

# --- Forecasting ------------------------------------------------------------
m("Plan Amount", "05 Forecasting",
  "CALCULATE ( SUM ( FactForecast[ForecastAmount] ), FactForecast[Version] = \"Budget\" )", "$#,0,,", "")
m("Latest Estimate", "05 Forecasting",
  "CALCULATE ( SUM ( FactForecast[ForecastAmount] ), FactForecast[Version] = \"Latest Estimate\" )", "$#,0,,", "")
m("Forecast Variance", "05 Forecasting", "[Total Revenue] - [Latest Estimate]", "$#,0,,", "")
m("Forecast Variance %", "05 Forecasting", "DIVIDE ( [Forecast Variance], [Latest Estimate] )", "+0.0%;-0.0%", "")
m("Forecast Accuracy %", "05 Forecasting", """VAR Detail =
    SUMMARIZE (
        FactForecast,
        FactForecast[FiscalMonthKey],
        DimRegion[Region],
        "@Actual", CALCULATE ( [Total Revenue] ),
        "@Forecast", CALCULATE ( SUM ( FactForecast[ForecastAmount] ), FactForecast[Version] = "Latest Estimate" )
    )
VAR Material = FILTER ( Detail, [@Actual] > 0 )
VAR AbsoluteError = SUMX ( Material, ABS ( [@Forecast] - [@Actual] ) )
VAR ActualTotal = SUMX ( Material, [@Actual] )
RETURN 1 - DIVIDE ( AbsoluteError, ActualTotal )""", "0.0%",
  "WAPE-based accuracy at the forecast-owner grain (territory x fiscal month), volume weighted so small"
  " territories cannot distort the score.")
m("Forecast Bias %", "05 Forecasting", """VAR Detail =
    SUMMARIZE (
        FactForecast,
        FactForecast[FiscalMonthKey],
        DimRegion[Region],
        "@Actual", CALCULATE ( [Total Revenue] ),
        "@Forecast", CALCULATE ( SUM ( FactForecast[ForecastAmount] ), FactForecast[Version] = "Latest Estimate" )
    )
VAR Material = FILTER ( Detail, [@Actual] > 0 )
RETURN DIVIDE ( SUMX ( Material, [@Forecast] - [@Actual] ), SUMX ( Material, [@Actual] ) )""", "+0.0%;-0.0%",
  "Positive = systematic over-forecast (optimism), negative = under-forecast (conservatism).")
m("Plan Attainment %", "05 Forecasting", "DIVIDE ( [Total Revenue], [Plan Amount] )", "0.0%", "")
m("Forecast Coverage Ratio", "05 Forecasting", "DIVIDE ( [Pipeline Value], [Plan Amount] )", "0.0x",
  "Open pipeline against the plan for the same period. 3.0x+ is healthy on a quarterly view.")
m("Pipeline Coverage Gap", "05 Forecasting", "[Pipeline Value] - [Plan Amount] * 3", "$#,0,,",
  "Dollars of pipeline missing to reach 3x coverage on the filtered plan.")

# --- Sales / pipeline -------------------------------------------------------
m("Pipeline Value", "06 Sales",
  "CALCULATE ( SUM ( FactOpportunity[Amount] ), FactOpportunity[Status] = \"Open\" )", "$#,0,,", "")
m("Weighted Pipeline", "06 Sales",
  "CALCULATE ( SUMX ( FactOpportunity, FactOpportunity[Amount] * FactOpportunity[Probability] ), FactOpportunity[Status] = \"Open\" )",
  "$#,0,,", "Probability-weighted open pipeline.")
m("Won Opportunities", "06 Sales",
  "CALCULATE ( COUNTROWS ( FactOpportunity ), FactOpportunity[Status] = \"Won\" )", "#,0", "")
m("Lost Opportunities", "06 Sales",
  "CALCULATE ( COUNTROWS ( FactOpportunity ), FactOpportunity[Status] = \"Lost\" )", "#,0", "")
m("Open Opportunities", "06 Sales",
  "CALCULATE ( COUNTROWS ( FactOpportunity ), FactOpportunity[Status] = \"Open\" )", "#,0", "")
m("Win Rate", "06 Sales", "DIVIDE ( [Won Opportunities], [Won Opportunities] + [Lost Opportunities] )", "0.0%",
  "Closed-won over all closed deals. Open pipeline is excluded by design.")
m("Loss Rate", "06 Sales", "DIVIDE ( [Lost Opportunities], [Won Opportunities] + [Lost Opportunities] )", "0.0%", "")
m("Conversion Rate", "06 Sales", "DIVIDE ( [Won Opportunities], COUNTROWS ( FactOpportunity ) )", "0.0%",
  "Won over every opportunity created - the funnel end-to-end conversion.")
m("Average Cycle Days", "06 Sales",
  "CALCULATE ( AVERAGE ( FactOpportunity[CycleDays] ), FactOpportunity[Status] = \"Won\" )", "0",
  "Average days from creation to close on won deals.")
m("Sales Velocity", "06 Sales", "DIVIDE ( [Weighted Pipeline] * [Win Rate], [Average Cycle Days] )", "$#,0",
  "Revenue per day of pipeline in motion: (weighted pipeline x win rate) / cycle time.")
m("Deals per Salesperson", "06 Sales",
  "DIVIDE ( [Order Count], CALCULATE ( DISTINCTCOUNT ( DimSalesperson[SalespersonKey] ), FactSales ) )", "0.0", "")
m("Quota Attainment %", "06 Sales", """VAR QuotaTotal = SUMX ( VALUES ( DimSalesperson[SalespersonKey] ), CALCULATE ( MAX ( DimSalesperson[AnnualQuota] ) ) )
VAR YearProgress = DIVIDE ( DISTINCTCOUNT ( DimDate[FiscalMonthNumber] ), 12 )
RETURN DIVIDE ( [Total Revenue], QuotaTotal * YearProgress )""", "0.0%",
  "Revenue against pro-rated annual quota for the fiscal months in context.")
m("Quota Gap", "06 Sales", """VAR QuotaTotal = SUMX ( VALUES ( DimSalesperson[SalespersonKey] ), CALCULATE ( MAX ( DimSalesperson[AnnualQuota] ) ) )
VAR YearProgress = DIVIDE ( DISTINCTCOUNT ( DimDate[FiscalMonthNumber] ), 12 )
RETURN [Total Revenue] - QuotaTotal * YearProgress""", "$#,0,,", "")
m("Deals at Risk", "06 Sales",
  "CALCULATE ( COUNTROWS ( FactOpportunity ), FactOpportunity[Status] = \"Open\", FactOpportunity[Probability] < 0.35 )",
  "#,0", "Open deals still sitting in early stage with low probability.")

# --- Data quality / model ---------------------------------------------------
m("Sales Line Count", "08 Performance", "COUNTROWS ( FactSales )", "#,0", "", table="Model Measures")
m("Distinct Orders", "08 Performance", "DISTINCTCOUNT ( FactSales[OrderNumber] )", "#,0", "", table="Model Measures")
m("Lines per Order", "08 Performance", "DIVIDE ( [Sales Line Count], [Distinct Orders] )", "0.0", "",
  table="Model Measures")
m("Fact Rows Total", "08 Performance",
  "COUNTROWS ( FactSales ) + COUNTROWS ( FactOrders ) + COUNTROWS ( FactOpportunity ) + COUNTROWS ( FactReturns )"
  " + COUNTROWS ( FactForecast ) + COUNTROWS ( FactCustomerActivity )", "#,0", "", table="Model Measures")
m("Orphan Sales Lines", "07 Data Quality",
  "CALCULATE ( COUNTROWS ( FactSales ), ISBLANK ( RELATED ( DimCustomer[CustomerKey] ) ) )", "#,0",
  "Sales lines whose customer key does not resolve - must be zero before publishing.", table="Model Measures")
m("Orphan Product Lines", "07 Data Quality",
  "CALCULATE ( COUNTROWS ( FactSales ), ISBLANK ( RELATED ( DimProduct[ProductKey] ) ) )", "#,0", "",
  table="Model Measures")
m("Date Coverage Days", "07 Data Quality", "COUNTROWS ( DimDate )", "#,0", "", table="Model Measures")
m("Customers Without Revenue", "07 Data Quality",
  "COUNTROWS ( FILTER ( DimCustomer, CALCULATE ( [Total Revenue] ) = 0 ) )", "#,0", "", table="Model Measures")
m("Data Quality Score", "07 Data Quality", """VAR Orphans = [Orphan Sales Lines] + [Orphan Product Lines]
VAR TotalLines = MAX ( [Sales Line Count], 1 )
VAR MissingCost = CALCULATE ( COUNTROWS ( FactSales ), FactSales[ProductCost] <= 0 )
RETURN 1 - DIVIDE ( Orphans + MissingCost, TotalLines )""", "0.0%",
  "Share of fact rows that pass referential and completeness tests. 100% is the release gate.",
  table="Model Measures")
m("Missing Cost Lines", "07 Data Quality",
  "CALCULATE ( COUNTROWS ( FactSales ), FactSales[ProductCost] <= 0 )", "#,0", "", table="Model Measures")

# ---------------------------------------------------------------------------
# Calculated tables
# ---------------------------------------------------------------------------
CALC_TABLES = {
    "Metric Selection": {
        "description": "Disconnected metric selector: drives dynamic measure switching without field parameters.",
        "dax": "DATATABLE ( \"Metric\", STRING, { { \"Revenue\" }, { \"Gross Profit\" }, "
               "{ \"Contribution Margin\" }, { \"New Business\" }, { \"Expansion\" }, { \"Renewal\" } } )",
        "columns": [("Metric", "string", "Metric")],
    },
}

m("Selected Metric", "00 Executive KPIs", """VAR Choice = SELECTEDVALUE ( 'Metric Selection'[Metric], "Revenue" )
RETURN
    SWITCH (
        Choice,
        "Revenue", [Total Revenue],
        "Gross Profit", [Gross Profit],
        "Contribution Margin", [Contribution Margin],
        "New Business", [New Business Revenue],
        "Expansion", [Expansion Revenue],
        "Renewal", [Renewal Revenue]
    )""", "$#,0",
  "Dynamic measure behind the metric selector. All six options share one currency format, which is why"
  " rate metrics are kept on separate cards instead of the switcher.")

MEASURES = M
