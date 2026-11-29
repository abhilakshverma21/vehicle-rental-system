"""Add the 200 India-wide demo vehicles to an existing database.

Usage: python scripts/add_india_vehicles.py
The operation is safe to repeat; registration numbers already present are skipped.
"""
import os

import psycopg2

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config  # noqa: E402


def main():
    sql_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "database", "india_vehicles.sql"
    )
    with open(sql_path, "r") as sql_file:
        sql = sql_file.read()

    with psycopg2.connect(Config.DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            print("Added India-wide demo vehicles (existing registrations skipped).")


if __name__ == "__main__":
    main()
