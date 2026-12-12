# How the project fits together

Three zoom levels, each drawn as a Mermaid sequence diagram:
**Level 0** shows the ecosystem, **Level 1** the pipeline stages, and **Level 2** one unit of work in detail.
Steps that are not built yet are marked **PLANNED**.

---

## Level 0 — The ecosystem

```mermaid
sequenceDiagram
    autonumber
    participant MoH as Ministry of Health (publisher)
    participant Portal as Saudi Open Data Portal
    participant Me as Analyst (me)
    participant Pipe as My pipeline (Python and SQLite)
    participant Out as Scorecard outputs
    participant Steward as Open data steward (decision maker)

    MoH->>Portal: Publishes each dataset as CSV and XLSX with metadata
    Me->>Portal: Downloads 16 files by hand (8 datasets)
    Note over Me,Portal: Scripted file downloads are blocked by the portal firewall
    Me->>Pipe: Puts raw files in data/raw and runs scripts and notebooks
    Pipe->>Portal: Requests metadata from the public API
    Portal-->>Pipe: Returns JSON with dates, frequency and declared columns
    Pipe->>Pipe: Profiles, scores 5 quality dimensions, repeats the checks in SQL, runs governance checks
    Pipe-->>Out: Writes scorecard, findings log, governance flags, report and Power BI tables
    Note over Out: Power BI report (.pbix, 5 pages) is built from the tables.
    Steward->>Out: Reviews scores, findings and possible disclosure risks
    Out-->>Steward: Shows which datasets to fix first and why
    opt PLANNED and outside this project
        Steward->>MoH: Sends fix requests for metadata, duplicates and small cells
        MoH->>Portal: Republishes corrected datasets
    end
```

### What to notice
1. **Two separate paths come out of the portal.** I downloaded the files by hand. The pipeline fetches the metadata from the API.
   Because the two arrive separately, I can test whether the portal's *description* matches the *file*, and the biggest
   findings came from exactly that gap.
2. **The pipeline only reads.** It never changes anything at the source. What it produces is evidence and recommendations.
   Fixing the data is the publisher's job, so the feedback loop is drawn as `opt` and marked PLANNED and outside this project.
3. **The decision maker reads the outputs, not the code.** An open data steward (or a data governance office) decides what to
   fix first. So the scorecard, findings log and report have to make sense without opening a notebook.

### How it connects
- **Up:** this is the top level. *Why* the project exists is explained in the README's "The problem" section.
- **Down:** Level 1 opens up the **My pipeline** box into its stages: profiling → quality scores → SQL checks → governance → Power BI export.
- **Sideways (files in the repo):**
  - Raw files: `data/raw/` (16 files, never modified). Inventory: `scripts/inventory.py` → `data/metadata/file_inventory.csv`.
  - Metadata API: `scripts/fetch_metadata.py` → `data/metadata/dataset_metadata.csv`, `declared_columns.csv`, `raw_json/`.
  - Scorecard outputs: `data/processed/scorecard.csv`, `findings_log.md`, `report/report.md`, and `powerbi/` (tables + `POWERBI_GUIDE.md`).

---

