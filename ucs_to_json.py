#!/usr/bin/env python3
"""
ucs_to_json.py — Convert the official UCS spreadsheet into clean, validated JSON.

The Universal Category System (UCS) is the open industry standard for naming and
categorising sound effects libraries. It is published as a spreadsheet, which is
fine for humans and awkward for software. This turns it into JSON that a program
can actually use, and validates it on the way through.

Usage:
    python3 ucs_to_json.py <ucs.xlsx|ucs.csv> [--out ucs.json] [--version 8.2.1]

Accepts:
    .xlsx  — via openpyxl (pip install openpyxl)
    .csv   — via the standard library

Column names vary between UCS releases and between the translated editions, so
the parser accepts the common spellings of each field rather than demanding one
exact header row. That flexibility is most of the value here.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import sys
import unicodedata
from pathlib import Path


# Accepted header spellings, in priority order. UCS releases and community
# re-exports are not consistent about these.
CAT_ID_KEYS = ("CatID", "catid", "cat_id", "Cat ID", "Category ID")
CATEGORY_KEYS = ("Category", "category", "CAT", "CategoryName")
SUBCATEGORY_KEYS = ("SubCategory", "Subcategory", "subcategory", "Sub Category", "SubCategoryName")
SUBCATEGORY_DISPLAY_KEYS = ("SubCategoryDisplay", "subcategory_display", "SubCategoryName")
SYNONYM_KEYS = ("Synonyms", "synonyms", "Synonyms - Comma Separated")
EXPLANATION_KEYS = ("Explanation", "explanation", "Description")


def _norm(s: str) -> str:
    """Normalise unicode so accented entries compare and dedupe correctly."""
    return unicodedata.normalize("NFC", s).strip()


def _first_present(row: dict, keys: tuple[str, ...]) -> str:
    for key in keys:
        val = row.get(key)
        if val:
            val = _norm(str(val))
            if val:
                return val
    return ""


def _parse_row(row: dict) -> dict | None:
    """Turn one spreadsheet row into a UCS entry, or None if it isn't one."""
    cat_id = _first_present(row, CAT_ID_KEYS)
    if not cat_id:
        return None

    category = _first_present(row, CATEGORY_KEYS).upper()
    subcategory = _first_present(row, SUBCATEGORY_KEYS).upper()
    if not category or not subcategory:
        return None

    display = _first_present(row, SUBCATEGORY_DISPLAY_KEYS) or subcategory.title()

    synonyms_raw = _first_present(row, SYNONYM_KEYS)
    synonyms = [s.strip() for s in synonyms_raw.split(",") if s.strip()] if synonyms_raw else []

    return {
        "cat_id": cat_id,
        "cat_short": category[:3].upper(),
        "category": category,
        "subcategory": subcategory,
        "subcategory_display": display,
        "synonyms": synonyms,
        "explanation": _first_present(row, EXPLANATION_KEYS),
    }


def _from_xlsx(filepath: Path) -> list[dict]:
    try:
        import openpyxl
    except ImportError:
        sys.exit("ERROR: openpyxl is required to read .xlsx — run: pip install openpyxl")

    wb = openpyxl.load_workbook(str(filepath), read_only=True, data_only=True)
    ws = wb.active

    entries: list[dict] = []
    headers: list[str] | None = None

    for row in ws.iter_rows(values_only=True):
        if headers is None:
            headers = [str(c).strip() if c else "" for c in row]
            continue
        row_dict = {
            headers[i]: (str(v).strip() if v is not None else "")
            for i, v in enumerate(row)
            if i < len(headers)
        }
        entry = _parse_row(row_dict)
        if entry:
            entries.append(entry)

    wb.close()
    return entries


def _from_csv(filepath: Path) -> list[dict]:
    entries: list[dict] = []
    # utf-8-sig strips the BOM Excel leaves on exported CSVs.
    with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            entry = _parse_row(row)
            if entry:
                entries.append(entry)
    return entries


def convert(filepath: Path, out_path: Path, version: str) -> int:
    if not filepath.exists():
        sys.exit(f"ERROR: file not found: {filepath}")

    suffix = filepath.suffix.lower()
    if suffix == ".xlsx":
        entries = _from_xlsx(filepath)
    elif suffix == ".csv":
        entries = _from_csv(filepath)
    else:
        sys.exit(f"ERROR: unsupported format '{suffix}' — use .xlsx or .csv")

    if not entries:
        sys.exit("ERROR: no UCS entries parsed. Check that the header row is intact.")

    cat_ids = [e["cat_id"] for e in entries]
    duplicates = sorted({c for c in cat_ids if cat_ids.count(c) > 1})
    if duplicates:
        print(f"WARNING: {len(duplicates)} duplicate CatIDs, first few: {duplicates[:10]}")

    categories = sorted({e["category"] for e in entries})

    output = {
        "ucs_version": version,
        "source": filepath.name,
        "generated": datetime.datetime.now().isoformat(timespec="seconds"),
        "category_count": len(categories),
        "subcategory_count": len(entries),
        "entries": entries,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Written: {out_path}")
    print(f"  Categories:    {len(categories)}")
    print(f"  Subcategories: {len(entries)}")
    print(f"  CatIDs unique: {not duplicates}")
    return 0 if not duplicates else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert the official UCS spreadsheet into validated JSON."
    )
    parser.add_argument("source", type=Path, help="path to the UCS .xlsx or .csv")
    parser.add_argument(
        "--out", type=Path, default=Path("ucs.json"), help="output path (default: ucs.json)"
    )
    parser.add_argument(
        "--version", default="unspecified", help="UCS version string to stamp, e.g. 8.2.1"
    )
    args = parser.parse_args()
    return convert(args.source, args.out, args.version)


if __name__ == "__main__":
    raise SystemExit(main())
