-- 00_views.sql
-- Cleaning rules written in SQL, on top of the raw parsed text loaded by scripts/load_sqlite.py.
-- Same rules as scripts/load_data.py:
--   * names: trim, collapse repeated spaces           ('No. of  Investigations' -> 'No. of Investigations')
--   * keys for matching: the normalised name in lower case
--   * values: remove thousands separators, then convert to a number ('8,591,748' -> 8591748)
--   * the 'Total' row is flagged, not deleted

DROP VIEW IF EXISTS v_cells;
CREATE VIEW v_cells AS
SELECT
    dataset,
    format,
    row_no,
    TRIM(region_raw)                                             AS region,
    LOWER(TRIM(region_raw)) = 'total'                            AS is_total,
    TRIM(REPLACE(REPLACE(REPLACE(column_raw, '  ', ' '), '  ', ' '), '  ', ' ')) AS column_name,
    value_text,
    CASE WHEN value_text IS NULL THEN NULL
         ELSE CAST(REPLACE(value_text, ',', '') AS REAL) END     AS value
FROM cells;

DROP VIEW IF EXISTS v_headers;
CREATE VIEW v_headers AS
SELECT
    dataset,
    format,
    position,
    raw_name,
    LOWER(TRIM(REPLACE(REPLACE(REPLACE(raw_name, '  ', ' '), '  ', ' '), '  ', ' '))) AS name_key
FROM headers;

DROP VIEW IF EXISTS v_declared;
CREATE VIEW v_declared AS
SELECT
    dataset,
    format,
    LOWER(TRIM(REPLACE(REPLACE(REPLACE(column_name, '  ', ' '), '  ', ' '), '  ', ' '))) AS name_key
FROM declared_columns;

-- one row per region row (not per cell)
DROP VIEW IF EXISTS v_region_rows;
CREATE VIEW v_region_rows AS
SELECT DISTINCT dataset, format, row_no, region, is_total,
       LOWER(TRIM(REPLACE(REPLACE(region, '  ', ' '), '  ', ' '))) AS region_key
FROM v_cells;

-- reference list of health regions = dataset A (population), Total row excluded
DROP VIEW IF EXISTS v_reference_regions;
CREATE VIEW v_reference_regions AS
SELECT DISTINCT region_key
FROM v_region_rows
WHERE dataset = 'A_population_2022' AND format = 'xlsx' AND NOT is_total;
