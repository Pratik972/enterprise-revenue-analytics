# DAX Documentation

99 measures, 2 measure tables (`Sales Measures`, `Model Measures`), 9 display
folders. Every measure has a description, an explicit format string, and an entry
in the metric dictionary.

## 1. Folder taxonomy

| Folder | Measures | Purpose |
|---|---|---|
| Executive KPIs | Total Revenue, Gross Profit, Gross Margin %, Net Profit, Net Margin %, Revenue YoY %, Revenue vs Plan %, Executive Health Score, Executive Narrative, Revenue per Salesperson | The 21-KPI framework, one page |
| Revenue | Order Count, Units Sold, Average Order Value, Average Selling Price, Revenue MTD/QTD/YTD, Revenue LY/LM, Discount Amount, Discount %, Gross List Value, Promotion Revenue, Promotion Revenue Share, New Business / Expansion / Renewal Revenue | Volume, price and composition |
| Profitability | COGS, Contribution Margin, Contribution Margin %, Freight Cost, Promotion Investment, Promotion ROI, Margin Bps vs FY2023, Margin Impact of Discount, Profit per Order, Return Rate %, Return Amount, Margin vs Segment Target | Where profit is made or lost |
| Customers | Active Customers, New Customers, Customers 12M, Customer Retention Rate, Customer Churn Rate, Repeat Purchase Rate, Order Frequency, Customer Lifetime Value, Avg Customer Tenure, Customers at Risk, Revenue at Risk, At Risk Revenue Share, Champions Revenue Share, Revenue from Top 20% Customers, CLV Total Book, Average CSAT, Support Tickets per 100 Customers | Value, retention, risk |
| Forecasting | Plan Amount, Latest Estimate, Forecast Variance, Forecast Variance %, Forecast Accuracy %, Forecast Bias %, Plan Attainment %, Forecast Coverage Ratio, Pipeline Coverage Gap | Accuracy and bias |
| Sales | Pipeline Value, Weighted Pipeline, Won/Lost/Open Opportunities, Win Rate, Loss Rate, Conversion Rate, Average Cycle Days, Sales Velocity, Deals per Salesperson, Quota Attainment %, Quota Gap, Deals at Risk | Funnel and productivity |
| Growth | Revenue MoM %, Revenue QoQ %, Revenue CAGR 3Y, Growth Contribution, Revenue Growth per Discount Point, Revenue Mix Shift | Rate and quality of growth |
| Data Quality | Sales Line Count, Distinct Orders, Lines per Order, Fact Rows Total, Orphan Sales Lines, Orphan Product Lines, Date Coverage Days, Customers Without Revenue, Data Quality Score, Missing Cost Lines | Trust |
| Performance | Selected Metric, Page Title | Report mechanics |

## 2. Patterns used

### Base measures and explicit DIVIDE

```dax
Gross Margin % =
DIVIDE ( [Gross Profit], [Total Revenue] )
```

`DIVIDE` returns BLANK on a zero denominator, which renders as an em dash. The `/`
operator would render `Infinity` in a card and break conditional formatting.

### Variables instead of repeated expressions

```dax
Revenue YoY % =
VAR CurrentRevenue = [Total Revenue]
VAR PriorRevenue   = [Revenue LY]
RETURN
    DIVIDE ( CurrentRevenue - PriorRevenue, PriorRevenue )
```

Two scans of the model instead of four, and the maths is readable without
counting parentheses.

### Time intelligence on the marked date table

```dax
Revenue LY =
CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( DimDate[Date] ) )

Revenue YTD =
TOTALYTD ( [Total Revenue], DimDate[Date], "03-31" )
```

The fiscal year ends 31 March, so every `TOTALYTD` passes the year-end date
explicitly. Relying on the calendar year would produce a wrong YTD in April of
every year - a defect that is invisible for eleven months.

### Inactive relationships, not FILTER

```dax
Revenue by Ship Date =
CALCULATE ( [Total Revenue], USERELATIONSHIP ( FactSales[ShipDateKey], DimDate[DateKey] ) )
```

`USERELATIONSHIP` activates an existing relationship for one measure. The
alternative - `CALCULATE ( [Total Revenue], FILTER ( FactSales, ... ) )` - iterates
38,432 rows and prevents the engine from using the relationship index.

