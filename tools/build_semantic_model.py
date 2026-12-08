#!/usr/bin/env python3
"""
Builds the PBIP semantic model (TMDL) from tools/model_spec.py.

Emits:
  data-model/Enterprise_Sales_Analytics.SemanticModel/
    definition.pbism, .platform
    definition/database.tmdl, model.tmdl, relationships.tmdl, expressions.tmdl
    definition/tables/*.tmdl
    definition/roles/*.tmdl

Design notes enforced by the generator:
  * surrogate keys and technical columns are hidden, business names are visible
  * every partition types its columns explicitly and projects only modelled columns
  * measure tables are calculated tables with no visible data
"""
from __future__ import annotations

import argparse
import os
import sys
import uuid
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_spec import (TABLES, MEASURE_TABLES, RELATIONSHIPS, ROLES,  # noqa: E402
                        MEASURES, CALC_TABLES)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "Enterprise_Sales_Analytics.SemanticModel")
DEF_DIR = os.path.join(MODEL_DIR, "definition")
TABLES_DIR = os.path.join(DEF_DIR, "tables")
ROLES_DIR = os.path.join(DEF_DIR, "roles")

NS = uuid.UUID("6f1b4d2e-3a44-4c8e-9a5e-1d2f7c9b0a11")
M_TYPE = {"int64": "Int64.Type", "double": "type number", "string": "type text",
          "dateTime": "type date", "boolean": "type logical"}
TMDL_TYPE = {"int64": "int64", "double": "double", "string": "string",
             "dateTime": "dateTime", "boolean": "boolean"}


def tag(*parts):
    return str(uuid.uuid5(NS, "|".join(parts)))


def q(name: str) -> str:
    return f"'{name}'" if (" " in name or "-" in name) else name


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def fmt_string(value):
    """Normalise display formats to TMDL-safe strings (no embedded quotes)."""
    if value.startswith("$#,0,,"):
        return "$#,0"
    return value


def m_expr(fname: str, cols) -> str:
    """Power Query expression for a CSV extract, indented to sit under `source =`."""
    types = ", ".join(f'{{ "{c[0]}", {M_TYPE[c[1]]} }}' for c in cols)
    projected = ", ".join(f'"{c[0]}"' for c in cols)
    base = "\t" * 4
    body = "\t" * 5
    return "\n".join([
        f"{base}let",
        f'{body}Source = Csv.Document ( File.Contents ( DataFolder & "\\{fname}" ), '
        f'[ Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv ] ),',
        f"{body}Promoted = Table.PromoteHeaders ( Source, [ PromoteAllScalars = true ] ),",
        f'{body}Cleaned = Table.ReplaceValue ( Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames ( Promoted ) ),',
        f"{body}Typed = Table.TransformColumnTypes ( Cleaned, {{ {types} }} ),",
        f"{body}Selected = Table.SelectColumns ( Typed, {{ {projected} }} )",
        f"{base}in",
        f"{body}Selected",
    ])


def doc_comment(text, indent="\t", width=100):
    """TMDL descriptions are /// doc comments immediately above the declaration."""
    prefix = indent + "/// "
    lines, current = [], ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if current and len(prefix) + len(candidate) > width:
            lines.append(prefix + current)
            current = word
        else:
            current = candidate
    lines.append(prefix + current)
    return lines


def build_table(name, description, columns):
    out = doc_comment(description, indent="") if description else []
    out += [f"table {q(name)}", f"\tlineageTag: {tag('table', name)}"]
    if name == "DimDate":
        out.append("\tdataCategory: Time")

    for (col, ctype, source, fmt, hidden, folder, sort_by) in columns:
        out.append("")
        out.append(f"\tcolumn {q(col)}")
        out.append(f"\t\tdataType: {TMDL_TYPE[ctype]}")
        if hidden:
            out.append("\t\tisHidden")
        if fmt and not hidden:
            out.append(f"\t\tformatString: {fmt_string(fmt)}")
        if sort_by:
            out.append(f"\t\tsortByColumn: {q(sort_by)}")
        if folder:
            out.append(f"\t\tdisplayFolder: {folder}")
        out.append(f"\t\tlineageTag: {tag('column', name, col)}")
        out.append("\t\tsummarizeBy: none")
        out.append(f"\t\tsourceColumn: {col}")

    out.append("")
    out.append(f"\tpartition {q(name)} = m")
    out.append("\t\tmode: import")
    out.append("\t\tsource =")
    out.append(m_expr(f"{name}.csv", columns))
    return "\n".join(out) + "\n"


