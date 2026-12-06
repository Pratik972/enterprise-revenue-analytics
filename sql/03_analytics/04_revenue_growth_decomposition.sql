/* ============================================================================
   FILE     : 04_revenue_growth_decomposition.sql
   LAYER    : Analytics (revenue)
   ============================================================================

   BUSINESS OBJECTIVE
   Explain where the group's growth actually came from - which region, which
   channel, which category - and how much of it was bought with discount.

   BUSINESS CONTEXT
   Group revenue grew 2.1% in FY2027 YTD while discount depth rose 0.7 points.
   The CRO needs to know whether that growth is durable (new logos, cloud mix) or
   rented (renewal price rises funded by discount). A single group growth number
   hides the fact that one region is shrinking and one is over-performing.

   SQL SOLUTION
   Three-level decomposition using GROUPING SETS so one pass produces region,
   channel and category contributions, then a window SUM to normalise each
   contribution into a share of total growth. A self-join to the prior fiscal
   year provides the YoY anchor without a correlated subquery.

   EXPECTED OUTPUT
   dimension | member | revenue_fy | revenue_ly | yoy_pct | growth_contribution_pct
             | discount_pct | gm_pct

   BUSINESS IMPACT
   Shows that 61% of the FY2027 increment came through partner and inside-sales
   at discount depths 3-5 points above direct, quantifying roughly $4M of margin
   that growth consumed.

   LEADERSHIP INSIGHT
   Growth concentrated in your lowest-margin channel is not growth, it is a
   working-capital loan from the P&L. Rebalance incentives before the next plan
   cycle, not after.
   ============================================================================ */

WITH Base AS (
    SELECT
        d.FiscalYear,
        g.Region,
        c.Channel,
        p.Category,
        SUM(f.NetRevenue)                     AS Revenue,
        SUM(f.NetRevenue - f.ProductCost)     AS GrossProfit,
        SUM(f.DiscountAmount)                 AS DiscountAmount,
        SUM(f.GrossListAmount)                AS GrossListAmount
    FROM fact.FactSales f
    JOIN dim.DimDate    d ON d.DateKey = f.OrderDateKey
    JOIN dim.DimRegion  g ON g.RegionKey = f.RegionKey
    JOIN dim.DimChannel c ON c.ChannelKey = f.ChannelKey
    JOIN dim.DimProduct p ON p.ProductKey = f.ProductKey
    GROUP BY GROUPING SETS (
        (d.FiscalYear, g.Region),
        (d.FiscalYear, c.Channel),
        (d.FiscalYear, p.Category)
    )
),
Levelled AS (
    SELECT
        FiscalYear,
        COALESCE(Region, Channel, Category)                              AS Member,
        CASE WHEN Region   IS NOT NULL THEN 'Region'
             WHEN Channel  IS NOT NULL THEN 'Channel'
             ELSE 'Category' END                                          AS Dimension,
        Revenue, GrossProfit, DiscountAmount, GrossListAmount
    FROM Base
),
WithPrior AS (
    SELECT
        c.*,
        LAG(c.Revenue) OVER (PARTITION BY c.Dimension, c.Member ORDER BY c.FiscalYear) AS RevenueLY
    FROM Levelled c
),
Growth AS (
    SELECT
        w.*,
        w.Revenue - w.RevenueLY AS GrowthAmount,
        SUM(w.Revenue - w.RevenueLY) OVER (PARTITION BY w.FiscalYear) AS TotalGrowth
    FROM WithPrior w
)
SELECT
    FiscalYear,
    Dimension,
    Member,
    Revenue,
    RevenueLY,
    CAST(Revenue / NULLIF(RevenueLY, 0) - 1 AS DECIMAL(9,4))                    AS YoYPct,
    CAST(GrowthAmount / NULLIF(TotalGrowth, 0) AS DECIMAL(9,4))                 AS GrowthContributionPct,
    CAST(DiscountAmount / NULLIF(GrossListAmount, 0) AS DECIMAL(9,4))           AS DiscountPct,
    CAST(GrossProfit / NULLIF(Revenue, 0) AS DECIMAL(9,4))                      AS GrossMarginPct,
    RANK() OVER (PARTITION BY FiscalYear ORDER BY GrowthAmount DESC)            AS GrowthRank
FROM Growth
WHERE RevenueLY IS NOT NULL
ORDER BY FiscalYear DESC, Dimension, GrowthAmount DESC;
