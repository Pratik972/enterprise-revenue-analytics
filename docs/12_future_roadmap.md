# Future Roadmap

Where this platform goes after the eight decisions are supported. Ordered by
value per unit of effort, with the precondition for each.

---

## 1. Near term (0-6 months)

### 1.1 Predictive churn model

| | |
|---|---|
| **Why** | The current risk score is transparent and additive. It captures 355 Critical accounts but cannot rank a new account with six months of history. |
| **What** | Gradient-boosted classifier on the same features (recency, CSAT trend, tickets, revenue contraction, contract end date), trained on FY2023-FY2026 churn, scored monthly into a `FactChurnScore` table. |
| **Precondition** | 18 months of labelled churn; currently 4 fiscal years, which is enough. |
| **Success measure** | Precision ≥ 60% on the top decile, beating the rule-based score by ≥ 15 points. |
| **Risk** | A black box replaces an explainable score. Mitigation: keep the rule-based score visible alongside it and require SHAP values in the tooltip. |

### 1.2 What-if pricing simulator

| | |
|---|---|
| **Why** | R1 (discount floor) is currently argued with a static impact estimate. |
| **What** | A parameter table (`Discount Change %`, `Elasticity`) driving a measure that returns revenue and margin under the scenario; rendered as a small multiples page. |
| **Precondition** | Price elasticity estimated from FY2023-FY2027 discount/win-rate history. |
| **Success measure** | Recommendation survives a ±0.3 elasticity assumption. |

### 1.3 Fabric migration

| | |
|---|---|
| **Why** | Import mode is correct at 38k rows; it stops being correct when order-line history reaches 5M rows or when near-real-time pipeline is required. |
| **What** | Warehouse → Fabric Warehouse, semantic model → Direct Lake on OneLake, report unchanged. |
| **Precondition** | F64 capacity; OneLake shortcuts to the ERP delta feed. |
| **Success measure** | Refresh time under 2 minutes; no DAX rewrite required. |
| **Note** | Direct Lake requires the model to avoid calculated tables on large data; `Metric Selection` is 7 rows and is fine. |

---

## 2. Medium term (6-18 months)

### 2.1 Customer 360 with contract and invoice grain

Add `FactContract` (term, renewal date, ARR, uplift clause) and `FactInvoice`
(billed, collected, DSO). This unlocks net revenue retention, ARR movement
waterfall (new, expansion, contraction, churn) and days-sales-outstanding - the
three numbers a SaaS board asks for before revenue.

### 2.2 Territory optimisation

Replace static territory assignment with a periodic optimisation: maximise
expected revenue per rep subject to travel cost and account-coverage constraints,
using sales velocity and win rate by segment as inputs. This is a 30-line
operations-research model, not a machine-learning project, and it is where the
next $1M of capacity usually sits.

### 2.3 Marketing attribution

Join campaign spend to opportunity source and closed revenue to produce
cost-per-acquired-dollar by channel. Precondition: a source field on
`FactOpportunity` that survives the CRM export - currently absent, which is the
real blocker, not the modelling.

### 2.4 Automated narrative generation

The `Executive Narrative` measure is a template. Replace it with a small
language-model call that takes the top five movers from the current filter context
and drafts the page narrative, then requires human approval before publishing.
Precondition: a review step, or executives will stop trusting every number on the
page.

---

## 3. Long term (18+ months)

### 3.1 Revenue intelligence as a product

Move from a report to a decision system: every recommendation becomes a tracked
initiative with a baseline, a target, an owner and a measured outcome, stored in
the warehouse. The platform then answers "what did we decide, and did it work?" -
which is the question that separates an analytics function from a reporting
function.

### 3.2 Scenario planning with driver-based budgets

Driver-based planning (pipeline coverage, win rate, cycle time, price realisation)
instead of a top-down number. The forecast page becomes the planning surface, and
FP&A stops maintaining a parallel spreadsheet model.

### 3.3 Data mesh for adjacent domains

Finance, supply chain and service each own their domain model, with `DimCustomer`,
`DimProduct` and `DimDate` as shared contracts. The revenue model becomes one
consumer of a governed product set rather than a monolith.

---

## 4. Technical debt register

| Item | Impact | Effort | Priority |
|---|---|---|---|
| `model_spec.py` is 2,400 lines | Review friction | 2 days to split | Medium |
| Bookmarks authored manually | Not reproducible | 1 day in Desktop | Low |
| No unit tests on DAX | Regression risk on measure edits | 3 days (DAX Studio + Tabular Editor) | Medium |
| `FactOpportunity` has no product line detail | Cannot analyse pipeline by product | Schema change + backfill | Medium |
| Data generation is single-file | Hard to extend with new facts | 1 day | Low |
| No deployment automation beyond the documented pipeline | Manual promotion | 2 days with `fabric-cicd` | Medium |

---

## 5. What will not be built

| Not building | Reason |
|---|---|
| A real-time streaming dashboard | Nothing in the eight decisions changes within minutes; streaming would add cost and complexity for no decision |
| A custom visual | Built-in visuals render faster, survive upgrades, and do not need a `.pbiviz` in version control |
| A chatbot over the model | The decisions are known and the pages are designed for them; a chatbot adds a failure mode without adding a decision |
| Machine learning for its own sake | The churn model earns its place by beating an explainable score; anything that cannot clear that bar stays a measure |
