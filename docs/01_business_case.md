# Business Case

> **Engagement framing.** This repository is written as the deliverable of a 10-week
> revenue analytics engagement for a $120M-revenue B2B technology company selling
> cloud subscriptions, enterprise software, support, managed services and hardware
> through four routes to market in 14 countries.

---

## 1. Situation

The company grew revenue 14.5% in FY2024 and 2.2% in FY2027 YTD. Gross margin fell
from 41.2% to 34.9%. Net revenue retention fell from 79.5% to 70.3%. The board deck
still reported "growth", but the operating committee could not answer four
questions with any confidence:

| Question | Asked by | Current answer |
|---|---|---|
| What happened? | CEO, board | Six competing spreadsheets, all defensible, none agreed |
| Why did it happen? | CRO | Anecdotes: "the market", "competition", "pricing pressure" |
| What will happen next? | CFO | A commit that has missed high for three consecutive quarters |
| What should we do? | COO | 41 initiatives, no financial ranking |

## 2. Complication

Three structural facts made the reporting problem worse than a formatting problem:

1. **The revenue mix moved faster than the reporting model.** Cloud went from
   $15.8M to $37.6M (+138%) while perpetual software fell 43% and hardware fell
   55%. Every legacy report was organised by product line, so the shift was
   invisible until the margin line moved.
2. **Discounting became the growth mechanism.** Average discount rose from 8.2%
   to 12.7% of gross list value. Revenue grew; gross profit per order fell.
   No report measured the trade.
3. **Churn was visible six months before it happened, in data nobody joined.**
   CSAT, support volume and order recency lived in three systems. Mid-Market CSAT
   dropped from 3.88 to 3.65 - the exact cohort that drove the retention fall.

## 3. Resolution

A single governed semantic model (star schema, 16 tables, 99 measures) behind
eight decision-oriented report pages, with every page answering the same five
questions: what happened, why, what it cost, what to do, what it is worth.

## 4. What the data says

| Finding | Evidence | Annual value at stake |
|---|---|---|
| Growth is bought, not earned | Discount 8.2% → 12.7%; GM −632 bps | $2.4M–$3.2M gross profit from a 300 bps cap |
| Margin dilution is a mix problem | Managed Services 26% of revenue at 8.2% margin; Hardware at 2.0% | $2.4M from a 9% rate correction |
| Retention is a service problem | Mid-Market CSAT 3.88 → 3.65; retention −9.2 pts | $1.4M protected in EMEA alone |
| The forecast is biased, not unlucky | Latest-estimate bias +10.9%; Budget bias +5.4% | $11M of guidance risk on a $102M commit |
| The book is concentrated | Top 20% of accounts = 61.4% of revenue | Concentration is now a board risk item |
| The catalogue has a long tail | Top 20% of SKUs = 89.2% of revenue | $1.9M of working capital in slow hardware |

## 5. Decisions this platform supports

1. **Pricing:** approve or reject discount requests above a margin floor, with the
   revenue and margin consequence shown at the point of decision.
2. **Portfolio:** retire, re-rate or reinvest in each product category, ranked by
   contribution rather than revenue.
3. **Coverage:** move account coverage from revenue deciles to lifetime-value
   deciles.
4. **Service:** fund the Mid-Market onboarding fix or accept the churn.
5. **Forecasting:** apply a bias correction to regional commits before consolidation.
6. **Territory:** rebalance quota and headcount against sales velocity, not tenure.

## 6. Success measures

| Measure | Baseline | Target (4 quarters) | Owner |
|---|---|---|---|
| Gross margin % | 34.9% | 37.5% | CRO + CFO |
| Discount % of list | 12.7% | 10.0% | CRO |
| Customer retention | 70.3% | 76.0% | COO |
| Forecast accuracy (WAPE) | 10.8% | ≤ 6.0% | FP&A |
| Decision latency (question → answer) | 9 days | < 1 day | Analytics |

## 7. Why this is not a dashboard exercise

A dashboard stops at "revenue fell 3% in EMEA". This platform carries the causal
chain (discount depth → margin → retention → forecast bias), the financial
quantification of each lever, and a named owner and date for each decision. The
report layer is the delivery mechanism; the semantic model, the SQL evidence layer
and the recommendation register are the product.
