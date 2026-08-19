WITH sorted_transactions AS (
SELECT
    ta.account_id,
    ta.amount,
    row_number() over (
        PARTITION BY ta.account_id,YEAR(ta.transaction_date), MONTH(ta.transaction_date)
        ORDER BY ta.amount DESC,transaction_id
        ) AS row_rank,
    DATE_FORMAT(ta.transaction_date, '%Y-%m') AS year_and_month,
    ta.transaction_id
FROM transactions ta
)
        SELECT st.row_rank , st.account_id, transaction_id, st.amount,st.year_and_month
        from sorted_transactions st
        WHERE st.row_rank <= 3
