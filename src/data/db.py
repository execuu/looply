"""Open the trusted host's configured PostgreSQL connection."""

import os

import psycopg


def connect_database():
    """Read the host-only connection setting and open a bounded-time transaction."""
    dsn = os.environ.get("LOOPLY_DATABASE_URL", "").strip()
    if not dsn:
        raise ValueError("Set LOOPLY_DATABASE_URL in the host environment.")
    return psycopg.connect(dsn, connect_timeout=10)
