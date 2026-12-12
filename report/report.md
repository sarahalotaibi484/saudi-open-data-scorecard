# Saudi Open Data Quality Scorecard: findings report

**Scope:** 8 Ministry of Health datasets (16 files) from the Saudi Open Data Portal · **Scores as of:** 2026-12-10
**Evidence:** every statement below comes from the project outputs (`data/processed/`, notebooks 01–04) and is logged in `findings_log.md`.

## 1. Summary

The eight datasets are **internally sound but poorly described and published late**. Values agree between CSV and XLSX, totals add up,
and only one value cell is missing. The weak points are the things a user meets first: metadata that doesn't match the files,
inconsistent region names, numbers stored as text, a duplicate publication, and data released 260–621 days after the period ended.
Nothing in the files identifies a person, and *Public* is the right classification. The infectious-disease tables do contain many
very small counts that deserve a documented review before publication.

Overall quality scores range from **72.5 to 85.6** (average 80.5). Timeliness is the weakest dimension in every dataset.

## 2. Data and approach

| | Datasets |
|---|---|
| Population (denominator) | A 2022 |
| Blood banks | B 2023, B 2024 |
| Emergency encounters | C 2023 v1, C 2023 v2 |
| Notifiable infectious diseases | D 2023 part1, part2, part3 |

Each dataset has a CSV and an XLSX file, with 20 health regions plus a national `Total` row. Portal metadata came from the public API.
Each dataset was scored on **15 rules in 5 dimensions** (completeness, validity, uniqueness, consistency, timeliness). Every rule
gives 0–100, a dimension is the average of its rules, and the overall score is the equal-weight average of the 5 dimensions.
All 15 rules were then **re-implemented in SQL**: 120 of 120 rule results match the Python results (largest difference 0.044,
from rounding), and all 8 ranks are identical.

## 3. Quality scorecard

| Dataset | Compl. | Valid. | Uniq. | Consist. | Timel. | Overall | Rank |
|---|---|---|---|---|---|---|---|
| B blood banks 2024 | 92.8 | 73.3 | 100.0 | 86.7 | 75.0 | 85.6 | 1 |
| C emergency 2023 v1 | 92.8 | 98.3 | 100.0 | 95.8 | 29.2 | 83.2 | 2 |
| B blood banks 2023 | 92.8 | 97.3 | 100.0 | 96.9 | 27.4 | 82.9 | 3 |
| D infectious 2023 part1 | 92.8 | 97.8 | 100.0 | 90.3 | 32.2 | 82.6 | 4 |
| D infectious 2023 part2 | 92.7 | 98.2 | 100.0 | 84.2 | 30.2 | 81.1 | 5 |
| C emergency 2023 v2 | 92.8 | 87.8 | 100.0 | 78.6 | 45.0 | 80.8 | 6 |
| A population 2022 | 92.8 | 83.3 | 100.0 | 93.8 | 7.4 | 75.5 | 7 |
| D infectious 2023 part3 | 92.8 | 98.3 | 66.7 | 76.4 | 28.2 | 72.5 | 8 |

**How to read it.** B 2024 ranks first because it is the most recent dataset. **Without timeliness it ranks 7th**, because its own
region spellings and renamed columns lower its validity and consistency. Dropping consistency moves C v2 from 6th to 2nd.
Completeness hardly varies (92.7–92.8), because every dataset has the same gap (empty spatial coverage), so it does not separate the datasets.

## 4. Main findings

**4.1 Timeliness.**
- All 8 datasets are tagged `YEARLY`.
- Publication lag (portal creation date minus the end of the data period) ranged from 260 days (D part1) to 621 days (A).
- On the as-of date, 7 of 8 had not been updated for more than 365 days. Only B 2024 was within cycle, last updated 336 days earlier.
- MoH publishes each year as a new dataset, so the `YEARLY` tag describes the series, not a dataset that will be refreshed.

**4.2 Metadata does not describe the files.**
- The share of each file's columns that the portal declares ranges from 100% (A, B 2024) down to 14.3% (C v2) and 5.6% (D part3).
- Some declared schemas contain errors that are *not* in the files. B 2023's CSV declares "transfused blood units" twice and omits
  "Total investigations". C v2's XLSX declares `Non-Saudi Female ` twice, with a trailing space.
