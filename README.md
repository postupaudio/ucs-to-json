# ucs-to-json

Convert the official **Universal Category System (UCS)** spreadsheet into clean, validated JSON.

UCS is the open industry standard for naming and categorising sound effects libraries. It is
published as a spreadsheet, which is fine for humans and awkward for software. This turns it
into JSON that a program can actually use, and checks it on the way through.

I wrote this while building sound-library tooling and got tired of re-solving the same parsing
problem every time UCS published an update.

## Why it isn't a one-liner

Column headers are not consistent between UCS releases, community re-exports, and the
translated editions. `CatID` shows up as `Cat ID`, `catid`, and `Category ID` depending on where
the file came from. Rather than demand one exact header row, this accepts the common spellings
of each field, which is most of the value here.

It also:

- normalises unicode to NFC, so accented entries compare and dedupe correctly
- strips the BOM Excel leaves on exported CSVs
- warns on duplicate `CatID`s instead of silently producing a broken lookup table
- skips rows that aren't entries (headers, notes, blank separators) rather than choking

## Usage

```bash
# From the official xlsx
python3 ucs_to_json.py UCS_v8.2.1.xlsx --out ucs.json --version 8.2.1

# Or from a CSV export
python3 ucs_to_json.py ucs.csv --out ucs.json --version 8.2.1
```

`.csv` needs nothing but the standard library. `.xlsx` needs `openpyxl`:

```bash
pip install openpyxl
```

Exit code is `0` on a clean run and `1` if duplicate `CatID`s were found, so it can gate a build.

## Output

```json
{
  "ucs_version": "8.2.1",
  "source": "UCS_v8.2.1.xlsx",
  "generated": "2026-08-11T14:22:05",
  "category_count": 82,
  "subcategory_count": 753,
  "entries": [
    {
      "cat_id": "AIRBrst",
      "cat_short": "AIR",
      "category": "AIR",
      "subcategory": "BURST",
      "subcategory_display": "Burst",
      "synonyms": ["blast", "puff", "pop"],
      "explanation": "Short bursts of air or gas under pressure."
    }
  ]
}
```

`cat_short` is derived rather than read, since not every export carries it.

## Getting the source spreadsheet

This repository does not redistribute the UCS data. Download the current release from
[universalcategorysystem.com](https://universalcategorysystem.com/) and point the script at it.
UCS is maintained by the sound community and the spreadsheet is theirs, not mine.

## Licence

MIT. See [LICENSE](LICENSE).
