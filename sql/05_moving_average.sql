WITH per_day AS(
    SELECT
        DATE_FORMAT(tf.created_at , '%Y-%m-%d') AS day ,
        SUM(tf.amount) AS total_amount
    FROM transfers tf
    group by day
)

    SELECT
        pd.day,
        pd.total_amount,
        AVG(pd.total_amount)over
            (ORDER BY pd.day
            ROWS BETWEEN 6 preceding and current row
            ) AS average_7_day
    FROM per_day pd
    ORDER BY pd.day
