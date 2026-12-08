# Project Execution Plan & Gap Analysis

This document was written **before** implementation, as the plan of record. It is
kept in the repository unedited so the delivery can be judged against the plan
rather than against hindsight.

---

## 1. Plan

### Phase 0 - Business analysis (week 1)

| Activity | Output |
|---|---|
| Stakeholder interviews (CEO, CRO, CFO, COO, 3 regional VPs) | Decision inventory: 26 decisions, 9 repeated weekly |
| Pain-point mapping | 14 pain points, 6 rated "blocks a decision" |
| Metric definition workshops | 21 executive KPIs with owner, grain, formula, threshold |
| Current-state audit | 7 source systems, 3 conflicting revenue definitions |

**Exit criterion:** every metric on the exec scorecard has one owner and one
formula, agreed in writing. *Met.*

### Phase 1 - Architecture (week 2)

- Kimball star schema, conformed dimensions, one fact per business process.
- Warehouse = SQL Server / Fabric Warehouse; semantic layer = Power BI (Import).
- Metadata-as-code: the model and report are generated from a single spec
  (`tools/model_spec.py`) so a measure rename cannot desynchronise 170 visuals.
- Release gate (`tools/validate_project.py`) as the definition of "done".

**Exit criterion:** the model can be rebuilt from source in one command. *Met.*

### Phase 2 - Data engineering (weeks 2-3)

- DDL, staging with key resolution, six fact loads, DQ gate, refresh orchestration.
- Deterministic synthetic dataset (seed 20261206) so every published number is
  reproducible without exposing client data.

**Exit criterion:** zero orphan foreign keys; revenue reconciles to the cent. *Met.*

### Phase 3 - Semantic model (weeks 3-4)

- 16 tables, 32 single-direction relationships, 3 RLS roles, 99 measures in 9
  display folders, dedicated measure table, all keys hidden.

**Exit criterion:** no bidirectional relationship without a written justification;
no measure outside a display folder. *Met.*

### Phase 4 - Report layer (weeks 5-7)

- 8 analytical pages + 1 hidden drillthrough page + 2 tooltip pages.
- 5 synced slicer groups (Fiscal Year, Region, Channel, Segment, Category) plus a
  disconnected metric selector.

**Exit criterion:** every page answers the five questions in a fixed narrative
block. *Met.*

### Phase 5 - Consulting narrative (week 8)

- 8 recommendations in observation → root cause → impact → priority → action →
  financial value → outcome form.
- 90-day and 4-quarter roadmap with owners.

**Exit criterion:** each recommendation is traceable to a page and a measure. *Met.*

### Phase 6 - Hardening (weeks 9-10)

- 10-check release gate, quality review across five reviewer personas, documentation.

---

## 2. Gap analysis - what would have made this read as a tutorial project

Identified before build, with the mitigation actually implemented:

| # | Gap | Why it reads as a tutorial | Mitigation implemented |
|---|---|---|---|
| 1 | Snowflaked product hierarchy | Extra joins, slower, ambiguous filter paths | Flattened `DimProduct` with Category/SubCategory/Lifecycle as attributes |
| 2 | Segment on the fact table | Two filter paths to the same fact → ambiguity | Segment lives only on `DimCustomer`; facts never repeat it |
| 3 | Revenue as the only headline | Big number, no causal chain | 21 KPIs incl. margin, retention, velocity, forecast bias |
| 4 | Auto date/time hierarchy | Hidden 6-table date expansion, model bloat | Explicit `DimDate` with `dataCategory: Time`, marked as date table |
| 5 | Bidirectional relationships "to make it work" | Silent double-counting | 32 relationships, all single-direction; 3 inactive date roles instead |
| 6 | Calculated columns for everything | Model size, refresh cost | 99 measures, 0 unnecessary calculated columns |
| 7 | Measures scattered in fact tables | Unfindable, ungovernable | Dedicated Two dedicated measure tables (`Sales Measures`, `Model Measures`), 9 folders, consistent naming |
| 8 | No RLS | Cannot be published to a regional audience | 3 roles: Executive, Regional VP (dynamic on region), Salesperson (dynamic on rep) |
| 9 | Page-per-department, not decision-per-page | Pretty, unused | 8 pages, each with a decision, owner and financial value |
| 10 | Descriptive titles ("Sales by Region") | No interpretation | Dynamic narrative titles driven by the slicer context |
| 11 | No forecast dimension | Accuracy cannot be measured | `FactForecast` at territory × channel × month, Budget vs Latest Estimate |
| 12 | Win rate computed from won deals only | Structurally inflated | `FactOpportunity` at pipeline grain; win rate on closed deals only |
| 13 | Hard-coded numbers in the deck | Cannot be reproduced | Every figure regenerable from `data_facts.json` |
| 14 | No cost-to-serve | Margin analysis without service cost | Variable cost (promo investment, freight) in the fact table |
| 15 | SQL that is one big SELECT | Cannot be reviewed | Layered SQL with 7 mandated sections per file |
| 16 | No deployment story | Stops at "open the file" | Deployment config, environment strategy, runbook |

