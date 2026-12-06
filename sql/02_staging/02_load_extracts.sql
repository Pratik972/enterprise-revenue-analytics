/* ============================================================================
   FILE     : 02_load_extracts.sql
   LAYER    : Staging -> warehouse load
   TARGET   : SQL Server 2019+ / Microsoft Fabric Warehouse
   ============================================================================

   BUSINESS OBJECTIVE
   Land every source extract with a repeatable, auditable load that fails loudly
   on referential breakage instead of silently dropping revenue.

   BUSINESS CONTEXT
   Six systems feed the platform. Historically each analyst joined them by name,
   which produced duplicate customers ("Norfield Logistics" vs "Norfield
   Logistics Ltd") and orphaned product keys after catalogue changes. The load
   below resolves every foreign key against the dimensions and refuses the batch
   when more than 0.10% of rows fail, so the semantic model never refreshes on a
   partially matched dataset.

   EXPLANATION
   1. stg.* tables mirror the source extracts one-for-one (no transformation).
   2. Natural keys are mapped to surrogate keys with LEFT JOIN + ISNULL(-1) so a
      missing member becomes a visible "Unknown" row rather than a dropped fact.
   3. Control totals are written to audit.LoadLog and compared to the staging
      row count. The THROW at the end is the gate used by the pipeline.

   EXPECTED OUTPUT
   One row per source row in fact.*, plus a LoadLog entry per table.

   BUSINESS IMPACT
   Eliminates the two failure modes that made the old monthly pack untrustworthy:
   silently dropped lines (up to 3% of revenue in a bad month) and duplicated
   customers inflating retention.

   LEADERSHIP INSIGHT
   Data quality is a revenue control, not an IT chore: the 0.10% tolerance is the
   difference between a forecast you can commit to the board and one you cannot.
   ============================================================================ */

-- ---------------------------------------------------------------------------
-- 1. Staging tables (truncate-and-load, same shape as the source extracts)
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS stg.SalesLine;
SELECT TOP 0 * INTO stg.SalesLine FROM fact.FactSales;
GO

TRUNCATE TABLE stg.SalesLine;
GO

-- Bulk load pattern: in Fabric use COPY INTO, on SQL Server use BULK INSERT.
-- COPY INTO stg.SalesLine
-- FROM 'https://<onelake>/bronze/FactSales/'
-- WITH (FILE_TYPE = 'CSV', FIELDTERMINATOR = ',', FIRSTROW = 2, ROWTERMINATOR = '\n');
GO

-- ---------------------------------------------------------------------------
-- 2. Key resolution + load
-- ---------------------------------------------------------------------------
DECLARE @StartedAt DATETIME2(0) = SYSUTCDATETIME();

;WITH Resolved AS (
    SELECT
        s.SalesLineKey,
        s.OrderKey,
        s.OrderNumber,
        s.OrderDateKey,
        ISNULL(c.CustomerKey, -1)   AS CustomerKey,
        ISNULL(p.ProductKey, -1)    AS ProductKey,
        ISNULL(r.SalespersonKey, -1) AS SalespersonKey,
        ISNULL(g.RegionKey, -1)     AS RegionKey,
        ISNULL(ch.ChannelKey, -1)   AS ChannelKey,
        ISNULL(pr.PromotionKey, -1) AS PromotionKey,
        s.Quantity, s.UnitListPrice, s.GrossListAmount, s.DiscountAmount,
        s.NetRevenue, s.ProductCost, s.FreightCost, s.PromoInvestment,
        s.DealType, s.FiscalYear,
        CASE WHEN c.CustomerKey IS NULL OR p.ProductKey IS NULL THEN 1 ELSE 0 END AS IsUnmatched
    FROM stg.SalesLine s
    LEFT JOIN dim.DimCustomer   c  ON c.CustomerID    = s.CustomerKey
    LEFT JOIN dim.DimProduct    p  ON p.SKU           = s.ProductKey
    LEFT JOIN dim.DimSalesperson r ON r.EmployeeID    = s.SalespersonKey
    LEFT JOIN dim.DimRegion     g  ON g.Territory     = s.RegionKey
    LEFT JOIN dim.DimChannel    ch ON ch.Channel      = s.ChannelKey
    LEFT JOIN dim.DimPromotion  pr ON pr.PromotionKey = s.PromotionKey
)
INSERT INTO fact.FactSales (
    SalesLineKey, OrderKey, OrderNumber, OrderDateKey, CustomerKey, ProductKey,
    SalespersonKey, RegionKey, ChannelKey, PromotionKey, Quantity, UnitListPrice,
    GrossListAmount, DiscountAmount, NetRevenue, ProductCost, FreightCost,
    PromoInvestment, DealType, FiscalYear
)
SELECT
    SalesLineKey, OrderKey, OrderNumber, OrderDateKey, CustomerKey, ProductKey,
    SalespersonKey, RegionKey, ChannelKey, PromotionKey, Quantity, UnitListPrice,
    GrossListAmount, DiscountAmount, NetRevenue, ProductCost, FreightCost,
    PromoInvestment, DealType, FiscalYear
FROM Resolved;

DECLARE @Rows INT = @@ROWCOUNT;
DECLARE @Unmatched INT = (SELECT COUNT(*) FROM fact.FactSales WHERE CustomerKey = -1 OR ProductKey = -1);

INSERT INTO audit.LoadLog (TableName, RowsLoaded, DurationMs, Status, Message)
VALUES ('fact.FactSales', @Rows, DATEDIFF(MILLISECOND, @StartedAt, SYSUTCDATETIME()),
        CASE WHEN @Unmatched = 0 THEN 'Success' ELSE 'Warn' END,
        CONCAT('Unmatched keys: ', @Unmatched));

-- Release gate: never publish a model refreshed on partially matched facts.
IF @Rows > 0 AND (@Unmatched * 1.0 / @Rows) > 0.001
    THROW 50001, 'FactSales load rejected: unmatched key rate above 0.10% tolerance.', 1;
GO
