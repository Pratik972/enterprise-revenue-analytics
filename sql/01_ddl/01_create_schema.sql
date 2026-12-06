/* ============================================================================
   FILE     : 01_create_schema.sql
   LAYER    : Warehouse DDL (bronze/silver source of truth for the semantic model)
   TARGET   : SQL Server 2019+ / Microsoft Fabric Warehouse (T-SQL)
   PURPOSE  : Create the conformed star schema consumed by
              Enterprise_Sales_Analytics.SemanticModel.
   ============================================================================

   BUSINESS OBJECTIVE
   Give the group a single, governed definition of revenue, margin, customer and
   pipeline facts so that finance, sales operations and the executive team stop
   reconciling three different versions of the same number.

   BUSINESS CONTEXT
   The commercial business runs on six extracts (orders, order lines, pipeline,
   returns, commitments and customer activity). Each is owned by a different
   system and arrives with its own grain. The star schema below fixes the grain
   contract once: one row per order line, per order, per opportunity, per credit
   note, per commitment cell and per customer-month.

   DESIGN NOTES
   - Surrogate integer keys everywhere; natural keys retained for lineage only.
   - DimDate is a true date dimension with a 1 February fiscal year start.
   - No snowflaking: category/subcategory live on DimProduct; segment lives on
     DimCustomer and is inherited by facts through the customer, never duplicated.
   - No fact-to-fact relationships: credit notes carry their own dimensions.
   ============================================================================ */

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'dim') EXEC('CREATE SCHEMA dim');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'fact') EXEC('CREATE SCHEMA fact');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'stg')  EXEC('CREATE SCHEMA stg');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'audit') EXEC('CREATE SCHEMA audit');
GO

/* ---------------------------------------------------------------------------
   DIMENSIONS
   --------------------------------------------------------------------------- */
DROP TABLE IF EXISTS dim.DimDate;
CREATE TABLE dim.DimDate (
    DateKey                 INT             NOT NULL CONSTRAINT PK_DimDate PRIMARY KEY,
    [Date]                  DATE            NOT NULL,
    [Year]                  SMALLINT        NOT NULL,
    [Quarter]               VARCHAR(2)      NOT NULL,
    MonthNumber             TINYINT         NOT NULL,
    MonthName               VARCHAR(20)     NOT NULL,
    MonthShort              VARCHAR(3)      NOT NULL,
    MonthYear               VARCHAR(10)     NOT NULL,
    YearMonthSort           INT             NOT NULL,
    DayOfWeek               TINYINT         NOT NULL,
    DayName                 VARCHAR(12)     NOT NULL,
    IsWeekend               BIT             NOT NULL,
    FiscalYear              SMALLINT        NOT NULL,
    FiscalYearLabel         VARCHAR(7)      NOT NULL,
    FiscalQuarter           TINYINT         NOT NULL,
    FiscalQuarterLabel      VARCHAR(10)     NOT NULL,
    FiscalMonthNumber       TINYINT         NOT NULL,
    FiscalMonthLabel        VARCHAR(10)     NOT NULL,
    FiscalWeek              TINYINT         NOT NULL,
    IsInActualsScope        BIT             NOT NULL,
    IsForecastPeriod        BIT             NOT NULL,
    IsCurrentFiscalYear     BIT             NOT NULL,
    IsLastCompleteFiscalYear BIT            NOT NULL
);
GO

DROP TABLE IF EXISTS dim.DimRegion;
CREATE TABLE dim.DimRegion (
    RegionKey       INT             NOT NULL CONSTRAINT PK_DimRegion PRIMARY KEY,
    Region          VARCHAR(30)     NOT NULL,
    RegionSort      TINYINT         NOT NULL,
    Territory       VARCHAR(40)     NOT NULL,
    Country         VARCHAR(60)     NOT NULL,
    CountryCode     CHAR(2)         NOT NULL,
    RegionalVp      VARCHAR(60)     NOT NULL,
    TerritoryWeight DECIMAL(9,4)    NOT NULL,
    RlsPrincipal    VARCHAR(120)    NOT NULL
);
GO

