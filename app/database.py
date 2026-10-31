"""PostgreSQL connection pool.

One ``Database`` instance is created at application start-up and shared by all
repositories. Each call to :meth:`Database.cursor` borrows a connection, runs
in its own transaction and returns the connection to the pool.
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager

from psycopg2 import OperationalError
from psycopg2.extras import RealDictCursor
from psycopg2.pool import PoolError, ThreadedConnectionPool

from app.config import Settings

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, settings: Settings) -> None:
        self._pool = ThreadedConnectionPool(
            settings.db_pool_min,
            settings.db_pool_max,
            host=settings.db_host,
            port=settings.db_port,
            dbname=settings.db_name,
            user=settings.db_user,
            password=settings.db_password.get_secret_value(),
            connect_timeout=5,
            application_name="store-api",
        )

    @contextmanager
    def cursor(self, *, commit: bool = False) -> Iterator[RealDictCursor]:
        """Yield a dict cursor. Commits when ``commit`` is true, otherwise rolls
        back at the end (closing the read transaction). Any error rolls back."""
        connection = self._pool.getconn()
        try:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                yield cursor
            if commit:
                connection.commit()
            else:
                connection.rollback()
        except Exception:
            connection.rollback()
            raise
        finally:
            self._pool.putconn(connection)

    def ping(self) -> bool:
        """Return True when the database answers a trivial query."""
        try:
            with self.cursor() as cursor:
                cursor.execute("SELECT 1")
            return True
        except (OperationalError, PoolError):
            logger.exception("Database health check failed")
            return False

    def close(self) -> None:
        self._pool.closeall()
