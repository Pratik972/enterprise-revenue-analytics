/* ============================================================================
   FILE     : 11_forecast_accuracy.sql
   LAYER    : Analytics (forecasting)
   ============================================================================

   BUSINESS OBJECTIVE
   Measure forecast accuracy and bias at the grain the forecast is owned, and
   prove whether the miss is structural or behavioural.

   BUSINESS CONTEXT
   Latest-estimate accuracy fell from 92.9% to 89.1% with a +10.9% positive bias,
   meaning the organisation consistently promises more than it delivers. Budget
   accuracy stayed near 93% over the same period - the difference isolates the
   problem to judgement, not to the market.

   SQL SOLUTION
   Joins commitments to actuals at territory x channel x fiscal month, computes
   volume-weighted absolute percentage error (WAPE) so small cells cannot distort
   the score, and reports signed bias alongside it. MAPE is deliberately not the
   headline: on a book of small territories it over-weights noise.

   EXPECTED OUTPUT
   fiscal_year | version | actual | forecast | wape_pct | accuracy_pct | bias_pct
               | cells_measured | worst_region

   BUSINESS IMPACT
   Quantifies the credibility gap: a +10.9% bias on a $104M half-year commit is
   $11M of guidance risk, which is why the board discount has widened.

   LEADERSHIP INSIGHT
   A consistently optimistic forecast is not a forecasting problem, it is an
   incentive problem. Bias-correct every regional commit by its trailing error
   before it reaches the board.
   ============================================================================ */

WITH Commitments AS (
    SELECT
        p.FiscalYear,
        p.[Version],
        p.FiscalMonthKey,
        p.RegionKey,
        p.ChannelKey,
        SUM(p.ForecastAmount) AS ForecastAmount
    FROM fact.FactForecast p
    WHERE p.[Version] = 'Latest Estimate'
    GROUP BY p.FiscalYear, p.[Version], p.FiscalMonthKey, p.RegionKey, p.ChannelKey
),
ActualByCell AS (
    SELECT
        d.FiscalYear,
        CAST(CONVERT(CHAR(6), DATEFROMPARTS(YEAR(d.[Date]), MONTH(d.[Date]), 1), 112) AS INT) * 100 + 1 AS MonthKey,
        f.RegionKey,
        f.ChannelKey,
        SUM(f.NetRevenue) AS ActualAmount
    FROM fact.FactSales f
    JOIN dim.DimDate d ON d.DateKey = f.OrderDateKey
    GROUP BY d.FiscalYear,
             CAST(CONVERT(CHAR(6), DATEFROMPARTS(YEAR(d.[Date]), MONTH(d.[Date]), 1), 112) AS INT) * 100 + 1,
             f.RegionKey, f.ChannelKey
),
Cell AS (
    SELECT
        c.FiscalYear,
        c.[Version],
        g.Region,
        c.FiscalMonthKey,
        c.ForecastAmount,
        ISNULL(a.ActualAmount, 0) AS ActualAmount
    FROM Commitments c
    JOIN dim.DimRegion g ON g.RegionKey = c.RegionKey
    LEFT JOIN ActualByCell a
           ON a.MonthKey   = c.FiscalMonthKey
          AND a.RegionKey  = c.RegionKey
          AND a.ChannelKey = c.ChannelKey
),
Scored AS (
    SELECT
        FiscalYear,
        [Version],
        Region,
        SUM(ActualAmount)                        AS ActualTotal,
        SUM(ForecastAmount)                      AS ForecastTotal,
        SUM(ABS(ForecastAmount - ActualAmount))  AS AbsoluteError,
        SUM(ForecastAmount - ActualAmount)       AS SignedError,
        COUNT(*)                                 AS CellsMeasured
    FROM Cell
    WHERE ActualAmount > 0
    GROUP BY FiscalYear, [Version], Region
)
SELECT
    FiscalYear,
    [Version],
    SUM(ActualTotal)                                                          AS Actual,
    SUM(ForecastTotal)                                                        AS Forecast,
    CAST(SUM(AbsoluteError) / NULLIF(SUM(ActualTotal), 0) AS DECIMAL(9,4))    AS WapePct,
    CAST(1 - SUM(AbsoluteError) / NULLIF(SUM(ActualTotal), 0) AS DECIMAL(9,4)) AS AccuracyPct,
    CAST(SUM(SignedError) / NULLIF(SUM(ActualTotal), 0) AS DECIMAL(9,4))      AS BiasPct,
    SUM(CellsMeasured)                                                        AS CellsMeasured,
    (SELECT TOP 1 s2.Region FROM Scored s2
      WHERE s2.FiscalYear = s.FiscalYear AND s2.[Version] = s.[Version]
      ORDER BY ABS(s2.SignedError) / NULLIF(s2.ActualTotal, 0) DESC)          AS WorstRegion
FROM Scored s
GROUP BY FiscalYear, [Version]
ORDER BY FiscalYear, [Version];
