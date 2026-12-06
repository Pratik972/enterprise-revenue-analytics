# Lessons Learned

Written as an engineering log, not a marketing page. Each entry is something that
cost time or would have caused a production incident.

---

## 1. The metric definition is the hard part, not the DAX

Fourteen of the first twenty requirements were "revenue". Seven of those fourteen
meant something different: booked, invoiced, recognised, collected, gross, net of
returns, net of discount. The model only became stable once each definition was
written down with a grain and an owner.

**Practice adopted:** no measure is written until its definition exists in
`docs/13_metric_dictionary.md`. Definition first, DAX second.

---

## 2. A second filter path is a bug, not a feature

The first model had `SegmentKey` on `FactSales` **and** on `DimCustomer`. The
customer page and the revenue page then disagreed by 4% for the same filter, and
the discrepancy was invisible because both numbers looked plausible. Removing
`SegmentKey` from the fact fixed it.

**Rule:** if a dimension can be reached from a fact by two paths, one path must be
deleted. Ambiguity is not resolved by "Power BI picks the active one" - it is
resolved by not creating it.

---

## 3. Generated artefacts need a validator, not discipline

170 visuals and 99 measures were produced by a generator. A single rename produced
four broken visuals in the first run and the report would not open. Hand-checking
183 files is not a control.

**Practice:** the release gate is the definition of done. It validates schemas,
field references, relationship shape, DAX structure, key integrity and revenue
reconciliation. It takes 20 seconds and has caught every class of breakage since.

---

## 4. Schema validation must be offline

The first gate run hung for four minutes resolving remote `$id` URIs in the
Microsoft schemas. On a machine without internet, it would never finish.

**Fix:** a vendored schema store with a `RefResolver` handler that resolves every
`$id` locally. Validation dropped to 20 seconds and now works in CI without
network access.

---

## 5. DAX quoting is a grammar, and it bit twice

`DimDate[Date]` is a column reference and takes no space before the bracket;
`[Total Revenue]` is a measure reference and conventionally takes one. The TMDL
parser is strict about the first and forgiving about the second. A concatenated
narrative string also failed the quote-balance check because a fragment ended with
`"` immediately after `&`.

**Practice:** the validator checks delimiter balance and reference resolution on
all 99 measures, so both classes fail at build time, not at open time.

---

## 6. Do not put a binary in a repository

The first iteration committed a `.pbix`. It was 8 MB, unreviewable, and every
change produced an unreadable diff. PBIP replaced it: the model is TMDL, the
report is JSON, and a reviewer can see exactly which visual changed.

**Trade-off accepted:** PBIP cannot store bookmarks or mobile layouts as
hand-authorable text. Those are documented as Desktop steps rather than fabricated.

---

## 7. A broken theme reference prevents the report from opening

`themeCollection` pointing at a JSON file that is not present at the expected path
makes Power BI Desktop fail to load the report - not degrade, fail. The report now
ships with an empty theme collection and the theme is applied at deploy time.

**Lesson:** an optional feature should fail soft. Design for the missing file.

---

## 8. Synthetic data must be generated, not invented

The first "dataset" was typed into a script by hand, and the numbers in the
documentation drifted from the numbers in the CSVs within a week. Regenerating the
dataset from a seeded generator and emitting `data_facts.json` made documentation
and data mechanically consistent.

**Practice:** every figure in every document is read from `data_facts.json`. If
the generator changes, the documents are wrong in a way the gate can detect
(revenue reconciliation), not in a way nobody notices.

---

## 9. Realistic data is a design constraint, not a detail

The first data generation produced Support & Maintenance at 56% of revenue because
product choice was filtered by affordability and only cheap SKUs qualified. The
narrative - "cloud funds the business" - was contradicted by the data.

**Fix:** choose the category by designed share, then the SKU nearest the line
budget. Category mix then follows the business model, and the story survives
contact with the numbers.

**Lesson:** if the narrative and the data disagree, one of them is wrong. Usually
it is the data generation, and it is worth fixing for a portfolio project exactly
as it is for a client.

---

## 10. Win rate on won deals only is a vanity metric

The first win-rate measure divided won by won, which is 100% by construction. The
honest denominator is won + lost, with open pipeline excluded. This required a
pipeline fact (`FactOpportunity`) that the original design did not include - a
good example of a metric forcing a modelling decision rather than the reverse.

---

## 11. Forecast needs its own grain

Forecasts are committed monthly by territory and channel, not per order. Modelling
forecast at order grain would have produced an accuracy figure with three decimal
places and no meaning. Coarser grain, honest precision.

---

## 12. Documentation is a deliverable, and it is what gets read

In review, the report was looked at for four minutes and the documentation for
twenty. The documents that mattered were the business case, the recommendation
register and the data model - in that order. A beautiful dashboard with a vague
business case reads as a tutorial; a plain dashboard with a sharp business case
reads as consulting.

---

## 13. What I would do differently

| Decision | Better alternative | Why |
|---|---|---|
| Hand-generated PBIR | Start in Desktop, export once as a reference implementation, then generate deltas | The schema is easier to learn from a valid example than from the spec |
| Six facts from day one | Start with three (Sales, Orders, Opportunity), add as metrics demand | Two of the six were added late and forced relationship re-checks |
| Narrative in the report | Narrative in a measure, formatted as a card | Easier to test and to localise |
| One big `model_spec.py` | Split into `dims.py`, `facts.py`, `measures.py` | 2,400 lines is at the edge of comfortable review |

---

## 14. The honest limitations of this build

- **DAX was not executed.** There was no Power BI engine available to evaluate
  measures. Expressions are statically validated for structure and reference
  integrity; arithmetic is proven in SQL, which reconciles to the cent.
- **Power BI Desktop was not opened.** Deliberately: launching a desktop
  application on a shared machine would have taken over the user's screen. The
  PBIP is schema-validated, not render-validated.
- **Bookmarks, mobile layout and expression-based conditional formatting are
  documented, not authored**, because they are Desktop-only artefacts that cannot
  be safely produced as text.
- **The data is synthetic.** It is internally consistent and deterministic, which
  is what a portfolio needs; it is not a client dataset and is not presented as
  one.
