import random
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from faker import Faker

from config.database import get_connection


class Generator:

    def __init__(self, account_type, currency_id, debit_type_id, credit_type_id):
        self.faker = Faker()
        self.faker.seed_instance(42)
        random.seed(42)

        self.connection = None
        self.cursor = None

        self.account_type = account_type
        self.currency_id = currency_id
        self.debit_type_id = debit_type_id
        self.credit_type_id = credit_type_id

        self.account_balances = {}
        self.initial_balances = {}

    # ---------------- CONNECTION ----------------

    def __enter__(self):
        self.connection = get_connection()
        self.cursor = self.connection.cursor(dictionary=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is not None and self.connection is not None:
                self.connection.rollback()
        finally:
            self.close()

    def close(self):
        if self.cursor is not None:
            self.cursor.close()
            self.cursor = None

        if self.connection is not None:
            self.connection.close()
            self.connection = None

    # ---------------- HELPERS ----------------

    @staticmethod
    def _money(value):
        return Decimal(str(value)).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

    # ---------------- USERS ----------------

    def generate_user(self):
        return {
            "first_name": self.faker.first_name(),
            "last_name": self.faker.last_name(),
            "national_id": self.faker.unique.numerify("##########"),
            "phone_number": self.faker.unique.numerify("09#########"),
            "email": self.faker.unique.email(),
            "created_at": self.faker.date_time_between(
                start_date="-1y",
                end_date="-9mo"
            ),
            "status": random.choices(
                [True, False],
                weights=[97, 3],
                k=1
            )[0],
            "date_of_birth": self.faker.date_of_birth(
                minimum_age=18,
                maximum_age=80
            ),
            "password": self.faker.password(),
        }

    def generate_users(self, count):
        return [
            self.generate_user()
            for _ in range(count)
        ]

    def insert_users(self, users):
        if not users:
            return []

        query = """
            INSERT INTO users (
                first_name,
                last_name,
                national_id,
                phone_number,
                email,
                created_at,
                status,
                date_of_birth,
                password
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = [
            (
                user["first_name"],
                user["last_name"],
                user["national_id"],
                user["phone_number"],
                user["email"],
                user["created_at"],
                user["status"],
                user["date_of_birth"],
                user["password"],
            )
            for user in users
        ]

        self.cursor.executemany(query, values)

        national_ids = [
            user["national_id"]
            for user in users
        ]

        placeholders = ", ".join(
            ["%s"] * len(national_ids)
        )

        self.cursor.execute(
            f"""
            SELECT user_id, national_id, created_at
            FROM users
            WHERE national_id IN ({placeholders})
            """,
            tuple(national_ids)
        )

        rows = self.cursor.fetchall()

        by_national_id = {
            row["national_id"]: row
            for row in rows
        }

        return [
            by_national_id[user["national_id"]]
            for user in users
        ]

    # ---------------- ACCOUNTS ----------------

    def _initial_balance(self):
        minimum = self._money(
            self.account_type["min_balance"]
        )

        upper = max(
            minimum + Decimal("1_000_000"),
            Decimal("100_000_000")
        )

        if self.account_type["transaction_limit"] is not None:
            upper = max(
                upper,
                self._money(
                    self.account_type["transaction_limit"]
                ) * 2
            )

        return self._money(
            random.uniform(
                float(minimum),
                float(upper)
            )
        )

    def generate_account(self, user_id, user_created_at):
        return {
            "user_id": user_id,
            "account_number": self.faker.unique.numerify(
                "################"
            ),
            "currency_id": self.currency_id,
            "balance": self._initial_balance(),
            "account_type_id": self.account_type["account_type_id"],
            "status": True,
            "created_at": (
                user_created_at
                + timedelta(days=random.randint(1, 20))
            ),
        }

    def generate_accounts(self, users):
        accounts = []

        for user in users:
            num_accounts = random.choices(
                [1, 2],
                weights=[80, 20],
                k=1
            )[0]

            for _ in range(num_accounts):
                accounts.append(
                    self.generate_account(
                        user["user_id"],
                        user["created_at"]
                    )
                )

        return accounts

    def insert_accounts(self, accounts):
        if not accounts:
            return []

        query = """
            INSERT INTO accounts (
                user_id,
                account_number,
                currency_id,
                balance,
                account_type_id,
                status,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        values = [
            (
                account["user_id"],
                account["account_number"],
                account["currency_id"],
                account["balance"],
                account["account_type_id"],
                account["status"],
                account["created_at"],
            )
            for account in accounts
        ]

        self.cursor.executemany(query, values)

        account_numbers = [
            account["account_number"]
            for account in accounts
        ]

        placeholders = ", ".join(
            ["%s"] * len(account_numbers)
        )

        self.cursor.execute(
            f"""
            SELECT account_id, account_number
            FROM accounts
            WHERE account_number IN ({placeholders})
            """,
            tuple(account_numbers)
        )

        rows = self.cursor.fetchall()

        by_number = {
            row["account_number"]: row["account_id"]
            for row in rows
        }

        account_ids = [
            by_number[account["account_number"]]
            for account in accounts
        ]

        self.initial_balances = {
            account_id: account["balance"]
            for account_id, account
            in zip(account_ids, accounts)
        }

        self.account_balances = self.initial_balances.copy()

        return account_ids

    # ---------------- TRANSFER RULES ----------------

    def _max_transfer_amount(self, account_id):
        current_balance = self.account_balances[account_id]

        minimum_balance = self._money(
            self.account_type["min_balance"]
        )

        available = current_balance - minimum_balance

        if available <= 0:
            return Decimal("0.00")

        limit = self.account_type["transaction_limit"]

        if limit is None:
            return available

        return min(
            available,
            self._money(limit)
        )

    def pick_amount(self, max_amount):
        max_amount = self._money(max_amount)

        if max_amount < Decimal("10_000.00"):
            return None

        tiers = [
            ("small", Decimal("10_000"), Decimal("500_000"), 70),
            ("medium", Decimal("500_000"), Decimal("3_000_000"), 25),
            ("large", Decimal("3_000_000"), Decimal("15_000_000"), 5),
        ]

        available_tiers = [
            tier
            for tier in tiers
            if tier[1] <= max_amount
        ]

        if not available_tiers:
            return self._money(
                random.uniform(
                    10_000,
                    float(max_amount)
                )
            )

        names = [
            tier[0]
            for tier in available_tiers
        ]

        weights = [
            tier[3]
            for tier in available_tiers
        ]

        selected = random.choices(
            names,
            weights=weights,
            k=1
        )[0]

        lo, hi = next(
            (tier[1], tier[2])
            for tier in tiers
            if tier[0] == selected
        )

        hi = min(hi, max_amount)

        return self._money(
            random.uniform(
                float(lo),
                float(hi)
            )
        )

    def create_transfer(
        self,
        from_account_id,
        to_account_id,
        amount,
        created_at,
        anomaly_type=None
    ):
        transfer = {
            "from_account_id": from_account_id,
            "to_account_id": to_account_id,
            "amount": amount,
            "status": "COMPLETED",
            "reference_number": self.faker.unique.bothify(
                "REF########"
            ),
            "created_at": created_at,
        }

        if anomaly_type is not None:
            transfer["_anomaly_type"] = anomaly_type

        return transfer

    # ---------------- NORMAL TRANSFERS ----------------

    def generate_transfers(
        self,
        account_ids,
        count,
        start_date,
        end_date
    ):
        dates = sorted(
            self.faker.date_time_between(
                start_date=start_date,
                end_date=end_date
            )
            for _ in range(count)
        )

        transfers = []

        for created_at in dates:
            for _ in range(10):
                from_id, to_id = random.sample(
                    account_ids,
                    2
                )

                max_amount = self._max_transfer_amount(
                    from_id
                )

                amount = self.pick_amount(
                    max_amount
                )

                if amount is None:
                    continue

                self.account_balances[from_id] -= amount
                self.account_balances[to_id] += amount

                transfers.append(
                    self.create_transfer(
                        from_id,
                        to_id,
                        amount,
                        created_at
                    )
                )

                break

        return transfers

    # ---------------- ANOMALIES ----------------

    def _large_anomaly_transfer(
        self,
        account_ids,
        created_at
    ):
        candidates = [
            account_id
            for account_id in account_ids
            if self._max_transfer_amount(account_id)
            >= Decimal("10_000_000")
        ]

        if not candidates:
            return None

        from_id = random.choice(candidates)

        targets = [
            account_id
            for account_id in account_ids
            if account_id != from_id
        ]

        if not targets:
            return None

        to_id = random.choice(targets)

        max_amount = self._max_transfer_amount(
            from_id
        )

        amount = self._money(
            random.uniform(
                float(max_amount * Decimal("0.70")),
                float(max_amount)
            )
        )

        if amount <= 0:
            return None

        self.account_balances[from_id] -= amount
        self.account_balances[to_id] += amount

        return self.create_transfer(
            from_id,
            to_id,
            amount,
            created_at,
            anomaly_type="large_amount"
        )

    def generate_anomalies(
        self,
        account_ids,
        end_date
    ):
        anomalies = []

        anomaly_start = (
            end_date - timedelta(days=10)
        )

        # Large amount anomalies
        for _ in range(5):
            created_at = (
                self.faker.date_time_between(
                    start_date=anomaly_start,
                    end_date=end_date
                )
            )

            transfer = self._large_anomaly_transfer(
                account_ids,
                created_at
            )

            if transfer is not None:
                anomalies.append(transfer)

        # Burst anomaly
        burst_candidates = [
            account_id
            for account_id in account_ids
            if self._max_transfer_amount(account_id)
            >= Decimal("6_000_000")
        ]

        if burst_candidates:
            burst_from = random.choice(
                burst_candidates
            )

            burst_targets = [
                account_id
                for account_id in account_ids
                if account_id != burst_from
            ]

            if burst_targets:
                burst_to = random.choice(
                    burst_targets
                )

                burst_start = (
                    self.faker.date_time_between(
                        start_date=anomaly_start,
                        end_date=end_date - timedelta(minutes=24)
                    )
                )

                for i in range(12):
                    max_amount = (
                        self._max_transfer_amount(
                            burst_from
                        )
                    )

                    amount = min(
                        self._money(
                            random.uniform(
                                100_000,
                                500_000
                            )
                        ),
                        max_amount
                    )

                    if amount <= 0:
                        break

                    self.account_balances[
                        burst_from
                    ] -= amount

                    self.account_balances[
                        burst_to
                    ] += amount

                    anomalies.append(
                        self.create_transfer(
                            burst_from,
                            burst_to,
                            amount,
                            burst_start
                            + timedelta(minutes=i * 2),
                            anomaly_type="burst_activity"
                        )
                    )

        anomalies.sort(
            key=lambda transfer:
            transfer["created_at"]
        )

        return anomalies

    # ---------------- TRANSACTIONS ----------------

    def build_transactions(
        self,
        transfers,
        transfer_ids
    ):
        transactions = []

        for transfer, transfer_id in zip(
            transfers,
            transfer_ids
        ):
            transactions.append({
                "account_id":
                    transfer["from_account_id"],
                "amount":
                    transfer["amount"],
                "transaction_type_id":
                    self.debit_type_id,
                "description":
                    "Transfer out",
                "transaction_date":
                    transfer["created_at"],
                "transfer_id":
                    transfer_id,
            })

            transactions.append({
                "account_id":
                    transfer["to_account_id"],
                "amount":
                    transfer["amount"],
                "transaction_type_id":
                    self.credit_type_id,
                "description":
                    "Transfer in",
                "transaction_date":
                    transfer["created_at"],
                "transfer_id":
                    transfer_id,
            })

        return transactions

    def insert_transactions(
        self,
        transactions
    ):
        if not transactions:
            return

        query = """
            INSERT INTO transactions (
                account_id,
                amount,
                transaction_type_id,
                description,
                transaction_date,
                transfer_id
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = [
            (
                transaction["account_id"],
                transaction["amount"],
                transaction["transaction_type_id"],
                transaction["description"],
                transaction["transaction_date"],
                transaction["transfer_id"],
            )
            for transaction in transactions
        ]

        self.cursor.executemany(
            query,
            values
        )

    # ---------------- TRANSFERS INSERT ----------------

    def insert_transfers(self, transfers):
        if not transfers:
            return []

        query = """
            INSERT INTO transfers (
                from_account_id,
                to_account_id,
                amount,
                status,
                reference_number,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = [
            (
                transfer["from_account_id"],
                transfer["to_account_id"],
                transfer["amount"],
                transfer["status"],
                transfer["reference_number"],
                transfer["created_at"],
            )
            for transfer in transfers
        ]

        self.cursor.executemany(
            query,
            values
        )

        references = [
            transfer["reference_number"]
            for transfer in transfers
        ]

        placeholders = ", ".join(
            ["%s"] * len(references)
        )

        self.cursor.execute(
            f"""
            SELECT transfer_id, reference_number
            FROM transfers
            WHERE reference_number IN ({placeholders})
            """,
            tuple(references)
        )

        rows = self.cursor.fetchall()

        by_reference = {
            row["reference_number"]:
                row["transfer_id"]
            for row in rows
        }

        return [
            by_reference[
                transfer["reference_number"]
            ]
            for transfer in transfers
        ]

    # ---------------- BALANCE SYNC ----------------

    def update_account_balances(self):
        query = """
            UPDATE accounts
            SET balance = %s
            WHERE account_id = %s
        """

        values = [
            (balance, account_id)
            for account_id, balance
            in self.account_balances.items()
        ]

        if values:
            self.cursor.executemany(
                query,
                values
            )