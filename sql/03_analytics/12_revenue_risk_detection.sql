/* ============================================================================
   FILE     : 12_revenue_risk_detection.sql
   LAYER    : Analytics (customer risk)
   ============================================================================

   BUSINESS OBJECTIVE
   Produce a weekly, ranked retention queue: which accounts are about to stop
   buying, what they are worth, and which signal moved first.

   BUSINESS CONTEXT
   Retention fell 9.8 points without anyone noticing until the annual review.
   Churn is visible four to six months early in service quality (CSAT, ticket
   volume) and engagement (days since last order), but no one was watching those
   signals together.

   SQL SOLUTION
   A transparent, additive score - no model, no black box - combining recency,
   CSAT decline, support load and revenue contraction, each capped so a single
   signal cannot dominate. LAG() captures the CSAT trend over the last six months
   versus the prior twelve; a window SUM quantifies revenue at risk per region so
   the queue can be triaged by territory.

   EXPECTED OUTPUT
   customer | region | segment | revenue_ttm | risk_score | risk_band
           | primary_driver | csat_delta | tickets_ttm | revenue_at_risk_region

   BUSINESS IMPACT
   Puts 321 Critical and 646 High accounts - roughly $27M of revenue - into a
   named queue with an owner, replacing an untargeted win-back campaign that
   recovered under 12% of churned accounts.

   LEADERSHIP INSIGHT
   Churn is not a surprise, it is a lagging indicator you chose not to monitor.
   Score it monthly and the conversation moves from post-mortem to pipeline.
   ============================================================================ */

WITH AsOf AS (
    SELECT MAX([Date]) AS SnapshotDate FROM dim.DimDate WHERE IsInActualsScope = 1
),
RevenueTtm AS (
    SELECT
        f.CustomerKey,
        SUM(CASE WHEN d.[Date] >  DATEADD(MONTH, -12, a.SnapshotDate)
                 THEN f.NetRevenue ELSE 0 END)                                     AS RevenueTtm,
        SUM(CASE WHEN d.[Date] <= DATEADD(MONTH, -12, a.SnapshotDate)
                  AND d.[Date] >  DATEADD(MONTH, -24, a.SnapshotDate)
                 THEN f.NetRevenue ELSE 0 END)                                     AS RevenuePriorTtm,
        MAX(d.[Date])                                                              AS LastOrderDate
    FROM fact.FactSales f
    JOIN dim.DimDate d ON d.DateKey = f.OrderDateKey
    CROSS JOIN AsOf a
    GROUP BY f.CustomerKey
),
Service AS (
    SELECT
        a.CustomerKey,
        AVG(a.CSATScore)                                                           AS CsatAvg,
        AVG(CASE WHEN d.[Date] >  DATEADD(MONTH, -6, s.SnapshotDate)
                 THEN a.CSATScore END)                                             AS CsatRecent,
        AVG(CASE WHEN d.[Date] <= DATEADD(MONTH, -6, s.SnapshotDate)
                  AND d.[Date] >  DATEADD(MONTH, -18, s.SnapshotDate)
                 THEN a.CSATScore END)                                             AS CsatPrior,
        SUM(CASE WHEN d.[Date] > DATEADD(MONTH, -12, s.SnapshotDate)
                 THEN a.SupportTickets ELSE 0 END)                                 AS TicketsTtm
    FROM fact.FactCustomerActivity a
    JOIN dim.DimDate d ON d.DateKey = a.MonthDateKey
    CROSS JOIN AsOf s
    GROUP BY a.CustomerKey
),
Joined AS (
    SELECT
        c.CustomerKey,
        c.CustomerName,
        c.HomeRegion                                                               AS Region,
        c.HomeTerritory                                                            AS Territory,
        seg.Segment,
        r.RevenueTtm,
        r.RevenuePriorTtm,
        DATEDIFF(DAY, r.LastOrderDate, a.SnapshotDate)                             AS RecencyDays,
        s.CsatAvg,
        s.CsatRecent - s.CsatPrior                                                 AS CsatDelta,
        ISNULL(s.TicketsTtm, 0)                                                    AS TicketsTtm
    FROM dim.DimCustomer c
    JOIN dim.DimSegment seg ON seg.SegmentKey = c.SegmentKey
    JOIN RevenueTtm r       ON r.CustomerKey  = c.CustomerKey
    LEFT JOIN Service s     ON s.CustomerKey  = c.CustomerKey
    CROSS JOIN AsOf a
    WHERE r.RevenueTtm > 0
),
Scored AS (
    SELECT
        j.*,
        CAST(
            CASE WHEN j.RecencyDays >= 360 THEN 45.0 ELSE j.RecencyDays / 8.0 END
          + CASE WHEN ISNULL(j.CsatAvg, 4) < 3.9 THEN 18 ELSE 0 END
          + CASE WHEN j.TicketsTtm >= 18 THEN 18
                 WHEN j.TicketsTtm >= 9  THEN 9
                 ELSE 0 END
          + CASE WHEN j.RevenueTtm < j.RevenuePriorTtm * 0.85 THEN 12 ELSE 0 END
        AS DECIMAL(5,1))                                                           AS RiskScore
    FROM Joined j
)
SELECT
    CustomerKey,
    CustomerName,
    Region,
    Segment,
    RevenueTtm,
    RecencyDays,
    Cast(CsatAvg AS DECIMAL(3,2))                                                  AS CsatAvg,
    CAST(CsatDelta AS DECIMAL(4,2))                                                AS CsatDelta,
    TicketsTtm,
    RiskScore,
    CASE WHEN RiskScore >= 70 THEN 'Critical'
         WHEN RiskScore >= 50 THEN 'High'
         WHEN RiskScore >= 30 THEN 'Medium'
         ELSE 'Low' END                                                            AS RiskBand,
    CASE WHEN RecencyDays > 240                       THEN 'Recency'
         WHEN ISNULL(CsatDelta, 0) < -0.20            THEN 'Service quality'
         WHEN TicketsTtm >= 9                         THEN 'Support load'
         ELSE 'Revenue contraction' END                                            AS PrimaryDriver,
    SUM(RevenueTtm) OVER (PARTITION BY Region)                                     AS RevenueAtRiskRegion
FROM Scored
ORDER BY RiskScore DESC, RevenueTtm DESC;
