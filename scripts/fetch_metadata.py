"""Stage 1: fetch portal metadata for the 8 datasets.

Calls https://open.data.gov.sa/api/datasets/<id> (metadata only, no file downloads) and saves:
  data/metadata/raw_json/<folder>.json        - untouched API response, for evidence
  data/metadata/dataset_metadata.csv          - one row per resource (CSV / XLSX)
  data/metadata/declared_columns.csv          - one row per declared column, names kept exactly

Note: the portal firewall rejects generic tool User-Agents (python-requests, curl) with an HTML
"Request Rejected" page, so we send an honest project User-Agent and check the reply is JSON.
"""
from pathlib import Path
import json
import time

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "data" / "metadata"
RAW_JSON = META / "raw_json"
RAW_JSON.mkdir(parents=True, exist_ok=True)

API = "https://open.data.gov.sa/api/datasets/{}"
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "saudi-open-data-scorecard/0.1 (portfolio project; metadata only)",
}

DATASETS = {
    "A_population_2022": "0c803464-a26c-4105-8a12-130f3c5a95bd",
    "B_bloodbanks_2023": "407e1db6-3f3d-419e-afca-17aff8da7217",
    "B_bloodbanks_2024": "618e48ec-88b5-49f7-8989-21c8216e7782",
    "C_emergency_2023_v1": "c344a2b3-59e5-4b24-8ecf-97fcec54ee12",
    "C_emergency_2023_v2": "1e18687f-bd5a-4635-a5dc-f7906b2f89d9",
    "D_infectious_2023_part1": "51525919-afc3-4f0b-8929-7c020e749d04",
    "D_infectious_2023_part2": "66cea4e3-eefa-4c95-92dc-3b89ca8b6db0",
    "D_infectious_2023_part3": "eebbefe8-604c-4777-afd1-009a7c805cb4",
}


def fetch(dataset_id):
    r = requests.get(API.format(dataset_id), headers=HEADERS, timeout=30)
    r.raise_for_status()
    if "json" not in r.headers.get("content-type", ""):
        raise RuntimeError(f"Blocked or non-JSON reply for {dataset_id}: {r.text[:120]!r}")
    return r.json()


resource_rows, column_rows = [], []
for folder, dataset_id in DATASETS.items():
    d = fetch(dataset_id)
    (RAW_JSON / f"{folder}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    time.sleep(1)  # be polite to the portal

    period = d.get("timePeriod") or {}
    base = {
        "folder": folder,
        "dataset_id": dataset_id,
        "title_en": d.get("titleEn"),
        "title_ar": d.get("titleAr"),
        "publisher": d.get("publisherNameEn"),
        "created": d.get("createdAt"),
        "updated": d.get("updatedAt"),
        "update_frequency": d.get("updateFrequency"),
        "period_from": period.get("fromDate"),
        "period_to": period.get("toDate"),
        "spatial_coverage_en": d.get("spatialCoverageEn"),
        "spatial_coverage_ar": d.get("spatialCoverageAr"),
        "spatial_coverage_type": d.get("spatialCoverageType"),
        "language": d.get("language"),
        "status": d.get("status"),
        "categories": " | ".join(c.get("titleEn", "") for c in d.get("categories") or []),
        "n_resources": len(d.get("resources") or []),
    }
    for res in d.get("resources") or []:
        cols = res.get("columns") or []
        names = [c.get("name") for c in cols]
        resource_rows.append({
            **base,
            "resource_id": res.get("resourceID"),
            "resource_name": res.get("name"),
            "format": res.get("format"),
            "resource_created": res.get("createdAt"),
            "resource_updated": res.get("updatedAt"),
            "n_declared_columns": len(cols),
            # repr() keeps hidden whitespace visible, e.g. 'Total ' vs 'Total'
            "declared_columns": " | ".join(repr(n) for n in names),
            "duplicate_declared_columns": " | ".join(sorted({repr(n) for n in names if names.count(n) > 1})),
        })
        for i, c in enumerate(cols):
            column_rows.append({
                "folder": folder,
                "dataset_id": dataset_id,
                "format": res.get("format"),
                "resource_id": res.get("resourceID"),
                "position": i,
                "column_name": c.get("name"),
                "column_name_repr": repr(c.get("name")),
                "has_edge_whitespace": c.get("name") != (c.get("name") or "").strip(),
                "declared_type": c.get("type"),
            })
    print(f"OK  {folder:26s} {base['title_en']}")

pd.DataFrame(resource_rows).to_csv(META / "dataset_metadata.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(column_rows).to_csv(META / "declared_columns.csv", index=False, encoding="utf-8-sig")
print(f"\nSaved {len(resource_rows)} resource rows and {len(column_rows)} declared columns to {META.relative_to(ROOT)}")
