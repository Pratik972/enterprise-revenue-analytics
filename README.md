# Enterprise Revenue & Sales Analytics Platform

Power BI · SQL Server / Fabric · DAX — an end-to-end revenue intelligence build for a
$120M B2B technology company: a governed Kimball star schema, 99 DAX measures, an
11-page report generated as code, and a CRO-level decision register worth
**$9.2M–$11.6M in annual gross profit**.

Built by **Pratik**, a BI and analytics professional with **3.6 years** of experience
across Power BI, SQL and DAX — sole author of the business framing, data engineering,
semantic model, DAX, report, deployment assets and documentation in this repository.

![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20TMDL%20%7C%20PBIR-F2C811?logo=powerbi&logoColor=black)
![SQL](https://img.shields.io/badge/SQL-T--SQL%20%2F%20Fabric-CC2927?logo=microsoftsqlserver&logoColor=white)
![DAX](https://img.shields.io/badge/DAX-99%20measures-blue)
![Gate](https://img.shields.io/badge/release%20gate-11%2F11%20passing-brightgreen)
![Docs](https://img.shields.io/badge/docs-16%20documents-informational)
![CI](https://github.com/Pratik972/enterprise-revenue-analytics/actions/workflows/release-gate.yml/badge.svg)

---

## Open it

```bash
git clone https://github.com/Pratik972/enterprise-revenue-analytics.git
cd enterprise-revenue-analytics
```

Double-click **`Enterprise_Sales_Analytics.pbip`** in Power BI Desktop (≥ 2.120) and
press **Refresh**. The model is Import mode and reads the 15 CSVs from `data/`, so the
first refresh takes a few seconds and needs no gateway.

> Cloned somewhere other than the path the model was built in? It stores a
> `DataFolder` path. Repoint it once with
> `python tools/build_semantic_model.py --data-folder "$(pwd)/data"`, then reopen the `.pbip`.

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

Every figure is reproduced from `docs/generated/data_facts.json` by the release gate,
which reconciles revenue to the cent on each rebuild.

---

## What the data actually says

| # | Finding | Evidence | Value at stake |
|---|---|---|---|
| 1 | Growth was purchased, not earned | Discount 8.2% → 12.7%; margin −632 bps while revenue +26% | $2.4M–$3.2M GP from a 300 bps margin floor |
| 2 | The mix moved and nobody priced it | Managed Services 26% of revenue at 8.2% margin; Hardware 4% at 2.0% | $2.4M GP from a 9% re-rate; $1.9M capital released |
| 3 | Retention is a service failure | Mid-Market CSAT 3.88 → 3.65 while other segments held; 355 accounts Critical | $1.4M–$4.1M revenue protected |
| 4 | The forecast is biased, not unlucky | Latest estimate +10.9% vs Budget +5.4% in the same market | $11M of guidance risk removed |
| 5 | Coverage follows the old business model | CLV deciles disagree with revenue deciles on 18% of named accounts | $2.9M GP over three years |
| 6 | The catalogue has a long tail | Top 20% of SKUs = 89.2% of revenue; Cloud +138%, perpetual software −43% | +150 bps from portfolio pruning |

The eight ranked recommendations behind these findings, each with an owner, a
quantified value and a success measure, are in
[`docs/09_business_recommendations.md`](docs/09_business_recommendations.md).

---

## Skills demonstrated — and where to verify each one

| Skill | How this repository evidences it | Start here |
|---|---|---|
| Dimensional modelling (Kimball) | 8 dimensions, 6 facts, 32 relationships, **0 bidirectional**, grain stated per fact, 3 inactive date roles instead of duplicate date tables | [`docs/04_data_model.md`](docs/04_data_model.md) |
| DAX | 99 measures in 9 display folders: time intelligence, `USERELATIONSHIP`, dynamic RLS, a disconnected metric selector, no calculated columns on facts | [`docs/07_dax_documentation.md`](docs/07_dax_documentation.md) |
| T-SQL | Layered DDL → staging with key resolution → 10 analytics queries → DQ gate and refresh orchestration; set-based, window functions, no cursors | [`sql/`](sql/) |
| Power BI as code (PBIP / TMDL / PBIR) | The model and all 170 visuals are generated from one spec, so a measure rename cannot silently break a visual | [`tools/build_report.py`](tools/build_report.py) |
| Data quality engineering | 32 foreign-key checks, zero orphans, revenue reconciled to the cent on every build | [`tools/validate_project.py`](tools/validate_project.py) |
| CI / release discipline | Schema + reference + reconciliation gate, wired into GitHub Actions | [`.github/workflows/release-gate.yml`](.github/workflows/release-gate.yml) |
| Security & governance | 3 RLS roles (executive, dynamic regional VP, dynamic salesperson), hidden keys, marked date table, no Auto Date/Time | [`docs/05_powerbi_architecture.md`](docs/05_powerbi_architecture.md) |
| Business communication | Situation → complication → resolution business case, McKinsey-structured recommendations, a decision register with owners and deadlines | [`docs/01_business_case.md`](docs/01_business_case.md) |
| Technical writing | 16 documents: architecture, model, PBIP rules, DAX patterns, runbook, metric dictionary, quality review | [`docs/`](docs/) |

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
- **Governance:** metadata-as-code (one spec generates the model and the report) plus
  an 11-check release gate that runs offline on the standard library plus
  `jsonschema`.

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

## The eleven pages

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

<!--
Screenshots go here once captured. Save as:
  docs/img/screenshots/01-executive-overview.png
  docs/img/screenshots/02-revenue-intelligence.png
  docs/img/screenshots/08-decision-center.png
  docs/img/screenshots/09-model-view.png
Then replace this comment with a ## Screenshots section.
-->

---

## Engineering quality

The gate is the definition of done — it runs on every change, locally and in CI:

```
PASS  186 PBIP JSON files parse cleanly
PASS  185 PBIR files validate against the enhanced-format schemas
PASS  project entry files use the correct Fabric schema families and resolve to the model
PASS  24 TMDL files use /// descriptions and no unsupported properties
PASS  220 report field references resolve to the semantic model
PASS  41 slicers bind an active Values field with a dropdown or list mode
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
| Report pages / visuals / slicers | 11 / 170 / 41 |
| Dataset size | ~14 MB compressed, refresh < 5 minutes |

The gate earned its keep during the build: it caught a truncated customer extract that
was silently dropping the `CohortMonth` column, 1,986 blank opportunity close dates,
and 41 slicers whose values projection was never activated — each one a defect that
would have shipped as an empty visual.

---

## Run it

```bash
python -m venv .venv && ./.venv/Scripts/pip install -r requirements.txt   # Windows
# python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt    # macOS / Linux

python scripts/generate_data.py             # 1. deterministic dataset (~2 s)
python tools/build_semantic_model.py        # 2. TMDL from tools/model_spec.py
python tools/build_report.py                # 3. PBIR from the same spec
python tools/validate_project.py            # 4. 11 checks, 0 warnings
```

Then open `Enterprise_Sales_Analytics.pbip`. The committed model points its
`DataFolder` parameter at this checkout's `data/` folder; cloned somewhere else,
repoint it in one command:

```bash
python tools/build_semantic_model.py --data-folder "$(pwd)/data"
```

SQL: run `sql/01_ddl`, then `sql/02_staging`, then any file in `sql/03_analytics`.
Deployment: `powerbi/deployment/deploy.ps1 -Environment Test`.

---

## Documentation

| Document | What it covers |
|---|---|
| [Business case](docs/01_business_case.md) | Situation, complication, resolution, decisions supported |
| [Execution plan & gap analysis](docs/02_project_execution_plan.md) | The plan of record, 16 tutorial-grade gaps and their mitigations |
| [Architecture](docs/03_architecture.md) | End-to-end design, layer contracts, security, refresh model |
| [Data model](docs/04_data_model.md) | Star schema ERD, grain, 32 relationship rules, optimisations |
| [Power BI architecture](docs/05_powerbi_architecture.md) | Model / report / theme / measures / git / environments |
| [PBIP documentation](docs/06_pbip_documentation.md) | File structure, editing rules, schema validation, constraints |
| [DAX documentation](docs/07_dax_documentation.md) | 9 folders, patterns, optimisation notes, pitfalls |
| [SQL documentation](docs/08_sql_documentation.md) | Layer map, standards, 12-query index, performance notes |
| [Business recommendations](docs/09_business_recommendations.md) | 8 recommendations, full consulting structure, $9.2M–$11.6M |
| [Implementation roadmap](docs/10_implementation_roadmap.md) | 90 days + 4 quarters, RACI, milestones, cost |
| [Lessons learned](docs/11_lessons_learned.md) | 14 engineering log entries, including what I would do differently |
| [Future roadmap](docs/12_future_roadmap.md) | Churn model, what-if pricing, Fabric migration, debt register |
| [Dashboard design spec](docs/13_dashboard_design_spec.md) | 8 pages, visuals, slicers, interaction rules, Desktop steps |
| [Metric dictionary](docs/14_metric_dictionary.md) | Every KPI: definition, formula, grain, owner, threshold |
| [Deployment runbook](docs/15_deployment_runbook.md) | Promotion, RLS tests, refresh ops, rollback |
| [Quality review](docs/16_quality_review.md) | Five reviewer personas, findings, fixes, scorecard |

---

## Scope notes

Stated up front, because a portfolio is only worth what it survives being questioned on:

- **The data is synthetic** — deterministic, seeded (20261206) and internally
  consistent, so every published number reproduces without touching client data. It
  is not presented as real.
- **DAX is statically validated, not unit-tested.** No Power BI engine was available
  at build time to evaluate measures against fixtures; the arithmetic behind each KPI
  is proven in SQL, which reconciles to the cent. DAX Studio fixtures are logged as
  technical debt with a 3-day estimate.
- **The report renders in Power BI Desktop 2.160** (Import mode, all 11 pages). Visual
  overflow fixes were made from a live render, not guessed from JSON.
- **Bookmarks, the mobile layout and expression-based conditional formatting are
  specified, not authored** — they are Desktop-only artefacts.
- **Recommendation values are modelled estimates**, each labelled with a confidence
  rating and its basis, not observed outcomes.

---

## About

I am a BI and analytics professional with 3.6 years of experience delivering Power BI,
SQL and DAX solutions — modelling, report engineering, data quality and the
stakeholder conversations that decide what gets built. This repository is a solo build
end to end: no template, no downloaded dashboard, every file generated from a spec I
wrote and proven by a gate I wrote.

Open to Data Analyst, Power BI Developer and Analytics Engineer roles.

- GitHub: [@Pratik972](https://github.com/Pratik972)
