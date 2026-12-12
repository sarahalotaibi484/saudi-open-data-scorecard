"""Stage 6: export tidy tables for Power BI into powerbi/.

Star-schema style: small "dim_" lookup tables + "fact_" tables, all joined on simple text keys.

  dim_dataset.csv           one row per dataset (8): labels, portal metadata, overall score
  dim_region.csv            one row per health region (20), population from dataset A
  dim_rule.csv              the 15 quality rules: dimension, formula, why
  fact_dimension_score.csv  dataset x dimension (8 x 5)
  fact_rule_detail.csv      dataset x rule (8 x 15), with the evidence text
  fact_findings.csv         findings_log.md as a table
  bridge_finding_dataset.csv  which dataset(s) each finding is about (a finding can mention several)
  fact_small_cells.csv      small-cell flags (1-4) from notebook 03
  fact_region_rates.csv     region values per 100,000 population, by dataset and measure
  fact_region_validity.csv  each published region name and whether it matches dataset A
  fact_classification.csv   NDMO classification assessment per dataset

Run after notebooks 01-03:  python scripts/export_powerbi.py
"""
from pathlib import Path
import re
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from load_data import FOLDERS, load_population, to_reference_region  # noqa: E402

PROC = ROOT / "data" / "processed"
OUT = ROOT / "powerbi"
OUT.mkdir(exist_ok=True)

LABELS = {
    "A_population_2022": ("A Population 2022", "Population", 2022),
    "B_bloodbanks_2023": ("B Blood banks 2023", "Blood banks", 2023),
    "B_bloodbanks_2024": ("B Blood banks 2024", "Blood banks", 2024),
    "C_emergency_2023_v1": ("C Emergency 2023 v1", "Emergency encounters", 2023),
    "C_emergency_2023_v2": ("C Emergency 2023 v2", "Emergency encounters", 2023),
    "D_infectious_2023_part1": ("D Infectious 2023 p1", "Infectious diseases", 2023),
    "D_infectious_2023_part2": ("D Infectious 2023 p2", "Infectious diseases", 2023),
    "D_infectious_2023_part3": ("D Infectious 2023 p3", "Infectious diseases", 2023),
}
DUPLICATES = {"D_infectious_2023_part3": "D_infectious_2023_part1"}

RULES = [  # rule_id, dimension, rule, formula, why  (same as the table in notebook 02)
    ("C1", "Completeness", "value cells filled", "filled value cells / all value cells x 100", "Empty counts can't be analysed"),
    ("C2", "Completeness", "metadata filled", "filled fields / 14 key portal fields x 100", "Open data must be findable and understandable"),
    ("V1", "Validity", "region in reference list", "regions matching dataset A (trim, spaces, case) / 20 x 100", "Region is the join key"),
    ("V2", "Validity", "plausible counts", "whole numbers >= 0 / filled value cells x 100", "All values are counts"),
    ("V3", "Validity", "stored as plain numbers", "cells without thousands separators / all value cells (CSV+XLSX) x 100", "Machine-readable numbers"),
    ("U1", "Uniqueness", "no duplicate rows", "unique rows / rows x 100", "Duplicate rows double count"),
    ("U2", "Uniqueness", "no duplicate regions", "unique region names / region rows x 100", "One row per region"),
    ("U3", "Uniqueness", "not a re-publication", "0 if identical to an earlier dataset, else 100", "Duplicate publications confuse users"),
    ("K1", "Consistency", "CSV = XLSX values", "identical value cells / value cells x 100", "Two formats should hold the same data"),
    ("K2", "Consistency", "CSV = XLSX headers", "identical raw headers / columns x 100", "Same column names in every format"),
    ("K3", "Consistency", "totals reconcile", "passing total checks / total checks x 100", "Internal arithmetic consistency"),
    ("K4", "Consistency", "metadata matches file", "declared actual columns / actual columns x 100 (mean CSV, XLSX)", "Declared schema should describe the file"),
    ("K5", "Consistency", "schema stable across years", "value columns named as in previous edition / value columns x 100 (B 2024 only)", "Renamed columns break trends"),
    ("T1", "Timeliness", "publication lag", "100 x max(0, 1 - lag days / 730)", "Late data is less useful"),
    ("T2", "Timeliness", "staleness vs frequency", "100 if age <= 365 d, then linear to 0 at 730 d", "Yearly data should be refreshed yearly"),
]


