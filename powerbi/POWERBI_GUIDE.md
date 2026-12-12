# Power BI guide: Saudi Open Data Quality Scorecard

This guide builds a 5-page report in **Power BI Desktop (Windows)** from the CSV files in this folder.
The finished report is already saved as `saudi_open_data_scorecard.pbix` in this folder. Use this guide to understand it or rebuild it.
Every file is produced by `scripts/export_powerbi.py`. Re-run that script after re-running the notebooks, then click **Refresh** in Power BI.

---

## 1. The tables

| File | One row per | Key column(s) | Used for |
|---|---|---|---|
| `dim_dataset.csv` | dataset (8) | `dataset` | labels, portal dates, publication lag |
| `dim_region.csv` | health region (20), spelled as in dataset A | `region` | population, region sort order |
| `dim_rule.csv` | quality rule (15) | `rule_id` | rule name, formula, why |
| `fact_dimension_score.csv` | dataset × dimension (40) | `dataset` | the scorecard matrix |
| `fact_rule_detail.csv` | dataset × rule (120) | `dataset`, `rule_id` | drill-down with evidence text |
| `fact_findings.csv` | finding in `findings_log.md` | `finding_id` | findings page |
| `bridge_finding_dataset.csv` | finding × dataset it mentions | `finding_id`, `dataset` | lets the dataset slicer filter findings |
| `fact_small_cells.csv` | flagged cell (count 1–4) | `dataset`, `region_in_A` | disclosure-risk page |
| `fact_classification.csv` | dataset (8) | `dataset` | NDMO classification assessment |
| `fact_region_validity.csv` | published region name (160) | `dataset`, `region` | region-name check |
| `fact_region_rates.csv` | dataset × measure × region (1,100) | `dataset`, `region` | rates per 100,000 |

Notes:
- `fact_region_rates.csv` leaves out dataset A (it is the denominator) and D part3 (an exact copy of D part1).
- Small-cell rows with `level = "national total"` have region `Total`. They don't join to `dim_region` on purpose.
- Scores were calculated **as of the date in the `as_of` column** (2026-12-10). Timeliness changes with the date.

---

## 2. Before you load anything (2 settings)

1. **File → Options and settings → Options → CURRENT FILE → Data Load** → untick **"Autodetect new relationships after data is loaded"**.
   Otherwise Power BI guesses wrong links, e.g. between the two `dimension` columns. You will create the relationships yourself in step 4.
2. **Same window → CURRENT FILE → Regional Settings** → set **Locale for import** to **English (United States)**.
   The CSVs use `.` as the decimal point. With an Arabic or European locale, `22826.55` could be read wrongly.

Click **OK**.

---

## 3. Load the 11 files

Repeat this for each CSV:

1. **Home → Get data → Text/CSV** → pick the file → **Open**.
2. In the preview window, check that **File origin** is `65001: Unicode (UTF-8)` and **Delimiter** is `Comma`.
3. Click **Transform Data** (not Load) the first time, so you can check the column types in Power Query.

In **Power Query** (one query per file), check the type icon at the top of each column. Change it by clicking the icon:

| Table | Column(s) | Type |
|---|---|---|
| all `fact_` tables | `score`, `rate_per_100k`, `value`, `count`, `population_*`, `small_pct` | Decimal number |
| `dim_dataset` | `created`, `updated`, `period_from`, `period_to`, `as_of` | Date |
| `dim_dataset` | `publication_lag_days`, `data_year`, `rank_python` | Whole number |
| `fact_rule_detail` | `applicable`, `passed_fully` | True/False |
| `fact_small_cells` | `counted_in_summary` | True/False |
| `fact_region_validity` | `in_reference` | True/False |
| `fact_findings` | `stage` | Whole number |
| `fact_dimension_score` | `dimension_order` | Whole number |

Then **Home → Close & Apply**.

> Tip: after the first file you can load the others faster with **Home → New Source → Text/CSV** from inside Power Query.

---

## 4. Relationships (Model view)

Click the **Model view** icon on the left (three linked boxes). Create each relationship by dragging the key from the first table
onto the same column in the second table. Then double-click the line and check the settings.

| From (one side) | To (many side) | Cardinality | Cross-filter direction |
|---|---|---|---|
| `dim_dataset[dataset]` | `fact_dimension_score[dataset]` | One to many | Single |
| `dim_dataset[dataset]` | `fact_rule_detail[dataset]` | One to many | Single |
| `dim_dataset[dataset]` | `fact_small_cells[dataset]` | One to many | Single |
| `dim_dataset[dataset]` | `fact_classification[dataset]` | One to one | Both (automatic for 1:1) |
| `dim_dataset[dataset]` | `fact_region_validity[dataset]` | One to many | Single |
| `dim_dataset[dataset]` | `fact_region_rates[dataset]` | One to many | Single |
| `dim_dataset[dataset]` | `bridge_finding_dataset[dataset]` | One to many | Single |
| `fact_findings[finding_id]` | `bridge_finding_dataset[finding_id]` | One to many | **Both** |
| `dim_rule[rule_id]` | `fact_rule_detail[rule_id]` | One to many | Single |
| `dim_region[region]` | `fact_region_rates[region]` | One to many | Single |
| `dim_region[region]` | `fact_region_validity[region]` | One to many | Single |
| `dim_region[region]` | `fact_small_cells[region_in_A]` | One to many | Single |

