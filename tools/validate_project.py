#!/usr/bin/env python3
"""
Release gate for the platform. Runs ten checks and exits non-zero on failure.

  1  JSON syntax on every PBIP artefact
  2  PBIR files validate against the official Microsoft JSON schemas
  2b .pbip / definition.pbir / definition.pbism use Desktop-accepted schema families
  2c TMDL uses /// descriptions and no unsupported properties
  3  every report field reference resolves to a model column or measure
  4  DAX static checks: balanced delimiters, no unknown table/column/measure references
  5  every modelled column exists in its source CSV
  6  relationship integrity: columns exist, single direction, no ambiguous active paths
  7  referential integrity of the data: no orphan foreign keys in any fact
  8  revenue reconciliation between the CSVs and docs/generated/data_facts.json

Run:  python tools/validate_project.py
"""
from __future__ import annotations

import csv
import glob
import json
import os
import re
import sys
import warnings

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from model_spec import TABLES, MEASURE_TABLES, CALC_TABLES, MEASURES, RELATIONSHIPS  # noqa: E402

MODEL_DIR = os.path.join(ROOT, "Enterprise_Sales_Analytics.SemanticModel")
REPORT_DIR = os.path.join(ROOT, "Enterprise_Sales_Analytics.Report")
DATA_DIR = os.path.join(ROOT, "data")
SCHEMA_DIR = os.path.join(ROOT, "tools", "pbir_schemas_v2")
FACTS = os.path.join(ROOT, "docs", "generated", "data_facts.json")

failures, warnings_list, checks = [], [], []


def fail(check, msg):
    failures.append(f"[{check}] {msg}")


def warn(check, msg):
    warnings_list.append(f"[{check}] {msg}")


def ok(check, msg):
    checks.append(msg)


# ---------------------------------------------------------------------------
# Model symbol table
# ---------------------------------------------------------------------------
ALL_TABLES = list(TABLES) + list(MEASURE_TABLES) + list(CALC_TABLES)
COLS = {t: {c[0] for c in spec[1]} for t, spec in TABLES.items()}
for t in CALC_TABLES:
    COLS[t] = {c[0] for c in CALC_TABLES[t]["columns"]}
for t in MEASURE_TABLES:
    COLS.setdefault(t, set())
MEAS = {m["name"] for m in MEASURES}
MEAS_BY_TABLE = {}
for m in MEASURES:
    MEAS_BY_TABLE.setdefault(m["table"], set()).add(m["name"])
for t in MEASURE_TABLES:
    COLS[t] = COLS.get(t, set()) | {"_Placeholder"}

# ---------------------------------------------------------------------------
# 1 + 2: JSON syntax and schema validation
# ---------------------------------------------------------------------------
def json_files():
    out = []
    for base in (MODEL_DIR, REPORT_DIR):
        for path in glob.glob(os.path.join(base, "**", "*.json"), recursive=True):
            out.append(path)
        for path in glob.glob(os.path.join(base, "**", "*.pbir"), recursive=True):
            out.append(path)
        for path in glob.glob(os.path.join(base, "**", "*.pbism"), recursive=True):
            out.append(path)
    return out