## Level 1 — The pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Me as Analyst (me)
    participant Py as Python (pandas, openpyxl, requests)
    participant API as Portal metadata API
    participant Disk as Project files (data folder)
    participant DB as SQLite
    participant PBI as Power BI Desktop

    rect rgba(128, 128, 128, 0.08)
    Note over Me,PBI: Download (manual) and inventory
    Me->>Disk: Save the 16 downloaded files in data/raw (never edited)
    Me->>Py: Run scripts/inventory.py
    Py->>Disk: Read every file in data/raw
    Py-->>Disk: Write data/metadata/file_inventory.csv
    end

    rect rgba(128, 128, 128, 0.08)
    Note over Me,PBI: Portal metadata
    Me->>Py: Run scripts/fetch_metadata.py
    Py->>API: Request metadata for the 8 dataset IDs
    API-->>Py: One JSON reply per dataset
    Py-->>Disk: Write dataset_metadata.csv, declared_columns.csv and raw_json
    end

    rect rgba(128, 128, 128, 0.08)
    Note over Me,PBI: Profiling
    Me->>Py: Run notebooks/01_profiling.ipynb
    loop For each of the 16 raw files
        Py->>Disk: Read the file with scripts/load_data.py
        Py->>Py: Find the header, drop title and footer rows, flag the Total row, turn text numbers into numbers
    end
    Py-->>Disk: Write data/processed/clean (16 tables) and profiling_summary.csv
    Py-->>Me: Show issues, which I log in findings_log.md
    end

    rect rgba(128, 128, 128, 0.08)
    Note over Me,PBI: Quality scoring in Python
    Me->>Py: Run notebooks/02_quality_scores.ipynb
    Py->>Disk: Read clean tables and metadata
    Py->>Py: Apply 15 rules in 5 dimensions, then average with equal weights
    Py-->>Disk: Write scorecard.csv, scorecard_detail.csv and region_validity.csv
    end

    rect rgba(128, 128, 128, 0.08)
    Note over Me,PBI: Same checks in SQL
    Me->>Py: Run scripts/run_sql_checks.py
    Py->>DB: Load parsed but uncleaned text with scripts/load_sqlite.py
    Py->>DB: Run sql/00_views.sql so the cleaning also happens in SQL
    Py->>DB: Run sql/01 to sql/05 (one file per dimension) and sql/06_scorecard.sql
    DB-->>Py: Rule scores, dimension scores and ranks
    Py->>Disk: Compare with the Python results in scorecard_detail.csv
    Py-->>Disk: Write sql_vs_python_rules.csv and sql_vs_python_scorecard.csv
    end

    rect rgba(128, 128, 128, 0.08)
    Note over Me,PBI: Classification and PDPL flags
    Me->>Py: Run notebooks/03_governance_pdpl.ipynb
    Py->>Disk: Read raw files, clean tables, population and data/reference/region_aliases.csv
    Py->>Py: Scan for identifiers, flag counts of 1 to 4, assess classification per dataset
    Py-->>Disk: Write identifier_scan.csv, small_cells.csv and classification_assessment.csv
    end

    opt Optional extra - regional outlier screen
        Me->>Py: Run notebooks/04_anomalies.ipynb
        Py-->>Disk: Write anomaly_outliers.csv and two related files
    end

    rect rgba(128, 128, 128, 0.08)
    Note over Me,PBI: Power BI scorecard
    Me->>Py: Run scripts/export_powerbi.py
    Py-->>Disk: Write 11 tidy CSV tables to the powerbi folder
    Me->>PBI: Load the CSVs and build 5 pages with powerbi/POWERBI_GUIDE.md
    PBI-->>Me: Scorecard report saved as powerbi/saudi_open_data_scorecard.pbix
    end

    Me->>Disk: Write README.md and report/report.md from the outputs
