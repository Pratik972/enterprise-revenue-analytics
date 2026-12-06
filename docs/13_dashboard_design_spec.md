# Dashboard Design Specification

11 pages: 8 analytical, 1 hidden drillthrough page, 2 tooltip pages. 170 visuals.
Canvas 1280 × 720. Every page carries the same five-part narrative block and the
same filter panel, so a reader never has to re-learn the layout.

---

## 0. Global frame

| Element | Placement | Behaviour |
|---|---|---|
| Navigation rail | 0-200px, full height | 8 page buttons; current page highlighted by a 4px teal bar driven by `page.name` |
| Filter panel | 200-320px, collapsible | 5 synced slicers + metric selector + reset button |
| Narrative block | Top 200-320px, full width minus rail | "So what" — 3 lines, dynamic where possible |
| KPI strip | 320-420px | 4-6 cards, consistent order on every page |
| Analysis area | 420-720px | 2-4 visuals, never more than 6 |
| Footer | bottom 16px | Granularity, last refresh, DQ score, source |

**Navigation is a rail, not tabs**, because tabs force a page reload and lose
filter context in the reader's head; a rail keeps the same frame visible.

---

## 1. Executive Overview — health check in 20 seconds

**Decision:** does the quarter need intervention, and where?

| Visual | Type | Fields |
|---|---|---|
| Headline | Card | `Total Revenue`, `Revenue YoY %`, `Gross Margin %`, `Executive Health Score` |
| Revenue trend | Line + column combo | `Revenue YTD` by fiscal month, `Plan Amount` as reference line |
| Margin bridge | Waterfall | FY2023 margin → price → volume → mix → discount → current margin |
| Segment performance | Matrix with data bars | Segment × revenue, GM %, retention |
| Risk panel | Card + text | `Customers at Risk`, `Revenue at Risk`, `Forecast Bias %` |

**Narrative:** what happened (growth is decelerating), why (discount), impact
(632 bps), action (discount floor), financial value ($2.4M-$3.2M).

---

## 2. Revenue Intelligence — where growth comes from

**Decision:** is growth durable, and which route to market deserves more funding?

| Visual | Type | Purpose |
|---|---|---|
| Revenue by month vs plan | Line + column | Trend and plan gap |
| Growth decomposition | Waterfall | Price / volume / mix / new / churn contribution |
| Channel performance | Scatter | Revenue vs margin, bubble = discount depth |
| Promotion impact | Clustered bar | Revenue with/without promotion, `Promotion ROI` |
| Deal-type mix | 100% stacked column | New vs expansion vs renewal over time |

The scatter is the page's centre: a channel in the bottom-right quadrant is high
revenue, low margin — the definition of bought growth.

---

## 3. Customer Intelligence — value, not size

**Decision:** which accounts get human coverage next quarter?

| Visual | Type | Purpose |
|---|---|---|
| RFM matrix | Matrix + conditional formatting | Segment × customers, revenue, share |
| CLV distribution | Histogram | Where value concentrates |
| Retention cohort | Matrix heat map | Cohort × month index, retention % |
| Churn risk queue | Table | Customer, revenue, risk band, primary driver |
| Concentration | Pareto | Cumulative revenue by customer rank |

Drillthrough to "9. Account Deep Dive" from every customer visual.

---

## 4. Product Intelligence — margin, not units

**Decision:** retire, re-rate or reinvest?

| Visual | Type | Purpose |
|---|---|---|
| Category margin trend | Line | GM % by category by fiscal year |
| ABC classification | Bar with cumulative line | Pareto curve, A/B/C bands |
| Margin vs revenue | Scatter | SKUs above/below the group margin line |
| Return rate | Bar | Return % by category, with reason split |
| Contribution waterfall | Waterfall | Revenue → COGS → promo → freight → contribution |

---

## 5. Regional Performance — compare like with like

**Decision:** where does the next headcount go?

