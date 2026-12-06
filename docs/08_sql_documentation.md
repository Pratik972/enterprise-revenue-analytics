# SQL Documentation

## 1. Layer map

```
sql/
├── 01_ddl/          01_create_schema.sql        schemas, tables, keys, indexes
├── 02_staging/      02_load_extracts.sql        typed loads, surrogate key resolution
├── 03_analytics/    03 … 12_*.sql               one business question per file
└── 04_ops/          20_data_quality_checks.sql  gate
                     21_refresh_orchestration.sql batch control
```

| Schema | Purpose | Consumer |
|---|---|---|
| `stg` | Landing, typed, key-resolved | Load procedures |
| `dim` | Conformed dimensions | Semantic model |
| `fact` | Fact tables | Semantic model, analytics |
| `dq` | Data quality views | Refresh gate |
| `audit` | Batch run log | Operations |

## 2. Standards applied to every file

1. **Seven mandatory sections** at the top of each analytics file: Business
   Objective, Business Context, SQL Solution, Expected Output, Business Impact,
   Leadership Insight - plus the file header (name, layer).
2. **No `SELECT *`** in any committed query.
3. **Explicit `JOIN` syntax**, never comma joins.
4. **`DECIMAL` for money**, never `FLOAT`. Financial reconciliation must be exact.
5. **`NULLIF` on every denominator**, so a zero-volume slice returns `NULL`
   instead of a divide-by-zero error.
6. **`DENSE_RANK` for ranking, `ROW_NUMBER` for de-duplication** - the two are not
   interchangeable and the choice is commented where it matters.
7. **Set-based only.** No cursors, no `WHILE` loops over rows, no scalar UDFs in
   predicates.
8. **Deterministic output ordering** with an explicit `ORDER BY` on every
   analytics query, so screenshots and tests are stable.

## 3. Query index

| File | Business question | Techniques |
|---|---|---|
| `03_executive_kpi_scorecard.sql` | How is the business performing on 12 executive KPIs at once? | Conditional aggregation, `LAG`, fiscal calendar, ratio `NULLIF` |
| `04_revenue_growth_decomposition.sql` | How much growth came from price, volume, mix and new vs existing customers? | Price/volume/mix decomposition, `FULL OUTER JOIN`, window shares |
| `05_customer_rfm_segmentation.sql` | Which customers are worth protecting, growing or winning back? | `NTILE`, `DENSE_RANK`, `CASE` banding, composite score |
| `06_cohort_retention.sql` | Do customers acquired in each cohort stay, and for how long? | Cohort matrix, `DATEDIFF` month index, retention curve |
| `07_customer_lifetime_value.sql` | What is an account worth over three years, in profit? | Annualised value, survival factor, `NTILE` deciles |
| `08_product_abc_profitability.sql` | Which SKUs carry the portfolio and which destroy margin? | Running total `ROWS UNBOUNDED PRECEDING`, Pareto, `LAG` margin trend |
| `09_market_basket.sql` | What is bought together, and is it deliberate? | Self-join, support/confidence/lift |
| `10_sales_funnel_velocity.sql` | Where do deals die and how fast does pipeline convert? | Win rate on closed only, velocity formula, `RANK` vs group |
| `11_forecast_accuracy.sql` | Is the forecast wrong, or is it biased? | WAPE, signed bias, cell-level join, correlated subquery for worst region |
| `12_revenue_risk_detection.sql` | Which accounts are about to churn and why? | Multi-signal additive score, `LAG` CSAT trend, window revenue at risk |
| `20_data_quality_checks.sql` | Can this refresh be published? | Named test result set, severity, pass/fail |
| `21_refresh_orchestration.sql` | Can the batch fail loudly and rerun safely? | `TRY/CATCH`, `THROW`, audit table, readiness flag |

## 4. Selected techniques explained

### Rolling metrics and moving averages

```sql
AVG(f.NetRevenue) OVER (
    PARTITION BY f.RegionKey
    ORDER BY d.FiscalMonth
    ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
) AS Revenue3MoAvg
```

`ROWS` (not `RANGE`) is used deliberately: with a dense fiscal month index the two
agree, but `ROWS` does not silently change behaviour if a month is missing.

### Pareto with a running total

```sql
SUM(Revenue) OVER (ORDER BY Revenue DESC ROWS UNBOUNDED PRECEDING) / SUM(Revenue) OVER ()
```

One pass, one sort, no self-join. On 426 SKUs this is instantaneous; the pattern
matters at 4M rows, where the self-join version does not finish.

### Win rate that cannot be gamed

```sql
Won * 1.0 / NULLIF(Won + Lost, 0)
```

Open pipeline is excluded from the denominator. Including it means a sales team
can improve its win rate by leaving deals open - a metric that rewards inaction is
not a metric.

### WAPE instead of MAPE

```
WAPE = SUM(|forecast − actual|) / SUM(actual)
```

MAPE averages percentage errors per cell, so a $40k territory with a $10k miss
counts as much as a $4M territory with the same miss. WAPE weights by volume, which
is what the CFO actually cares about.

## 5. Performance notes

| Pattern | Why it is fast |
|---|---|
| Filter on `DateKey` (integer) rather than `Date` | Sargable range scan on the clustered key |
| Pre-aggregated `FactForecast` at month grain | 6.6k rows instead of 38k |
| `EXISTS` over `IN` for key checks | Short-circuits on first match |
| Truncate + insert per fiscal year | No row-by-row merge, no index maintenance mid-load |
| `OPTION (RECOMPILE)` on the batch procedure | Avoids a bad plan cached from the first (empty) run |

## 6. How to run

```bash
# 1. Schema
sqlcmd -S localhost -d SalesAnalytics -i sql/01_ddl/01_create_schema.sql

# 2. Load extracts (expects CSV in ./data)
sqlcmd -S localhost -d SalesAnalytics -i sql/02_staging/02_load_extracts.sql

# 3. Any analytics file
sqlcmd -S localhost -d SalesAnalytics -i sql/03_analytics/05_customer_rfm_segmentation.sql

# 4. Refresh with quality gate
sqlcmd -S localhost -d SalesAnalytics -Q "EXEC audit.usp_RunRefresh"
```

## 7. Result of the gate

| Check | Result |
|---|---|
| Orphan foreign keys | 0 across 32 relationships |
| Missing product cost | 0 |
| Negative net revenue | 0 |
| Discount above gross list | 0 |
| Orders split across dates | 0 |
| Won opportunities without close date | 0 |
| Revenue reconciliation | $549,756,717, 0.0000% drift |
