"""
One shared Postgres connection for the whole process.

The connection runs in autocommit mode: plain reads never leave an open transaction behind.
Writes that must happen together are wrapped in a transaction
"""

from __future__ import annotations

import os
import threading

import psycopg

DB_HOSTNAME = os.environ.get("POSTGRES_HOST", "localhost")
DB_PORT = os.environ.get("POSTGRES_PORT", "5432")
DB_NAME = os.environ.get("POSTGRES_DB", "sgcedb")
DB_USER = os.environ.get("POSTGRES_USER", "sgceuser")
# Default only for the local docker-compose setup. Any real deployment must set POSTGRES_PASSWORD itself.
DB_PASS = os.environ.get("POSTGRES_PASSWORD", "local_db_password")
# seconds per host address - without it an unreachable DB can block forever instead of failing
DB_CONNECT_TIMEOUT = int(os.environ.get("POSTGRES_CONNECT_TIMEOUT", "5"))

_conn: psycopg.Connection | None = None
_lock = threading.Lock()


def get_connection() -> psycopg.Connection:
    """Return the shared connection, (re)connecting if it is missing or dead."""
    global _conn
    with _lock:
        if _conn is None or _conn.closed or _conn.broken:
            _conn = psycopg.connect(
                host=DB_HOSTNAME,
                port=DB_PORT,
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASS,
                autocommit=True,
                connect_timeout=DB_CONNECT_TIMEOUT,
            )
        return _conn


def close_connection() -> None:
    """Close the shared connection (e.g. at the end of a pipeline run)."""
    global _conn
    with _lock:
        if _conn is not None and not _conn.closed:
            _conn.close()
        _conn = None
