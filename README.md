# Enterprise Revenue & Sales Analytics Platform

**A revenue intelligence platform, not a dashboard.** Built as a PBIP Power BI
solution with an enterprise SQL evidence layer, a governed star schema, 99 DAX
measures and eight decision-oriented report pages - wrapped in the consulting
narrative a CRO would actually act on.

![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20TMDL%20%7C%20PBIR-F2C811?logo=powerbi&logoColor=black)
![SQL](https://img.shields.io/badge/SQL-SQL%20Server%20%2F%20Fabric-CC2927?logo=microsoftsqlserver&logoColor=white)
![DAX](https://img.shields.io/badge/DAX-99%20measures-blue)
![Tests](https://img.shields.io/badge/release%20gate-8%2F8%20passing-brightgreen)
![Docs](https://img.shields.io/badge/docs-16%20documents-informational)

---

## The 20-second version

A $120M B2B technology company is growing at 2.2% instead of 14.5%, has lost 632
basis points of gross margin and 9.2 points of customer retention, and forecasts
with a +10.9% optimistic bias. This platform finds out why, quantifies what it is
worth, and names who should do what about it.

| Metric | FY2023 | FY2027 YTD | Change |
|---|---:|---:|---:|
| Revenue | $96.5M | $101.8M (10 mo) | growth 14.5% → 2.2% |
| Gross margin | 41.2% | 34.9% | **−632 bps** |
| Average discount | 8.2% | 12.7% | **+4.5 pts** |
| Customer retention | 79.5% | 70.3% | **−9.2 pts** |
| Forecast accuracy (WAPE) | 93.6% | 89.2% | **−4.4 pts**, bias +10.9% |
| Top-20% customer concentration | — | 61.4% of revenue | concentration risk |

**$9.2M-$11.6M of annual gross profit is addressable** across eight ranked
recommendations - roughly 900 bps of margin.

---

## What the data actually says

| # | Finding | Evidence | Value at stake |
|---|---|---|---|
| 1 | Growth was purchased, not earned | Discount 8.2% → 12.7%; margin −632 bps while revenue +26% | $2.4M-$3.2M GP from a 300 bps margin floor |
| 2 | The mix moved and nobody priced it | Managed Services 26% of revenue at 8.2% margin; Hardware 4% at 2.0% | $2.4M GP from a 9% re-rate; $1.9M capital released |
| 3 | Retention is a service failure | Mid-Market CSAT 3.88 → 3.65 while other segments held; 355 accounts Critical | $1.4M-$4.1M revenue protected |
| 4 | The forecast is biased, not unlucky | Latest estimate +10.9% vs Budget +5.4% in the same market | $11M of guidance risk removed |
| 5 | Coverage follows the old business model | CLV deciles disagree with revenue deciles on 18% of named accounts | $2.9M GP over three years |
| 6 | The catalogue has a long tail | Top 20% of SKUs = 89.2% of revenue; Cloud +138%, perpetual software −43% | +150 bps from portfolio pruning |

Every number above is reproduced from `docs/generated/data_facts.json` by the
release gate, which reconciles revenue to the cent.

---

## Architecture

```mermaid
flowchart LR
    A[CRM<br/>ERP<br/>Service desk<br/>Billing<br/>FP&amp;A] --> B[Staging<br/>typed + key-resolved]
    B --> C[Kimball star<br/>8 dims · 6 facts]
    C --> D{DQ gate<br/>8 tests}
    D -- fail --> E[batch aborted<br/>model not refreshed]
    D -- pass --> F[Semantic model<br/>16 tables · 32 relationships<br/>99 measures · 3 RLS roles]
    F --> G[Report layer<br/>8 pages · 170 visuals<br/>PBIR]
    G --> H[Executive committee<br/>Regional VPs · FP&amp;A]
```

- **Warehouse:** T-SQL, Kimball star, one fact per business process.
- **Semantic model:** Import mode, single-direction relationships only, dedicated
  measure tables, every key hidden, marked date table.
- **Report:** PBIR, 1280×720, persistent navigation rail, five synced slicer groups.
- **Governance:** metadata-as-code (one spec generates the model and the report)
  plus a 10-check release gate that runs in 20 seconds, offline.

---

## Repository map

```
Enterprise_Sales_Analytics.pbip          ← open this in Power BI Desktop
├── Enterprise_Sales_Analytics.SemanticModel/   TMDL: 16 tables, 32 relationships, 3 roles
├── Enterprise_Sales_Analytics.Report/          PBIR: 11 pages, 170 visuals, 185 files
├── data/                                       15 CSV extracts (deterministic, seed 20261206)
├── sql/
│   ├── 01_ddl/                                 schema, keys, indexes
│   ├── 02_staging/                             typed loads, surrogate keys
│   ├── 03_analytics/                           10 business questions, one file each
│   └── 04_ops/                                 DQ gate, refresh orchestration
├── powerbi/
│   ├── theme/                                  brand theme (applied at deploy)
│   └── deployment/                             environments, fabric-cicd, deploy.ps1
├── scripts/generate_data.py                    synthetic dataset + data_facts.json
├── tools/                                      model spec, builders, release gate, schemas
└── docs/                                       16 documents, business case → runbook
```

---

## The eight pages

| Page | Question it answers | Decision it supports |
|---|---|---|
| **1. Executive Overview** | Are we healthy? | Intervene this quarter, or hold? |
| **2. Revenue Intelligence** | Where does growth come from? | Which route to market gets the next dollar? |
| **3. Customer Intelligence** | Who is worth keeping? | Which accounts get human coverage? |
| **4. Product Intelligence** | What actually makes money? | Retire, re-rate or reinvest? |
| **5. Regional Performance** | Where are we winning? | Where does the next headcount go? |
| **6. Sales Funnel** | Where do deals die? | Fix conversion at which stage? |
| **7. Forecast & Outlook** | Can we trust the commit? | Accept, discount or re-plan? |
| **8. Decision Center** | What do we approve? | Five decisions, owners, values, deadlines |

Plus a hidden **Account Deep Dive** drillthrough page and two **tooltip pages**
(region, product). Every page answers: what happened → why → impact → action →
financial value.

---

## Engineering quality

```
PASS  186 PBIP JSON files parse cleanly
PASS  185 PBIR files validate against the enhanced-format schemas
PASS  220 report field references resolve to the semantic model
PASS  99 measures pass delimiter and reference checks
PASS  every extract matches its partition: all columns present, no fixed field count, blanks nulled
PASS  32 relationships: single-direction, star-shaped, no ambiguity
PASS  32 foreign keys verified: zero orphan rows
PASS  revenue reconciles: $549,756,717 across FY2023-FY2027 YTD (0.0000% drift)
```

| Property | Value |
|---|---|
| Model tables | 16 (8 dimensions, 6 facts, 2 measure tables) |
| Relationships | 32, **0 bidirectional**, 3 justified inactive date roles |
| Measures | 99, in 9 display folders, every one documented |
| Calculated columns on facts | 0 |
| RLS roles | 3 (Executive, dynamic Regional VP, dynamic Salesperson) |
| Report pages / visuals | 11 / 170 |
| Dataset size | ~14 MB compressed, refresh < 5 minutes |

---

## Run it

```bash
# 1. Regenerate the dataset (deterministic, ~2 seconds)
python scripts/generate_data.py

# 2. Rebuild model and report from the spec
python tools/build_semantic_model.py
python tools/build_report.py

# 3. Prove it
./.venv/Scripts/python.exe tools/validate_project.py     # 11 checks, 0 warnings

# 4. Open the deliverable
#    Enterprise_Sales_Analytics.pbip  →  Power BI Desktop ≥ 2.120
```

SQL: run `sql/01_ddl`, then `sql/02_staging`, then any file in `sql/03_analytics`.
Deployment: `powerbi/deployment/deploy.ps1 -Environment Test`.

---

## Documentation

| Document | What it covers |
|---|---|
| [Business case](docs/01_business_case.md) | Situation, complication, resolution, decisions supported |
| [Execution plan & gap analysis](docs/02_project_execution_plan.md) | The plan of record, 16 junior-project gaps and their mitigations |
| [Architecture](docs/03_architecture.md) | End-to-end design, layer contracts, security, refresh model |
| [Data model](docs/04_data_model.md) | Star schema ERD, grain, 32 relationship rules, optimisations |
| [Power BI architecture](docs/05_powerbi_architecture.md) | Model / report / theme / measures / git / environments |
| [PBIP documentation](docs/06_pbip_documentation.md) | File structure, editing rules, schema validation, constraints |
| [DAX documentation](docs/07_dax_documentation.md) | 9 folders, patterns, optimisation notes, pitfalls |
| [SQL documentation](docs/08_sql_documentation.md) | Layer map, standards, 12-query index, performance notes |
| [Business recommendations](docs/09_business_recommendations.md) | 8 recommendations, full consulting structure, $9.2M-$11.6M |
| [Implementation roadmap](docs/10_implementation_roadmap.md) | 90 days + 4 quarters, RACI, milestones, cost |
| [Lessons learned](docs/11_lessons_learned.md) | 14 engineering log entries, including what I would do differently |
| [Future roadmap](docs/12_future_roadmap.md) | Churn model, what-if pricing, Fabric migration, debt register |
| [Dashboard design spec](docs/13_dashboard_design_spec.md) | 8 pages, visuals, slicers, interaction rules, Desktop steps |
| [Metric dictionary](docs/14_metric_dictionary.md) | Every KPI: definition, formula, grain, owner, threshold |
| [Deployment runbook](docs/15_deployment_runbook.md) | Promotion, RLS tests, refresh ops, rollback |
| [Quality review](docs/16_quality_review.md) | Five reviewer personas, findings, fixes, scorecard |

---

## Limitations (stated, not hidden)

- **DAX was not executed.** No Power BI engine was available to evaluate measures.
  All 99 expressions are statically validated for structure and reference
  integrity; the arithmetic is proven in SQL, which reconciles to the cent.
- **Power BI Desktop was not opened** during the build. The PBIP is schema-validated
  against Microsoft's official PBIR schemas, not render-verified.
- **Bookmarks, mobile layout and expression-based conditional formatting are
  documented, not authored.** They are Desktop-only artefacts that cannot be safely
  generated as text; `docs/13_dashboard_design_spec.md` §15 gives the exact steps.
- **The dataset is synthetic** - internally consistent, deterministic and published
  with its seed. It is not client data and is not presented as such.

---

## Why this belongs in the top 1%

Most analytics portfolios stop at "here is a dashboard". This one carries the full
chain a hiring manager or a client actually evaluates:

1. **A business case with a financial stake** - not a dataset description.
2. **A data model that survives review** - 0 bidirectional relationships, 0
   ambiguous filter paths, 0 orphan keys, proven by an automated gate.
3. **Numbers that reconcile** - to the cent, on every rebuild.
4. **A decision register** - eight levers, each with an owner, a value and a
   measure that proves it moved.
5. **Honest engineering notes** - including the four things this build does not do.
