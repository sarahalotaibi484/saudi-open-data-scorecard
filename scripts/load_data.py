"""Shared helpers for reading the raw MoH files.

The raw files are "report-style" tables, not clean data tables:
  - some have a title row above the header and a "Source: ..." footer
  - D part1 has a two-row header (group "Hepatitis" + sub-columns "Hepatitis A" ...)
  - CSVs store numbers as text with thousands separators ("8,591,748")
  - some CSVs have empty trailing rows / columns
  - every table has a "Total" row mixed in with the region rows

read_raw()    -> the file exactly as cells (all strings, no header guessing)
parse_table() -> a structured result: header names, data rows, notes about what was removed
clean_table() -> a tidy wide table: region, is_total, numeric value columns
"""
from pathlib import Path
import re

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

FOLDERS = [
    "A_population_2022", "B_bloodbanks_2023", "B_bloodbanks_2024",
    "C_emergency_2023_v1", "C_emergency_2023_v2",
    "D_infectious_2023_part1", "D_infectious_2023_part2", "D_infectious_2023_part3",
]
REGION_HEADER = "health region"


def raw_files():
    """List of (folder, format, path) for every raw file."""
    out = []
    for folder in FOLDERS:
        for p in sorted((RAW / folder).iterdir()):
            if p.suffix.lower() in (".csv", ".xlsx"):
                out.append((folder, p.suffix.lower().lstrip("."), p))
    return out


def read_raw(path):
    """Read every cell as text, no header. Empty cells become None."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, header=None, dtype=str, encoding="utf-8-sig", keep_default_na=False)
    else:
        df = pd.read_excel(path, header=None, dtype=str, keep_default_na=False)
    df = df.map(lambda v: None if v is None or str(v).strip() == "" else str(v))
    return df


def normalise_name(name):
    """Trim and collapse inner whitespace: 'No. of  Investigations' -> 'No. of Investigations'."""
    return re.sub(r"\s+", " ", str(name)).strip()


def to_number(text):
    """'1,154' -> 1154.0 ; returns None if the text is not a number."""
    if text is None or pd.isna(text):
        return None
    t = str(text).replace(",", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


def parse_table(path):
    """Find header, sub-header, data rows and footer in a raw report-style file."""
    raw = read_raw(path)
    notes = []

    # 1. header row = first row containing a 'Health Region' cell
    header_idx = next(i for i, row in raw.iterrows()
                      if any(isinstance(v, str) and v.strip().lower() == REGION_HEADER for v in row))
    if header_idx > 0:
        notes.append(f"{header_idx} title row(s) above header: {raw.iloc[:header_idx, 0].tolist()}")
    header = raw.iloc[header_idx].tolist()
    region_col = next(j for j, v in enumerate(header)
                      if isinstance(v, str) and v.strip().lower() == REGION_HEADER)

    # 2. sub-header rows = rows right after the header with no region and no numbers
    i = header_idx + 1
    sub_rows = []
    while i < len(raw):
        row = raw.iloc[i]
        values = [v for j, v in enumerate(row) if j != region_col and pd.notna(v)]
        if pd.isna(row.iloc[region_col]) and values and all(to_number(v) is None for v in values):
            sub_rows.append(i)
            i += 1
        else:
            break
    names = list(header)
    for r in sub_rows:
        for j, v in enumerate(raw.iloc[r]):
            if pd.notna(v):
                names[j] = v  # sub-header wins over the group header
    if sub_rows:
        notes.append(f"{len(sub_rows)} sub-header row(s) merged into header")

    body = raw.iloc[i:].copy()
    body.columns = range(raw.shape[1])

    # 3. drop fully empty rows and columns (incl. header) -> record how many
    empty_rows = body.index[body.isna().all(axis=1)]
    if len(empty_rows):
        notes.append(f"{len(empty_rows)} fully empty row(s) removed")
    body = body.drop(index=empty_rows)
    empty_cols = [j for j in body.columns if pd.isna(names[j]) and body[j].isna().all()]
    if empty_cols:
        notes.append(f"{len(empty_cols)} fully empty column(s) removed")
    keep = [j for j in body.columns if j not in empty_cols]

    # 4. footer = rows with no region value (e.g. 'Source: ...')
    footer_mask = body[region_col].isna()
    footer = body[footer_mask]
    if len(footer):
        notes.append(f"{len(footer)} footer row(s) removed: {footer[0].tolist()}")
    body = body[~footer_mask]

    data = body[keep].copy()
    data.columns = [names[j] for j in keep]
    return {
        "raw": raw,
        "data": data.reset_index(drop=True),        # still text, original column names
        "header_row": header_idx,
        "notes": notes,
        "raw_column_names": [names[j] for j in keep],
        "region_column": names[region_col],
    }


def clean_table(path):
    """Tidy wide table: region (trimmed), is_total, numeric columns with normalised names."""
    p = parse_table(path)
    data = p["data"]
    region_name = p["region_column"]
    out = pd.DataFrame({"region": data[region_name].map(normalise_name)})
    out["is_total"] = out["region"].str.lower().eq("total")
    for col in data.columns:
        if col == region_name:
            continue
        out[normalise_name(col)] = data[col].map(to_number)
    return out


def load_population():
    """Dataset A: one row per health region (Total row removed)."""
    path = next(p for f, fmt, p in raw_files() if f == "A_population_2022" and fmt == "xlsx")
    df = clean_table(path)
    return df[~df["is_total"]].drop(columns="is_total").reset_index(drop=True)


def region_aliases():
    """Documented spelling variants -> the name used in dataset A (data/reference/region_aliases.csv)."""
    a = pd.read_csv(ROOT / "data" / "reference" / "region_aliases.csv", encoding="utf-8")
    return {normalise_name(k).casefold(): v for k, v in zip(a["alias"], a["region_in_A"])}


def to_reference_region(name, aliases=None):
    """Map a region name to dataset A's spelling: trim/normalise, then apply the alias table.
    Used ONLY for joins (per-capita rates, population context). Quality scores use the raw names."""
    aliases = aliases if aliases is not None else region_aliases()
    n = normalise_name(name)
    return aliases.get(n.casefold(), n)