DROP TABLE IF EXISTS dim.DimSegment;
CREATE TABLE dim.DimSegment (
    SegmentKey      INT             NOT NULL CONSTRAINT PK_DimSegment PRIMARY KEY,
    Segment         VARCHAR(30)     NOT NULL,
    SegmentTier     VARCHAR(20)     NOT NULL,
    TargetMarginPct DECIMAL(6,4)    NOT NULL,
    SegmentSort     TINYINT         NOT NULL
);
GO

DROP TABLE IF EXISTS dim.DimChannel;
CREATE TABLE dim.DimChannel (
    ChannelKey  INT         NOT NULL CONSTRAINT PK_DimChannel PRIMARY KEY,
    Channel     VARCHAR(40) NOT NULL,
    ChannelType VARCHAR(20) NOT NULL,
    IsDirect    BIT         NOT NULL,
    ChannelSort TINYINT     NOT NULL
);
GO

DROP TABLE IF EXISTS dim.DimPromotion;
CREATE TABLE dim.DimPromotion (
    PromotionKey       INT          NOT NULL CONSTRAINT PK_DimPromotion PRIMARY KEY,
    PromotionCode      VARCHAR(20)  NOT NULL,
    PromotionName      VARCHAR(60)  NOT NULL,
    PromotionType      VARCHAR(30)  NOT NULL,
    PromotionDepthPct  DECIMAL(6,4) NOT NULL,
    PromotionSort      TINYINT      NOT NULL
);
GO

DROP TABLE IF EXISTS dim.DimProduct;
CREATE TABLE dim.DimProduct (
    ProductKey          INT          NOT NULL CONSTRAINT PK_DimProduct PRIMARY KEY,
    SKU                 VARCHAR(30)  NOT NULL,
    ProductName         VARCHAR(80)  NOT NULL,
    Category            VARCHAR(40)  NOT NULL,
    SubCategory         VARCHAR(40)  NOT NULL,
    ProductFamily       VARCHAR(80)  NOT NULL,
    LifecycleStage      VARCHAR(20)  NOT NULL,
    ListPrice           DECIMAL(12,2) NOT NULL,
    StandardCost        DECIMAL(12,2) NOT NULL,
    LaunchDate          DATE         NOT NULL,
    IsActive            BIT          NOT NULL,
    StrategicFlag       BIT          NOT NULL,
    ABCClass            CHAR(1)      NULL,
    LifetimeRevenue     DECIMAL(18,2) NULL,
    LifetimeGrossProfit DECIMAL(18,2) NULL
);
GO

DROP TABLE IF EXISTS dim.DimCustomer;
CREATE TABLE dim.DimCustomer (
    CustomerKey          INT           NOT NULL CONSTRAINT PK_DimCustomer PRIMARY KEY,
    CustomerID           VARCHAR(20)   NOT NULL,
    CustomerName         VARCHAR(120)  NOT NULL,
    SegmentKey           INT           NOT NULL CONSTRAINT FK_DimCustomer_Segment REFERENCES dim.DimSegment (SegmentKey),
    Industry             VARCHAR(40)   NOT NULL,
    AcquisitionDate      DATE          NOT NULL,
    CohortMonth          CHAR(7)       NOT NULL,
    CustomerType         VARCHAR(20)   NOT NULL,
    AcquisitionChannel   VARCHAR(40)   NOT NULL,
    EmployeeBand         VARCHAR(20)   NOT NULL,
    IsStrategic          BIT           NOT NULL,
    HomeCountry          VARCHAR(60)   NOT NULL,
    HomeRegion           VARCHAR(30)   NOT NULL,
    HomeTerritory        VARCHAR(40)   NOT NULL,
    AccountOwner         VARCHAR(60)   NOT NULL,
    SnapshotRevenue      DECIMAL(18,2) NOT NULL,
    SnapshotOrders       INT           NOT NULL,
    SnapshotGrossProfit  DECIMAL(18,2) NOT NULL,
    SnapshotAOV          DECIMAL(12,2) NOT NULL,
    SnapshotRecencyDays  INT           NOT NULL,
    SnapshotTenureMonths DECIMAL(6,1)  NOT NULL,
    SnapshotSessions     INT           NOT NULL,
    SnapshotTickets      INT           NOT NULL,
    SnapshotCSAT         DECIMAL(3,2)  NULL,
    RecencyScore         TINYINT       NULL,
    FrequencyScore       TINYINT       NULL,
    MonetaryScore        TINYINT       NULL,
    RFMScore             CHAR(3)       NULL,
    RFMSegment           VARCHAR(30)   NULL,
    CLVHistoric          DECIMAL(18,2) NULL,
    CLVForecast          DECIMAL(18,2) NULL,
    ChurnRiskScore       DECIMAL(5,1)  NULL,
    ChurnRiskBand        VARCHAR(10)   NULL,
    IsActiveAccount      BIT           NOT NULL
);
GO