```

### What to notice
1. **Each stage reads files that the stage before it wrote.** Nothing is kept in memory between stages, so any stage can be re-run on its own.
   All notebooks read the raw files through one helper (`scripts/load_data.py`), so every stage cleans the data with the same rules.
2. **The SQL stage is a second implementation, not a copy.** SQLite receives the text *before* cleaning, and the cleaning is written
   again in `sql/00_views.sql`. If Python and SQL agree, that is real evidence the rules are right. The one shared step is finding the
   header and removing title and footer rows.
3. **Power BI only gets finished tables.** All calculations happen in Python and SQL. Power BI just averages and ranks with a few DAX
   measures, so the numbers in the dashboard match the report. The built `.pbix` was checked against the guide's expected values
   (80.5 average, 46 of 113 rules not fully passed, 75 small cells).

### How it connects
- **Up:** this is the inside of the **My pipeline** box in Level 0. Its last steps produce the **Scorecard outputs** box.
- **Down:** Level 2(a) zooms into *Quality scoring in Python* and its SQL twin (one rule, step by step). Level 2(b) zooms into
  *Classification and PDPL flags* (how one dataset gets its verdict).
- **Sideways:**
  - The README's "How to run" section lists the same commands in the same order.
  - `requirements.txt` lists the Python packages.
  - `findings_log.md` gets new rows at every stage.
  - `data/processed/scorecard.db` is rebuilt on every SQL run and is not stored in git.

---

## Level 2(a) — One quality rule, step by step (completeness)

```mermaid
sequenceDiagram
    autonumber
    participant NB as notebooks/02_quality_scores.ipynb
    participant LD as scripts/load_data.py
    participant Res as scorecard_detail.csv
    participant Chk as scripts/run_sql_checks.py
    participant SQL as sql/01_completeness.sql

    Note over NB,SQL: Rule C1 value cells filled, for ONE dataset (its CSV and its XLSX)
    NB->>LD: parse_table for the CSV and for the XLSX
    alt No cell says Health Region
        LD-->>NB: Error, the notebook stops and no score is written
    else Header found
        LD-->>NB: Clean table with region rows, the Total row and numeric value columns
    end
    NB->>NB: Collect every value cell from both files, n cells in total
    NB->>NB: Count the empty ones as e, then score = 100 x (1 - e / n)
    alt No empty cells
        NB->>Res: Score 100, detail says 0 empty of n value cells
    else Some cells empty
        NB->>Res: Score below 100, detail says e empty of n value cells
        Note over NB,Res: I also log the exact file, region and column in findings_log.md
    else Every cell empty
        NB->>Res: Score 0, nothing to analyse (not observed in this data)
    end
    NB->>NB: Average C1 with C2 (metadata filled) to get the Completeness score
    Chk->>SQL: Run the same rule on the uncleaned text in v_cells
    SQL-->>Chk: Empty count and total count per dataset, and the score
    Chk->>Res: Read the Python score for the same dataset and rule
    alt Difference is 0.05 or less
        Chk-->>Chk: Mark as match
    else Bigger difference
        Chk-->>Chk: Mark as mismatch, then find out which side is wrong
    end
```

### What to notice
1. **The rule scores a whole dataset, not one column.** C1 counts every value cell in *both* files, and the two files are one
   dataset. A per-column score would use the same formula on one column's cells. I chose the dataset because the scorecard compares datasets.
2. **Each outcome writes a reason, not just a number.** The `detail` text ("e empty of n value cells") goes into
   `scorecard_detail.csv` and Power BI, so a low score can be explained without opening the code. In this data the "some cells empty"
   branch happened once: D part2, where Diphtheria/Aseer is blank in both files.
3. **A rule is trusted only when two implementations agree.** The SQL twin counts `NULL`s in text that SQL cleaned itself, and the
   comparison script allows 0.05 for rounding. If they disagree, neither result is trusted until I find out why.

### How it connects
- **Up:** this is one of the 15 rules inside *Quality scoring in Python* and *Same checks in SQL* (Level 1). C1 and C2 together make the Completeness column of the scorecard.
- **Down:** this is the most detailed level. The exact formula and reason for every rule are in the rules table at the top of notebook 02.
- **Sideways:**
  - The other 14 rules follow the same pattern, in `sql/02_validity.sql` to `sql/05_timeliness.sql`.
  - Results go to `sql_vs_python_rules.csv` and to `powerbi/fact_rule_detail.csv`.
  - Each missing cell is logged in `findings_log.md`.

---

## Level 2(b) — How one dataset gets its classification and personal-data flags

```mermaid
sequenceDiagram
    autonumber
    participant NB as notebooks/03_governance_pdpl.ipynb
    participant Raw as data/raw (both files)
    participant Ref as Population and region_aliases.csv
    participant Out as classification_assessment.csv
    participant Owner as Data owner (MoH)

    Note over NB,Owner: ONE dataset. The NDMO level follows the impact if the data were disclosed without authorisation
    NB->>Raw: Read every cell and header as text
    NB->>NB: Scan for ID or iqama numbers, mobile numbers, emails, dates and IBANs
    alt Direct identifiers found (not observed, 0 matches in all 8 datasets)
        NB-->>Owner: Not coded, manual step - stop and escalate, the file should not stay Public as it is
    else No identifiers found
        NB->>Ref: Match regions to the 2022 population through the alias table
        NB->>NB: Flag region cells with a count from 1 to 4, and national totals from 1 to 4
        NB->>NB: Look up the topic sensitivity I set by hand (low or medium)
        alt No small cells
            NB->>Out: Public - appropriate
        else Small cells, low-sensitivity topic
            NB->>Out: Public - appropriate, a count of visits reveals nothing about a person
        else Small cells, medium-sensitivity topic
            NB->>Out: Public - appropriate, with a possible small-cell risk to review
            Out-->>Owner: Recommend a documented small-cell review before each release
        else Finer breakdown such as city, age, sex or month (not coded, not in this data)
            NB-->>Owner: Restricted could be justified, the decision belongs to the data owner
        end
    end
    Note over NB,Owner: Secret and Top Secret are for national-level harm, which regional health counts cannot cause
    Note over NB,Owner: The 1 to 4 threshold is a disclosure-control practice, not a PDPL rule
