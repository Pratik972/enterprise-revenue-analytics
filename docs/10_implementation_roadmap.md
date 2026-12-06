# Implementation Roadmap

Two horizons: **90 days** to stabilise the number, **four quarters** to change it.
Every workstream has one accountable owner - shared ownership is how analytics
programmes fail.

---

## Horizon 1 - 90 days: make the number trustworthy and the problem visible

| Week | Workstream | Deliverable | Owner | Exit criterion |
|---|---|---|---|---|
| 1-2 | Data | Warehouse live, 32 FKs verified, DQ gate wired to refresh | Data engineering | Zero Critical DQ failures for 10 consecutive refreshes |
| 2-3 | Model | Semantic model published to Test, RLS verified by impersonation for 3 roles | BI architect | Regional VP sees only their region; exec sees all |
| 3-4 | Report | 8 pages live in Test, 5 synced slicers, drillthrough to account | Analytics engineer | UAT: 12 executives, 0 unresolved defects |
| 4-5 | Adoption | Executive Overview walked through live with the exec committee | Analytics lead | 8 of 10 committee members open it unaided in week 5 |
| 5-6 | Governance | Metric dictionary signed off; every KPI has one owner | Analytics lead | No KPI with two definitions |
| 6-8 | Action | R1 discount floor and R3 onboarding pilot launched | CRO / COO | Approval matrix live; pilot cohort named |
| 8-10 | Forecast | R4 bias correction applied to the next cycle | FP&A | Corrected commit accepted by the CFO |
| 10-12 | Operations | Refresh monitored, batch alerting to Teams, runbook exercised | Data engineering | One simulated failure recovered in under 30 minutes |

**90-day success test:** a board question is answered in the meeting, from the
platform, without a follow-up email.

---

## Horizon 2 - four quarters

### Q1 - Stabilise margin

| Initiative | Owner | Measure of success |
|---|---|---|
| Discount approval matrix (R1) | CRO | Discount % ≤ 10.5%; GM ≥ 36.5% |
| Managed Services re-rate (R2) | CRO + Product | 80% of renewals uplifted; MS margin ≥ 12% |
| Hardware wind-down plan | COO | Inventory down $1.2M; no new hardware SKUs |

### Q2 - Fix retention

| Initiative | Owner | Measure of success |
|---|---|---|
| Mid-Market onboarding rebuild (R3) | COO | Time-to-first-value ≤ 30 days; CSAT ≥ 3.85 |
| Risk queue operating rhythm | Customer success | 100% of Critical accounts contacted within 5 days |
| Retention target in rep compensation | CRO + HR | Retention ≥ 74% |

### Q3 - Reallocate coverage

| Initiative | Owner | Measure of success |
|---|---|---|
| CLV coverage model (R5) | CRO | Decile mapping complete; 15% of coverage moved |
| Designed bundles (R6) | Product + Sales ops | Cloud attach ≥ 55% |
| Partner cycle time (R7) | Sales ops | Cycle time ≤ 80 days on partner deals |

### Q4 - Institutionalise

| Initiative | Owner | Measure of success |
|---|---|---|
| Forecast accuracy programme (R4) | FP&A | WAPE ≤ 6% |
| Data quality score on every page (R8) | Analytics | DQ ≥ 98 on all pages |
| FY2029 plan built from the platform | CFO | Plan traced to model measures, not spreadsheets |

---

## Milestones

```mermaid
gantt
    title Enterprise Revenue & Sales Analytics - delivery
    dateFormat  YYYY-MM-DD
    axisFormat  %b
    section Build
    Warehouse & DQ gate        :done, a1, 2026-09-01, 21d
    Semantic model             :done, a2, 2026-09-15, 21d
    Report layer (8 pages)     :done, a3, 2026-10-01, 35d
    Docs & release gate        :done, a4, 2026-11-01, 30d
    section Adopt
    UAT & RLS verification     :active, b1, 2026-12-01, 21d
    Exec rollout               :b2, 2026-12-15, 30d
    section Change
    R1 discount floor          :c1, 2027-01-05, 60d
    R3 onboarding rebuild      :c2, 2027-01-15, 90d
    R2 MS re-rate              :c3, 2027-02-01, 75d
    R4 forecast correction     :c4, 2027-03-01, 45d
    R5 coverage reallocation   :c5, 2027-05-01, 90d
```

---

## RACI

| Activity | Analytics | CRO | CFO | COO | IT / Data |
|---|---|---|---|---|---|
| Metric definitions | A | C | C | C | I |
| Warehouse & refresh | R | I | I | I | A |
| Semantic model | A/R | I | C | I | C |
| Report build | A/R | C | C | C | I |
| Discount policy | C | A/R | C | I | I |
| Retention programme | C | C | I | A/R | I |
| Forecast process | C | C | A/R | I | I |
| Access & security | C | I | C | I | A/R |

`A` accountable, `R` responsible, `C` consulted, `I` informed.

---

## Resourcing

| Role | FTE | Duration |
|---|---|---|
| Analytics lead (engagement owner) | 1.0 | 10 weeks build, 0.4 ongoing |
| BI architect | 1.0 | 6 weeks |
| Analytics engineer | 1.0 | 10 weeks |
| Data engineer | 0.6 | 4 weeks |
| Business analyst (requirements, UAT) | 0.5 | 10 weeks |
| Change owner per recommendation | 0.2 each | Ongoing |

**Total build cost:** approximately 8 person-months. Against the $9.2M-$11.6M of
identified annual gross profit, payback is under two months if one
recommendation lands.

---

## Risks to the roadmap

| Risk | Mitigation |
|---|---|
| Executives keep using their own spreadsheets | Publish the DQ score; make the platform the only source at the exec meeting |
| Discount policy reversed under quarterly pressure | Tie the policy to the FY plan, not to a quarter; report margin per rep weekly |
| Retention programme starved of resource | Fund it from the hardware wind-down savings |
| Scope creep into a data lake programme | The platform answers the eight decisions; anything else is a separate business case |
