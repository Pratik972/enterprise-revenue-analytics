# Solution Architecture

## 1. End-to-end architecture

```mermaid
flowchart LR
    subgraph SRC["Source systems"]
        CRM["CRM<br/>opportunities, accounts"]
        ERP["ERP<br/>orders, invoices, costs"]
        SVC["Service desk<br/>tickets, CSAT"]
        SUB["Subscription billing<br/>recurring revenue"]
        FP["FP&A<br/>budget & latest estimate"]
    end

    subgraph ING["Ingestion"]
        CSV["Parquet / CSV extracts<br/>daily 02:00 UTC"]
        STG["Staging schema<br/>stg.* - typed, key-resolved"]
    end

    subgraph WH["Warehouse - Kimball star"]
        DIM["dim.*<br/>8 conformed dimensions"]
        FACT["fact.*<br/>6 fact tables"]
        DQ["dq.vw_DataQualityGate"]
        AUD["audit.BatchRun"]
    end

    subgraph SEM["Semantic layer"]
        MODEL["Power BI semantic model<br/>Import mode, 16 tables,<br/>32 relationships, 99 measures"]
    end

    subgraph REP["Report layer"]
        PBIR["PBIR report definition<br/>8 analytical pages + 2 tooltips<br/>+ 1 drillthrough"]
        THEME["Theme layer<br/>aurelia_executive_theme.json"]
    end

    subgraph CON["Consumers"]
        EXEC["Executive committee<br/>weekly"]
        CRO["Revenue leadership<br/>daily"]
        REG["Regional VPs<br/>RLS filtered"]
        FPNA["FP&A<br/>forecast cycle"]
    end

    CRM --> CSV
    ERP --> CSV
    SVC --> CSV
    SUB --> CSV
    FP --> CSV
    CSV --> STG --> DIM
    STG --> FACT
    DIM --> DQ
    FACT --> DQ
    DQ -->|"any Critical FAIL blocks publish"| AUD
    DIM --> MODEL
    FACT --> MODEL
    MODEL --> PBIR
    THEME --> PBIR
    PBIR --> EXEC
    PBIR --> CRO
    PBIR --> REG
    PBIR --> FPNA
```

## 2. Why this shape

| Decision | Alternative rejected | Reason |
|---|---|---|
| Kimball star, one fact per process | Snowflake / Data Vault | The question set is fixed and analytical; star gives one join path and predictable DAX. Data Vault would add auditability the business does not use and cost 3x the model complexity. |
| Import mode | DirectQuery / Direct Lake | Dataset is 38k sales lines; Import gives sub-second visuals and full DAX. DirectQuery would add latency for no benefit. Direct Lake needs Fabric capacity. |
| Warehouse-side transformation | Power Query transformations | Business logic must be testable in SQL and reusable outside Power BI. Power Query would hide logic in a proprietary layer. |
| Metadata-as-code (Python spec → TMDL/PBIR) | Authoring in Desktop, then git | 170 visuals and 99 measures cannot be renamed consistently by hand. The spec is the single source of truth; the gate proves no visual points at a measure that no longer exists. |
| Synthetic but deterministic data | Anonymised sample | Reproducibility. Anyone can run `python scripts/generate_data.py` and get the exact numbers in this documentation. |

## 3. Layer contracts

| Layer | Input contract | Output contract | Validation |
|---|---|---|---|
| Staging | Raw CSV, header-matched, UTF-8 | Typed columns, surrogate keys resolved, rejects logged | Row counts + null keys |
| Warehouse | Staging tables | Star schema, FKs enforced logically | 32 FK checks, 0 orphans |
| Semantic model | Warehouse tables | Star schema, single-direction relationships | 32 relationship checks |
| Report | Semantic model | Page/visual JSON referencing model objects | 220 field references resolve |
| Publish | Report + model | `.pbip` openable in Desktop, deployable via Fabric CICD | 186 JSON parse + 185 schema validations |

## 4. Technology stack

| Concern | Choice | Version / detail |
|---|---|---|
| Warehouse | SQL Server 2022 / Fabric Warehouse (T-SQL compatible) | `sql/01_ddl` targets both |
| Transformation | T-SQL stored procedures, set-based | No cursors |
| Semantic model | Power BI Desktop, TMDL (PBIP) | TMDL 1.0, PBIR 1.0 |
| Report | Power BI PBIR (`definition.pbir`, `pages/*/visuals/*`) | Schema 1.0.0 |
| Deployment | Fabric Deployment Pipelines + `fabric-cicd` | See `powerbi/deployment/` |
| Version control | Git, text-first PBIP | `.gitignore` excludes `.pbi/` caches |
| Validation | Python 3.10 + `jsonschema` | Offline schema store |

## 5. Security architecture

```mermaid
flowchart TD
    U1["Executive committee"] --> R1["Role: Executive<br/>all rows"]
    U2["Regional VP"] --> R2["Role: Regional VP<br/>USERPRINCIPALNAME() maps to region"]
    U3["Salesperson"] --> R3["Role: Salesperson<br/>USERPRINCIPALNAME() maps to rep key"]
    R1 --> M["Model"]
    R2 --> M
    R3 --> M
    M --> T["RLS filter applied on<br/>DimRegion / DimSalesperson"]
```

RLS is defined in the model (`roles/*.tmdl`) and tested by impersonation in
Desktop. Dynamic filters use a security mapping table rather than hard-coded
email lists, so joiners and leavers are handled by the HR feed, not by a model
edit.

## 6. Refresh and failure model

```mermaid
sequenceDiagram
    participant S as Scheduler (05:45 UTC)
    participant W as Warehouse
    participant Q as DQ gate
    participant P as Power BI
    S->>W: EXEC audit.usp_RunRefresh
    W->>W: truncate + reload 6 facts
    W->>Q: evaluate 8 quality tests
    alt any Critical FAIL
        Q-->>W: FAIL
        W-->>S: THROW 50002, batch marked Failed
        Note over P: model refresh is NOT triggered
    else all pass
        Q-->>W: PASS
        W-->>S: RefreshControl.IsReadyForModel = 1
        S->>P: trigger dataset refresh
        P-->>S: refresh history
    end
```

The gate is deliberately in front of the model refresh. A stale dashboard is a
known quantity; a wrong dashboard is a liability.

## 7. Repository architecture

```
Enterprise Sales Analytics Platform/
├── Enterprise_Sales_Analytics.pbip          entry point
├── Enterprise_Sales_Analytics.SemanticModel/ TMDL: tables, relationships, roles
├── Enterprise_Sales_Analytics.Report/        PBIR: pages, visuals, bookmarks
├── data/                                     15 CSV extracts (generated)
├── sql/                                      01_ddl, 02_staging, 03_analytics, 04_ops
├── powerbi/                                  theme, deployment config
├── scripts/generate_data.py                  deterministic dataset simulator
├── tools/                                    model spec, builders, release gate
└── docs/                                     business case → runbook
```
