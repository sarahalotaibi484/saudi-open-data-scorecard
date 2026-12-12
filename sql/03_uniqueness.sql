-- 03_uniqueness.sql
-- U1 no duplicate rows      : unique data rows / data rows x 100                    (XLSX resource)
-- U2 no duplicate regions   : unique region names / region rows x 100               (XLSX resource)
-- U3 not a re-publication   : 0 if every cell equals a dataset created EARLIER, else 100

WITH row_signature AS (          -- one text "fingerprint" per row: region + all its values
    SELECT dataset, row_no,
           region || '|' || GROUP_CONCAT(COALESCE(value_text, '<empty>'), '|' ORDER BY column_name) AS sig
    FROM v_cells
    WHERE format = 'xlsx'
    GROUP BY dataset, row_no
),
cell_counts AS (
    SELECT dataset, COUNT(*) AS n_cells FROM v_cells WHERE format = 'xlsx' GROUP BY dataset
),
pair_matches AS (                -- for each dataset f and each EARLIER dataset g: how many cells are identical
    SELECT f.dataset AS f, g.dataset AS g, COUNT(*) AS n_same
    FROM v_cells AS f
    JOIN v_cells AS g
      ON  g.format = 'xlsx' AND f.format = 'xlsx'
      AND g.dataset <> f.dataset
      AND g.row_no = f.row_no AND g.region = f.region AND g.column_name = f.column_name
      AND (g.value = f.value OR (g.value IS NULL AND f.value IS NULL))
    JOIN dataset_meta AS mf ON mf.dataset = f.dataset
    JOIN dataset_meta AS mg ON mg.dataset = g.dataset
    WHERE mg.created < mf.created
    GROUP BY f.dataset, g.dataset
),
copies AS (                      -- a copy = all cells identical and same number of cells
    SELECT p.f, p.g
    FROM pair_matches AS p
    JOIN cell_counts AS cf ON cf.dataset = p.f
    JOIN cell_counts AS cg ON cg.dataset = p.g
    WHERE p.n_same = cf.n_cells AND p.n_same = cg.n_cells
)

SELECT dataset, 'Uniqueness' AS dimension, 'U1 no duplicate rows' AS rule,
       100.0 * (1 - (COUNT(*) - COUNT(DISTINCT sig)) * 1.0 / COUNT(*)) AS score,
       (COUNT(*) - COUNT(DISTINCT sig)) || ' duplicate rows' AS detail
FROM row_signature
GROUP BY dataset

UNION ALL

SELECT dataset, 'Uniqueness', 'U2 no duplicate regions',
       100.0 * (1 - (COUNT(*) - COUNT(DISTINCT region)) * 1.0 / COUNT(*)),
       (COUNT(*) - COUNT(DISTINCT region)) || ' duplicate region names'
FROM v_region_rows
WHERE format = 'xlsx'
GROUP BY dataset

UNION ALL

SELECT m.dataset, 'Uniqueness', 'U3 not a re-publication',
       CASE WHEN c.g IS NULL THEN 100.0 ELSE 0.0 END,
       CASE WHEN c.g IS NULL THEN 'no identical earlier dataset'
            ELSE 'identical to earlier ' || c.g || ' (created ' || DATE(m.created) || ')' END
FROM dataset_meta AS m
LEFT JOIN copies AS c ON c.f = m.dataset;
