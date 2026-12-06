# Data Model

## 1. Star schema

```mermaid
erDiagram
    DimDate ||--o{ FactSales : OrderDateKey
    DimDate ||--o{ FactOrders : OrderDateKey
    DimDate ||--o{ FactReturns : ReturnDateKey
    DimDate ||--o{ FactForecast : FiscalMonthKey
    DimDate ||--o{ FactCustomerActivity : MonthDateKey
    DimCustomer ||--o{ FactSales : CustomerKey
    DimCustomer ||--o{ FactOrders : CustomerKey
    DimCustomer ||--o{ FactReturns : CustomerKey
    DimCustomer ||--o{ FactCustomerActivity : CustomerKey
    DimProduct ||--o{ FactSales : ProductKey
    DimProduct ||--o{ FactReturns : ProductKey
    DimChannel ||--o{ FactSales : ChannelKey
    DimChannel ||--o{ FactOrders : ChannelKey
    DimChannel ||--o{ FactForecast : ChannelKey
    DimChannel ||--o{ FactOpportunity : ChannelKey
    DimRegion ||--o{ FactSales : RegionKey
    DimRegion ||--o{ FactForecast : RegionKey
    DimRegion ||--o{ FactOpportunity : RegionKey
    DimSalesperson ||--o{ FactSales : SalespersonKey
    DimSalesperson ||--o{ FactOpportunity : OwnerKey
    DimSegment ||--o{ DimCustomer : SegmentKey
    DimPromotion ||--o{ FactSales : PromotionKey

    DimDate {
        int DateKey PK
        date Date
        int FiscalYear
        int FiscalQuarter
        int FiscalMonth
        bool IsInActualsScope
    }
    DimCustomer {
        int CustomerKey PK
        string CustomerName
        int SegmentKey FK
        string Industry
        string HomeRegion
        int AcquisitionDateKey
    }
    DimProduct {
        int ProductKey PK
        string ProductName
        string Category
        string SubCategory
        string LifecycleStage
        decimal ListPrice
        decimal StandardCost
    }
    DimSalesperson {
        int SalespersonKey PK
        string SalespersonName
        string Region
        string Territory
        decimal AnnualQuota
    }
    DimRegion {
        int RegionKey PK
        string Region
        string Country
        string Territory
    }
    DimChannel {
        int ChannelKey PK
        string Channel
        string RouteToMarket
    }
    DimSegment {
        int SegmentKey PK
        string Segment
        string ServiceTier
    }
    DimPromotion {
        int PromotionKey PK
        string PromotionName
        string PromotionType
    }
    FactSales {
        bigint SalesKey PK
        int OrderDateKey FK
        string OrderNumber
        int CustomerKey FK
        int ProductKey FK
        int SalespersonKey FK
        int RegionKey FK
        int ChannelKey FK
        int PromotionKey FK
        decimal Quantity
        decimal GrossListAmount
        decimal DiscountAmount
        decimal NetRevenue
        decimal ProductCost
        decimal PromoInvestment
        decimal FreightCost
    }
    FactOrders {
        bigint OrderKey PK
        string OrderNumber
        int OrderDateKey FK
        int CustomerKey FK
        int ChannelKey FK
        decimal OrderValue
        string DealType
    }
    FactReturns {
        bigint ReturnKey PK
        string ReturnNumber
        int ReturnDateKey FK
        int CustomerKey FK
        int ProductKey FK
        decimal ReturnValue
        string Reason
    }
    FactForecast {
        bigint ForecastKey PK
        int FiscalMonthKey FK
        int RegionKey FK
        int ChannelKey FK
        string Version
        decimal ForecastAmount
    }
    FactCustomerActivity {
        bigint ActivityKey PK
        int MonthDateKey FK
        int CustomerKey FK
        int SupportTickets
        decimal CSATScore
        int WebSessions
        int ActiveUsers
    }
    FactOpportunity {
        bigint OpportunityKey PK
        int CreatedDateKey FK
        int ClosedDateKey FK
        int RegionKey FK
        int ChannelKey FK
        int OwnerKey FK
        decimal Amount
        decimal Probability
        string Stage
        string Status
        int CycleDays
        string LossReason
    }
```

## 2. Grain, keys and row counts