def build_measure_table(name, description, measures):
    out = doc_comment(description, indent="") if description else []
    out += [f"table {q(name)}", f"\tlineageTag: {tag('table', name)}"]
    for ms in measures:
        out.append("")
        if ms["desc"]:
            out += doc_comment(ms["desc"])
        expr = ms["expr"]
        if "\n" in expr:
            out.append(f"\tmeasure '{ms['name']}' =")
            for line in expr.split("\n"):
                out.append("\t\t\t" + line)
        else:
            out.append(f"\tmeasure '{ms['name']}' = {expr}")
        out.append(f"\t\tformatString: {fmt_string(ms['fmt'])}")
        out.append(f"\t\tdisplayFolder: {ms['folder']}")
        out.append(f"\t\tlineageTag: {tag('measure', ms['name'])}")

    out += ["", "\tcolumn _Placeholder", "\t\tdataType: int64", "\t\tisHidden",
            "\t\tformatString: 0", f"\t\tlineageTag: {tag('column', name, '_Placeholder')}",
            "\t\tsummarizeBy: none", "\t\tsourceColumn: _Placeholder",
            "", f"\tpartition {q(name)} = calculated", "\t\tmode: import",
            "\t\tsource =", '\t\t\t\tROW ( "_Placeholder", 1 )']
    return "\n".join(out) + "\n"

def m_escape(path):
    """TMDL string literals escape backslashes; keep Windows paths intact."""
    return os.path.abspath(path).replace("\\", "\\\\").replace('"', '""')


def main():
    ap = argparse.ArgumentParser(
        description="Build the PBIP semantic model (TMDL) from tools/model_spec.py.")
    ap.add_argument("--data-folder",
                    default=os.environ.get("PBIP_DATA_FOLDER", os.path.join(ROOT, "data")),
                    help="folder holding the CSV extracts (default: <repo>/data)")
    args = ap.parse_args()

    for d in (DEF_DIR, TABLES_DIR, ROLES_DIR):
        os.makedirs(d, exist_ok=True)

    write(os.path.join(DEF_DIR, "database.tmdl"),
          "database\n\tcompatibilityLevel: 1604\n")

    write(os.path.join(DEF_DIR, "model.tmdl"), "\n".join([
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
    ]) + "\n")

    write(os.path.join(DEF_DIR, "expressions.tmdl"), "\n".join([
        # Defaults to this checkout's data/ folder, so a fresh clone or
        # a CI run refreshes without editing the model; --data-folder overrides.
        f'expression DataFolder = "{m_escape(args.data_folder)}"',
        "\tlineageTag: " + tag("expression", "DataFolder"),
        "\tannotation PBI_ResultType = Text",
        "",
    ]) + "\n")

    rel_lines = []
    for (from_table, from_col, to_table, to_col, active, desc) in RELATIONSHIPS:
        rel_lines.append(f"relationship {tag('rel', from_table, from_col, to_table, to_col)}")
        rel_lines.append(f"\tfromColumn: {q(from_table)}.{from_col}")
        rel_lines.append(f"\ttoColumn: {q(to_table)}.{to_col}")
        if not active:
            rel_lines.append("\tisActive: false")
        # integer date keys: no datePartOnly behaviour, and every relationship is single-direction
        rel_lines.append("\tcrossFilteringBehavior: oneDirection")
        rel_lines.append("")
    write(os.path.join(DEF_DIR, "relationships.tmdl"), "\n".join(rel_lines))

    for name, (desc, cols) in TABLES.items():
        write(os.path.join(TABLES_DIR, f"{name}.tmdl"), build_table(name, desc, cols))

    for name, desc in MEASURE_TABLES.items():
        ms = [x for x in MEASURES if x["table"] == name]
        write(os.path.join(TABLES_DIR, f"{name}.tmdl"), build_measure_table(name, desc, ms))

    for name, spec in CALC_TABLES.items():
        lines = doc_comment(spec["description"], indent="") + [
            f"table {q(name)}", f"\tlineageTag: {tag('table', name)}"]
        for (col, ctype, source) in spec["columns"]:
            lines += ["", f"\tcolumn {q(col)}", f"\t\tdataType: {TMDL_TYPE[ctype]}",
                      f"\t\tlineageTag: {tag('column', name, col)}",
                      "\t\tsummarizeBy: none", f"\t\tsourceColumn: {source}"]
        lines += ["", f"\tpartition {q(name)} = calculated", "\t\tmode: import",
                  "\t\tsource =", f"\t\t\t\t{spec['dax']}"]
        write(os.path.join(TABLES_DIR, f"{name}.tmdl"), "\n".join(lines) + "\n")

    for role, filters in ROLES.items():
        lines = [f"role {q(role)}", "\tmodelPermission: read", ""]
        for table, expression in filters:
            lines.append(f"\ttablePermission {q(table)} = {expression}")
            lines.append("")
        write(os.path.join(ROLES_DIR, f"{role}.tmdl"), "\n".join(lines))

    write(os.path.join(MODEL_DIR, "definition.pbism"), json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {},
    }, indent=2) + "\n")
    write(os.path.join(MODEL_DIR, ".platform"), json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": "Enterprise_Sales_Analytics"},
        "config": {"version": "2.0", "logicalId": tag("platform", "model")},
    }, indent=2) + "\n")

    print(f"Wrote {len(TABLES) + len(MEASURE_TABLES)} tables, {len(RELATIONSHIPS)} relationships, "
          f"{len(ROLES)} roles, {len(MEASURES)} measures to {MODEL_DIR}")


if __name__ == "__main__":
    main()