**Why "Both" on the findings bridge?** One finding can be about several datasets, e.g. "D part1 vs part3". The bridge table holds one row
per finding × dataset. A filter on `dim_dataset` reaches the bridge, and "Both" lets it continue to `fact_findings`. Interview phrase:
*"a many-to-many relationship resolved with a bridge table"*.

**Sort orders** (Data view → select the column → **Column tools → Sort by column**):
- `fact_dimension_score[dimension]` → sort by `dimension_order`. This puts Completeness → Timeliness in the order used in the notebooks.
- `dim_region[region]` → sort by `sort_order`. This is MoH's usual region order.

---

## 5. Measures (DAX)

Keep measures in their own table: **Home → Enter data** → name the table `_Measures` → **Load**.
Then select `_Measures` in the Data pane → **Home → New measure**, and paste each one below.
(You can delete the empty `Column1` afterwards. The table then moves to the top of the Data pane.)

```DAX
Score =
AVERAGE ( fact_dimension_score[score] )
```
*In a matrix cell (one dataset × one dimension) this is the dimension score. On a dataset row total it is the average of the 5 dimensions = the overall score (equal weights).*

```DAX
Overall Score =
CALCULATE ( [Score], REMOVEFILTERS ( fact_dimension_score[dimension] ) )
```

```DAX
Overall Rank =
RANKX (
    ALL ( dim_dataset[dataset_label] ),
    ROUND ( [Overall Score], 1 ),
    ,
    DESC,
    Skip
)
```
*`ROUND(…, 1)` copies the Python rule: rank on the score rounded to 1 decimal, and tied datasets share the same rank.*

```DAX
Overall Score without Timeliness =
CALCULATE (
    [Score],
    REMOVEFILTERS ( fact_dimension_score[dimension] ),
    fact_dimension_score[dimension] <> "Timeliness"
)
```

```DAX
Rank without Timeliness =
RANKX (
    ALL ( dim_dataset[dataset_label] ),
    ROUND ( [Overall Score without Timeliness], 1 ),
    ,
    DESC,
    Skip
)
```

```DAX
Rules Not Fully Passed =
CALCULATE (
    COUNTROWS ( fact_rule_detail ),
    fact_rule_detail[applicable] = TRUE (),
    fact_rule_detail[passed_fully] = FALSE ()
)
```

```DAX
Findings =
COUNTROWS ( fact_findings )
```

```DAX
Small Cells =
CALCULATE (
    COUNTROWS ( fact_small_cells ),
    fact_small_cells[level] = "region",
    fact_small_cells[counted_in_summary] = TRUE ()
)
```
*Region-level cells with counts 1–4. D part3 is left out because it duplicates D part1.*

```DAX
Single-Case Cells =
CALCULATE ( [Small Cells], fact_small_cells[count] = 1 )
```

```DAX
Value =
SUM ( fact_region_rates[value] )
```

```DAX
Population 2022 =
SUMX (
    VALUES ( fact_region_rates[region] ),
    CALCULATE ( MAX ( fact_region_rates[population_2022] ) )
)
```
*Population appears on every measure row. A plain SUM would add the same region's population several times. This version counts each region once.*

```DAX
Rate per 100k =
DIVIDE ( [Value], [Population 2022] ) * 100000
```
*Only meaningful when **one dataset and one measure** are selected. The slicers on page 5 enforce this.*

```DAX
Publication Lag (days) =
AVERAGE ( dim_dataset[publication_lag_days] )
```

```DAX
Days Since Update (today) =
DATEDIFF ( MAX ( dim_dataset[updated] ), TODAY (), DAY )
```
*This uses today's date when you open the report, so it will be larger than the value in the notebook (as of 2026-12-10).*

Format: select each measure → **Measure tools** → set decimals. Use 1 for scores, 0 for counts and days, 1 for the rate.

---

## 6. Report pages

### Page 1 — Scorecard
1. **Matrix** (Visualizations pane). Set **Rows** = `dim_dataset[dataset_label]`, **Columns** = `fact_dimension_score[dimension]`, **Values** = `[Score]`.
2. Colour the cells: in the Values well, click the arrow on `Score` → **Conditional formatting → Background color** → Format style **Gradient** → tick **Add a middle color**. Set Minimum = Number 0 (red), Center = Number 50 (yellow), Maximum = Number 100 (green) → **OK**.
3. Rename the total column: Format pane → **Column subtotals** → **Subtotal label** = `Overall`.
4. **Table** next to it: `dim_dataset[dataset_label]`, `[Overall Score]`, `[Overall Rank]`, `[Rank without Timeliness]`. Click the `Overall Rank` header to sort.
5. **Cards** (one per measure): `[Overall Score]` (average of all 8), `[Rules Not Fully Passed]`, `[Findings]`.
6. **Text box** (Insert → Text box): *"Scores as of 2026-12-10. Equal weights. B 2024 ranks 1st only because it is the most recent; without Timeliness it ranks 7th."*