DROP TABLE IF EXISTS dim.DimSalesperson;
CREATE TABLE dim.DimSalesperson (
    SalespersonKey  INT           NOT NULL CONSTRAINT PK_DimSalesperson PRIMARY KEY,
    EmployeeID      VARCHAR(20)   NOT NULL,
    SalespersonName VARCHAR(80)   NOT NULL,
    Role            VARCHAR(40)   NOT NULL,
    ManagerName     VARCHAR(60)   NOT NULL,
    HomeTerritory   VARCHAR(40)   NOT NULL,
    Region          VARCHAR(30)   NOT NULL,
    HireDate        DATE          NOT NULL,
    AnnualQuota     DECIMAL(14,2) NOT NULL,
    UPN             VARCHAR(120)  NOT NULL,
    IsActive        BIT           NOT NULL
);
GO

/* ---------------------------------------------------------------------------
   FACTS
   --------------------------------------------------------------------------- */
DROP TABLE IF EXISTS fact.FactSales;
CREATE TABLE fact.FactSales (
    SalesLineKey    BIGINT        NOT NULL CONSTRAINT PK_FactSales PRIMARY KEY,
    OrderKey        BIGINT        NOT NULL,
    OrderNumber     VARCHAR(30)   NOT NULL,
    OrderDateKey    INT           NOT NULL CONSTRAINT FK_FactSales_Date REFERENCES dim.DimDate (DateKey),
    CustomerKey     INT           NOT NULL CONSTRAINT FK_FactSales_Customer REFERENCES dim.DimCustomer (CustomerKey),
    ProductKey      INT           NOT NULL CONSTRAINT FK_FactSales_Product REFERENCES dim.DimProduct (ProductKey),
    SalespersonKey  INT           NOT NULL CONSTRAINT FK_FactSales_Rep REFERENCES dim.DimSalesperson (SalespersonKey),
    RegionKey       INT           NOT NULL CONSTRAINT FK_FactSales_Region REFERENCES dim.DimRegion (RegionKey),
    ChannelKey      INT           NOT NULL CONSTRAINT FK_FactSales_Channel REFERENCES dim.DimChannel (ChannelKey),
    PromotionKey    INT           NOT NULL CONSTRAINT FK_FactSales_Promo REFERENCES dim.DimPromotion (PromotionKey),
    Quantity        INT           NOT NULL,
    UnitListPrice   DECIMAL(12,2) NOT NULL,
    GrossListAmount DECIMAL(14,2) NOT NULL,
    DiscountAmount  DECIMAL(14,2) NOT NULL,
    NetRevenue      DECIMAL(14,2) NOT NULL,
    ProductCost     DECIMAL(14,2) NOT NULL,
    FreightCost     DECIMAL(14,2) NOT NULL,
    PromoInvestment DECIMAL(14,2) NOT NULL,
    DealType        VARCHAR(12)   NOT NULL,
    FiscalYear      SMALLINT      NOT NULL,
    CONSTRAINT CK_FactSales_Net CHECK (NetRevenue >= 0 AND DiscountAmount <= GrossListAmount)
);
CREATE INDEX IX_FactSales_Date     ON fact.FactSales (OrderDateKey) INCLUDE (NetRevenue, ProductCost);
CREATE INDEX IX_FactSales_Customer ON fact.FactSales (CustomerKey)  INCLUDE (NetRevenue);
CREATE INDEX IX_FactSales_Product  ON fact.FactSales (ProductKey)   INCLUDE (NetRevenue, ProductCost);
GO