| Visual | Type | Purpose |
|---|---|---|
| Region scorecard | Matrix | Revenue, growth, GM %, retention, win rate per region |
| Country contribution | Bar (top 10 + other) | Country-level revenue with growth colouring |
| Territory velocity | Scatter | `Sales Velocity` vs quota attainment |
| Regional tooltip | Hover | 320×240 page with the region's trend and top product |

Drillthrough to the region tooltip on hover gives depth without adding visuals.

---

## 6. Sales Funnel — where deals die

**Decision:** fix conversion at the right stage.

| Visual | Type | Purpose |
|---|---|---|
| Funnel | Funnel visual | Stage counts and conversion % |
| Stage conversion | Bar | Stage-to-stage drop, ranked |
| Cycle time | Bar | `Average Cycle Days` by channel |
| Loss reasons | Donut | Loss reason share, price highlighted |
| Velocity ranking | Table | `Sales Velocity` by region × channel with rank |

---

## 7. Forecast & Outlook — is the commit credible?

**Decision:** accept, discount or re-plan the number.

| Visual | Type | Purpose |
|---|---|---|
| Actual vs Budget vs Latest | Line | Three lines, one axis, actuals to date |
| Accuracy trend | Column + line | `Forecast Accuracy %` and `Forecast Bias %` by fiscal year |
| Bias by region | Bar | Signed bias, worst region highlighted |
| Coverage | Card + gauge | `Forecast Coverage Ratio` against the 3.0x threshold |
| Waterfall | Waterfall | Commit → bias correction → risk-adjusted outlook |

---

## 8. Decision Center — the consulting page

**Decision:** what do we approve this week?

Five decision cards, each with: the finding, the owner, the value, the deadline,
and the measure that proves it moved. This page is deliberately text-heavy; it is
the page a COO forwards.

| Card | Contains |
|---|---|
| D1 Pricing | Discount floor, margin uplift, `Discount %` and `Gross Margin %` |
| D2 Portfolio | MS re-rate + hardware exit, $2.4M, `Contribution Margin %` by category |
| D3 Retention | Mid-Market onboarding pilot, $1.4M, `Customer Retention Rate` |
| D4 Forecast | Bias correction, $11M guidance risk, `Forecast Bias %` |
| D5 Coverage | CLV reallocation, $2.9M, `Customer Lifetime Value` deciles |

---

## 9. Drillthrough — Account Deep Dive (hidden)

Filtered on `DimCustomer[CustomerKey]`. Contents: account header (name, segment,
region, tenure), revenue trend, product mix, service quality (`Average CSAT`,
tickets), RFM and CLV position, and the next-best action. Reachable from pages 3,
5 and 8.

## 10. Tooltip pages

| Page | Size | Contents |
|---|---|---|
| Tooltip - Region | 320 × 240 | Revenue trend, GM %, top product, growth |
| Tooltip - Product | 320 × 240 | Margin vs category, return rate, ABC class, units |

Tooltips are built as pages, not as default tooltips, so they can carry measures
and a second visual rather than a single value.

---

## 11. Global slicers and sync

| Slicer | Field | Group | Synced to |
|---|---|---|---|
| Fiscal Year | `DimDate[FiscalYear]` | `s_fy` | All pages |
| Region | `DimRegion[Region]` | `s_region` | All pages |
| Channel | `DimChannel[Channel]` | `s_channel` | All pages |
| Segment | `DimSegment[Segment]` | `s_segment` | Pages 1, 3, 5, 8 |
| Product Category | `DimProduct[Category]` | `s_category` | Pages 1, 2, 4, 8 |
| Metric selector | `Metric Selection[Metric]` | `s_metric` | Pages 2, 4, 5 |
| Country | `DimRegion[Country]` | — | Page 5 only (cascades from Region) |
| Customer type | `DimCustomer[CustomerType]` | — | Page 3 only |
| Promotion type | `DimPromotion[PromotionType]` | — | Page 2 only |
| Salesperson | `DimSalesperson[SalespersonName]` | — | Page 6 only |

**Deliberate omissions from the global panel.** Country, salesperson and promotion
are high-cardinality and would dominate the canvas; they live on the page where
they change the decision. A 10-slicer panel is a filter form, not a dashboard.

