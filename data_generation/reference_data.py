from config.database import get_connection


class ReferenceDataReader:

    def __init__(self):
        self.connection = get_connection()
        self.cursor = self.connection.cursor(dictionary=True)

    def get_account_types(self):
        self.cursor.execute(
            "SELECT * FROM account_type"
        )
        return self.cursor.fetchall()

    def get_currencies(self):
        self.cursor.execute(
            "SELECT * FROM currency"
        )
        return self.cursor.fetchall()

    def get_transaction_types(self):
        self.cursor.execute(
            "SELECT * FROM transaction_type"
        )
        return self.cursor.fetchall()

    def close(self):
        self.cursor.close()
        self.connection.close()