```

### What to notice
1. **The check goes from strongest risk to weakest.** First, direct identifiers: if there were any, nothing else would matter.
   Then small counts, then how sensitive the topic is. Only one test, the topic rating, is a judgement call I made by hand, and it is written down
   next to every dataset in the `TOPIC` table in notebook 03.
2. **Only three branches actually happened.** In this data:
   - "no small cells" covered A, B 2023, B 2024 and C v1.
   - "small cells, low sensitivity" covered C v2.
   - "small cells, medium sensitivity" covered D part1, part2 and part3.

   The identifier and Restricted branches are drawn so the logic is complete, but they are **not coded and were not triggered**.
   The notebook would not catch a finer breakdown automatically.
3. **The output is a recommendation with a reason, never a verdict of "violation".** Classification decisions belong to the data owner.
   The 1–4 threshold comes from statistical disclosure-control practice and is **not a PDPL rule**.

### How it connects
- **Up:** this is the *Classification and PDPL flags* stage in Level 1. Its result is the "possible disclosure risks" that the decision maker reviews in Level 0.
- **Down:** this is the most detailed level. The cell-by-cell flags are in `data/processed/small_cells.csv`.
- **Sideways:**
  - The scan results are in `identifier_scan.csv`.
  - Region names are matched using `data/reference/region_aliases.csv`, the same alias table used for rates in notebook 04.
  - Power BI shows the results through `fact_classification.csv` and `fact_small_cells.csv`.
  - The PDPL section of `report/report.md` summarises the result.

---

## Every piece of the project

| Piece | Levels it appears in | What it is | Feeds into |
|---|---|---|---|
| 8 MoH datasets, 16 raw files (`data/raw/`) | 0, 1, 2a, 2b | CSV and XLSX copies downloaded by hand from open.data.gov.sa, never edited | Inventory, profiling, scoring, governance |
| Portal metadata (`data/metadata/`) | 0, 1 | API replies (`raw_json/`), `dataset_metadata.csv`, `declared_columns.csv` | Completeness (C2), consistency (K4), timeliness rules |
| `scripts/inventory.py` | 1 | Lists every raw file with size, encoding and hash | `file_inventory.csv` |
| `scripts/fetch_metadata.py` | 0, 1 | Calls the public metadata API for the 8 dataset IDs | Portal metadata files |
| `scripts/load_data.py` | 1, 2a | Shared helpers that read the report-style files and clean them the same way everywhere | All four notebooks, `load_sqlite.py` |
| `notebooks/01_profiling.ipynb` | 1 | Structure, nulls, duplicates, region names, totals, CSV vs XLSX | `data/processed/clean/`, `profiling_summary.csv`, findings log |
| `notebooks/02_quality_scores.ipynb` | 1, 2a | 15 rules in 5 dimensions, equal weights, sensitivity check | `scorecard.csv`, `scorecard_detail.csv`, `region_validity.csv` |
| `scripts/load_sqlite.py` + `sql/00_views.sql` | 1, 2a | Loads uncleaned text into SQLite; the views clean it in SQL | `scorecard.db` (rebuilt each run, not in git) |
| `sql/01`–`05` (one per dimension) and `sql/06_scorecard.sql` | 1, 2a | The same 15 rules, dimension averages and ranks written in SQL | `run_sql_checks.py` |
| `scripts/run_sql_checks.py` | 1, 2a | Runs the SQL and compares it with Python, rule by rule | `sql_vs_python_rules.csv`, `sql_vs_python_scorecard.csv` |
| `data/reference/region_aliases.csv` | 1, 2b | 6 documented spelling variants of region names, used only for joins | Governance notebook, anomaly notebook, Power BI region table |
| `notebooks/03_governance_pdpl.ipynb` | 1, 2b | Identifier scan, small-cell (1–4) screen, NDMO classification check per dataset | `identifier_scan.csv`, `small_cells.csv`, `classification_assessment.csv` |
| `notebooks/04_anomalies.ipynb` (optional) | 1 | Rates per 100,000, IQR outlier screen, blood bank year-on-year change | `anomaly_*.csv`, report section 6 |
| `data/reference/business_glossary.xlsx` (+ CSV, `docs/BUSINESS_GLOSSARY.md` index) | none | Register of 14 business terms and 5 indicators: Arabic/English name and description, misconception, business logic, source, impact and classification level, personal-data flags, domain, owner. Draft for the publisher to confirm | README; questions to the publisher |
| `scripts/export_powerbi.py` | 1 | Turns the outputs into 11 star-schema tables | `powerbi/*.csv` |
| `powerbi/POWERBI_GUIDE.md` | 0, 1 | Click-by-click build steps, relationships, DAX measures, expected values | The `.pbix` file |
| `powerbi/saudi_open_data_scorecard.pbix` | 0, 1 | 5-page report built from the 11 tables: scorecard, rule detail, findings, disclosure risk, region rates | The decision maker in Level 0 |
| `findings_log.md` | 0, 1, 2a | Every observation with date, dataset and evidence | README key findings, report, Power BI findings table |
| `README.md` and `report/report.md` | 0, 1 | Project summary and a 3-page findings report with recommendations | Readers and interviewers |

---

## Self-check questions

**1. In two sentences, what does this project do?**
It scores 8 Ministry of Health open datasets on five data-quality dimensions and checks whether they are safe to publish (NDMO classification and PDPL disclosure risk). Every score is computed twice, in Python and in SQL, and the results go to a report and Power BI tables.

**2. Why compute the scores twice, in Python and in SQL?**
To test my own rules. SQL gets the text before cleaning and does its own cleaning, so agreement means the logic is right, not just repeated. All 120 rule results matched (largest difference 0.044, from rounding) and all 8 ranks were the same.

**3. What was your most important finding?**
The data inside the files is sound, but the portal's description of it is not. CSV and XLSX values match and every total adds up. But one dataset's metadata describes a different table (C v2 is "by sex and nationality" in the title but by surgical specialty in the file), only 14.3% of its columns are declared, and D part3 is an exact copy of D part1, published 58 days later.

**4. Your top-ranked dataset is B 2024. Is it the best?**
Not really. It ranks 1st because it is the most recent. Without timeliness it drops to 7th, because its region spellings and renamed columns hurt validity and consistency. That's why I ran a sensitivity check and say it whenever I show the ranking.

**5. Did you find personal data? Is this a PDPL problem?**
No direct identifiers (0 matches). But 75 of 1,160 region cells (6.5%) hold counts of 1–4, 32 of them single cases, almost all in the infectious-disease tables. Linked with local knowledge, a single case could confirm someone's diagnosis. I call this a *possible* risk, not a violation. The 1–4 threshold is disclosure-control practice, not a PDPL rule.

**6. What classification would you give these datasets?**
Public for all 8, because the data are counts by health region with no identifiers. For the three infectious-disease datasets I'd keep Public but recommend a documented small-cell review before each release. Restricted would only make sense for a finer breakdown, such as by city, age or month.

**7. Why did you download the files by hand?**
The portal's firewall blocks scripted file downloads, so I didn't try to get around it. The script only calls the public metadata API, with a User-Agent that says what it is. I kept the raw files unchanged and hashed them, so anyone can check that my copies match.

**8. What would you do next?**
Ask the publisher to confirm the glossary definitions, and send the findings as concrete fixes: retire the duplicate, retitle C v2, standardise region names, and fill the declared columns from the files themselves.
