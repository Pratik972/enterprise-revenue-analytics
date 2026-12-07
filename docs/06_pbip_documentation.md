# PBIP Documentation

Power BI Project (PBIP) is the only supported format for version-controlling a
Power BI solution as text. This repository is a complete PBIP: it opens in Power
BI Desktop with no conversion step, and every part of the model and report is a
reviewable text file.

## 1. Structure

```
Enterprise_Sales_Analytics.pbip
├── Enterprise_Sales_Analytics.SemanticModel/
│   ├── definition.pbism
│   ├── .platform
│   └── definition/
│       ├── database.tmdl
│       ├── model.tmdl
│       ├── expressions.tmdl
│       ├── relationships.tmdl
│       ├── roles/Executive.tmdl, RegionalVP.tmdl, Salesperson.tmdl
│       └── tables/
│           ├── DimDate.tmdl ... DimPromotion.tmdl
│           ├── FactSales.tmdl ... FactOpportunity.tmdl
│           ├── _Measures.tmdl
│           └── Metric Selection.tmdl
└── Enterprise_Sales_Analytics.Report/
    ├── definition.pbir
    ├── .platform
    └── definition/
        ├── report.json
        ├── version.json
        └── pages/
            ├── pages.json
            └── <pageName>/
                ├── page.json
                └── visuals/<visualName>/visual.json
```

**186 JSON files** in total (185 PBIR + 3 model/platform descriptors), plus 16
TMDL files.

## 2. Opening the project

1. Power BI Desktop ≥ 2.120 (PBIP/PBIR generally available).
2. Enable **File → Options → Preview features → Power BI Project (.pbip) save option**
   if your build predates GA.
3. Open `Enterprise_Sales_Analytics.pbip`.
4. If prompted about the data source, point the model at `data/` (or your
   warehouse). The model uses a parameterised source so the same file works in
   Dev, Test and Prod.

**Do not** "Save As" a `.pbix` and commit it - that discards the text model and
ends the git history of the semantic layer.

## 3. What each file controls

| File | Controls | Safe to hand-edit |
|---|---|---|
| `definition.pbir` | Report ↔ model binding, schema version | Rarely |
| `version.json` | Report definition content version (`2.0.0`) | No |
| `report.json` | Theme collection, report settings, filter pane defaults | Yes (theme, settings) |
| `pages/pages.json` | Page order, active page, page size | Yes |
| `pages/<p>/page.json` | Page name, display name, visibility, filters, background | Yes |
| `pages/<p>/visuals/<v>/visual.json` | Visual type, position, projections, formatting | Yes, carefully |
| `model.tmdl` | Model-level settings (`dataAccessOptions`, culture, annotations) | Yes |
| `relationships.tmdl` | Cardinality, cross-filter direction, active flag | Yes |
| `tables/*.tmdl` | Columns, measures, hierarchies, partitions, annotations | Yes |
| `roles/*.tmdl` | RLS filters per role | Yes |

## 4. Editing rules for this repository

1. **Never edit generated TMDL or PBIR by hand.** Both are produced by
   `tools/build_semantic_model.py` and `tools/build_report.py` from
   `tools/model_spec.py`. A hand edit is overwritten at the next build and, worse,
   desynchronises the spec from the artefact.
2. **Change the spec, rebuild, then re-validate.** The loop is:
   ```
   python tools/build_semantic_model.py
   python tools/build_report.py
   ./.venv/Scripts/python.exe tools/validate_project.py
   ```
3. **A rename is one edit.** Because every visual reference is generated from the
   measure name, renaming a measure in the spec updates all 220 field references.
   This is the entire reason the spec exists.
4. **Report changes made in Desktop must be back-ported to the builder.** If a
   designer adds a visual in Desktop, the visual JSON is diffed and the builder is
   updated, otherwise the next build deletes the work.

## 5. Schema validation

`tools/validate_project.py` validates every PBIR file against the official
the current Microsoft JSON schemas (vendored offline in `tools/pbir_schemas_v2/`), then checks
that every field reference resolves to a real model object.

```
PASS  186 PBIP JSON files parse cleanly
PASS  185 PBIR files validate against the enhanced-format schemas
PASS  project entry files use the correct Fabric schema families and resolve to the model
PASS  24 TMDL files use /// descriptions and no unsupported properties
PASS  220 report field references resolve to the semantic model
PASS  41 slicers bind an active Values field with a dropdown or list mode
```

Schema validation catches the class of error that otherwise only appears as
"Power BI cannot open this file": a misnamed property, a `legend` on a container
instead of a visual, an invalid enum.

