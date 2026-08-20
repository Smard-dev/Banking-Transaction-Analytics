WITH monthly_totals AS (
    SELECT
        DATE_FORMAT(tf.created_at, '%Y-%m') AS date,
        SUM(tf.amount) AS total_volume
    FROM transfers tf
    GROUP BY DATE_FORMAT(tf.created_at, '%Y-%m')
)
SELECT
    date,
    total_volume,
    LAG(total_volume) OVER (ORDER BY date) AS previous_month,
    total_volume - LAG(total_volume) OVER (ORDER BY date) AS change_of_this_month
FROM monthly_totals
ORDER BY date;