DROP TABLE IF EXISTS fact.FactOrders;
CREATE TABLE fact.FactOrders (
    OrderKey       BIGINT        NOT NULL CONSTRAINT PK_FactOrders PRIMARY KEY,
    OrderNumber    VARCHAR(30)   NOT NULL,
    CreatedDateKey INT           NOT NULL CONSTRAINT FK_FactOrders_Created REFERENCES dim.DimDate (DateKey),
    ClosedDateKey  INT           NOT NULL,
    CustomerKey    INT           NOT NULL CONSTRAINT FK_FactOrders_Customer REFERENCES dim.DimCustomer (CustomerKey),
    SalespersonKey INT           NOT NULL CONSTRAINT FK_FactOrders_Rep REFERENCES dim.DimSalesperson (SalespersonKey),
    RegionKey      INT           NOT NULL CONSTRAINT FK_FactOrders_Region REFERENCES dim.DimRegion (RegionKey),
    ChannelKey     INT           NOT NULL CONSTRAINT FK_FactOrders_Channel REFERENCES dim.DimChannel (ChannelKey),
    Amount         DECIMAL(14,2) NOT NULL,
    FiscalYear     SMALLINT      NOT NULL
);
GO

DROP TABLE IF EXISTS fact.FactOpportunity;
CREATE TABLE fact.FactOpportunity (
    OpportunityKey       BIGINT        NOT NULL CONSTRAINT PK_FactOpportunity PRIMARY KEY,
    OpportunityNumber    VARCHAR(30)   NOT NULL,
    CreatedDateKey       INT           NOT NULL CONSTRAINT FK_Opp_Created REFERENCES dim.DimDate (DateKey),
    ClosedDateKey        INT           NULL,
    ExpectedCloseDateKey INT           NOT NULL CONSTRAINT FK_Opp_Expected REFERENCES dim.DimDate (DateKey),
    CustomerKey          INT           NOT NULL CONSTRAINT FK_Opp_Customer REFERENCES dim.DimCustomer (CustomerKey),
    SalespersonKey       INT           NOT NULL CONSTRAINT FK_Opp_Rep REFERENCES dim.DimSalesperson (SalespersonKey),
    RegionKey            INT           NOT NULL CONSTRAINT FK_Opp_Region REFERENCES dim.DimRegion (RegionKey),
    ChannelKey           INT           NOT NULL CONSTRAINT FK_Opp_Channel REFERENCES dim.DimChannel (ChannelKey),
    ProductKey           INT           NOT NULL CONSTRAINT FK_Opp_Product REFERENCES dim.DimProduct (ProductKey),
    Stage                VARCHAR(20)   NOT NULL,
    StageOrder           TINYINT       NOT NULL,
    Status               VARCHAR(10)   NOT NULL,
    Amount               DECIMAL(14,2) NOT NULL,
    Probability          DECIMAL(4,3)  NOT NULL,
    CycleDays            INT           NOT NULL,
    LossReason           VARCHAR(40)   NULL,
    ForecastCategory     VARCHAR(20)   NOT NULL,
    FiscalYear           SMALLINT      NOT NULL,
    CONSTRAINT CK_Opp_Status CHECK (Status IN ('Won', 'Lost', 'Open'))
);
GO

