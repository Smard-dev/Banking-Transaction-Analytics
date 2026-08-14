import random

from faker import Faker

from config.database import get_connection


class Generator:

    def __init__(self):
        self.faker = Faker()
        self.faker.seed_instance(42)
        random.seed(42)
        self.connection = None
        self.cursor = None

    def __enter__(self):
        self.connection = get_connection()  # الان دقیقاً موقع ورود به with باز می‌شه
        self.cursor = self.connection.cursor()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        self.cursor.close()
        self.connection.close()

    def generate_user(self):
        first_name = self.faker.first_name()
        last_name = self.faker.last_name()
        national_id = self.faker.unique.numerify("##########")
        email = self.faker.unique.email()
        created_at = self.faker.date_time_between(
            start_date="-1y",
            end_date="-9mo"
        )
        phone = self.faker.unique.numerify("09#########")

        status = random.choices(
            [True, False],
            weights=[97, 3],
            k=1
        )[0]

        date_of_birth = self.faker.date_of_birth(minimum_age=18, maximum_age=80)

        password = self.faker.password()

        return {
            "first_name": first_name,
            "last_name": last_name,
            "national_id": national_id,
            "phone_number": phone,
            "email": email,
            "created_at": created_at,
            "status": status,
            "date_of_birth": date_of_birth,
            "password": password
        }

    def generate_users(self, count):
        users = []
        for _ in range(count):
            users.append(self.generate_user())
        return users

    def insert_users(self, users):
        query = """INSERT INTO users (first_name, last_name, national_id, phone_number,email, created_at, status, date_of_birth, password) 
                   values (%s, %s, %s, %s, %s, %s, %s, %s,%s)"""
        values = []
        for user in users:
            values.append((
                user["first_name"],
                user["last_name"],
                user["national_id"],
                user["phone_number"],
                user["email"],
                user["created_at"],
                user["status"],
                user["date_of_birth"],
                user["password"]
            ))
        self.cursor.executemany(query, values)
        self.connection.commit()