def save(df, name):
    df.to_csv(OUT / name, index=False, encoding="utf-8-sig")
    print(f"  {name:30s} {len(df):5d} rows  {list(df.columns)}")


print("Exporting to powerbi/")

# ---- dim_dataset ------------------------------------------------------------------
meta = pd.read_csv(ROOT / "data/metadata/dataset_metadata.csv", encoding="utf-8-sig", keep_default_na=False).drop_duplicates("folder")
score = pd.read_csv(PROC / "scorecard.csv", encoding="utf-8-sig")
dim_dataset = pd.DataFrame({"dataset": FOLDERS})
dim_dataset["dataset_label"] = dim_dataset["dataset"].map(lambda d: LABELS[d][0])
dim_dataset["topic"] = dim_dataset["dataset"].map(lambda d: LABELS[d][1])
dim_dataset["data_year"] = dim_dataset["dataset"].map(lambda d: LABELS[d][2])
dim_dataset = dim_dataset.merge(
    meta.rename(columns={"folder": "dataset"})[["dataset", "dataset_id", "title_en", "created", "updated",
                                                 "update_frequency", "period_from", "period_to"]], on="dataset")
dim_dataset["created"] = pd.to_datetime(dim_dataset["created"]).dt.date
dim_dataset["updated"] = pd.to_datetime(dim_dataset["updated"]).dt.date
dim_dataset["publication_lag_days"] = (pd.to_datetime(dim_dataset["created"]) - pd.to_datetime(dim_dataset["period_to"])).dt.days
dim_dataset["duplicate_of"] = dim_dataset["dataset"].map(DUPLICATES).fillna("")
dim_dataset = dim_dataset.merge(score[["dataset", "Overall", "Rank", "as_of"]].rename(
    columns={"Overall": "overall_score_python", "Rank": "rank_python"}), on="dataset")
save(dim_dataset, "dim_dataset.csv")

# ---- dim_region -------------------------------------------------------------------
pop = load_population().rename(columns={"Saudi": "population_saudi", "Non Saudi": "population_non_saudi",
                                        "Total": "population_total"})
pop.insert(1, "sort_order", range(1, len(pop) + 1))          # MoH order, used to sort visuals
save(pop, "dim_region.csv")

# ---- rules and scores -----------------------------------------------------------------
save(pd.DataFrame(RULES, columns=["rule_id", "dimension", "rule_name", "formula", "why"]), "dim_rule.csv")

detail = pd.read_csv(PROC / "scorecard_detail.csv", encoding="utf-8-sig")
detail["rule_id"] = detail["rule"].str.split(" ").str[0]
detail["applicable"] = detail["score"].notna()
detail["passed_fully"] = detail["score"].eq(100)
save(detail[["dataset", "dimension", "rule_id", "rule", "score", "applicable", "passed_fully", "detail", "as_of"]],
     "fact_rule_detail.csv")

dims = score.melt(id_vars="dataset", value_vars=["Completeness", "Validity", "Uniqueness", "Consistency", "Timeliness"],
                  var_name="dimension", value_name="score")
DIM_ORDER = {"Completeness": 1, "Validity": 2, "Uniqueness": 3, "Consistency": 4, "Timeliness": 5}
dims["dimension_order"] = dims["dimension"].map(DIM_ORDER)     # for "Sort by column" in Power BI
save(dims, "fact_dimension_score.csv")

# ---- findings log -------------------------------------------------------------------------
rows = []
for line in (ROOT / "findings_log.md").read_text(encoding="utf-8").splitlines():
    if not re.match(r"\| \d{4}-\d{2}-\d{2} \|", line):
        continue
    parts = [p.strip() for p in line.strip().strip("|").split(" | ")]
    if len(parts) != 5:
        raise ValueError(f"findings_log row does not have 5 columns: {line[:80]}")
    rows.append(parts)
