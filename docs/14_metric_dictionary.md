# Metric Dictionary

The single source of truth for every KPI in the model. A measure without an entry
here is not allowed in the semantic model.

**Conventions.** `Σ` means the measure respects the current filter context. All
financial measures are additive across every dimension except `DimDate` (where
YTD/MTD variants exist). All ratios use `DIVIDE` and return blank on a zero
denominator.

---

## Executive KPIs

| KPI | Measure | Definition | Grain | Owner | Threshold |
|---|---|---|---|---|---|
| Revenue | `Total Revenue` | Σ `FactSales[NetRevenue]` (net of discount, before returns) | Invoice line | CRO | Plan ±2% |
| Gross Profit | `Gross Profit` | Σ (`NetRevenue` − `ProductCost`) | Invoice line | CFO | ≥ 38% |
| Gross Margin % | `Gross Margin %` | `Gross Profit` / `Total Revenue` | Ratio | CFO | ≥ 37.5% |
| Net Profit | `Net Profit` | `Gross Profit` − allocated opex (`Operating Expense Allocation`) | Ratio by segment | CFO | ≥ 12% |
| Net Margin % | `Net Margin %` | `Net Profit` / `Total Revenue` | Ratio | CFO | ≥ 12% |
| Revenue YoY % | `Revenue YoY %` | (`Total Revenue` − `Revenue LY`) / `Revenue LY` | Ratio | CRO | ≥ 5% |
| Revenue vs Plan % | `Revenue vs Plan %` | (`Total Revenue` − `Plan Amount`) / `Plan Amount` | Ratio | FP&A | ≥ 98% |
| Revenue MoM % | `Revenue MoM %` | (`Total Revenue` − `Revenue LM`) / `Revenue LM` | Ratio | CRO | — |
| Revenue QoQ % | `Revenue QoQ %` | Current quarter vs prior quarter | Ratio | CRO | — |
| Revenue CAGR 3Y | `Revenue CAGR 3Y` | (Latest FY / FY-3)^(1/3) − 1 | Fiscal year | CFO | ≥ 6% |
| Average Order Value | `Average Order Value` | `Total Revenue` / `Order Count` | Order | CRO | ≥ $26k |
| Revenue per Customer | `Revenue per Customer` | `Total Revenue` / `Active Customers` | Customer | CRO | ≥ $45k |
| Executive Health Score | `Executive Health Score` | Weighted composite (growth 30%, margin 30%, retention 25%, forecast 15%), 0-100 | Group | CEO | ≥ 60 |
| COGS | `COGS` | Σ `ProductCost` + `Freight Cost` | Invoice line | CFO | — |
| Contribution Margin | `Contribution Margin` | `Gross Profit` − `Promotion Investment` − `Freight Cost` | Invoice line | CFO | ≥ 30% |
| Contribution Margin % | `Contribution Margin %` | `Contribution Margin` / `Total Revenue` | Ratio | CFO | ≥ 30% |

## Revenue and price

| KPI | Measure | Definition | Threshold |
|---|---|---|---|
| Discount % | `Discount %` | Σ `DiscountAmount` / Σ `GrossListAmount` | ≤ 10% |
| Discount Amount | `Discount Amount` | Σ `FactSales[DiscountAmount]` | — |
| Gross List Value | `Gross List Value` | Σ `GrossListAmount` | — |
| Average Selling Price | `Average Selling Price` | `Total Revenue` / `Units Sold` | — |
| Promotion Revenue Share | `Promotion Revenue Share` | Promotion-attributed revenue / `Total Revenue` | ≤ 20% |
| New Business Revenue | `New Business Revenue` | Σ revenue where `DealType = "New Business"` | — |
| Expansion Revenue | `Expansion Revenue` | Σ revenue where `DealType = "Expansion"` | — |
| Renewal Revenue | `Renewal Revenue` | Σ revenue where `DealType = "Renewal"` | — |
| Revenue Growth per Discount Point | `Revenue Growth per Discount Point` | `Revenue YoY %` / change in `Discount %` | ≥ 1.5x |

## Profitability

| KPI | Measure | Definition | Threshold |
|---|---|---|---|
| Margin Bps vs FY2023 | `Margin Bps vs FY2023` | (`Gross Margin %` − FY2023 margin) × 10,000 | ≥ 0 |
| Margin Impact of Discount | `Margin Impact of Discount` | Σ discount × average cost ratio | — |
| Profit per Order | `Profit per Order` | `Gross Profit` / `Order Count` | ≥ $8.5k |
| Return Rate % | `Return Rate %` | Σ `FactReturns[ReturnValue]` / `Total Revenue` | ≤ 3% |
| Promotion ROI | `Promotion ROI` | Incremental gross profit / `Promotion Investment` | ≥ 2.0 |
| Margin vs Segment Target | `Margin vs Segment Target` | `Gross Margin %` − segment target | ≥ 0 |

## Customer

