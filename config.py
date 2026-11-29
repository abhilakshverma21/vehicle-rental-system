"""Application configuration.

Values are read from environment variables (see .env.example). A .env file in
the project root is loaded automatically when python-dotenv is installed.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # dotenv is optional; env vars can be set another way
    pass


def _build_database_url():
    """Return a psycopg2-compatible connection URL.

    DATABASE_URL wins if provided; otherwise it is assembled from the
    individual DB_* pieces so local setups only need to set a password.
    """
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    host = os.environ.get("DB_HOST", "localhost")
    port = os.environ.get("DB_PORT", "5432")
    name = os.environ.get("DB_NAME", "vehicle_rental")
    user = os.environ.get("DB_USER", "postgres")
    password = os.environ.get("DB_PASSWORD", "postgres")
    return "postgresql://%s:%s@%s:%s/%s" % (user, password, host, port, name)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    DATABASE_URL = _build_database_url()
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

    # Business rules used by the pricing engine
    TAX_RATE = 0.18                 # 18% GST on the rental charge
    LONG_RENTAL_DAYS = 7           # rentals >= this many days get a discount
    LONG_RENTAL_DISCOUNT = 0.10   # 10% off the rental charge
    CANCELLATION_FULL_REFUND_HOURS = 48  # cancel this long before pickup -> full refund
    CANCELLATION_PARTIAL_REFUND = 0.50   # otherwise refund 50% of what was paid
