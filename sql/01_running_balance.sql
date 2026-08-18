WITH transaction_balances AS (
    SELECT
        accounts.account_id,
        transactions.transaction_id,
        transactions.amount,
        transactions.transaction_type_id,
        transaction_date,

        balance
        + SUM(
            CASE
                WHEN transaction_type_id = 1
                    THEN amount
                WHEN transaction_type_id = 2
                    THEN -amount
            END
        ) OVER (
            PARTITION BY accounts.account_id
            ORDER BY transaction_date
        ) AS balance_before_transaction

    FROM transactions
    INNER JOIN accounts
        ON transactions.account_id = accounts.account_id
)

SELECT
    account_id,
    transaction_id,
    amount,
    transaction_type_id,
    transaction_date,
    balance_before_transaction,

    LAST_VALUE(balance_before_transaction) OVER (
        PARTITION BY account_id
        ORDER BY transaction_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ) AS opening_balance,

    LAST_VALUE(balance_before_transaction) OVER (
        PARTITION BY account_id
        ORDER BY transaction_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    )
    +
    SUM(
        CASE
            WHEN transaction_type_id = 1
                THEN -amount
            WHEN transaction_type_id = 2
                THEN amount
        END
    ) OVER (
        PARTITION BY account_id
        ORDER BY transaction_date
    ) AS running_balance

FROM transaction_balances

ORDER BY
    account_id,
    transaction_date;