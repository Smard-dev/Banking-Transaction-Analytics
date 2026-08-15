from config.database import get_connection


class ReferenceDataReader:

    def __init__(self):
        self.connection = get_connection()
        self.cursor = self.connection.cursor(dictionary=True)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def get_account_types(self):
        self.cursor.execute("""
            SELECT
                account_type_id,
                account_type_name,
                is_type_active,
                monthly_interest_rate,
                transaction_fee,
                transaction_limit,
                min_balance
            FROM account_type
            WHERE is_type_active = TRUE
        """)
        return self.cursor.fetchall()

    def get_currencies(self):
        self.cursor.execute("""
            SELECT
                currency_id,
                currency_code,
                currency_name,
                is_currency_active
            FROM currency
            WHERE is_currency_active = TRUE
        """)
        return self.cursor.fetchall()

    def get_transaction_types(self):
        self.cursor.execute("""
            SELECT
                transaction_type_id,
                type_name,
                is_type_active
            FROM transaction_type
            WHERE is_type_active = TRUE
        """)
        return self.cursor.fetchall()

    def get_users(self):
        self.cursor.execute("""
            SELECT
                user_id,
                created_at
            FROM users
            WHERE status = TRUE
        """)
        return self.cursor.fetchall()

    def close(self):
        if self.cursor is not None:
            self.cursor.close()
            self.cursor = None

        if self.connection is not None:
            self.connection.close()
            self.connection = None