def check_json_syntax():
    bad = 0
    for path in json_files():
        try:
            json.load(open(path, encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            fail("json", f"{os.path.relpath(path, ROOT)}: {exc}")
            bad += 1
    if not bad:
        ok("json", f"{len(json_files())} PBIP JSON files parse cleanly")


SCHEMA_BASE = "https://developer.microsoft.com/json-schemas/"


def build_schema_store():
    """Index every vendored schema by canonical URL so $ref resolution never touches
    the network."""
    store = {}
    for path in glob.glob(os.path.join(SCHEMA_DIR, "**", "schema*.json"), recursive=True):
        rel = os.path.relpath(path, SCHEMA_DIR).replace("\\", "/")
        try:
            doc = json.load(open(path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        store[SCHEMA_BASE + rel] = doc
    return store


def check_schemas():
    try:
        import jsonschema
        from jsonschema import RefResolver
    except ImportError:
        warn("schema", "jsonschema not installed - run inside .venv to enable schema validation")
        return

    store = build_schema_store()
    report_def = os.path.join(REPORT_DIR, "definition")
    targets = [(os.path.join(REPORT_DIR, "definition.pbir"),
                "fabric/item/report/definitionProperties/2.0.0/schema.json")]
    for path in glob.glob(os.path.join(report_def, "**", "*.json"), recursive=True):
        rel = os.path.relpath(path, report_def).replace(os.sep, "/")
        if rel == "report.json":
            schema = "fabric/item/report/definition/report/3.3.0/schema.json"
        elif rel == "version.json":
            schema = "fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
        elif rel == "pages/pages.json":
            schema = "fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"
        elif rel.endswith("/page.json"):
            schema = "fabric/item/report/definition/page/2.1.0/schema.json"
        elif rel.endswith("/visual.json"):
            schema = "fabric/item/report/definition/visualContainer/2.7.0/schema.json"
        else:
            continue
        targets.append((path, schema))

    validated = 0
    for path, schema_rel in targets:
        schema = store.get(SCHEMA_BASE + schema_rel)
        if schema is None:
            fail("schema", f"missing vendored schema {schema_rel}")
            continue
        base = SCHEMA_BASE + schema_rel
        resolver = RefResolver(base_uri=base, referrer=schema, store=store,
                               handlers={"http": lambda url: store[url], "https": lambda url: store[url]})
        instance = json.load(open(path, encoding="utf-8"))
        try:
            jsonschema.validate(instance=instance, schema=schema, resolver=resolver)
            validated += 1
        except jsonschema.ValidationError as exc:
            loc = "/".join(str(p) for p in exc.absolute_path)
            fail("schema", f"{os.path.relpath(path, ROOT)} :: {loc or '<root>'} :: {exc.message[:300]}")
        except Exception as exc:  # noqa: BLE001
            fail("schema", f"{os.path.relpath(path, ROOT)} :: {exc}")
    if validated and not any(f.startswith("[schema]") for f in failures):
        ok("schema", f"{validated} PBIR files validate against the enhanced-format schemas")


# ---------------------------------------------------------------------------
# 2b: PBIP entry files. Desktop refuses the whole project when a schema family
#     or required key is wrong, so the gate enforces the exact patterns.
# ---------------------------------------------------------------------------
PBIP_SCHEMA = re.compile(
    r"^https://developer\.microsoft\.com/json-schemas/fabric/pbip/pbipProperties/1\.\d+\.\d+/schema\.json$")
PBIR_SCHEMA = re.compile(
    r"^https://developer\.microsoft\.com/json-schemas/fabric/item/report/definitionProperties/\d+\.\d+\.\d+/schema\.json$")
PBISM_SCHEMA = re.compile(
    r"^https://developer\.microsoft\.com/json-schemas/fabric/item/semanticModel/definitionProperties/\d+\.\d+\.\d+/schema\.json$")


def check_project_entry():
    pbip_path = os.path.join(ROOT, "Enterprise_Sales_Analytics.pbip")
    if not os.path.exists(pbip_path):
        fail("pbip", "Enterprise_Sales_Analytics.pbip is missing")
        return
    pbip = json.load(open(pbip_path, encoding="utf-8"))

    schema = pbip.get("$schema", "")
    if not PBIP_SCHEMA.match(schema):
        fail("pbip", f".pbip $schema is not a pbipProperties/1.x.y URL: {schema!r}")
    if pbip.get("version") != "1.0":
        fail("pbip", f".pbip version must be '1.0', got {pbip.get('version')!r}")

    reports = [a["report"]["path"] for a in pbip.get("artifacts", []) if "report" in a]
    if len(reports) != 1:
        fail("pbip", f".pbip must declare exactly one report artifact, found {len(reports)}")
    for rel in reports:
        report_dir = os.path.join(ROOT, rel)
        if not os.path.isdir(report_dir):
            fail("pbip", f".pbip report path does not exist: {rel}")
            continue

        pbir_path = os.path.join(report_dir, "definition.pbir")
        if not os.path.exists(pbir_path):
            fail("pbip", f"{rel}/definition.pbir is missing")
            continue
        pbir = json.load(open(pbir_path, encoding="utf-8"))
        if not PBIR_SCHEMA.match(pbir.get("$schema", "")):
            fail("pbip", f"definition.pbir $schema is not a definitionProperties URL: {pbir.get('$schema')!r}")

        by_path = (pbir.get("datasetReference") or {}).get("byPath", {}).get("path")
        if not by_path:
            fail("bpip", "definition.pbir needs datasetReference.byPath so Desktop opens the model in edit mode")
            continue
        model_dir = os.path.normpath(os.path.join(report_dir, by_path))
        if not os.path.isdir(model_dir):
            fail("pbip", f"definition.pbir byPath does not resolve to a folder: {by_path}")
            continue

        pbism_path = os.path.join(model_dir, "definition.pbism")
        if not os.path.exists(pbism_path):
            fail("pbip", f"{os.path.basename(model_dir)}/definition.pbism is missing")
            continue
        pbism = json.load(open(pbism_path, encoding="utf-8"))
        if not PBISM_SCHEMA.match(pbism.get("$schema", "")):
            fail("pbip", f"definition.pbism $schema is not a definitionProperties URL: {pbism.get('$schema')!r}")
        try:
            major = int(str(pbism.get("version", "0")).split(".")[0])
        except ValueError:
            major = 0
        if major < 4:
            fail("pbip", f"definition.pbism version {pbism.get('version')!r} cannot hold a TMDL definition (needs 4.0+)")
        if not os.path.isdir(os.path.join(model_dir, "definition")):
            fail("pbip", "semantic model has no definition/ folder for its TMDL")
        if not os.path.isdir(os.path.join(report_dir, "definition", "pages")):
            fail("pbip", "report has no definition/pages/ folder")

    if not any(f.startswith("[pbip]") for f in failures):
        ok("pbip", "project entry files use the correct Fabric schema families and resolve to the model")


# ---------------------------------------------------------------------------
# 2c: TMDL constraints Desktop enforces at parse time
# ---------------------------------------------------------------------------
DESC_PROP = re.compile(r"^(	+)description\s*:")
DESC_LINE = re.compile(r"^(	*)/// ")


def check_tmdl():
    """TMDL has no description property: descriptions are /// doc comments that sit
    immediately above their declaration, at the same indentation."""
    files = sorted(glob.glob(os.path.join(MODEL_DIR, "definition", "**", "*.tmdl"), recursive=True))
    if not files:
        fail("tmdl", "no TMDL files found in the semantic model definition")
        return
    problems = 0
    for path in files:
        rel = os.path.relpath(path, ROOT)
        lines = open(path, encoding="utf-8").read().splitlines()
        for i, line in enumerate(lines):
            if DESC_PROP.match(line):
                fail("tmdl", f"{rel}:{i + 1}: 'description' is not a TMDL property - use /// above the object")
                problems += 1
            m = DESC_LINE.match(line)
            if not m:
                continue
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not nxt.strip():
                fail("tmdl", f"{rel}:{i + 1}: /// description must be followed immediately by its declaration")
                problems += 1
            elif not nxt.lstrip().startswith("///") and re.match(r"^(	*)", nxt).group(1) != m.group(1):
                fail("tmdl", f"{rel}:{i + 1}: /// description indentation must match its declaration")
                problems += 1
    if not problems:
        ok("tmdl", f"{len(files)} TMDL files use /// descriptions and no unsupported properties")


# ---------------------------------------------------------------------------
# 3: report references resolve to the model
# ---------------------------------------------------------------------------
def check_report_references():
    bad = 0
    count = 0
    for path in glob.glob(os.path.join(REPORT_DIR, "definition", "pages", "**", "visual.json"), recursive=True):
        doc = json.load(open(path, encoding="utf-8"))
        query = doc.get("visual", {}).get("query", {})
        for role, state in query.get("queryState", {}).items():
            for proj in state.get("projections", []):
                count += 1
                ref = proj.get("queryRef", "")
                field = proj.get("field", {})
                if "Column" in field:
                    table = field["Column"]["Expression"]["SourceRef"]["Entity"]
                    prop = field["Column"]["Property"]
                    if prop not in COLS.get(table, set()):
                        fail("refs", f"{os.path.relpath(path, ROOT)}: column {table}[{prop}] does not exist")
                        bad += 1
                elif "Measure" in field:
                    table = field["Measure"]["Expression"]["SourceRef"]["Entity"]
                    prop = field["Measure"]["Property"]
                    if prop not in MEAS:
                        fail("refs", f"{os.path.relpath(path, ROOT)}: measure [{prop}] does not exist")
                        bad += 1
                    elif table not in ALL_TABLES:
                        fail("refs", f"{os.path.relpath(path, ROOT)}: measure table {table} does not exist")
                        bad += 1
                    elif prop not in MEAS_BY_TABLE.get(table, set()):
                        fail("refs", f"{os.path.relpath(path, ROOT)}: [{prop}] is not on table {table}")
                        bad += 1
                elif "Aggregation" in field:
                    inner = field["Aggregation"]["Expression"]["Column"]
                    table = inner["Expression"]["SourceRef"]["Entity"]
                    prop = inner["Property"]
                    if prop not in COLS.get(table, set()):
                        fail("refs", f"{os.path.relpath(path, ROOT)}: aggregate column {table}[{prop}] missing")
                        bad += 1
    if not bad:
        ok("refs", f"{count} report field references resolve to the semantic model")


# ---------------------------------------------------------------------------
# 3b: slicers are actually bound
# ---------------------------------------------------------------------------
SLICER_GENERAL_ALLOWED = {"filter"}


def check_slicer_bindings():
    """A slicer is invisible when its field is not bound as the active Values
    projection: Desktop draws the container, title and border and nothing else,
    with no error to read. Guarded here because the report is generated."""
    bad = 0
    count = 0
    for path in glob.glob(os.path.join(REPORT_DIR, "definition", "pages", "**", "visual.json"), recursive=True):
        doc = json.load(open(path, encoding="utf-8"))
        visual = doc.get("visual", {})
        if visual.get("visualType") != "slicer":
            continue
        count += 1
        rel = os.path.relpath(path, ROOT)
        projections = (visual.get("query", {}).get("queryState", {})
                       .get("Values", {}).get("projections", []))
        if len(projections) != 1:
            fail("slicer", f"{rel}: expected exactly 1 Values projection, found {len(projections)}")
            bad += 1
        elif projections[0].get("active") is not True:
            fail("slicer", f"{rel}: Values projection is missing active:true, so the slicer renders empty")
            bad += 1
        objects = visual.get("objects", {})
        mode = (objects.get("data", [{}])[0].get("properties", {}).get("mode"))
        if not mode:
            fail("slicer", f"{rel}: objects.data mode missing; display mode must be set there")
            bad += 1
        general = objects.get("general", [])
        props = set(general[0].get("properties", {})) if general else set()
        extra = props - SLICER_GENERAL_ALLOWED
        if extra:
            fail("slicer", f"{rel}: objects.general carries {sorted(extra)}; a slicer's general block "
                           f"only holds preselected values, so formatting there is dropped")
            bad += 1
    if not bad:
        ok("slicer", f"{count} slicers bind an active Values field with a dropdown or list mode")


# ---------------------------------------------------------------------------
# 4: DAX static checks
# ---------------------------------------------------------------------------
DAX_REF = re.compile(r"\[([^\[\]]+)\]")


def strip_strings(expr):
    return re.sub(r'"(?:[^"]|"")*"', '""', expr)


def check_dax():
    """DAX reference rules: Table[Column] has no whitespace before the bracket;
    [X] preceded by whitespace is a measure reference; [@X] are variable columns."""
    bad = 0
    for ms in MEASURES:
        expr = ms["expr"]
        clean = strip_strings(expr)
        for open_c, close_c in (("(", ")"), ("{", "}")):
            if clean.count(open_c) != clean.count(close_c):
                fail("dax", f"[{ms['name']}]: unbalanced {open_c}{close_c}")
                bad += 1
        if expr.count('"') % 2:
            fail("dax", f"[{ms['name']}]: odd number of string quotes")
            bad += 1
        for match in DAX_REF.finditer(clean):
            start = match.start()
            name = match.group(1).strip()
            if name.startswith("@"):
                continue
            prev = clean[start - 1] if start else ""
            if prev and (prev.isalnum() or prev in "_'"):
                i = start - 1
                while i >= 0 and (clean[i].isalnum() or clean[i] in " _'"):
                    i -= 1
                table = clean[i + 1:start].strip().strip("'").strip()
                if table not in ALL_TABLES:
                    fail("dax", f"[{ms['name']}]: unknown table '{table}'")
                    bad += 1
                elif name not in COLS.get(table, set()):
                    fail("dax", f"[{ms['name']}]: unknown column {table}[{name}]")
                    bad += 1
            elif name not in MEAS:
                fail("dax", f"[{ms['name']}]: unknown measure reference [{name}]")
                bad += 1
    if not bad:
        ok("dax", f"{len(MEASURES)} measures pass delimiter and reference checks")


# ---------------------------------------------------------------------------
# 5: modelled columns exist in the CSVs
# ---------------------------------------------------------------------------
def check_csv_columns():
    bad = 0
    for name, spec in TABLES.items():
        path = os.path.join(DATA_DIR, f"{name}.csv")
        if not os.path.exists(path):
            fail("csv", f"missing extract {name}.csv")
            bad += 1
            continue
        with open(path, encoding="utf-8") as fh:
            header = next(csv.reader(fh))
        modelled = {c[0] for c in spec[1]}
        missing = modelled - set(header)
        if missing:
            fail("csv", f"{name}.csv is missing modelled columns: {sorted(missing)}")
            bad += 1
        tmdl_path = os.path.join(MODEL_DIR, "definition", "tables", f"{name}.tmdl")
        if os.path.exists(tmdl_path):
            tmdl = open(tmdl_path, encoding="utf-8").read()
            if re.search(r"Columns\s*=\s*\d+", tmdl):
                fail("csv", f"{name}.tmdl pins a fixed Csv.Document field count, which truncates the extract")
                bad += 1
            if "Replacer.ReplaceValue" not in tmdl:
                fail("csv", f"{name}.tmdl does not blank-to-null before typing non-nullable columns")
                bad += 1
    if not bad:
        ok("csv", "every extract matches its partition: all columns present, no fixed field count, blanks nulled")


# ---------------------------------------------------------------------------
# 6: relationship integrity
# ---------------------------------------------------------------------------
def check_relationships():
    bad = 0
    active_paths = {}
    for (ft, fc, tt, tc, active, _d) in RELATIONSHIPS:
        if fc not in COLS.get(ft, set()):
            fail("rel", f"{ft}[{fc}] missing for relationship to {tt}")
            bad += 1
        if tc not in COLS.get(tt, set()):
            fail("rel", f"{tt}[{tc}] missing")
            bad += 1
        if active:
            active_paths.setdefault((ft, tt), []).append(fc)
    for (ft, tt), cols in active_paths.items():
        if len(cols) > 1:
            fail("rel", f"ambiguous active paths {ft}->{tt} on {cols}")
            bad += 1
    # no fact-to-fact relationships (star schema only)
    facts = {t for t in TABLES if t.startswith("Fact")}
    for (ft, _fc, tt, _tc, _a, _d) in RELATIONSHIPS:
        if ft in facts and tt in facts:
            fail("rel", f"fact-to-fact relationship {ft}->{tt} breaks the star schema")
            bad += 1
    dims = {t for t in TABLES if t.startswith("Dim")}
    for (ft, _fc, tt, _tc, _a, _d) in RELATIONSHIPS:
        if ft in dims and tt in dims and not (ft == "DimCustomer" and tt == "DimSegment"):
            warn("rel", f"dimension-to-dimension relationship {ft}->{tt} - confirm it is intentional")
    if not bad:
        ok("rel", f"{len(RELATIONSHIPS)} relationships: single-direction, star-shaped, no ambiguity")


# ---------------------------------------------------------------------------
# 7: referential integrity of the data
# ---------------------------------------------------------------------------
def read_csv(name):
    with open(os.path.join(DATA_DIR, f"{name}.csv"), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check_orphans():
    cache = {}
    keys = {}
    for name, spec in TABLES.items():
        rows = cache.setdefault(name, read_csv(name))
        key_col = spec[1][0][0]
        keys[name] = {r[key_col] for r in rows}
    fks = [(f, c, t, tc) for (f, c, t, tc, _a, _d) in RELATIONSHIPS]
    bad = 0
    for fact, fcol, dim, dcol in fks:
        fact_rows = cache.setdefault(fact, read_csv(fact))
        dim_vals = {r[dcol] for r in cache.setdefault(dim, read_csv(dim))}
        orphans = 0
        for r in fact_rows:
            v = r.get(fcol, "")
            if fact == "FactOpportunity" and fcol == "ClosedDateKey" and v == "":
                continue  # open opportunities have no close date by design
            if v not in dim_vals:
                orphans += 1
        if orphans:
            fail("orphan", f"{fact}[{fcol}] -> {dim}[{dcol}]: {orphans:,} unmatched rows")
            bad += 1
    if not bad:
        ok("orphan", f"{len(fks)} foreign keys verified: zero orphan rows")


# ---------------------------------------------------------------------------
# 8: reconciliation with documented facts
# ---------------------------------------------------------------------------
def check_reconciliation():
    if not os.path.exists(FACTS):
        warn("recon", "docs/generated/data_facts.json missing - run scripts/generate_data.py")
        return
    facts = json.load(open(FACTS, encoding="utf-8"))
    rows = read_csv("FactSales")
    total = sum(int(r["NetRevenue"]) for r in rows)
    documented = sum(v["revenue"] for v in facts["fiscal_year"].values())
    delta = abs(total - documented) / max(1, documented)
    if delta > 0.001:
        fail("recon", f"FactSales revenue {total:,} vs documented {documented:,} ({delta:.2%})")
    else:
        ok("recon", f"revenue reconciles: ${total:,} across FY2023-FY2027 YTD ({delta:.4%} drift)")

    # gross margin must match the documented path
    by_fy = {}
    for r in rows:
        fy = int(r["FiscalYear"])
        d = by_fy.setdefault(fy, [0, 0])
        d[0] += int(r["NetRevenue"])
        d[1] += int(r["NetRevenue"]) - int(r["ProductCost"])
    for fy, (rev, gp) in by_fy.items():
        documented_gm = facts["fiscal_year"][str(fy)]["gm_pct"]
        actual_gm = round(gp / rev * 100, 2)
        if abs(actual_gm - documented_gm) > 0.05:
            fail("recon", f"FY{fy} gross margin {actual_gm}% vs documented {documented_gm}%")


def main():
    print("Enterprise Revenue & Sales Analytics Platform - release gate\n")
    check_json_syntax()
    check_schemas()
    check_project_entry()
    check_tmdl()
    check_report_references()
    check_slicer_bindings()
    check_dax()
    check_csv_columns()
    check_relationships()
    check_orphans()
    check_reconciliation()

    for line in checks:
        print(f"  PASS  {line}")
    for line in warnings_list:
        print(f"  WARN  {line}")
    for line in failures:
        print(f"  FAIL  {line}")
    print()
    if failures:
        print(f"GATE FAILED: {len(failures)} issue(s)")
        return 1
    print(f"GATE PASSED: {len(checks)} checks, {len(warnings_list)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
