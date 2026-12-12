-- 04_consistency.sql
-- K1 CSV = XLSX values          : identical value cells / value cells x 100
-- K2 CSV = XLSX headers         : columns whose raw header text is identical / columns x 100
-- K3 totals reconcile           : passing total checks / total checks x 100
--                                 (Total row = sum of regions per column; Total column = sum of the other columns per row)
--                                 a difference below 0.000001 counts as equal (floating point)
-- K4 metadata matches file      : actual columns declared by the portal / actual columns x 100, mean of CSV and XLSX
-- K5 schema stable across years : value columns also named in the previous edition / value columns x 100
--                                 only B_bloodbanks_2024 has a previous edition (B_bloodbanks_2023); NULL = N/A

WITH
k1 AS (
    SELECT x.dataset,
           100.0 * SUM(c.value = x.value OR (c.value IS NULL AND x.value IS NULL)) / COUNT(*) AS score,
           SUM(NOT (c.value = x.value OR (c.value IS NULL AND x.value IS NULL)) OR c.dataset IS NULL)
               || ' differing of ' || COUNT(*) || ' value cells' AS detail
    FROM v_cells AS x
    LEFT JOIN v_cells AS c
      ON c.dataset = x.dataset AND c.format = 'csv' AND c.row_no = x.row_no AND c.column_name = x.column_name
    WHERE x.format = 'xlsx'
    GROUP BY x.dataset
),
k2 AS (
    SELECT x.dataset,
           100.0 * SUM(c.raw_name = x.raw_name) / COUNT(*) AS score,
           'different: ' || COALESCE(GROUP_CONCAT(CASE WHEN c.raw_name <> x.raw_name
                                     THEN '''' || c.raw_name || ''' vs ''' || x.raw_name || '''' END, '; '), 'none') AS detail
    FROM v_headers AS x
    JOIN v_headers AS c ON c.dataset = x.dataset AND c.format = 'csv' AND c.position = x.position
    WHERE x.format = 'xlsx'
    GROUP BY x.dataset
),
column_checks AS (               -- Total row vs sum of the region rows, per column
    SELECT dataset, format, column_name,
           ABS(SUM(CASE WHEN is_total THEN value END) - SUM(CASE WHEN NOT is_total THEN value END)) < 0.000001 AS ok
    FROM v_cells
    GROUP BY dataset, format, column_name
),
row_checks AS (                  -- Total column vs sum of the other columns, per row (only tables with a Total column)
    SELECT dataset, format, row_no,
           ABS(SUM(CASE WHEN column_name = 'Total' THEN value END)
               - SUM(CASE WHEN column_name <> 'Total' THEN value END)) < 0.000001 AS ok
    FROM v_cells
    WHERE dataset IN (SELECT DISTINCT dataset FROM v_cells WHERE column_name = 'Total')
    GROUP BY dataset, format, row_no
),
k3 AS (
    SELECT dataset, 100.0 * SUM(ok) / COUNT(*) AS score,
           SUM(ok) || '/' || COUNT(*) || ' total checks pass' AS detail
    FROM (SELECT dataset, ok FROM column_checks UNION ALL SELECT dataset, ok FROM row_checks)
    GROUP BY dataset
),
coverage AS (                    -- per resource: share of actual columns that the portal declares
    SELECT h.dataset, h.format,
           100.0 * SUM(h.name_key IN (SELECT d.name_key FROM v_declared AS d
                                      WHERE d.dataset = h.dataset AND d.format = h.format)) / COUNT(*) AS pct
    FROM (SELECT DISTINCT dataset, format, name_key FROM v_headers) AS h
    GROUP BY h.dataset, h.format
),
k4 AS (
    SELECT dataset, AVG(pct) AS score,
           'declared coverage CSV ' || PRINTF('%.1f', MAX(CASE WHEN format = 'csv' THEN pct END))
           || '%, XLSX ' || PRINTF('%.1f', MAX(CASE WHEN format = 'xlsx' THEN pct END)) || '%' AS detail
    FROM coverage
    GROUP BY dataset
),
previous_edition(dataset, previous) AS (VALUES ('B_bloodbanks_2024', 'B_bloodbanks_2023')),
value_columns AS (
    SELECT DISTINCT dataset, column_name FROM v_cells WHERE format = 'xlsx'
),
k5 AS (
    SELECT m.dataset,
           CASE WHEN p.previous IS NULL THEN NULL
                ELSE 100.0 * (SELECT COUNT(*) FROM value_columns AS n
                              WHERE n.dataset = m.dataset
                                AND n.column_name IN (SELECT column_name FROM value_columns WHERE dataset = p.previous))
                     / (SELECT COUNT(*) FROM value_columns WHERE dataset = m.dataset) END AS score,
           CASE WHEN p.previous IS NULL THEN 'N/A - no previous edition in this collection'
                ELSE 'compared with ' || p.previous END AS detail
    FROM dataset_meta AS m
    LEFT JOIN previous_edition AS p ON p.dataset = m.dataset
)

SELECT dataset, 'Consistency' AS dimension, 'K1 CSV = XLSX values' AS rule, score, detail FROM k1
UNION ALL SELECT dataset, 'Consistency', 'K2 CSV = XLSX headers', score, detail FROM k2
UNION ALL SELECT dataset, 'Consistency', 'K3 totals reconcile', score, detail FROM k3
UNION ALL SELECT dataset, 'Consistency', 'K4 metadata matches file', score, detail FROM k4
UNION ALL SELECT dataset, 'Consistency', 'K5 schema stable across years', score, detail FROM k5;
