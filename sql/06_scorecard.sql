-- 06_scorecard.sql
-- Turns the rule results (table sql_rule_results, filled by scripts/run_sql_checks.py from files 01-05)
-- into one row per dataset: dimension = average of its rules (N/A rules ignored),
-- overall = average of the 5 dimensions (equal weights), rank 1 = best.

WITH dims AS (
    SELECT dataset,
           AVG(CASE WHEN dimension = 'Completeness' THEN score END) AS completeness,
           AVG(CASE WHEN dimension = 'Validity'     THEN score END) AS validity,
           AVG(CASE WHEN dimension = 'Uniqueness'   THEN score END) AS uniqueness,
           AVG(CASE WHEN dimension = 'Consistency'  THEN score END) AS consistency,
           AVG(CASE WHEN dimension = 'Timeliness'   THEN score END) AS timeliness
    FROM sql_rule_results          -- AVG ignores NULL, so N/A rules are left out
    GROUP BY dataset
),
overall AS (
    SELECT *, (completeness + validity + uniqueness + consistency + timeliness) / 5.0 AS overall
    FROM dims
)
SELECT dataset,
       ROUND(completeness, 1) AS completeness,
       ROUND(validity, 1)     AS validity,
       ROUND(uniqueness, 1)   AS uniqueness,
       ROUND(consistency, 1)  AS consistency,
       ROUND(timeliness, 1)   AS timeliness,
       ROUND(overall, 1)      AS overall,
       RANK() OVER (ORDER BY ROUND(overall, 1) DESC) AS rank
FROM overall
ORDER BY dataset;