**Interaction rules.** Cross-filtering is enabled from KPI cards and matrices;
charts cross-highlight; the trend chart on pages 1, 2 and 7 is set to *none* so the
time axis does not collapse when a category is selected.

---

## 12. Advanced features

| Feature | Implementation | Notes |
|---|---|---|
| Synced slicers | 5 slicer groups, page-synced | Sync group IDs in `report.json` |
| Dynamic measure switching | `Metric Selection` + `[Selected Metric]` + `Page Title` | Disconnected table; no field parameters |
| Dynamic titles | `Page Title` measure on every page header | States the filtered number |
| Custom tooltips | 2 tooltip pages | 320×240 |
| Drillthrough | `p09_customer_detail`, filtered on `CustomerKey` | Header card with "back" action |
| Custom navigation | Rail buttons with `page.navigation` action | Current page highlighted |
| Conditional formatting | Margin vs target: colour scale; growth: diverging; risk: icon set | Rule table in §13 |
| Executive narratives | Text boxes bound to measures where possible; static where not | Reviewed for accuracy against `data_facts.json` |
| Information panel | A "ⓘ" button opening a tooltip listing source, grain, refresh, DQ score | Prevents "where does this come from" |
| Reset filters | Bookmark + button (Desktop step) | Clears 5 synced slicers and the metric selector |

## 13. Conditional formatting rules

| Visual | Field | Rule |
|---|---|---|
| KPI cards | `Revenue YoY %` | teal ≥ 5%, amber 0-5%, clay < 0 |
| Margin matrix | `Gross Margin %` | 3-stop scale clay → amber → teal, centred on 37.5% target |
| Region table | `Revenue vs Plan %` | data bar, negative in clay |
| Risk queue | `RiskScore` band | icon set: Critical red, High amber, Medium grey, Low teal |
| Funnel | stage conversion | data bar scaled per stage, not globally |
| Product scatter | `Contribution Margin %` | colour by above/below group margin |

## 14. Bookmark strategy

| Bookmark | Purpose | Authored |
|---|---|---|
| `BM_Reset` | Clear all filters | Desktop step (§15) |
| `BM_FiltersOpen` / `BM_FiltersClosed` | Expand/collapse filter panel | Desktop step |
| `BM_View_Revenue` / `BM_View_Margin` | Toggle the analysis area between revenue and margin visuals | Desktop step |
| `BM_Narrative` | Show/hide the narrative block for presenting | Desktop step |

**Why not authored as files:** bookmarks live inside `report.json` in a structure
Desktop rewrites on every save. Hand-writing them risks a report that will not
open. The steps below produce them exactly.

## 15. Desktop steps still required (exact)

1. **Reset button:** View → Bookmarks → Add → name `BM_Reset` → tick *Data* only →
   Edit each slicer's *Reset all* equivalent by setting the slicer to "All" →
   save bookmark → insert Button → Action: Bookmark → `BM_Reset`.
2. **Filter panel toggle:** two bookmarks capturing the panel's visibility state
   (`BM_FiltersOpen`, `BM_FiltersClosed`) → button with Action: Bookmark, toggling
   between them via the *Alternate* action.
3. **Metric view toggle:** two bookmarks capturing the analysis-area visibility →
   button group with two states.
4. **Mobile layout:** View → Mobile layout → drag the KPI strip to the top, one
   visual per row, hide the navigation rail and the filter panel → Save.
5. **Publish the theme:** View → Themes → Browse for themes →
   `powerbi/theme/aurelia_executive_theme.json`.

## 16. Accessibility

| Requirement | Implementation |
|---|---|
| Contrast | All text ≥ 4.5:1 on its background; verified against the palette |
| Colour independence | Risk and growth use icon/shape as well as colour |
| Alt text | Every visual has `altText` describing the insight, not the chart type |
| Tab order | Rail → filter panel → KPI strip → analysis area |
| Font size | Minimum 9pt body, 11pt default; no text below 9pt anywhere |
| Data table alternative | Every chart on pages 1-8 has a table view available via the visual header |