- C v2's title and description say "by sex, nationality and health region", but both of its files break emergency encounters down by
  **surgical specialty** (grand total 641,870, against C v1's 14,338,219).
- Spatial coverage is empty in all 8 records, even though every table is by health region.

**4.3 Duplicate and overlapping publications.**
- D part3 is an exact copy of D part1: same 17 diseases and all 357 XLSX value cells identical. It was published 58 days later.
  The 2023 infectious-disease data is therefore 2 tables plus 1 duplicate, not a 3-part split.
- C v1 and v2 share a title and period but are different tables. That is a labelling problem, not a duplicate.

**4.4 Region names.**
- The order of regions is the same in every file; the spelling is not.
- Dataset A writes `Northern`; all 7 other datasets write `Northern Borders`.
- B 2024 uses a different transliteration scheme (`Madinah`, `Qassim`, `Asir`, `Hail`, `Al Jouf`), so 14 of its 20 regions match A.
- Several region values carry leading spaces.
- Joining any table to population needed a documented alias table of 6 entries.

**4.5 Machine-readability.**
- No file can be loaded correctly with a plain `read_csv`/`read_excel`.
- A and D part1 have title rows, A has a source footer, D part1 has a two-row header, and D part2's CSV has 26 empty rows.
- 5 of 8 CSVs store numbers as text with thousands separators (all 63 value cells in A and in B 2024). The XLSX files store real numbers.

**4.6 Values to confirm with MoH.**
- B 2023 reports **22,826.55 transfused blood units** for Jeddah. The typed national total (330,771.55) includes the same decimal.
- Blood bank investigations look **calculated or carried over** in places:
  - Jazan reports exactly 369,550 in both 2023 and 2024, the only value repeated across the two years.
  - In 2023, investigations equal exactly 10 × collected units in Medinah, Hafr Al-Baten, Jazan and Qunfudah.
- The renamed blood bank columns ("collected blood units" → "blood donors", "Total investigations" → "No. of Investigations")
  also make year-on-year comparison uncertain.

**4.7 What is good.**
- CSV and XLSX values are identical for all 8 datasets.
- No duplicate rows or regions.
- Only 1 missing value in the collection (Diphtheria, Aseer, in D part2).
- Every `Total` row equals the sum of its regions. Totals are typed values in B 2023, C v1 and D part3; elsewhere they are partly Excel formulas.

## 5. Governance and PDPL

**Direct identifiers.** Every cell and header of the 16 files was scanned for ID/iqama numbers, mobile numbers, emails, dates and
IBANs: **0 matches**. The tables are aggregates by health region; the smallest region has 195,016 residents.

**Small cells.** As a screening step I flagged counts of 1–4. This is a common statistical disclosure-control practice, **not a PDPL
legal threshold**.
- With the duplicate D part3 counted once, **75 of 1,160 region cells (6.5%)** are flagged, and 32 of them are single cases.
- They are almost all in the infectious-disease tables (D part2: 53 of 280, 18.9%; D part1: 21 of 340), plus one cell in C v2.
- They appear in 19 of 20 regions, including the largest. They come from rare diseases, not small regions.
- The breakdown by sex and nationality (C v1) has none; its smallest cell is 2,101.

**Possible risk.**
- Where a national total is itself 1–4, the regional breakdown shows where each case was: "other infectious hepatitis" 1 (Aseer),
  neonatal tetanus 3 (The Holy Capital 2, Jeddah 1), diphtheria 2, hepatitis D 2.
- Combined with local knowledge, such a cell could confirm a person's diagnosis. This is a *possible* risk, not a violation.
- The single blank cell can be recomputed from the Total row (it equals 0). This shows that any future suppression would need the totals adjusted as well.

**Classification.**
- **Public** is appropriate for all 8 datasets. Nothing at health-region level argues for a higher level.
- For the three infectious-disease datasets, I recommend keeping Public, with a documented small-cell review before each release.

## 6. Regional rates (screening)

Counts were converted to rates per 100,000 (2022 population). Regions were screened with the IQR rule (robust with only 20 regions),
only for the 30 of 55 measures whose median regional count is at least 20.
- **Result:** 33 outliers in 19 measures, mostly emergency surgical specialties in Al-Bahah, Bishah, Najran and Qaseem.
- **Largest outliers:** measles in Najran (18.95 × the median region's rate) and emergency encounters in Qurayyat (229,592 per 100,000; 2.85 × the median).
- **How to read them:** these are questions for the data owner, not errors. Possible explanations include MoH's share of services,
  repeat visits, non-residents and the 2022 denominator.

## 7. Recommendations to the publisher

1. Generate declared columns automatically from the published file, and fill spatial coverage ("Kingdom of Saudi Arabia, by health region").
2. Retire or merge D part3 into D part1, and retitle C v2 to say "by surgical specialty".
3. Publish one tidy machine-readable resource per table: a single header row, no title or footer rows, plain numbers, and a separate or flagged Total row.
4. Adopt one reference list of health-region names, with codes, across all MoH datasets.
5. Keep measure names stable across years, or publish a change note when a definition changes.
6. Confirm the Jeddah fractional value and how blood bank investigations are counted.
7. Write and apply a small-cell rule for disease counts, adjusting totals so that suppressed cells cannot be recomputed.
8. Publish closer to the end of the period, or tag one-off yearly datasets so users don't expect updates.

## 8. Limitations

- Only 8 datasets from one publisher.
- The rules and weights are my own documented choices; the sensitivity check shows timeliness drives the top rank.
- Timeliness changes with the as-of date.
- Region validity uses dataset A's spellings as the reference, including its `Northern`.
- Rates use the 2022 population for 2023/2024 data.
- Outliers and small cells are screening results.
- The governance review is outside-in and is not legal advice. Classification decisions belong to the data owner.