| KPI | Measure | Definition | Threshold |
|---|---|---|---|
| Active Customers | `Active Customers` | Distinct customers with revenue in context | — |
| New Customers | `New Customers` | Customers whose first order is in context | — |
| Customer Retention Rate | `Customer Retention Rate` | Customers buying in period and prior period / customers in prior period | ≥ 76% |
| Customer Churn Rate | `Customer Churn Rate` | 1 − `Customer Retention Rate` | ≤ 24% |
| Repeat Purchase Rate | `Repeat Purchase Rate` | Customers with ≥ 2 orders / customers with ≥ 1 order | ≥ 65% |
| Order Frequency | `Order Frequency` | Orders / `Active Customers` | ≥ 2.0 |
| Customer Lifetime Value | `Customer Lifetime Value` | Annualised gross profit × 3 × survival factor | — |
| Avg Customer Tenure | `Avg Customer Tenure (Years)` | Mean (last order date − first order date) / 365 | — |
| Customers at Risk | `Customers at Risk` | Count of customers with retention < 75% or frequency < 1.5 | — |
| Revenue at Risk | `Revenue at Risk` | Revenue of the at-risk cohort | — |
| Champions Revenue Share | `Champions Revenue Share` | Revenue of RFM Champions / `Total Revenue` | ≥ 40% |
| Revenue from Top 20% Customers | `Revenue from Top 20% Customers` | Revenue share of the top quintile | — |
| Average CSAT | `Average CSAT` | Mean `FactCustomerActivity[CSATScore]` | ≥ 3.85 |
| Support Tickets per 100 Customers | `Support Tickets per 100 Customers` | Tickets / customers × 100 | ≤ 45 |

## Forecasting

| KPI | Measure | Definition | Threshold |
|---|---|---|---|
| Plan Amount | `Plan Amount` | Σ `FactForecast[ForecastAmount]` where `Version = "Budget"` | — |
| Latest Estimate | `Latest Estimate` | Σ `FactForecast[ForecastAmount]` where `Version = "Latest Estimate"` | — |
| Forecast Variance | `Forecast Variance` | `Total Revenue` − `Latest Estimate` | — |
| Forecast Accuracy % | `Forecast Accuracy %` | 1 − Σ\|forecast − actual\| / Σ actual (WAPE-based) | ≥ 94% |
| Forecast Bias % | `Forecast Bias %` | Σ(forecast − actual) / Σ actual | \|bias\| ≤ 3% |
| Plan Attainment % | `Plan Attainment %` | `Total Revenue` / `Plan Amount` | ≥ 98% |
| Forecast Coverage Ratio | `Forecast Coverage Ratio` | `Weighted Pipeline` / plan for the remaining period | ≥ 3.0x |
| Pipeline Coverage Gap | `Pipeline Coverage Gap` | Plan remaining − `Weighted Pipeline` | ≤ 0 |

## Sales and pipeline

| KPI | Measure | Definition | Threshold |
|---|---|---|---|
| Pipeline Value | `Pipeline Value` | Σ `FactOpportunity[Amount]` where `Status = "Open"` | — |
| Weighted Pipeline | `Weighted Pipeline` | Σ `Amount` × `Probability` for open deals | — |
| Win Rate | `Win Rate` | Won / (Won + Lost) — open excluded | ≥ 32% |
| Loss Rate | `Loss Rate` | Lost / (Won + Lost) | ≤ 68% |
| Conversion Rate | `Conversion Rate` | Won / all created opportunities | ≥ 30% |
| Average Cycle Days | `Average Cycle Days` | Mean `CycleDays` for won opportunities | ≤ 80 |
| Sales Velocity | `Sales Velocity` | (`Weighted Pipeline` × `Win Rate`) / `Average Cycle Days` | ↑ |
| Quota Attainment % | `Quota Attainment %` | `Total Revenue` / Σ `AnnualQuota` (pro-rated to months in context) | ≥ 100% |
| Deals per Salesperson | `Deals per Salesperson` | Won deals / distinct reps in context | — |

## Data quality

| KPI | Measure | Definition | Threshold |
|---|---|---|---|
| Data Quality Score | `Data Quality Score` | 100 − weighted penalty for failed DQ tests | ≥ 98 |
| Orphan Sales Lines | `Orphan Sales Lines` | Sales lines with an unresolved dimension key | 0 |
| Missing Cost Lines | `Missing Cost Lines` | Sales lines with `ProductCost <= 0` | 0 |
| Customers Without Revenue | `Customers Without Revenue` | Customers with no sales line | ≤ 25% of book |
| Date Coverage Days | `Date Coverage Days` | Distinct dates with activity in context | — |

---

## Notes on definitional choices

1. **Revenue is net of discount, before returns.** Returns are a separate fact so
   the return rate is visible rather than buried in a net figure. Gross revenue in
   the report = `Total Revenue`; net revenue after returns is a page-level measure.
2. **Retention is logo-based, not revenue-based.** NRR requires contract data that
   this model does not have; the dictionary says so rather than mislabelling a
   logo-retention measure as NRR.
3. **Win rate excludes open pipeline** by construction. Including it lets a team
   improve the metric by leaving deals open.
4. **Forecast accuracy is WAPE-based, not MAPE.** Volume weighting, because a
   $40k territory must not count as much as a $4M one.
5. **CLV is three-year gross profit, not revenue.** Revenue-based CLV flatters
   low-margin hardware accounts, which is exactly the error the platform exists to
   correct.
