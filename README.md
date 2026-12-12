# Saudi Open Data Quality Scorecard

A data-quality and data-governance review of **8 Ministry of Health datasets** published on the Saudi Open Data Portal
([open.data.gov.sa](https://open.data.gov.sa)). It covers profiling, quality scores in Python and again in SQL, an NDMO classification
and PDPL disclosure-risk check, and a 5-page Power BI report.

> Scores are calculated **as of 2026-12-10**. Timeliness depends on that date (see *Limitations*).

---

## The problem

Open data is only useful if people can trust it and load it, and if it is safe to publish. Portals usually show *that* a dataset
exists, not *how good* it is. This project asks three questions about a small, real sample of MoH open data:

1. **Quality:** how complete, valid, unique, consistent and timely is each dataset, and does the portal's metadata describe the files correctly?
2. **Governance:** is "Public" the right classification, and could any published cell disclose information about individuals (PDPL)?
3. **Use:** can the data support a simple analysis (rates per 100,000 by health region), and what goes wrong when you try?

## The data

| Folder | Dataset (portal title, shortened) | Data year | Portal ID |
|---|---|---|---|
| `A_population_2022` | Population by health region and nationality (used as the denominator) | 2022 | `0c803464-…` |
| `B_bloodbanks_2023` | Activities at MoH blood banks by health region | 2023 | `407e1db6-…` |
| `B_bloodbanks_2024` | Activities at MoH blood banks by health region | 2024 | `618e48ec-…` |
| `C_emergency_2023_v1` | Emergency encounters in MoH hospitals by sex, nationality and region | 2023 | `c344a2b3-…` |
| `C_emergency_2023_v2` | Same title, but the file is by surgical specialty (see findings) | 2023 | `1e18687f-…` |
| `D_infectious_2023_part1` | Notifiable infectious diseases by health region (hepatitis, dengue, …) | 2023 | `51525919-…` |
| `D_infectious_2023_part2` | Notifiable infectious diseases by health region (measles, meningitis, …) | 2023 | `66cea4e3-…` |
| `D_infectious_2023_part3` | Notifiable infectious diseases by health region (same as part1) | 2023 | `eebbefe8-…` |

Each dataset has a CSV and an XLSX resource, so there are **16 raw files**. Every table has 20 health regions plus a `Total` row.
Portal metadata came from the public API `https://open.data.gov.sa/api/datasets/<id>`. Raw files are kept unchanged in `data/raw/`.
Full IDs are in `data/metadata/dataset_metadata.csv`.

## Method

| Stage | What | Where |
|---|---|---|
| 0 | Inventory of the 16 files; byte-for-byte copy check | `scripts/inventory.py` |
| 1 | Portal metadata for all 8 datasets (dates, frequency, period, declared columns) | `scripts/fetch_metadata.py` |
| 2 | Profiling: structure, dtypes, nulls, duplicates, region names, totals, numbers-as-text, CSV vs XLSX | `notebooks/01_profiling.ipynb` |
| 3 | **15 rules in 5 dimensions**, each scored 0–100; equal weights; sensitivity check | `notebooks/02_quality_scores.ipynb` |
| 4 | The same 15 rules re-implemented in **SQLite** (cleaning done in SQL too) and compared with Python | `sql/`, `scripts/run_sql_checks.py` |
| 5 | NDMO classification check; PDPL direct-identifier scan; small-cell (1–4) screen | `notebooks/03_governance_pdpl.ipynb` |
| 6 | Tidy star-schema tables, a click-by-click guide with DAX, and the built 5-page report | `powerbi/` |
| 7 | Rates per 100,000 by region; IQR outlier screen; blood bank 2023→2024 change | `notebooks/04_anomalies.ipynb` |

The scoring rules (rule, formula, why) are listed in a table at the top of notebook 02. In short:
- **Completeness:** value cells filled; key metadata fields filled.
- **Validity:** region names match dataset A; counts are whole numbers ≥ 0; numbers stored without thousands separators.
- **Uniqueness:** no duplicate rows or regions; not a re-publication of an earlier dataset.
- **Consistency:** CSV = XLSX (values and headers); totals reconcile; declared columns match the file; schema stable across years.
- **Timeliness:** publication lag; time since last update compared with the declared yearly cycle.

Every observation is logged with evidence (file + row/column) in [`findings_log.md`](findings_log.md).
Diagrams of how the pieces fit together, at three zoom levels, are in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
The terms used in the data (health region, emergency encounter, blood donors vs collected units, notifiable disease, small cell…)
are defined in the business glossary register [`data/reference/business_glossary.xlsx`](data/reference/business_glossary.xlsx)
(14 terms and 5 indicators, Arabic and English; index in [`docs/BUSINESS_GLOSSARY.md`](docs/BUSINESS_GLOSSARY.md)).

## Key findings

**Scorecard** (0–100, as of 2026-12-10)

| Dataset | Completeness | Validity | Uniqueness | Consistency | Timeliness | Overall | Rank |
|---|---|---|---|---|---|---|---|
| B blood banks 2024 | 92.8 | 73.3 | 100.0 | 86.7 | 75.0 | **85.6** | 1 |
| C emergency 2023 v1 | 92.8 | 98.3 | 100.0 | 95.8 | 29.2 | **83.2** | 2 |
| B blood banks 2023 | 92.8 | 97.3 | 100.0 | 96.9 | 27.4 | **82.9** | 3 |
| D infectious 2023 part1 | 92.8 | 97.8 | 100.0 | 90.3 | 32.2 | **82.6** | 4 |
| D infectious 2023 part2 | 92.7 | 98.2 | 100.0 | 84.2 | 30.2 | **81.1** | 5 |
| C emergency 2023 v2 | 92.8 | 87.8 | 100.0 | 78.6 | 45.0 | **80.8** | 6 |
| A population 2022 | 92.8 | 83.3 | 100.0 | 93.8 | 7.4 | **75.5** | 7 |
| D infectious 2023 part3 | 92.8 | 98.3 | 66.7 | 76.4 | 28.2 | **72.5** | 8 |

1. **Timeliness is the weakest dimension** (7.4–75.0).
   - Data were published 260–621 days after the period they describe ended.
   - 7 of 8 datasets have not been updated within their declared `YEARLY` cycle.
   - The ranking depends on it: **without timeliness, B 2024 drops from 1st to 7th.** In other words, "best" here mostly means "most recent".
2. **The data are internally sound; the metadata is not.**
   - CSV and XLSX values match in all 8 datasets, and every total reconciles.
   - But the portal's declared columns cover only 5.6% of D part3's columns and 14.3% of C v2's.
   - C v2's title says "by sex and nationality" while its file is by surgical specialty.
   - Spatial coverage is empty for all 8 datasets.
3. **There is a duplicate publication.** D part3 is identical to D part1 (all 357 XLSX value cells) and was published 58 days later.
   C v1 and v2, which look like duplicates, actually contain different tables.
4. **Region names are not standardised.**
   - Dataset A writes `Northern`; the other 7 datasets write `Northern Borders`.
   - B 2024 uses its own spellings (`Madinah`, `Qassim`, `Asir`, `Hail`, `Al Jouf`), so only 14 of 20 match A.
   - A documented alias table (`data/reference/region_aliases.csv`) is needed for any join.
5. **Values that need a question to MoH:**
   - A fractional count in B 2023 (Jeddah transfused blood units = 22,826.55).
   - Blood bank investigations that look **calculated or carried over**: Jazan = 369,550 in both 2023 and 2024, and in 2023 four regions are exactly 10 × collected units.
6. **Machine-readability.** 5 of 8 CSVs store numbers as text with thousands separators. Several files have title rows, footers, empty rows or a two-row header.
7. **SQL reproduces Python:** 120/120 rule results match (largest difference 0.044, from rounding), and all 8 ranks are identical.
8. **Governance and PDPL:**
   - No direct identifiers were found in any file, and *Public* is appropriate for all 8 datasets.
   - **75 of 1,160 region cells (6.5%) hold counts of 1–4.** All are in the infectious-disease tables except one in C v2.
   - A few national totals are 1–4, so the region breakdown shows exactly where those cases were (e.g. 1 case of "other infectious hepatitis", in Aseer).
   - This is reported as a **possible** disclosure risk. The 1–4 threshold is a statistical disclosure-control practice, **not a PDPL rule**.

## How to run

Windows, Python 3.13 (tested). From the project folder in PowerShell:

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```

Then run the steps in order. Stage 1 calls the live portal API and **overwrites** the saved metadata; skip it to reproduce these results exactly.

```powershell
python scripts/inventory.py
```
```powershell
python scripts/fetch_metadata.py
```
```powershell
jupyter nbconvert --to notebook --execute --inplace notebooks/01_profiling.ipynb notebooks/02_quality_scores.ipynb notebooks/03_governance_pdpl.ipynb notebooks/04_anomalies.ipynb
```
```powershell
python scripts/run_sql_checks.py
```
```powershell
python scripts/export_powerbi.py
```

To reproduce the timeliness scores of a past run, set `AS_OF` to a fixed date in the first code cell of notebook 02
(e.g. `pd.Timestamp("2026-12-10")`). The SQL check always uses the as-of date stored by notebook 02.

The Power BI report is [`powerbi/saudi_open_data_scorecard.pbix`](powerbi/saudi_open_data_scorecard.pbix) (5 pages: Scorecard,
Rule detail, Findings log, Disclosure risk, Region rates). It reads the CSVs from `D:\saudi-open-data-scorecard\powerbi\`; if the
project sits elsewhere, change the source paths (see the guide) and click **Refresh**. To rebuild it by hand, follow
[`powerbi/POWERBI_GUIDE.md`](powerbi/POWERBI_GUIDE.md).

## Project structure

```
data/raw/            16 original files, never modified
data/metadata/       portal metadata (raw JSON + tables), file inventory
data/reference/      region alias table (documented spelling variants), business glossary CSV
data/processed/      cleaned tables, scorecard, governance and anomaly outputs, SQLite DB (not in git)
notebooks/           01 profiling, 02 quality scores, 03 governance/PDPL, 04 anomalies
scripts/             reading/cleaning helpers, metadata fetch, SQLite load + checks, Power BI export, glossary build
sql/                 00 views, 01–05 one file per dimension, 06 scorecard
powerbi/             11 tables, POWERBI_GUIDE.md and the built report (.pbix)
docs/                architecture diagrams, business glossary
report/report.md     2–3 page write-up
findings_log.md      every observation with evidence
```

## Limitations

- **Small sample:** 8 datasets from one publisher. The scorecard compares these 8 with each other; it is not a ranking of the portal.
- **The rules are my own choices.** They are simple and written down, and equal weights were tested with a sensitivity check, but other reasonable rules would give other numbers.
- **Timeliness depends on the date.** It is measured against the as-of date. MoH publishes each year as a *new* dataset, so older datasets always look stale; the `YEARLY` tag describes the series, not the dataset.
- **Region validity uses dataset A as the reference as-is**, including its `Northern` spelling, so every other dataset loses one region on that rule.
- **Rates use the 2022 population** for 2023/2024 data. Emergency figures count visits, not people. MoH's share of services varies by region.
- **Outliers and small cells are screening results.** They are questions for the data owner, not errors or violations.
- **Outside-in governance check:** classification decisions belong to the data owner, and this is not legal advice.
- The metadata API rejects generic tool User-Agents, so the script sends a descriptive one. It fetches metadata only; it never downloads files.