DROP TABLE IF EXISTS fact.FactReturns;
CREATE TABLE fact.FactReturns (
    ReturnKey      BIGINT        NOT NULL CONSTRAINT PK_FactReturns PRIMARY KEY,
    ReturnDateKey  INT           NOT NULL CONSTRAINT FK_Returns_Date REFERENCES dim.DimDate (DateKey),
    SalesLineKey   BIGINT        NOT NULL,
    OrderNumber    VARCHAR(30)   NOT NULL,
    CustomerKey    INT           NOT NULL CONSTRAINT FK_Returns_Customer REFERENCES dim.DimCustomer (CustomerKey),
    ProductKey     INT           NOT NULL CONSTRAINT FK_Returns_Product REFERENCES dim.DimProduct (ProductKey),
    RegionKey      INT           NOT NULL CONSTRAINT FK_Returns_Region REFERENCES dim.DimRegion (RegionKey),
    ChannelKey     INT           NOT NULL CONSTRAINT FK_Returns_Channel REFERENCES dim.DimChannel (ChannelKey),
    ReturnQuantity INT           NOT NULL,
    ReturnAmount   DECIMAL(14,2) NOT NULL,
    ReturnReason   VARCHAR(40)   NOT NULL,
    IsWarrantyClaim BIT          NOT NULL,
    FiscalYear     SMALLINT      NOT NULL
);
GO

DROP TABLE IF EXISTS fact.FactForecast;
CREATE TABLE fact.FactForecast (
    ForecastKey   BIGINT        NOT NULL CONSTRAINT PK_FactForecast PRIMARY KEY,
    FiscalMonthKey INT          NOT NULL CONSTRAINT FK_Forecast_Date REFERENCES dim.DimDate (DateKey),
    FiscalYear    SMALLINT      NOT NULL,
    [Version]     VARCHAR(20)   NOT NULL,
    RegionKey     INT           NOT NULL CONSTRAINT FK_Forecast_Region REFERENCES dim.DimRegion (RegionKey),
    ChannelKey    INT           NOT NULL CONSTRAINT FK_Forecast_Channel REFERENCES dim.DimChannel (ChannelKey),
    ForecastAmount DECIMAL(14,2) NOT NULL,
    CONSTRAINT CK_Forecast_Version CHECK ([Version] IN ('Budget', 'Latest Estimate'))
);
GO

DROP TABLE IF EXISTS fact.FactCustomerActivity;
CREATE TABLE fact.FactCustomerActivity (
    ActivityKey        BIGINT      NOT NULL CONSTRAINT PK_FactActivity PRIMARY KEY,
    MonthDateKey       INT         NOT NULL CONSTRAINT FK_Activity_Date REFERENCES dim.DimDate (DateKey),
    CustomerKey        INT         NOT NULL CONSTRAINT FK_Activity_Customer REFERENCES dim.DimCustomer (CustomerKey),
    WebSessions        INT         NOT NULL,
    SupportTickets     INT         NOT NULL,
    AvgResolutionHours DECIMAL(6,1) NULL,
    CSATScore          DECIMAL(3,2) NULL,
    DaysSinceLastOrder INT         NOT NULL,
    IsChurnEvent       BIT         NOT NULL,
    FiscalYear         SMALLINT    NOT NULL
);
GO

/* ---------------------------------------------------------------------------
   AUDIT
   --------------------------------------------------------------------------- */
DROP TABLE IF EXISTS audit.LoadLog;
CREATE TABLE audit.LoadLog (
    LoadId       INT IDENTITY(1,1) PRIMARY KEY,
    TableName    VARCHAR(60)   NOT NULL,
    RowsLoaded   INT           NOT NULL,
    LoadedAtUtc  DATETIME2(0)  NOT NULL CONSTRAINT DF_LoadLog_At DEFAULT SYSUTCDATETIME(),
    DurationMs   INT           NOT NULL,
    Status       VARCHAR(12)   NOT NULL,
    Message      VARCHAR(400)  NULL
);
GO
