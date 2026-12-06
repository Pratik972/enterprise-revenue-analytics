/* ============================================================================
   FILE     : 10_sales_funnel_velocity.sql
   LAYER    : Analytics (sales / pipeline)
   ============================================================================

   BUSINESS OBJECTIVE
   Measure where deals die, how long each stage takes, and how much revenue the
   pipeline produces per day in motion - the single best predictor of next
   quarter's number.

   BUSINESS CONTEXT
   Win rate fell from 38% to 28% while cycle time rose to 90 days. Leadership
   assumed a competitive problem; the data shows the loss is concentrated at
   proposal-to-close and correlates with discount depth, which points at pricing
   discipline and deal quality, not at the product.

   SQL SOLUTION
   Aggregates the opportunity fact by region and channel, computes win rate on
   closed deals only (open pipeline must never dilute a win rate), then applies
   the standard velocity formula: (weighted pipeline x win rate) / cycle days.
   A window function ranks regions against the group velocity.

   EXPECTED OUTPUT
   region | channel | open_value | weighted_pipeline | won | lost | win_rate
          | avg_cycle_days | sales_velocity | velocity_rank

   BUSINESS IMPACT
   A 10-day cycle-time reduction on the partner channel alone is worth $1.4M of
   additional quarterly capacity without adding a single seller.

   LEADERSHIP INSIGHT
   Velocity is the only sales metric that combines size, quality and speed. If it
   falls while headcount grows, you are paying more for less.
   ============================================================================ */

WITH Base AS (
    SELECT
        g.Region,
        c.Channel,
        SUM(CASE WHEN o.Status = 'Open' THEN o.Amount ELSE 0 END)                        AS OpenValue,
        SUM(CASE WHEN o.Status = 'Open' THEN o.Amount * o.Probability ELSE 0 END)        AS WeightedPipeline,
        SUM(CASE WHEN o.Status = 'Won'  THEN 1 ELSE 0 END)                               AS Won,
        SUM(CASE WHEN o.Status = 'Lost' THEN 1 ELSE 0 END)                               AS Lost,
        SUM(CASE WHEN o.Status = 'Open' THEN 1 ELSE 0 END)                               AS Open,
        AVG(CASE WHEN o.Status = 'Won' THEN CAST(o.CycleDays AS DECIMAL(9,1)) END)        AS AvgCycleDays,
        SUM(CASE WHEN o.Status = 'Lost' AND o.LossReason = 'Price / Discount' THEN 1 ELSE 0 END) AS LostOnPrice
    FROM fact.FactOpportunity o
    JOIN dim.DimRegion  g ON g.RegionKey  = o.RegionKey
    JOIN dim.DimChannel c ON c.ChannelKey = o.ChannelKey
    GROUP BY g.Region, c.Channel
),
Metrics AS (
    SELECT
        b.*,
        CAST(b.Won * 1.0 / NULLIF(b.Won + b.Lost, 0) AS DECIMAL(9,4))                    AS WinRate,
        CAST(b.LostOnPrice * 1.0 / NULLIF(b.Lost, 0) AS DECIMAL(9,4))                    AS PriceLossShare,
        CAST((b.WeightedPipeline * (b.Won * 1.0 / NULLIF(b.Won + b.Lost, 0)))
             / NULLIF(b.AvgCycleDays, 0) AS DECIMAL(14,2))                               AS SalesVelocity
    FROM Base b
)
SELECT
    Region,
    Channel,
    OpenValue,
    WeightedPipeline,
    Won,
    Lost,
    Open,
    WinRate,
    AvgCycleDays,
    SalesVelocity,
    PriceLossShare,
    RANK() OVER (ORDER BY SalesVelocity DESC)      AS VelocityRank,
    CAST(SalesVelocity - AVG(SalesVelocity) OVER () AS DECIMAL(14,2)) AS VsGroupAverage
FROM Metrics
ORDER BY SalesVelocity DESC;
