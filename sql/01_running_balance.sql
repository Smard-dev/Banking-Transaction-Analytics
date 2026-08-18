WITH signed AS (
    SELECT
        t.transaction_id,
        t.account_id,
        t.amount,
        t.transaction_type_id,
        t.transaction_date,
        CASE WHEN tt.type_name = 'CREDIT' THEN t.amount ELSE -t.amount END AS effect
    FROM transactions t
    JOIN transaction_type tt ON tt.transaction_type_id = t.transaction_type_id
),
computed AS (
    SELECT
        s.*,
        SUM(effect) OVER (
            PARTITION BY account_id
            ORDER BY transaction_date, transaction_id
        ) AS running_from_zero,
        SUM(effect) OVER (PARTITION BY account_id) AS total_effect
    FROM signed s
)
SELECT
    c.account_id,
    c.transaction_id,
    c.amount,
    c.transaction_type_id,
    c.transaction_date,
    a.balance - c.total_effect + c.running_from_zero AS running_balance
FROM computed c
JOIN accounts a ON a.account_id = c.account_id
ORDER BY c.account_id, c.transaction_date, c.transaction_id;