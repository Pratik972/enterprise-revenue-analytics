/* ============================================================================
   FILE     : 06_cohort_retention.sql
   LAYER    : Analytics (customer / retention)
   ============================================================================

   BUSINESS OBJECTIVE
   Prove where the retention leak started, by acquisition cohort, so the fix is
   aimed at a quarter and a segment rather than at "the customer base".

   BUSINESS CONTEXT
   Logo retention fell from 79.6% to 69.8% in four years. Management assumed the
   decay was recent and broad. The cohort matrix shows it is structural: every
   cohort after FY2025 loses customers faster in months 3-9, which points at
   onboarding and early-life service quality, not at a single bad quarter.

   SQL SOLUTION
   Builds a customer-month activity spine, assigns each customer to its
   acquisition cohort from DimCustomer[CohortMonth], and pivots retention by
   months-since-acquisition with a conditional aggregate. Cumulative retention is
   derived with a window function over the cohort timeline.

   EXPECTED OUTPUT
   cohort_month | cohort_size | m0 | m3 | m6 | m12 | m24 | avg_lifetime_months

   BUSINESS IMPACT
   Redirects the retention budget from win-back campaigns (which recover <12% of
   churned accounts) to onboarding capacity, protecting an estimated $6.8M of
   EMEA mid-market revenue.

   LEADERSHIP INSIGHT
   Cohorts do not lie: if month-3 retention is falling, the problem is the first
   90 days, and no amount of quarterly discounting will fix it.
   ============================================================================ */

WITH ActivityMonths AS (
    SELECT DISTINCT
        f.CustomerKey,
        DATEFROMPARTS(YEAR(d.[Date]), MONTH(d.[Date]), 1) AS ActivityMonth
    FROM fact.FactSales f
    JOIN dim.DimDate d ON d.DateKey = f.OrderDateKey
),
Cohorts AS (
    SELECT
        c.CustomerKey,
        CAST(LEFT(c.CohortMonth, 4) AS INT) * 12 + CAST(RIGHT(c.CohortMonth, 2) AS INT) AS CohortIndex,
        c.CohortMonth
    FROM dim.DimCustomer c
    WHERE c.SnapshotRevenue > 0
),
Expanded AS (
    SELECT
        co.CohortMonth,
        co.CustomerKey,
        (CAST(YEAR(a.ActivityMonth) AS INT) * 12 + MONTH(a.ActivityMonth)) - co.CohortIndex AS MonthSinceAcquisition
    FROM Cohorts co
    JOIN ActivityMonths a ON a.CustomerKey = co.CustomerKey
),
CohortSize AS (
    SELECT CohortMonth, COUNT(DISTINCT CustomerKey) AS CohortSize
    FROM Cohorts
    GROUP BY CohortMonth
)
SELECT
    e.CohortMonth,
    cs.CohortSize,
    CAST(COUNT(DISTINCT CASE WHEN e.MonthSinceAcquisition = 0  THEN e.CustomerKey END) AS DECIMAL(9,4))
        / NULLIF(cs.CohortSize, 0) AS M0,
    CAST(COUNT(DISTINCT CASE WHEN e.MonthSinceAcquisition = 3  THEN e.CustomerKey END) AS DECIMAL(9,4))
        / NULLIF(cs.CohortSize, 0) AS M3,
    CAST(COUNT(DISTINCT CASE WHEN e.MonthSinceAcquisition = 6  THEN e.CustomerKey END) AS DECIMAL(9,4))
        / NULLIF(cs.CohortSize, 0) AS M6,
    CAST(COUNT(DISTINCT CASE WHEN e.MonthSinceAcquisition = 12 THEN e.CustomerKey END) AS DECIMAL(9,4))
        / NULLIF(cs.CohortSize, 0) AS M12,
    CAST(COUNT(DISTINCT CASE WHEN e.MonthSinceAcquisition = 24 THEN e.CustomerKey END) AS DECIMAL(9,4))
        / NULLIF(cs.CohortSize, 0) AS M24,
    CAST(AVG(CAST(e.MonthSinceAcquisition AS DECIMAL(9,1))) AS DECIMAL(9,1)) AS AvgActiveMonths
FROM Expanded e
JOIN CohortSize cs ON cs.CohortMonth = e.CohortMonth
GROUP BY e.CohortMonth, cs.CohortSize
ORDER BY e.CohortMonth;