### 5.1 Rules the schema cannot catch

A file can be schema-valid and still render nothing, so the gate also enforces the
render-layer rules that produce a silent failure:

| Rule | What happens without it |
|---|---|
| Page directory names are 20-character lowercase hex | Friendly names load as a report with no pages |
| A `cardVisual` takes its measure in the `Data` role | The card frame draws with no number |
| A slicer's `Values` projection carries `active: true` | The slicer frame, title, border and background draw, and its item list is empty - no error, no placeholder |
| A slicer's display mode lives in `objects.data.mode` (`'Basic'` list, `'Dropdown'`) | Setting it under `objects.general` is dropped and the slicer stays a vertical list |
| Only `filter` is written to a slicer's `objects.general` | That block carries the preselected values and nothing else; any other property is silently discarded |
| A `tableEx` projection carries no `active` | Desktop renders only the first column and drops the rest |

The slicer case is the one that reads as a broken deliverable rather than a bug:
five correctly positioned, correctly titled, correctly bordered white boxes in the
filter rail. It was found on the canvas, not by a validator, which is why check 3b
now binds the rule to the build.

The three project entry files use three *different* schema families, and Desktop
rejects the project at the shredder stage - before it reads a single TMDL file - when
one is wrong:

| File | Schema family |
|---|---|
| `*.pbip` | `fabric/pbip/pbipProperties/1.0.0/schema.json` |
| `definition.pbir` | `fabric/item/report/definitionProperties/2.0.0/schema.json` |
| `definition.pbism` | `fabric/item/semanticModel/definitionProperties/1.0.0/schema.json` |

The gate therefore asserts each entry file's `$schema` against those patterns, that the
`.pbip` declares exactly one report artifact, that its path exists, and that the report's
`datasetReference.byPath` resolves to a folder containing `definition.pbism` and the
`definition/` TMDL directory. Schema-only validation of `definition/` is not enough:
every PBIR file can be perfect while the shortcut file that opens them is malformed.

The report files must use the **enhanced PBIR** format that current Desktop
materialises. A 1.0.0 definition validates against the old schema but opens as a
report with no pages, so the generators pin current versions:

| File | `$schema` version |
|---|---|
| `report.json` | `report/3.3.0` |
| `version.json` (content) | `2.0.0` |
| `pages/pages.json` | `pagesMetadata/1.1.0` |
| `page.json` | `page/2.1.0` |
| `visual.json` | `visualContainer/2.7.0` |

Page and visual folder names are 20 lowercase hex characters derived from the
logical name, matching Desktop's own convention; friendly names such as
`p01_executive_overview` are schema-valid but do not materialise. KPI cards use
`cardVisual` with the `Data` role, not the legacy `card` + `Values`.

TMDL has no `description` property. Descriptions are first-class `///` doc comments that sit
immediately above the declaration they document, at the same indentation, with no blank line
between them and no indentation at the document root:

```tmdl
/// Route to market (direct / indirect).
table DimChannel

    /// Net revenue after discounts, order-line grain.
    measure 'Total Revenue' = SUM ( FactSales[NetRevenue] )
```

Writing `description: "..."` parses as an unknown keyword and Desktop refuses the model with
`TMDL Format Error - UnknownKeyword`. The gate rejects that property and checks that every
`///` block is followed immediately by a declaration at matching indentation.

## 6. Known PBIP constraints

| Constraint | Consequence here |
|---|---|
| Bookmarks are stored inside `report.json` under a structure that Desktop rewrites on save | Authored visually, not generated; documented steps provided |
| Mobile layout is per-page canvas metadata written only by Desktop | Documented in the design spec, not generated |
| Conditional-formatting rules that reference measures require a Desktop round trip to validate | Rule table documented; the measures they depend on are in the model |
| Custom visuals require a `.pbiviz` resource | Only built-in visuals are used - no resource path to break |
| A theme file path is absolute at save time | Report ships with an empty theme collection and the theme is applied at deploy |

## 7. Deployment from PBIP

PBIP is deployable without a `.pbix`: the Fabric deployment pipeline publishes
the semantic model and the report from the project folder. See
`docs/16_deployment_runbook.md` and `powerbi/deployment/`.

## 8. Repository hygiene

- `.gitignore` excludes `.pbi/`, `*.pbix`, `*.pbip.local`, `__pycache__/`, `.venv/`.
- Binary assets are limited to nothing: there are no images in the report.
- Every generated artefact is reproducible from `scripts/` and `tools/`, so the
  repository can be rebuilt from scratch in under two minutes.
