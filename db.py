"""Thin PostgreSQL access layer built on psycopg2.

Everything goes through parameterised queries (``%s`` placeholders) so user
input is never concatenated into SQL. A fresh connection is opened per request
and closed when the request ends (registered in ``app.py``).
"""
import psycopg2
import psycopg2.extras
from flask import g

from config import Config


def get_connection():
    """Return the request-scoped connection, creating it on first use."""
    if "db_conn" not in g:
        g.db_conn = psycopg2.connect(Config.DATABASE_URL)
    return g.db_conn


def close_connection(exception=None):
    conn = g.pop("db_conn", None)
    if conn is not None:
        if exception is None:
            conn.commit()
        else:
            conn.rollback()
        conn.close()


def query(sql, params=None, one=False):
    """Run a SELECT and return rows as dicts (or a single dict when ``one``)."""
    conn = get_connection()
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params or ())
        rows = cur.fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=None, returning=False):
    """Run an INSERT/UPDATE/DELETE.

    When ``returning`` is True the query is expected to end with a RETURNING
    clause and the first returned row (dict) is handed back.
    """
    conn = get_connection()
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params or ())
        result = cur.fetchone() if returning else None
    return result


class transaction(object):
    """Context manager that groups several statements into one commit/rollback.

    Usage::

        with transaction() as cur:
            cur.execute(...)
            cur.execute(...)

    On a clean exit the surrounding request connection is committed; on an
    exception it is rolled back and the error propagates.
    """

    def __enter__(self):
        self.conn = get_connection()
        self.cur = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        return self.cur

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cur.close()
        if exc_type is None:
            self.conn.commit()
        else:
            self.conn.rollback()
        return False
