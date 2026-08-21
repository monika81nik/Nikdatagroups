#!/usr/bin/env python3
"""Consistency validator for the Retail_Daily_Sales_Project PBIP project.

Checks the PBIR report definition against the TMDL semantic model:
  1. every report JSON file parses
  2. every visual field reference (Entity.Property) exists in the model
  3. every relationship endpoint exists
  4. pages.json page order matches the page folders on disk
  5. the base theme is present, parses, and is registered
  6. model.tmdl table refs match the table files on disk
  7. sortByColumn targets exist in the same table
  8. measure names are unique and contain no path separators
  9. calculation groups have unique, contiguous item ordinals
 10. no slicer carries a syncGroup (pages are intentionally independent)

Exits non-zero if any check fails.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "Retail_Daily_Sales_Project.Report"
MODEL = ROOT / "Retail_Daily_Sales_Project.SemanticModel"

errors = []
warnings = []


def parse_tmdl_tables():
    """Light TMDL parse: table -> {columns, measures, sortby, calcitems}."""
    tables = {}
    for f in sorted((MODEL / "definition" / "tables").glob("*.tmdl")):
        text = f.read_text()
        m = re.match(r"table\s+'?([^'\n]+)'?\n", text)
        name = m.group(1)
        cols = re.findall(r"^\tcolumn\s+'?([^'\n]+?)'?\s*$", text, re.M)
        meas = re.findall(r"^\tmeasure\s+'?(.+?)'?\s*=", text, re.M)
        sortby = re.findall(
            r"^\tcolumn\s+'?([^'\n]+?)'?\s*\n(?:\t\t[^\n]*\n)*?\t\tsortByColumn: (\S+)$",
            text, re.M)
        ords = [int(o) for o in re.findall(r"^\t\t\tordinal: (\d+)$", text, re.M)]
        items = re.findall(r"^\t\tcalculationItem\s+(\S+?)\s*=", text, re.M)
        tables[name] = {
            "columns": set(cols), "measures": set(meas),
            "sortby": sortby, "ordinals": ords, "calcitems": items,
        }
    return tables


def walk_refs(obj, out):
    if isinstance(obj, dict):
        for kind in ("Column", "Measure", "HierarchyLevel", "Hierarchy"):
            if kind in obj and isinstance(obj[kind], dict):
                node = obj[kind]
                ent = (node.get("Expression", {}).get("SourceRef", {}).get("Entity"))
                prop = node.get("Property") or node.get("Hierarchy")
                if ent and prop:
                    out.append((kind, ent, prop))
        for v in obj.values():
            walk_refs(v, out)
    elif isinstance(obj, list):
        for v in obj:
            walk_refs(v, out)


def main():
    tables = parse_tmdl_tables()

    # 6. model.tmdl refs vs files
    model_text = (MODEL / "definition" / "model.tmdl").read_text()
    refs = set(re.findall(r"^ref table (\S+)$", model_text, re.M))
    files = set(tables)
    for missing in sorted(refs - files):
        errors.append(f"model.tmdl refs table with no file: {missing}")
    for orphan in sorted(files - refs):
        errors.append(f"table file not referenced by model.tmdl: {orphan}")
    if "__PBI_TimeIntelligenceEnabled = 1" in model_text:
        warnings.append("auto date/time still enabled")

    # 3. relationships
    rel_text = (MODEL / "definition" / "relationships.tmdl").read_text()
    for side, tbl, col in re.findall(r"(fromColumn|toColumn): '?([^'.\n]+)'?\.'?([^'\n]+?)'?$",
                                     rel_text, re.M):
        if tbl not in tables:
            errors.append(f"relationship {side} references missing table {tbl}")
        elif col not in tables[tbl]["columns"]:
            errors.append(f"relationship {side} references missing column {tbl}.{col}")

    # 7. sortByColumn targets
    for tbl, info in tables.items():
        for col, target in info["sortby"]:
            if target not in info["columns"]:
                errors.append(f"{tbl}.{col} sorts by missing column {target}")

    # 8. measure names
    all_measures = {}
    for tbl, info in tables.items():
        for m in info["measures"]:
            if "\\" in m or "/" in m:
                errors.append(f"measure name contains path separator: {tbl}[{m}]")
            if m in all_measures:
                errors.append(f"duplicate measure name {m} in {tbl} and {all_measures[m]}")
            all_measures[m] = tbl

    # 9. calc item ordinals
    for tbl, info in tables.items():
        if info["calcitems"]:
            n = len(info["calcitems"])
            if sorted(info["ordinals"]) != list(range(n)):
                errors.append(f"calculation group {tbl}: ordinals {info['ordinals']} "
                              f"not contiguous for {n} items")

    # 1/2/10. report files parse; field refs resolve; no syncGroup
    lookup = {(t, p) for t, info in tables.items()
              for p in info["columns"] | info["measures"]}
    n_visuals = n_refs = 0
    for f in sorted(REPORT.rglob("*.json")):
        try:
            data = json.loads(f.read_text())
        except json.JSONDecodeError as e:
            errors.append(f"invalid JSON {f.relative_to(ROOT)}: {e}")
            continue
        if f.name == "visual.json":
            n_visuals += 1
            if "syncGroup" in f.read_text():
                errors.append(f"slicer still synced: {f.relative_to(ROOT)}")
            found = []
            walk_refs(data, found)
            for kind, ent, prop in found:
                n_refs += 1
                if kind in ("Column", "Measure") and (ent, prop) not in lookup:
                    errors.append(f"{f.relative_to(ROOT)}: unresolved {kind} "
                                  f"reference {ent}.{prop}")
                if kind in ("Hierarchy", "HierarchyLevel"):
                    errors.append(f"{f.relative_to(ROOT)}: auto date hierarchy "
                                  f"reference survives: {ent}.{prop}")

    # 4. pages.json vs folders
    pages_meta = json.loads((REPORT / "definition" / "pages" / "pages.json").read_text())
    folders = {p.name for p in (REPORT / "definition" / "pages").iterdir() if p.is_dir()}
    order = set(pages_meta["pageOrder"])
    for missing in sorted(order - folders):
        errors.append(f"pages.json orders missing page {missing}")
    for orphan in sorted(folders - order):
        errors.append(f"page folder not in pages.json order: {orphan}")
    if pages_meta.get("activePageName") not in folders:
        errors.append("activePageName does not exist")

    # 5. theme
    report_json = json.loads((REPORT / "definition" / "report.json").read_text())
    theme = report_json.get("themeCollection", {}).get("baseTheme", {})
    theme_path = (REPORT / "StaticResources" / "SharedResources" / "BaseThemes" /
                  f"{theme.get('name')}.json")
    if not theme_path.is_file():
        errors.append(f"base theme file missing: {theme_path.name}")
    else:
        tj = json.loads(theme_path.read_text())
        if not tj.get("dataColors"):
            warnings.append("theme has no dataColors")
    registered = {i["name"] for pkg in report_json.get("resourcePackages", [])
                  for i in pkg.get("items", [])}
    if theme.get("name") not in registered:
        errors.append("base theme not registered in resourcePackages")

    print(f"tables: {len(tables)}  visuals: {n_visuals}  field refs checked: {n_refs}")
    for w in warnings:
        print("WARN:", w)
    if errors:
        for e in errors:
            print("FAIL:", e)
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
