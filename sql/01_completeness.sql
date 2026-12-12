-- 01_completeness.sql
-- C1 value cells filled : filled value cells / all value cells (region rows + Total, CSV and XLSX) x 100
-- C2 metadata filled    : filled fields / 14 key portal metadata fields x 100

SELECT
    dataset,
    'Completeness'                                                AS dimension,
    'C1 value cells filled'                                       AS rule,
    100.0 * (1 - SUM(value_text IS NULL) * 1.0 / COUNT(*))        AS score,
    SUM(value_text IS NULL) || ' empty of ' || COUNT(*) || ' value cells' AS detail
FROM v_cells
GROUP BY dataset

UNION ALL

SELECT
    dataset,
    'Completeness',
    'C2 metadata filled',
    100.0 * SUM(is_filled) / COUNT(*),
    'empty: ' || COALESCE(GROUP_CONCAT(CASE WHEN is_filled = 0 THEN field END, ', '), 'none')
FROM (
    SELECT dataset, field,
           CASE WHEN value_text IS NULL OR value_text IN ('', '[]', 'None') THEN 0 ELSE 1 END AS is_filled
    FROM metadata_fields
)
GROUP BY dataset;
