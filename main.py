from datetime import datetime, timedelta

from data_generation.generate_synthetic_transactions import Generator
from data_generation.reference_data import ReferenceDataReader


if __name__ == "__main__":

    with ReferenceDataReader() as reader:
        account_types = reader.get_account_types()
        currencies = reader.get_currencies()
        transaction_types = reader.get_transaction_types()
        users = reader.get_users()

    account_type = next(
        account_type
        for account_type in account_types
        if account_type["account_type_name"] == "SAVINGS"
    )

    currency_id = next(
        currency["currency_id"]
        for currency in currencies
        if currency["currency_code"] == "IRR"
    )

    debit_type_id = next(
        transaction_type["transaction_type_id"]
        for transaction_type in transaction_types
        if transaction_type["type_name"] == "DEBIT"
    )

    credit_type_id = next(
        transaction_type["transaction_type_id"]
        for transaction_type in transaction_types
        if transaction_type["type_name"] == "CREDIT"
    )

    with Generator(
        account_type,
        currency_id,
        debit_type_id,
        credit_type_id
    ) as gen:

        accounts = gen.generate_accounts(users)
        account_ids = gen.insert_accounts(accounts)

        transfer_end = datetime.now()
        transfer_start = (
            transfer_end - timedelta(days=180)
        )

        # Normal transfers تا 11 روز قبل
        normal_transfer_end = (
            transfer_end - timedelta(days=11)
        )

        normal_transfers = gen.generate_transfers(
            account_ids,
            count=4000,
            start_date=transfer_start,
            end_date=normal_transfer_end
        )

        # Anomalies در 10 روز آخر
        anomaly_transfers = gen.generate_anomalies(
            account_ids,
            transfer_end
        )

        all_transfers = (
            normal_transfers
            + anomaly_transfers
        )

        all_transfers.sort(
            key=lambda transfer:
            transfer["created_at"]
        )

        transfer_ids = gen.insert_transfers(
            all_transfers
        )

        transactions = gen.build_transactions(
            all_transfers,
            transfer_ids
        )

        gen.insert_transactions(
            transactions
        )

        # موجودی نهایی Accounts
        gen.update_account_balances()

        # یک Transaction واحد برای کل Generation
        gen.connection.commit()

        print(
            f"{len(accounts)} accounts | "
            f"{len(all_transfers)} transfers | "
            f"{len(transactions)} transactions created."
        )