### Disconnected selector instead of field parameters

```dax
Selected Metric =
VAR Choice = SELECTEDVALUE ( 'Metric Selection'[Metric], "Total Revenue" )
RETURN
    SWITCH (
        Choice,
        "Total Revenue",   [Total Revenue],
        "Gross Profit",    [Gross Profit],
        "Gross Margin %",  [Gross Margin %],
        "Revenue YoY %",   [Revenue YoY %],
        "Customer Retention Rate", [Customer Retention Rate],
        "Win Rate",        [Win Rate],
        "Forecast Accuracy %", [Forecast Accuracy %],
        [Total Revenue]
    )
```

The `SWITCH` returns measures (not strings), so the result keeps its numeric
behaviour: a chart axis, a card value, conditional formatting all work. The
default branch guarantees a value when the slicer is empty.

### Dynamic title with narrative

```dax
Page Title =
VAR Scope = SELECTEDVALUE ( DimRegion[Region], "Group" )
VAR Rev   = FORMAT ( [Total Revenue] / 1000000, "$0.0M" )
VAR Gr    = FORMAT ( [Revenue YoY %], "+0.0%;-0.0%" )
RETURN
    Scope & " | " & Rev & " revenue, " & Gr & " YoY"
```

A title that states the number forces the page to be read, not just looked at.
When the slicer changes, the headline changes with it.

### Risk banding (transparent, auditable)

```dax
Customers at Risk =
COUNTROWS (
    FILTER (
        VALUES ( DimCustomer[CustomerKey] ),
        [Customer Retention Rate] < 0.75 || [Order Frequency] < 1.5
    )
)
```

`VALUES` over the dimension key (2,890 rows), not over the fact (38,432), keeps
the iteration small. The threshold is visible in the code, so a business user can
challenge it - which is the point.

## 3. Optimisation notes

| Technique | Where | Why |
|---|---|---|
| Variables for reused expressions | Every ratio | Halves the storage-engine scans |
| Iterate dimensions, not facts | `Customers at Risk`, RFM | 2,890 vs 38,432 rows |
| `KEEPFILTERS` where slicer intent must survive | Discount banding | Prevents a measure from overwriting the user's filter |
| Avoid `FILTER ( ALL ( ... ) )` | Throughout | Defeats the index; replaced with `REMOVEFILTERS` on one column |
| Format strings on measures | All 99 | Removes per-visual formatting, which is where inconsistency appears |
| No calculated columns on facts | Throughout | Keeps the fact narrow; refresh stays under 5 minutes |
| `ISBLANK` guards on divisions | Ratios with sparse denominators | Returns blank not zero, so charts do not plot a false floor |
| Measure descriptions | All 99 | Powers the field-list tooltip and the metric dictionary |

## 4. Validation

The release gate statically parses all 99 measure expressions and checks:

- balanced parentheses, quotes and brackets;
- every `Table[Column]` reference resolves to a real column;
- every `[Measure]` reference resolves to a real measure;
- no `/` division operator in a ratio measure;
- no measure defined outside the two measure tables.

```
PASS  99 measures pass delimiter and reference checks
```

**Limitation, stated plainly:** measure *results* are not executed in this
repository, because that requires a live Power BI engine. The expressions are
validated for structure and reference integrity; arithmetic correctness is proven
by the SQL layer, which is reconciled to the cent
($549,756,717, 0.0000% drift).

## 5. Pitfalls hit while building this model

| Pitfall | Symptom | Fix |
|---|---|---|
| `Table [Column]` with a space | Parser failure on every TMDL load | Column references have no space before `[`; measure references do |
| `joinOnDateBehavior: datePartOnly` on an int64 date key | TMDL load error | Removed; the key is already a date-part integer |
| Quote balance in a concatenated narrative string | Gate failure on `Executive Narrative` | Explicit terminal space before the closing quote of a concatenated fragment |
| `TOTALYTD` without the fiscal year-end date | Silently wrong for 11 months of the year | Year-end date passed explicitly |
| Auto Date/Time left on | Six hidden date tables, +12 MB | Disabled at model level, explicit `DimDate` marked |
