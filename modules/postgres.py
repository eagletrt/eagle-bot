import logging
import os
from contextlib import contextmanager
from psycopg2.pool import SimpleConnectionPool

_dbconf: dict = {}
_pools: dict[str, SimpleConnectionPool] = {}

def configure(dbconf: dict) -> None:
    """Store the [Database] config section. Pools are created lazily, so disabled features never connect."""

    _dbconf.update(dbconf)

def close_all() -> None:
    """Close every pooled connection; called on shutdown."""

    for pool in _pools.values():
        pool.closeall()
    _pools.clear()

@contextmanager
def get_connection(db_key: str):
    """Yield a pooled connection to the database named by the config key db_key (e.g. 'DB_QUIZ').

    The transaction is committed on success and rolled back on error, so a failed query never
    returns a connection stuck in an aborted transaction to the pool.
    """

    if db_key not in _pools:
        _pools[db_key] = SimpleConnectionPool(
            1, 20,
            host=_dbconf['DB_HOST'],
            port=_dbconf['DB_PORT'],
            database=_dbconf[db_key],
            user=_dbconf['DB_USER'],
            password=os.getenv("DB_PASSWORD"),
        )
        logging.info(f"modules/postgres - Connection pool created for {db_key}")

    pool = _pools[db_key]
    conn = pool.getconn()
    try:
        with conn:
            yield conn
    finally:
        # Drop connections the server closed (e.g. DB restart) instead of reusing them.
        pool.putconn(conn, close=bool(conn.closed))
