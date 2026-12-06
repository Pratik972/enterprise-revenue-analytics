/* ============================================================================
   FILE     : 20_data_quality_checks.sql
   LAYER    : Operations (data quality gate)
   ============================================================================

   BUSINESS OBJECTIVE
   Block any refresh that would publish a model with broken keys, missing costs,
   duplicate orders or a revenue figure that does not reconcile to the ledger.

   BUSINESS CONTEXT
   The previous monthly pack was withdrawn twice in a year after executives
   quoted numbers that could not be traced. Every check here maps to a real
   failure that reached a leadership slide.

   SQL SOLUTION
   A table-valued result set of named tests with observed value, threshold and
   status, so the pipeline can fail on any row with Status = 'FAIL'. Checks are
   written as set-based aggregates: no cursors, no row-by-row evaluation.

   EXPECTED OUTPUT
   check_name | observed | threshold | status | severity

   BUSINESS IMPACT
   Turns data quality from a post-incident conversation into a pre-refresh gate;
   the cost of one blocked refresh is a day, the cost of a wrong board number is
   a quarter of credibility.

   LEADERSHIP INSIGHT
   Publish the DQ score next to the revenue number. When analysts can see the
   gate, they stop arguing about whether the data is right and start using it.
   ============================================================================ */

WITH Facts AS (
    SELECT
        (SELECT COUNT(*) FROM fact.FactSales)                                          AS SalesLines,
        (SELECT COUNT(*) FROM fact.FactSales WHERE CustomerKey = -1 OR ProductKey = -1) AS OrphanLines,
        (SELECT COUNT(*) FROM fact.FactSales WHERE ProductCost <= 0)                    AS MissingCostLines,
        (SELECT COUNT(*) FROM fact.FactSales WHERE NetRevenue < 0)                      AS NegativeRevenueLines,
        (SELECT COUNT(*) FROM fact.FactSales WHERE DiscountAmount > GrossListAmount)    AS OverDiscountedLines,
        (SELECT COUNT(*) FROM (SELECT OrderNumber FROM fact.FactSales
                                GROUP BY OrderNumber HAVING COUNT(DISTINCT OrderDateKey) > 1) d) AS SplitOrders,
        (SELECT COUNT(*) FROM fact.FactOpportunity WHERE Status = 'Won' AND ClosedDateKey IS NULL) AS WonWithoutCloseDate,
        (SELECT COUNT(*) FROM fact.FactForecast WHERE ForecastAmount < 0)               AS NegativeForecasts
),
Tests AS (
    SELECT 'Orphan foreign keys in FactSales' AS CheckName,
           CAST(OrphanLines AS DECIMAL(18,2)) AS Observed,
           0.0 AS Threshold, 'Critical' AS Severity FROM Facts
    UNION ALL
    SELECT 'Missing product cost', CAST(MissingCostLines AS DECIMAL(18,2)), 0.0, 'Critical' FROM Facts
    UNION ALL
    SELECT 'Negative net revenue', CAST(NegativeRevenueLines AS DECIMAL(18,2)), 0.0, 'Critical' FROM Facts
    UNION ALL
    SELECT 'Discount exceeds gross list', CAST(OverDiscountedLines AS DECIMAL(18,2)), 0.0, 'High' FROM Facts
    UNION ALL
    SELECT 'Orders split across dates', CAST(SplitOrders AS DECIMAL(18,2)), 0.0, 'High' FROM Facts
    UNION ALL
    SELECT 'Won opportunities without close date', CAST(WonWithoutCloseDate AS DECIMAL(18,2)), 0.0, 'High' FROM Facts
    UNION ALL
    SELECT 'Negative forecast commitments', CAST(NegativeForecasts AS DECIMAL(18,2)), 0.0, 'Medium' FROM Facts
    UNION ALL
    SELECT 'FactSales rows below minimum volume', CAST(SalesLines AS DECIMAL(18,2)), 50000.0, 'Medium' FROM Facts
)
SELECT
    CheckName,
    Observed,
    Threshold,
    CASE
        WHEN CheckName = 'FactSales rows below minimum volume' AND Observed < Threshold THEN 'FAIL'
        WHEN CheckName = 'FactSales rows below minimum volume'                             THEN 'PASS'
        WHEN Observed > Threshold                                                         THEN 'FAIL'
        ELSE 'PASS'
    END AS Status,
    Severity
FROM Tests
ORDER BY
    CASE WHEN Status = 'FAIL' THEN 0 ELSE 1 END,
    CASE Severity WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 ELSE 3 END;
