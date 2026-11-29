"""Create the database schema and load sample data.

Usage:
    python scripts/init_db.py            # schema + seed data
    python scripts/init_db.py --schema   # schema only
    python scripts/init_db.py --reset    # same as default (schema.sql already drops tables)

Reads the connection details from the same environment / .env file the app uses.
The target database itself must already exist, e.g.:
    createdb vehicle_rental
"""
import os
import sys

import psycopg2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(os.path.dirname(HERE), "database")


def run_sql_file(cur, path):
    with open(path, "r") as fh:
        cur.execute(fh.read())
    print("  applied %s" % os.path.basename(path))


def main():
    schema_only = "--schema" in sys.argv
    print("Connecting to: %s" % Config.DATABASE_URL.rsplit("@", 1)[-1])
    conn = psycopg2.connect(Config.DATABASE_URL)
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            run_sql_file(cur, os.path.join(DB_DIR, "schema.sql"))
            if not schema_only:
                run_sql_file(cur, os.path.join(DB_DIR, "seed.sql"))
                run_sql_file(cur, os.path.join(DB_DIR, "india_vehicles.sql"))
        conn.commit()
        print("Done. Database is ready.")
        if not schema_only:
            print("\nDemo logins:")
            print("  admin     -> admin@rental.com / Admin@123")
            print("  customer  -> rahul@example.com / Passw0rd!")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
