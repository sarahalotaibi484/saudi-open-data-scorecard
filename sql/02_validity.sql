-- 02_validity.sql
-- V1 region in reference list : region rows whose normalised name is in dataset A's list / region rows x 100
-- V2 plausible counts         : filled value cells that are whole numbers >= 0 / filled value cells x 100
-- V3 stored as plain numbers  : value cells written without a thousands separator / all value cells x 100

SELECT
    r.dataset,
    'Validity'                                                    AS dimension,
    'V1 region in reference list'                                 AS rule,
    100.0 * SUM(ref.region_key IS NOT NULL) / COUNT(*)            AS score,
    SUM(ref.region_key IS NOT NULL) || '/' || COUNT(*) || ' match A; not matching: '
        || COALESCE(GROUP_CONCAT(CASE WHEN ref.region_key IS NULL THEN r.region END, ', '), 'none') AS detail
FROM v_region_rows AS r
LEFT JOIN v_reference_regions AS ref ON ref.region_key = r.region_key
WHERE r.format = 'xlsx' AND NOT r.is_total          -- region names are identical in CSV and XLSX
GROUP BY r.dataset

UNION ALL

SELECT
    dataset,
    'Validity',
    'V2 plausible counts',
    100.0 * SUM(value >= 0 AND value = ROUND(value)) / COUNT(*),
    SUM(NOT (value >= 0 AND value = ROUND(value))) || ' implausible of ' || COUNT(*) || ' filled cells'
FROM v_cells
WHERE value IS NOT NULL
GROUP BY dataset

UNION ALL

SELECT
    dataset,
    'Validity',
    'V3 stored as plain numbers',
    100.0 * (1 - SUM(value_text LIKE '%,%') * 1.0 / COUNT(*)),
    SUM(value_text LIKE '%,%') || ' of ' || COUNT(*) || ' value cells (CSV+XLSX) have thousands separators'
FROM v_cells
GROUP BY dataset;
