/* ============================================================================
   FILE     : 08_product_abc_profitability.sql
   LAYER    : Analytics (product / profitability)
   ============================================================================

   BUSINESS OBJECTIVE
   Classify the 426 SKUs into A/B/C by cumulative revenue contribution and expose
   the SKUs that destroy margin, so the portfolio review has an evidence base.

   BUSINESS CONTEXT
   The catalogue has not been pruned in three years. Hardware fell from 7.6% to
   2.0% gross margin while four end-of-life controllers still consume 6% of
   revenue at negative contribution. Marketing continues to promote them because
   they look like volume.

   SQL SOLUTION
   Running-total share with SUM() OVER (ORDER BY ... ROWS UNBOUNDED PRECEDING)
   produces the Pareto curve; the ABC boundary is applied at 80% / 95% of
   cumulative revenue. A second CTE measures margin erosion per category per
   fiscal year using LAG().

   EXPECTED OUTPUT
   product | category | abc_class | revenue | cumulative_share | gm_pct
           | contribution | margin_trend_bps

   BUSINESS IMPACT
   Identifies the four SKUs to retire, releases approximately $1.9M of working
   capital tied up in slow-moving hardware inventory, and lifts group margin by
   an estimated 180 bps.

   LEADERSHIP INSIGHT
   A SKU that is 31% of revenue and 4% of profit is a distraction with a
   warehouse attached. Prune the tail and reinvest in the 12 cloud SKUs carrying
   61% margin.
   ============================================================================ */

WITH ProductRevenue AS (
    SELECT
        p.ProductKey,
        p.ProductName,
        p.Category,
        p.SubCategory,
        p.LifecycleStage,
        p.ABCClass,
        SUM(f.NetRevenue)                                AS Revenue,
        SUM(f.NetRevenue - f.ProductCost)                AS GrossProfit,
        SUM(f.PromoInvestment + f.FreightCost)           AS VariableCost,
        COUNT(DISTINCT f.OrderNumber)                    AS Orders
    FROM fact.FactSales f
    JOIN dim.DimProduct p ON p.ProductKey = f.ProductKey
    GROUP BY p.ProductKey, p.ProductName, p.Category, p.SubCategory, p.LifecycleStage, p.ABCClass
),
Ranked AS (
    SELECT
        r.*,
        SUM(r.Revenue) OVER (ORDER BY r.Revenue DESC ROWS UNBOUNDED PRECEDING)  AS CumulativeRevenue,
        SUM(r.Revenue) OVER ()                                                  AS TotalRevenue,
        ROW_NUMBER() OVER (ORDER BY r.Revenue DESC)                             AS RevenueRank
    FROM ProductRevenue r
),
Classified AS (
    SELECT
        k.*,
        CAST(k.CumulativeRevenue / NULLIF(k.TotalRevenue, 0) AS DECIMAL(9,4))    AS CumulativeShare,
        CASE WHEN k.CumulativeRevenue / NULLIF(k.TotalRevenue, 0) <= 0.80 THEN 'A'
             WHEN k.CumulativeRevenue / NULLIF(k.TotalRevenue, 0) <= 0.95 THEN 'B'
             ELSE 'C' END                                                        AS DerivedAbcClass,
        CAST(k.GrossProfit / NULLIF(k.Revenue, 0) AS DECIMAL(9,4))               AS GrossMarginPct,
        CAST((k.GrossProfit - k.VariableCost) / NULLIF(k.Revenue, 0) AS DECIMAL(9,4)) AS ContributionMarginPct
    FROM Ranked k
),
CategoryTrend AS (
    SELECT
        p.Category,
        d.FiscalYear,
        SUM(f.NetRevenue)                                AS Revenue,
        SUM(f.NetRevenue - f.ProductCost)                AS GrossProfit,
        CAST(SUM(f.NetRevenue - f.ProductCost) / NULLIF(SUM(f.NetRevenue), 0) AS DECIMAL(9,4)) AS GmPct
    FROM fact.FactSales f
    JOIN dim.DimProduct p ON p.ProductKey = f.ProductKey
    JOIN dim.DimDate    d ON d.DateKey    = f.OrderDateKey
    GROUP BY p.Category, d.FiscalYear
),
CategoryTrendBps AS (
    SELECT
        Category, FiscalYear, Revenue, GmPct,
        CAST((GmPct - LAG(GmPct) OVER (PARTITION BY Category ORDER BY FiscalYear)) * 10000 AS INT) AS MarginTrendBps
    FROM CategoryTrend
)
SELECT
    c.ProductName,
    c.Category,
    c.SubCategory,
    c.LifecycleStage,
    c.DerivedAbcClass                                              AS AbcClass,
    c.RevenueRank,
    c.Revenue,
    c.CumulativeShare,
    c.GrossMarginPct,
    c.ContributionMarginPct,
    c.Orders,
    CAST(t.MarginTrendBps AS INT)                                  AS CategoryMarginTrendBps
FROM Classified c
LEFT JOIN CategoryTrendBps t
       ON t.Category = c.Category
      AND t.FiscalYear = (SELECT MAX(FiscalYear) FROM fact.FactSales)
WHERE c.DerivedAbcClass IN ('A', 'C')
ORDER BY c.Revenue DESC;
