"""Stage 4: load the data into SQLite (data/processed/scorecard.db).

What is loaded is the *parsed text* of each file: title rows, footers and fully empty rows/columns are
removed (by load_data.parse_table), but nothing else is cleaned. Trimming, removing thousands separators,
converting to numbers and normalising names are done in SQL (sql/00_views.sql), so the SQL checks are an
independent re-implementation of the Python ones, not a copy of their results.

Tables
  cells(dataset, format, row_no, region_raw, column_raw, value_text)   one row per value cell
  headers(dataset, format, position, raw_name)                         file headers, incl. Health Region
  declared_columns(dataset, format, column_name)                       portal metadata (Stage 1)
  dataset_meta(dataset, dataset_id, title_en, created, updated, update_frequency, period_from, period_to)
  metadata_fields(dataset, field, value_text)                          14 key metadata fields, raw
  params(as_of)                                                        date used for timeliness
"""
from pathlib import Path
import json
import sqlite3
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from load_data import raw_files, parse_table, FOLDERS  # noqa: E402

DB = ROOT / "data" / "processed" / "scorecard.db"

META_FIELDS = {
    "title_en": "titleEn", "title_ar": "titleAr", "description_en": "descriptionEn",
    "description_ar": "descriptionAr", "publisher": "publisherNameEn", "source_link": "sourceLink",
    "language": "language", "update_frequency": "updateFrequency", "period_from": "timePeriod.fromDate",
    "period_to": "timePeriod.toDate", "spatial_coverage_en": "spatialCoverageEn",
    "spatial_coverage_ar": "spatialCoverageAr", "categories": "categories", "tags": "tags",
}


def get(d, dotted):
    for part in dotted.split("."):
        d = (d or {}).get(part)
    return d


def build(as_of):
    cells, headers = [], []
    for folder, fmt, path in raw_files():
        p = parse_table(path)
        data, region_col = p["data"], p["region_column"]
        for pos, name in enumerate(p["raw_column_names"]):
            headers.append({"dataset": folder, "format": fmt, "position": pos, "raw_name": name})
        for row_no, row in data.iterrows():
            for col in data.columns:
                if col == region_col:
                    continue
                v = row[col]
                cells.append({"dataset": folder, "format": fmt, "row_no": int(row_no),
                              "region_raw": row[region_col], "column_raw": col,
                              "value_text": None if pd.isna(v) else str(v)})

    declared = pd.read_csv(ROOT / "data/metadata/declared_columns.csv", encoding="utf-8-sig")
    declared = declared.rename(columns={"folder": "dataset"})[["dataset", "format", "column_name"]]
    declared["format"] = declared["format"].str.lower()

    meta = pd.read_csv(ROOT / "data/metadata/dataset_metadata.csv", encoding="utf-8-sig", keep_default_na=False)
    dataset_meta = (meta.drop_duplicates("folder").rename(columns={"folder": "dataset"})
                    [["dataset", "dataset_id", "title_en", "created", "updated", "update_frequency",
                      "period_from", "period_to"]])

    fields = []
    for f in FOLDERS:
        d = json.loads((ROOT / f"data/metadata/raw_json/{f}.json").read_text(encoding="utf-8"))
        for name, key in META_FIELDS.items():
            v = get(d, key)
            fields.append({"dataset": f, "field": name,
                           "value_text": None if v is None else (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v))})

    DB.unlink(missing_ok=True)
    with sqlite3.connect(DB) as con:
        pd.DataFrame(cells).to_sql("cells", con, index=False)
        pd.DataFrame(headers).to_sql("headers", con, index=False)
        declared.to_sql("declared_columns", con, index=False)
        dataset_meta.to_sql("dataset_meta", con, index=False)
        pd.DataFrame(fields).to_sql("metadata_fields", con, index=False)
        pd.DataFrame([{"as_of": str(as_of)}]).to_sql("params", con, index=False)
    print(f"Built {DB.relative_to(ROOT)}: {len(cells)} cells, {len(headers)} headers, "
          f"{len(declared)} declared columns, {len(fields)} metadata fields, as_of={as_of}")
    return DB


if __name__ == "__main__":
    from datetime import date
    build(sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat())
