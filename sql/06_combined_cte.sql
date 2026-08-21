WITH per_day AS (
    SELECT
        DATE_FORMAT(tf.created_at, '%Y-%m-%d') AS day,
        SUM(tf.amount) AS total_amount
    FROM transfers tf
    GROUP BY day
),
in_7_day AS (
    SELECT
        pd.day,
        pd.total_amount,
        AVG(pd.total_amount) OVER (
            ORDER BY pd.day
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ) AS average_7_day,
        STDDEV(pd.total_amount) OVER (
            ORDER BY pd.day
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ) AS stddev_prior_7_day
    FROM per_day pd
),
deviation AS (
    SELECT
        isd.day,
        isd.total_amount,
        isd.average_7_day,
        isd.stddev_prior_7_day,
        CASE WHEN isd.average_7_day = 0 OR isd.average_7_day IS NULL THEN NULL
             ELSE (isd.total_amount - isd.average_7_day) / isd.average_7_day
        END AS deviation_ratio
    FROM in_7_day isd
)
SELECT
    d.day,
    d.total_amount,
    d.average_7_day,
    d.stddev_prior_7_day,
    d.deviation_ratio,
    CASE
        WHEN d.stddev_prior_7_day IS NULL THEN 'Insufficient History'
        WHEN d.total_amount > d.average_7_day + 2 * d.stddev_prior_7_day THEN 'Suspicious'
        ELSE 'Normal'
    END AS status
FROM deviation d
ORDER BY d.day;