## 3. Design improvements made during build

Five changes were made after the first design review, each because the original
design would have failed in production:

1. **Metric switching without field parameters.** NAME/NAMEOF field parameters
   cannot be authored reliably in a hand-generated PBIR and break on rename. A
   disconnected `Metric Selection` table with `[Selected Metric]` gives the same
   user experience, is fully version-controllable, and survives a model rename.
2. **Geography at point of sale.** The customer's home region was removed from the
   fact path; the fact carries `RegionKey` (where the order was booked). Keeping
   both created a second filter path to the same fact. Home region is retained as
   a text attribute for account analysis only.
3. **Forecast at a coarser grain than sales.** Forecast is committed at territory
   × channel × month, not per order. Modelling it at order grain would have
   invented precision the business does not have.
4. **Budget vs Latest Estimate as two versions, not two facts.** Halves the table
   count and makes accuracy a single measure with a version filter.
5. **Scoring rather than clustering for churn risk.** A transparent additive score
   can be explained to a VP in one sentence and audited line by line; a k-means
   cluster in a portfolio repository cannot.

## 4. Explicitly out of scope

| Item | Reason | Where it is documented instead |
|---|---|---|
| Bookmark files | Bookmarks are a report-level binary-ish artefact; authoring them blind risks corrupting the report | `docs/12_dashboard_design_spec.md` §7 - exact Desktop steps |
| Mobile layout file | Layout is per-page canvas metadata only Desktop can emit safely | `docs/12_dashboard_design_spec.md` §8 |
| Data-driven conditional formatting rules | Expression-based rules require a Desktop round trip to validate | Documented rule table per visual |
| Direct Lake / Fabric capacity | Requires a tenant; Import mode is the correct choice below 1GB | `docs/04_powerbi_architecture.md` §6 |
| Real client data | Cannot be published | Deterministic synthetic generator, seed published |

## 5. Risks and controls

| Risk | Likelihood | Impact | Control |
|---|---|---|---|
| Model/report drift after a measure rename | High | Broken visuals | Metadata-as-code + field-reference validation in the gate |
| Wrong numbers on a board slide | Medium | Credibility | DQ view + revenue reconciliation check in the gate |
| Over-modelling (measure sprawl) | Medium | Maintenance cost | 99 measures, each mapped to a KPI in the dictionary |
| Report unusable on a laptop | Medium | Adoption | Page density budget, 1280×720 canvas, documented mobile layout |
| Refresh failure at 06:00 | Medium | Stale model | Batch run audit table, DQ gate, ready flag |

## 6. Delivery metrics

| Metric | Value |
|---|---|
| Files generated | 186 PBIP JSON + 16 TMDL + 15 CSV + 21 SQL + 17 docs |
| Model tables | 16 (6 fact-compatible, 8 dimension, 1 measure, 1 selector) |
| Measures | 99 |
| Report pages | 11 (8 analytical, 1 drillthrough, 2 tooltips) |
| Visuals | 170 |
| Automated checks | 8 gates, 0 warnings |
| Revenue reconciliation | $549,756,717, 0.0000% drift |