findings = pd.DataFrame(rows, columns=["date", "stage", "dataset_text", "finding", "evidence"])
findings.insert(0, "finding_id", [f"F{i:03d}" for i in range(1, len(findings) + 1)])
findings["stage"] = findings["stage"].astype(int)
findings["lead"] = findings["finding"].str.extract(r"[Ll]ead (\d[a-c]?)", expand=False).fillna("")
findings["lead_status"] = findings["finding"].str.extract(
    r"(NOT VERIFIABLE|NOT CONFIRMED|CONFIRMED in metadata, NOT in the file|CONFIRMED|PARTLY|PRELIMINARY)",
    expand=False).fillna("")
findings.loc[findings["lead"] == "", "lead_status"] = ""        # status only for the 5 leads from the brief
findings["finding_plain"] = (findings["finding"].str.replace(r"\*\*|`", "", regex=True))
save(findings, "fact_findings.csv")


def datasets_in(text):
    """Which datasets a findings-log 'Dataset' cell refers to."""
    if text.startswith("All") or "all others" in text:
        return list(FOLDERS)
    found = set()
    if re.search(r"(^|[\s,(])A([\s,)_]|$)", text):
        found.add("A_population_2022")
    if re.search(r"B[_ ]?(bloodbanks_)?2023|B23", text):
        found.add("B_bloodbanks_2023")
    if re.search(r"B[_ ]?(bloodbanks_)?2024|B_2024|vs 2024|B24", text):
        found.add("B_bloodbanks_2024")
    if "v1" in text:
        found.add("C_emergency_2023_v1")
    if "v2" in text:
        found.add("C_emergency_2023_v2")
    parts = [p for grp in re.findall(r"part\s?([\d/]+)", text) for p in grp.split("/")]
    if re.search(r"(^|[\s,(])D([\s,)_]|$)", text) and not parts:
        parts = ["1", "2", "3"]
    for p in parts:
        found.add(f"D_infectious_2023_part{p}")
    return sorted(found)


bridge = [{"finding_id": fid, "dataset": d} for fid, txt in zip(findings["finding_id"], findings["dataset_text"])
          for d in datasets_in(txt)]
bridge = pd.DataFrame(bridge)
unmapped = set(findings["finding_id"]) - set(bridge["finding_id"])
if unmapped:
    raise ValueError(f"findings with no dataset mapped: {unmapped}")
save(bridge, "bridge_finding_dataset.csv")

# ---- governance ---------------------------------------------------------------------------
save(pd.read_csv(PROC / "small_cells.csv", encoding="utf-8-sig"), "fact_small_cells.csv")
save(pd.read_csv(PROC / "classification_assessment.csv", encoding="utf-8-sig"), "fact_classification.csv")
rv = pd.read_csv(PROC / "region_validity.csv", encoding="utf-8-sig").rename(columns={"region": "region_as_published"})
rv["region"] = rv["region_as_published"].map(to_reference_region)
save(rv[["dataset", "region_as_published", "region", "in_reference"]], "fact_region_validity.csv")

# ---- region rates per 100,000 ----------------------------------------------------------------
population = pop.set_index("region")["population_total"]
rates = []
for f in FOLDERS:
    if f == "A_population_2022" or f in DUPLICATES:      # A is the denominator; part3 = part1
        continue
    t = pd.read_csv(PROC / "clean" / f"{f}__xlsx.csv", encoding="utf-8-sig")
    t = t[~t["is_total"]]
    long = t.melt(id_vars=["region", "is_total"], var_name="measure", value_name="value").drop(columns="is_total")
    long = long.rename(columns={"region": "region_as_published"})
    long["region"] = long["region_as_published"].map(to_reference_region)
    long["population_2022"] = long["region"].map(population)
    long["rate_per_100k"] = (long["value"] / long["population_2022"] * 100_000).round(2)
    long.insert(0, "dataset", f)
    rates.append(long)
rates = pd.concat(rates, ignore_index=True)
if rates["population_2022"].isna().any():
    raise ValueError("some regions did not match dataset A")
rates["note"] = "denominator = 2022 population (dataset A); data year may differ"
save(rates[["dataset", "measure", "region", "region_as_published", "value", "population_2022", "rate_per_100k", "note"]],
     "fact_region_rates.csv")
print("done")