| Table | Grain | Rows | Notes |
|---|---|---|---|
| `FactSales` | One invoice line | 38,432 | Additive; the only table with revenue |
| `FactOrders` | One order header | 21,610 | Order value, deal type; no revenue (avoids double count) |
| `FactReturns` | One return line | 1,089 | Negative-side fact, 2.83% of revenue |
| `FactForecast` | Territory × channel × fiscal month × version | 6,624 | Budget and Latest Estimate, FY2024+ |
| `FactCustomerActivity` | Customer × month | 36,492 | Tickets, CSAT, sessions, active users |
| `FactOpportunity` | One opportunity | 50,302 | Pipeline grain; enables win rate and velocity |
| `DimCustomer` | One account | 2,890 | 2,232 with revenue |
| `DimProduct` | One SKU | 426 | Flattened hierarchy |
| `DimSalesperson` | One rep | 140 | Quota carried here, not on the fact |
| `DimDate` | One day | 1,885 | 2023-01-01 → 2027-03-31, marked date table |
| `DimRegion` | One territory | 18 | 4 regions, 14 countries |
| `DimPromotion` | One promotion | 14 | Type + funding mechanism |

**Key convention.** Every dimension has an integer surrogate key; every fact
carries only surrogate keys plus degenerate attributes (`OrderNumber`,
`ReturnNumber`). Natural keys are hidden from the report view.

## 3. Relationship rules (all 32)

1. **Single direction, dimension → fact.** 32 of 32 relationships are
   `crossFilteringBehavior: oneDirection`. There is no bidirectional relationship
   in the model, and therefore no ambiguity visible to the DAX engine.
2. **One active relationship per date role.** `FactSales` has three date
   relationships: `OrderDateKey` (active), `ShipDateKey` and `DueDateKey`
   (inactive, activated by `USERELATIONSHIP` in three specific measures -
   shipping latency, payment terms, revenue recognition timing).
3. **No fact-to-fact relationships.** Cross-fact analysis is done by conformed
   dimensions only. Returns are analysed against sales through `DimProduct` and
   `DimDate`, never through a direct join.
4. **Segment is a customer attribute.** `DimSegment` joins `DimCustomer` only. It
   is not on any fact. Putting it on the fact would create two filter paths to the
   same rows - the single most common cause of unexplained double counting.
5. **Geography is at point of sale.** Facts carry `RegionKey` (where the order was
   booked). `DimCustomer.HomeRegion` exists as a text attribute for account
   analysis but is deliberately *not* related to `DimRegion`.
6. **`Metric Selection` is disconnected.** A one-column calculated table with no
   relationship, used only to drive `[Selected Metric]`.

## 4. Model optimisations

| Optimisation | Implementation | Effect |
|---|---|---|
| Hidden keys | All `*Key` columns `isHidden: true` | Report authors cannot build a key-based visual; 0 accidental cartesian products |
| Dedicated measure table | `Sales Measures` + `Model Measures`, no columns | Measures are findable; 0 measures on fact tables |
| Display folders | 9 folders (Executive KPIs, Revenue, Profitability, Customers, Forecasting, Sales, Growth, Data Quality, Performance) | 99 measures navigable in under 5 seconds |
| No calculated columns on facts | All derivations are measures | Fact table stays narrow; no refresh-time cost |
| Marked date table | `DimDate` with `dataCategory: Time` | Time intelligence works without Auto Date/Time; removes 6 hidden date tables |
| Auto Date/Time off | `__PBI_TimeIntelligenceEnabled = 0` | Model size reduced by ~12 MB |
| Integer surrogate keys | `int64` FK/PK | Faster relationships than string keys |
| VertiPaq-friendly cardinality | 426 products, 2,890 customers, 1,885 dates | All dimensions under 3k rows - dictionary encoding is near-optimal |
| Measure-driven formatting | Format strings on measures | No visual-level formatting drift between pages |
| Inactive relationships over `FILTER` | `USERELATIONSHIP` in 3 measures | Set-based, no row-by-row `FILTER` over a fact table |

## 5. What was deliberately not built

| Not built | Why |
|---|---|
| Snowflaked product hierarchy | Adds a join, slows the model, creates a filter path; 426 rows do not need normalisation |
| A second date table per role | Three inactive relationships replace three tables |
| `FactBudget` separate from `FactForecast` | Version column halves table count |
| Order-level forecast | The business commits monthly by territory; order-level forecast would fabricate precision |
| Calculated table for RFM | RFM is a measure over `DimCustomer`; a calculated table would need a refresh-time scan of 38k rows and duplicate the segment logic |
