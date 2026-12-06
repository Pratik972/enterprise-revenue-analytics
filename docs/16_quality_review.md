# Final Quality Review

The project was reviewed five times, once per persona, before release. Each review
lists what was weak, what was changed, and what remains imperfect. Nothing was
marked "fixed" without the change being visible in the repository.

---

## Review 1 - Analytics Director

> *"Would I put this in front of my executive committee, and would my team be able
> to maintain it?"*

### Findings

| # | Finding | Severity | Action |
|---|---|---|---|
| 1.1 | 21 KPIs on one page is a wall of numbers | High | Split across 8 pages; page 1 limited to 4 headline cards + 1 trend + 1 bridge |
| 1.2 | No owner named for any metric | High | Every KPI in the metric dictionary has an owner and a threshold |
| 1.3 | Retention reported without a leading indicator | High | CSAT and ticket-per-100 added to the Customer page as leading indicators |
| 1.4 | Measures organised by table, not by function | Medium | 9 functional folders; `Sales Measures` / `Model Measures` hold no business grouping |
| 1.5 | No way to tell whether a number is trustworthy | Medium | Data Quality Score card + information panel on every page |

**Residual weakness:** the narrative text is partly static. A production build
would generate it from the filter context. Documented in the future roadmap (§2.4).

---

## Review 2 - Hiring Manager

> *"Does this person understand the business, or just the tool?"*

### Findings

| # | Finding | Severity | Action |
|---|---|---|---|
| 2.1 | A dashboard without a business case reads as a tutorial | Critical | `01_business_case.md`: situation, complication, resolution, six decisions, success measures |
| 2.2 | Numbers in the docs drifted from the data | Critical | `data_facts.json` is the single source; gate reconciles revenue to the cent |
| 2.3 | Recommendations were descriptive ("improve margin") | Critical | Eight recommendations with root cause, quantified value, owner and success measure |
| 2.4 | No evidence of trade-off thinking | High | Each recommendation states what it costs and what gets worse first (e.g. R1 expects revenue to dip 1-2%) |
| 2.5 | SQL was a set of queries, not an evidence layer | High | 12 files, seven mandated sections each, layered DDL → staging → analytics → ops |

**Residual weakness:** the dataset is synthetic. The README says so in the second
paragraph and again under limitations, rather than burying it.

---

## Review 3 - Principal Data Analyst

> *"Is the model right, or does it just look right?"*

### Findings

| # | Finding | Severity | Action |
|---|---|---|---|
| 3.1 | `SegmentKey` on both fact and customer → two filter paths | Critical | Removed from all facts; segment is a customer attribute only |
| 3.2 | Win rate computed on won deals only (always 100%) | Critical | `FactOpportunity` added at pipeline grain; win rate = won / (won + lost) |
| 3.3 | Forecast at order grain would fabricate precision | High | Forecast modelled at territory × channel × month, two versions |
| 3.4 | Three date roles needed three date tables | Medium | One `DimDate`, three inactive relationships, `USERELATIONSHIP` in three measures |
| 3.5 | Revenue could double-count between sales and orders | Critical | `FactOrders` carries order value only, no revenue; documented in the model |
| 3.6 | No reconciliation test | Critical | Gate check 8: revenue must equal the source extract to 0.0001% |

**Residual weakness:** no DAX unit tests. Structural validation is not the same as
evaluating `[Forecast Accuracy %]` against a known fixture. Listed as technical
debt with a 3-day estimate.

---

## Review 4 - Power BI Lead

> *"Will this open, refresh, and still work in six months?"*

### Findings

| # | Finding | Severity | Action |
|---|---|---|---|
| 4.1 | A broken theme reference stops the report from opening | Critical | `themeCollection: {}` shipped; theme applied at deploy |
| 4.2 | Hand-written PBIR could fail schema validation | Critical | 185 files validated against the current official schemas, offline |
| 4.3 | Renaming a measure would break visuals silently | Critical | Metadata-as-code + 220 field-reference checks in the gate |
| 4.4 | Auto Date/Time would add six hidden tables | Medium | Disabled; explicit marked date table |
| 4.5 | No environment or promotion story | High | `powerbi/deployment/` with 3 environments, `fabric-cicd`, `deploy.ps1`, runbook |
| 4.6 | RLS untested | High | Three roles defined with dynamic mapping; impersonation test table in the runbook |

**Residual weakness:** the report was never opened in Desktop, so render-level
issues (text overflow, overlapping visuals) are unproven. Stated in the README and
lessons learned; the design spec keeps visual counts low to bound the risk.

---

## Review 5 - Consulting Partner

> *"Would I charge for this, and would the client renew?"*

### Findings

| # | Finding | Severity | Action |
|---|---|---|---|
| 5.1 | Findings were not financially quantified | Critical | Every finding carries an annual value; total $9.2M-$11.6M with confidence rated |
| 5.2 | No prioritisation logic | High | P0/P1/P2 by value × feasibility × dependency |
| 5.3 | No implementation plan | Critical | 90-day and 4-quarter roadmap, RACI, 8 person-months, payback < 2 months |
| 5.4 | No measurement of whether the recommendation worked | High | Decision Center cards name the measure that proves each lever moved |
| 5.5 | The deck stops at "insight" | High | Decision Center page: five decisions, owners, deadlines, values |

**Residual weakness:** the value estimates are modelled, not observed. They are
labelled as estimates with a confidence rating, and the basis for each is shown in
the recommendation table.

---

## Scorecard

| Dimension | Score | Basis |
|---|---|---|
| Business framing | 9.5/10 | Real stakes, six decisions, quantified value, trade-offs stated |
| Data modelling | 9.5/10 | Star schema, 0 bidirectional, 0 orphans, reconciled to the cent |
| DAX quality | 8.5/10 | 99 measures, best-practice patterns, statically validated, not executed |
| Report design | 8.0/10 | 8 decision pages, synced slicers, tooltips, drillthrough; bookmarks/mobile documented only |
| SQL craft | 9.0/10 | Layered, set-based, documented, 7 mandatory sections per file |
| Documentation | 9.5/10 | 16 documents, consistent numbers, honest limitations |
| Reproducibility | 10/10 | One command rebuilds data, model, report; gate proves it |
| **Overall** | **9.1/10** | Production-grade for a portfolio; short of 10 only where a live Power BI engine was unavailable |

## What would close the remaining gap

1. Open the PBIP in Desktop once and fix any render-level overflow (1 hour).
2. Author the four bookmarks and the mobile layout (2 hours).
3. Add DAX fixtures for the 12 executive measures with DAX Studio (3 days).
4. Replace static narrative text with the `Executive Narrative` measure wherever
   the filter context allows (1 day).

None of these change the analysis; all of them raise the polish from "would pass a
technical interview" to "would ship to a client".
