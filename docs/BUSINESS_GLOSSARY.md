# Business glossary

A short glossary of the terms used in the 8 Ministry of Health datasets and in this project.

**Where the definitions come from.** The portal metadata gives one description per dataset. That description repeats the title,
e.g. *"Activities at MoH Blood Banks by Health Region, 2023G"*. The metadata defines **no individual columns**. So the definitions
below are **working definitions**: I wrote them from the dataset titles, the column headers and what the values show. The Arabic
terms are taken from the portal's Arabic titles and descriptions where they exist. Terms marked *(project term)* are mine.

Treat this as a draft for the data owner to confirm. It is not an official MoH definition.
The same content is in machine-readable form in [`data/reference/business_glossary.csv`](../data/reference/business_glossary.csv).

| # | Term | Arabic | Unit | Datasets |
|---|---|---|---|---|
| 1 | [Health region](#1-health-region) | المنطقة الصحية | category (20 values) | all 8 |
| 2 | [Northern / Northern Borders](#2-northern--northern-borders) | منطقة الحدود الشمالية | category | all 8 |
| 3 | [Population](#3-population) | عدد السكان | people | A |
| 4 | [Nationality (Saudi / Non-Saudi)](#4-nationality-saudi--non-saudi) | الجنسية (سعودي / غير سعودي) | category | A, C v1 |
| 5 | [Emergency encounter](#5-emergency-encounter) | زيارات مراجعي الطوارئ | visits | C v1, C v2 |
| 6 | [Surgical specialty](#6-surgical-specialty) | التخصص الجراحي | category | C v2 |
| 7 | [Collected blood units](#7-collected-blood-units) | وحدات الدم المجمعة | blood units | B 2023 |
| 8 | [Blood donors](#8-blood-donors) | المتبرعون بالدم | people (donors) | B 2024 |
| 9 | [Transfused blood units](#9-transfused-blood-units) | وحدات الدم المنقولة | blood units | B 2023, B 2024 |
| 10 | [Blood bank investigations](#10-blood-bank-investigations) | الفحوصات | tests | B 2023, B 2024 |
| 11 | [Notifiable infectious disease](#11-notifiable-infectious-disease) | الأمراض المعدية الواجب الإبلاغ عنها | category (31 diseases) | D part1–3 |
| 12 | [Reported case](#12-reported-case) | الحالات المبلغ عنها | cases | D part1–3 |
| 13 | [Total row / Total column](#13-total-row--total-column) | الإجمالي | same as the measure | all 8 |
| 14 | [Small cell](#14-small-cell-project-term) *(project term)* | خلية صغيرة | count 1–4 | D part1, D part2, C v2 |
| 15 | [Rate per 100,000](#15-rate-per-100000-project-term) *(project term)* | المعدل لكل 100 ألف نسمة | per 100,000 residents | B, C, D |
| 16 | [Publication lag](#16-publication-lag-project-term) *(project term)* | مدة التأخر في النشر | days | all 8 |

---

### 1. Health region
- **Definition:** The unit MoH uses to organise health services. Every dataset has one row per health region plus a `Total` row.
- **Values:** 20 regions, e.g. Riyadh, The Holy Capital, Jeddah, Al-Ahsa, Hafr Al-Baten, Qurayyat, Qunfudah, Bishah.
- **Watch out:** Health regions are **not** Saudi Arabia's 13 administrative regions. Some cities (Jeddah, Ta`if) and governorates
  (Al-Ahsa, Qurayyat) are health regions of their own. That is why the Power BI report uses a bar chart and not a map.
- **Column:** `Health Region` (D part3 CSV declares it as `Health region`, with a lower-case r).

### 2. Northern / Northern Borders
- **Definition:** One health region with two names. Dataset A (population) writes `Northern`. The other 7 datasets write `Northern Borders`.
- **Watch out:** Joining on the name without a fix drops this region from every per-capita rate. B 2024 also spells 5 other regions
  differently (e.g. `Madinah` vs `Medinah`, `Asir` vs `Aseer`). All 6 variants are documented in
  [`data/reference/region_aliases.csv`](../data/reference/region_aliases.csv). They are mapped only for joins; the published names are kept as published.

### 3. Population
- **Definition:** Number of residents of each health region in 2022, split into Saudi and Non-Saudi (portal: *"the population of health regions by nationality"*).
- **Unit:** people. **Dataset:** A, the only population table in the project.
- **Use:** The denominator for every rate. The 2022 figures are also used for 2023 and 2024 data, so those rates are approximate.

### 4. Nationality (Saudi / Non-Saudi)
- **Definition:** Whether the person counted is a Saudi citizen or not.
- **Columns:** A: `Saudi`, `Non Saudi`. C v1: `Saudi Male`, `Saudi Female`, `Non-Saudi Male`, `Non-Saudi Female`.
- **Watch out:** The spelling differs between datasets (`Non Saudi` vs `Non-Saudi`). The A XLSX header has a leading space (`' Non Saudi'`).

### 5. Emergency encounter
- **Definition:** One visit to the emergency department of an MoH hospital (portal Arabic: *زيارات مراجعي الطوارئ المرضية*).
- **Unit:** visits, **not people**. One person who visits three times is counted three times.
- **Evidence:** C v1 counts 14,338,219 encounters in 2023, which is 44,562.9 per 100,000 residents. In Qurayyat the rate is 229,591.9,
  about 2.3 visits per resident. That only makes sense if the unit is visits.

### 6. Surgical specialty
- **Definition:** The breakdown used in C v2: 11 specialties (e.g. General Surgery, Orthopedics, Neurosurgery, OBS/GYN), plus `Others` and `Total`.
- **Watch out:** C v2's title, description and declared columns all describe a **sex × nationality** table, but both files are by
  surgical specialty. Its total (641,870) is far below C v1's, so it is a different table, not a second copy. The metadata needs fixing.

### 7. Collected blood units
- **Definition:** Units of blood collected by MoH blood banks in the year.
- **Column:** `No. of collected blood units`, in B 2023 only.
- **Watch out:** In 2024 this column is replaced by `No. of Blood Donors` (see 8).

### 8. Blood donors
- **Definition:** Number of donors who gave blood at MoH blood banks in the year.
- **Column:** `No. of Blood Donors`, in B 2024 only.
- **Watch out:** One donor can give more than one unit. So "collected units" (2023) and "donors" (2024) may not measure the same thing.
  **Don't compare them year-on-year** until the publisher confirms the definitions.

### 9. Transfused blood units
- **Definition:** Units of blood given to patients by MoH blood banks in the year.
- **Column:** `No. of transfused blood units`, in B 2023 and B 2024.
- **Watch out:** A count of units should be a whole number. B 2023 Jeddah shows 22,826.55 in both the CSV and the XLSX, and the
  Total row (330,771.55) includes it. This is probably an entry error at source. The B 2023 CSV metadata also declares this column twice.

### 10. Blood bank investigations
- **Definition:** Laboratory tests done by blood banks. The files don't say which tests; the likely ones are donor screening and blood typing (my assumption, not confirmed).
- **Columns:** `Total investigations` (B 2023) → `No. of  Investigations` (B 2024, with a double space).
- **Watch out:** The column was renamed between years. The project assumes it is the same measure. In 2023 investigations are exactly
  10 × collected units in 4 regions, and Jazan shows 369,550 in both years. So some values may be estimated, not counted.

### 11. Notifiable infectious disease
- **Definition:** An infectious disease that must be reported to the health authority when a case is found (portal Arabic:
  *الأمراض المعدية الواجب الإبلاغ عنها*).
- **Values:** 31 diseases: 17 in D part1 (e.g. Hepatitis A–E, Dengue fever, Rabies) and 14 in D part2 (e.g. Measles, Brucellosis, Chickenpox).
- **Watch out:** D part3 is an exact copy of D part1 (every value matches), so 2023 has 2 distinct tables, not 3.

### 12. Reported case
- **Definition:** One case of a notifiable disease reported in the year, counted in the health region where it was reported.
- **Unit:** cases, which is not necessarily the same as people.
- **Watch out:** Hepatitis C appears twice, once by test type: `Hepatitis C ( HCV-AB)` (antibody test) and `Hepatitis C ( HCV-PCR)`.
  These may overlap, so don't add them together without checking. D part2 has the collection's only empty cell (Diphtheria, Aseer).

### 13. Total row / Total column
- **Definition:** The `Total` row is the national figure, i.e. the sum of the 20 regions. A `Total` column (A, C v1, C v2) is the sum of the other columns in the row.
- **Quality:** Every Total reconciles with its parts in all 16 files. But in 5 XLSX files the totals are Excel formulas, not typed values.
- **Watch out:** A national total of 1–4 can point to single cases in a region. See 14.

### 14. Small cell *(project term)*
- **Definition:** A region-level count between 1 and 4. This is a **common statistical disclosure-control screen, not a PDPL legal rule**.
- **In the data:** 75 of 1,160 region cells (6.5%), 32 of them single cases. They are mostly in D part2 and D part1, plus 1 in C v2.
- **Meaning:** A possible re-identification risk when combined with local knowledge. It is not a violation.

### 15. Rate per 100,000 *(project term)*
- **Formula:** value ÷ 2022 population of the region × 100,000.
- **Use:** Compares regions of very different sizes. It is only meaningful for **one dataset and one measure** at a time.
- **Watch out:** All rates use the 2022 population (see 3). For emergency data the rate counts visits, not people (see 5).

### 16. Publication lag *(project term)*
- **Formula:** the portal `created` date minus the end of the period the data covers.
- **In the data:** 260 days (D part1) to 621 days (A). It drives the Timeliness score.

---

**Status:** draft, 16 terms, built from public data only. Next step: ask the publisher to confirm the definitions for terms 5–12. These are the ones the metadata leaves open.
