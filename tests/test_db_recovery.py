"""A failed connection acquisition must not leave the whole server stuck."""
import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch

from psycopg_pool import PoolTimeout


class PoolRecoveryTest(unittest.TestCase):
    def test_acquisition_timeout_replaces_pool_but_never_retries_transaction(self):
        import database

        @contextmanager
        def unavailable():
            raise PoolTimeout("stale pool")
            yield

        @contextmanager
        def available():
            yield connection

        connection = Mock()
        stale = Mock()
        stale.connection.side_effect = unavailable
        fresh = Mock()
        fresh.connection.side_effect = available
        with patch.object(database, "USE_POSTGRES", True), \
             patch.object(database, "_pool", stale), \
             patch.object(database, "_last_pool_reset", float("-inf")), \
             patch.object(database, "_new_pool", return_value=fresh) as create, \
             self.assertLogs(database._logger, level="WARNING"):
            with database.db_connection() as conn:
                conn.execute("SELECT ?", (1,))
            stale.close.assert_called_once_with(timeout=0)
            connection.execute.assert_called_once_with("SELECT %s", (1,))
            with self.assertRaises(PoolTimeout):
                with database.db_connection():
                    raise PoolTimeout("error inside transaction")
            create.assert_called_once_with()

    def test_repeated_acquisition_failure_is_bounded(self):
        import database

        @contextmanager
        def unavailable():
            raise PoolTimeout("database unavailable")
            yield

        stale, fresh = Mock(), Mock()
        stale.connection.side_effect = unavailable
        fresh.connection.side_effect = unavailable
        with patch.object(database, "USE_POSTGRES", True), \
             patch.object(database, "_pool", stale), \
             patch.object(database, "_last_pool_reset", float("-inf")), \
             patch.object(database, "_new_pool", return_value=fresh) as create, \
             self.assertLogs(database._logger, level="WARNING"):
            for _ in range(2):
                with self.assertRaises(PoolTimeout):
                    with database.db_connection():
                        self.fail("no connection should be yielded")
            create.assert_called_once_with()
            fresh.close.assert_not_called()
