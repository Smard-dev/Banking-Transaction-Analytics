WITH account_totals AS (
SELECT
    transactions.account_id,
    SUM(transactions.amount) AS total_transaction_volume
FROM transactions
GROUP BY account_id

)
SELECT
    RANK() over (ORDER BY account_totals.total_transaction_volume DESC ) AS account_rank ,
    account_totals.total_transaction_volume,
    account_totals.account_id
FROM account_totals

ORDER BY account_rank;


