# Power BI Architecture

## 1. Four layers, four owners

| Layer | Artefact | Owner | Change control |
|---|---|---|---|
| Semantic model | `Enterprise_Sales_Analytics.SemanticModel/definition/**/*.tmdl` | BI architect | PR + gate |
| Report layer | `Enterprise_Sales_Analytics.Report/definition/**` | Analytics engineer | PR + gate |
| Theme layer | `powerbi/theme/aurelia_executive_theme.json` | Design lead | PR |
| Measures layer | `Sales Measures` and `Model Measures` tables (inside the model) | Analytics lead | PR + metric dictionary update |

The measures layer lives inside the semantic model because Power BI has no
separate measure artefact - but it is treated as its own layer: it is the only
place measures may be defined, it has its own 9-folder taxonomy, and every
measure must appear in `docs/13_metric_dictionary.md`.

## 2. Semantic model design

```mermaid
flowchart TB
    subgraph DIMS["Conformed dimensions (8)"]
        D1[DimDate]
        D2[DimCustomer]
        D3[DimProduct]
        D4[DimSalesperson]
        D5[DimRegion]
        D6[DimChannel]
        D7[DimSegment]
        D8[DimPromotion]
    end
    subgraph FACTS["Facts (6)"]
        F1[FactSales]
        F2[FactOrders]
        F3[FactReturns]
        F4[FactForecast]
        F5[FactCustomerActivity]
        F6[FactOpportunity]
    end
    subgraph SPEC["Model-only tables"]
        M1["Sales Measures<br/>Model Measures<br/>99 measures"]
        M2["Metric Selection<br/>disconnected"]
    end
    D1 --> F1
    D1 --> F2
    D1 --> F3
    D1 --> F4
    D1 --> F5
    D1 --> F6
    D2 --> F1
    D2 --> F3
    D2 --> F5
    D3 --> F1
    D3 --> F3
    D5 --> F1
    D5 --> F4
    D5 --> F6
    D6 --> F1
    D6 --> F2
    D6 --> F4
    D6 --> F6
    D4 --> F1
    D4 --> F6
    D7 --> D2
    D8 --> F1
    M2 -.-> M1
```

**Properties applied to every relationship:** `crossFilteringBehavior:
oneDirection`, integer keys, no `isActive: false` without a matching
`USERELATIONSHIP` measure.

## 3. Measure layer conventions

1. **Naming.** `[Base Metric]` → `[Base Metric %]` → `[Base Metric YoY %]`.
   Never `Total Sales 2` or `KPI_Final_v3`.
2. **Explicit `DIVIDE`.** Every ratio uses `DIVIDE(numerator, denominator)`; no
   `/` operator anywhere in the model (division by zero returns blank, not an
   error, and blank renders as an em dash rather than `Infinity`).
3. **Variables over repetition.** Every measure that references the same
   expression twice uses `VAR` - it is both faster and readable.
4. **No `FILTER` over a fact table.** Slicing uses `KEEPFILTERS` or a direct
   column predicate; `FILTER(FactSales, ...)` is banned in the model.
5. **Format strings on the measure.** Currency, percentage and integer formatting
   is declared once, in the measure, so a visual cannot render `0.349` as a rate.
6. **Display folders mandatory.** 9 folders, no measure at the table root.
7. **Description on every measure.** Shown as a tooltip in the field list and used
   as the definition source for the metric dictionary.

## 4. Report layer architecture

| Concern | Implementation |
|---|---|
| Canvas | 1280 × 720, 16:9, 8px grid, 24px margins |
| Navigation | Persistent left rail (200px) with 8 page buttons + reset; current page highlighted by a shape with `page.name` conditional fill |
| Global filters | 5 synced slicer groups (`s_fy`, `s_region`, `s_channel`, `s_segment`, `s_category`) + metric selector, all in a collapsible filter panel |
| Narrative | Every page has a "So what" text box bound to measures via dynamic titles, not static prose |
| Tooltips | 2 dedicated tooltip pages (320×240): customer tooltip (CLV, RFM, retention) and product tooltip (margin, returns, ABC class) |
| Drillthrough | Hidden page "9. Account Deep Dive", filtered on `DimCustomer[CustomerKey]`, reachable from every customer visual |
| Bookmarks | Documented, not authored (see `12_dashboard_design_spec.md` §7) |
| Mobile | Documented layout, not authored (§8) - phone canvas is a Desktop-only artefact |

## 5. Theme layer

`powerbi/theme/aurelia_executive_theme.json` defines:

- A 12-colour categorical palette (deep navy, slate, teal, amber, clay) chosen for
  colour-blind safety and print legibility.
- Semantic colours bound to named measures: positive growth teal, negative clay,
  warning amber - applied through conditional formatting, not per-visual.
- Typography: Segoe UI Semibold 20pt titles, 11pt body, 9pt captions, tabular
  numerals for all figures.
- Card and table defaults: no borders, 4px radius, 1px #E6E9EF grid lines.

The theme is referenced **by path at deploy time**, and the report ships with
`themeCollection: {}` so that a missing theme file degrades to the Power BI
default rather than a broken report. This is deliberate: a broken theme reference
prevents the report from opening at all.

## 6. Storage mode decision

| Mode | Verdict | Reason |
|---|---|---|
| Import | **Selected** | 38k fact rows, ~14 MB compressed; refresh 40s; all DAX available |
| DirectQuery | Rejected | Adds latency to every visual for a dataset that fits in memory |
| Composite | Rejected | No real-time requirement; adds complexity and aggregation-management overhead |
| Direct Lake | Documented alternative | Correct choice at Fabric scale (>1 GB, frequent small updates); requires F2+ capacity |

## 7. Git integration strategy

```
main            protected; deployable; gate must pass
 ├── feat/*     page or measure work; PR into main
 ├── fix/*      defect; PR into main
 └── release/*  tagged; deployed to Test then Prod
```

- PBIP is text-first: TMDL for the model, JSON for the report. Both diff cleanly.
- `.gitignore` excludes `.pbi/` (local cache), `*.pbix`, `*.pbip.local`, and
  anything under `data/raw/` that is not a generated extract.
- **No binary artefacts in git.** A `.pbix` in a repository is an un-reviewable
  blob; this project ships PBIP only.
- Commit convention: `feat(report): add funnel stage conversion` /
  `fix(model): correct inactive date role on FactReturns`.

## 8. Environment strategy

| Environment | Workspace | Data | Refresh | Purpose |
|---|---|---|---|---|
| Dev | `Sales Analytics - Dev` | Full synthetic extract | Manual | Build |
| Test | `Sales Analytics - Test` | Full extract, frozen snapshot | Nightly | UAT, RLS impersonation tests |
| Prod | `Sales Analytics - Prod` | Warehouse | 06:00 UTC daily | Executives |

Promotion is by deployment pipeline (Dev → Test → Prod), not by re-publishing
from Desktop. The semantic model and the report are promoted together, because a
report referencing a measure that exists only in Dev is the most common
production breakage in Power BI estates.

## 9. Performance budget

| Interaction | Budget | How it is met |
|---|---|---|
| Page load | < 2s | Import mode, no page > 12 visuals, no `FILTER` over facts |
| Slicer click | < 500ms | 5 synced slicers only; no high-cardinality slicer on the canvas |
| Matrix render (customer) | < 3s | Top-N + "others", no custom visual |
| Model size | < 50 MB | 16 tables, 0 calculated columns on facts, Auto Date/Time off |
| Refresh | < 5 min | Set-based SQL, truncate + insert, no per-row logic |
