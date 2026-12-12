-- 05_timeliness.sql
-- T1 publication lag        : lag = created date - end of time period (days)
--                             score = 100 x max(0, 1 - lag / 730)   (0 d = 100, 365 d = 50, >= 730 d = 0)
-- T2 staleness vs frequency : age = as-of date - last updated date (days); cycle = 365 days for YEARLY
--                             score = 100 if age <= cycle, else 100 x max(0, 1 - (age - cycle) / cycle)

WITH t AS (
    SELECT m.dataset,
           DATE(m.created) AS created_date,
           m.period_to,
           DATE(m.updated) AS updated_date,
           p.as_of,
           JULIANDAY(DATE(m.created)) - JULIANDAY(m.period_to) AS lag_days,
           JULIANDAY(p.as_of) - JULIANDAY(DATE(m.updated))     AS age_days,
           CASE m.update_frequency WHEN 'YEARLY' THEN 365 END   AS cycle_days
    FROM dataset_meta AS m
    CROSS JOIN params AS p
)

SELECT dataset, 'Timeliness' AS dimension, 'T1 publication lag' AS rule,
       100.0 * MAX(0, 1 - lag_days / (2.0 * cycle_days)) AS score,
       'created ' || created_date || ', period ended ' || period_to || ': ' || CAST(lag_days AS INTEGER) || ' days' AS detail
FROM t

UNION ALL

SELECT dataset, 'Timeliness', 'T2 staleness vs frequency',
       CASE WHEN age_days <= cycle_days THEN 100.0
            ELSE 100.0 * MAX(0, 1 - (age_days - cycle_days) / cycle_days) END,
       'last updated ' || updated_date || ', ' || CAST(age_days AS INTEGER) || ' days before ' || as_of
           || ' (cycle ' || cycle_days || ' d)'
FROM t;