### Page 2 — Rule detail
1. **Slicer**: `dim_dataset[dataset_label]` → Format pane → **Slicer settings → Selection → Single select** On.
2. **Table**: `dim_rule[rule_id]`, `dim_rule[dimension]`, `dim_rule[rule_name]`, `fact_rule_detail[score]` (set to *Don't summarize*: click the arrow → **Don't summarize**), `fact_rule_detail[detail]`, `dim_rule[formula]`.
3. Conditional formatting on `score`, the same gradient as page 1.
4. Format pane → **Specific column** → `detail` → turn on **Text wrap**.

### Page 3 — Findings log
1. **Slicers**: `dim_dataset[dataset_label]`, `fact_findings[stage]`, `fact_findings[lead_status]`.
2. **Table**: `fact_findings[finding_id]`, `date`, `stage`, `dataset_text`, `finding_plain`, `evidence`. Turn on **Text wrap** for `finding_plain` and `evidence`.
3. Optional **Stacked bar**: Y-axis `fact_findings[stage]`, X-axis `[Findings]`.

### Page 4 — Disclosure risk (PDPL)
1. **Filters pane → Filters on this page**: drag `fact_small_cells[level]` → tick `region`. Drag `fact_small_cells[counted_in_summary]` → tick `True`.
2. **Matrix**: Rows = `dim_region[region]`, Columns = `fact_small_cells[column]`, Values = `fact_small_cells[count]` (Sum). Background-colour the cells; 1 is the most sensitive.
3. **Cards**: `[Small Cells]` and `[Single-Case Cells]`.
4. **Table**: `fact_classification[dataset]`, `proposed_level`, `justification` (text wrap on).
5. **Text box**: *"Counts 1–4 are flagged using a common statistical disclosure-control screen. This is NOT a PDPL legal threshold. Flags show possible risks, not violations."*

### Page 5 — Region rates per 100,000
1. **Slicer**: `dim_dataset[dataset_label]` → Single select.
2. **Slicer**: `fact_region_rates[measure]` → Single select.
3. **Clustered bar chart**: Y-axis = `dim_region[region]`, X-axis = `[Rate per 100k]`. Sort: **… → Sort axis → Rate per 100k → Sort descending**.
4. **Cards**: `[Rate per 100k]` (national rate, all regions) and `[Value]`.
5. **Text box**: *"Denominator = 2022 population (dataset A), the only population table in this project. Rates for 2023/2024 data are approximate. Emergency figures count encounters (visits), not people."*

> **Why no map?** Health regions (e.g. Qurayyat, Hafr Al-Baten, Al-Ahsa) are not the same as Saudi Arabia's 13 administrative regions.
> Power BI's map would place several of them wrongly. A sorted bar chart is more honest here.

---

## 7. Check your numbers

After building, these values should appear (from the exported CSVs, as of 2026-12-10):

| Where | Selection | Expected |
|---|---|---|
| Page 1 card `[Overall Score]` | none | 80.5 |
| Page 1 Overall column | A Population 2022 / B Blood banks 2024 / D Infectious 2023 p3 | 75.5 / 85.6 / 72.5 |
| Page 1 `[Overall Rank]` | B Blood banks 2024 | 1 |
| Page 1 `[Rank without Timeliness]` | B Blood banks 2024 / B Blood banks 2023 | 7 / 1 |
| Page 1 `[Rules Not Fully Passed]` | none | 46 (of 113 applicable rule results) |
| Page 3 `[Findings]` | none | equals the number of rows in `fact_findings.csv` |
| Page 4 `[Small Cells]` / `[Single-Case Cells]` | none | 75 / 32 |
| Page 5 `[Rate per 100k]` | C Emergency 2023 v1, measure `Total` | 44,562.9 (top region Qurayyat 229,591.9) |
| Page 5 `[Rate per 100k]` | B Blood banks 2024, `No. of Blood Donors` | 1,463.6 (top region Jazan 2,858.4) |
| Page 5 `[Rate per 100k]` | D Infectious 2023 p1, `Hepatitis B` | 23.8 (top region Jazan 72.5) |

If a number is different, check first: (1) the column types in step 3, (2) the relationships in step 4, (3) the slicers are set to single select.

---

## 8. Saving and refreshing
- **File → Save as** → `powerbi/saudi_open_data_scorecard.pbix`.
- After re-running the notebooks and `scripts/export_powerbi.py`: **Home → Refresh**.
- If you move the project folder: **Home → Transform data → Data source settings → Change Source…** for each file. Power BI stores full file paths.
