import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.monitor import create_database, get_summary, load_endpoints, save_result


class MonitorTests(unittest.TestCase):
    def test_load_endpoints_rejects_invalid_url(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "endpoints.json"
            path.write_text(
                '[{"name":"bad","url":"ftp://example.com","timeout_seconds":5}]',
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_endpoints(path)

    def test_save_result_and_summary(self):
        with sqlite3.connect(":memory:") as connection:
            create_database(connection)
            result = {
                "endpoint_name": "Test API",
                "url": "https://example.com",
                "checked_at": "2026-12-22T00:00:00+00:00",
                "status_code": 200,
                "response_time_ms": 42.5,
                "state": "UP",
                "error": None,
            }
            save_result(connection, result)
            self.assertEqual(
                get_summary(connection),
                [("Test API", 1, 1, 42.5)],
            )

    def test_database_rejects_unknown_state(self):
        with sqlite3.connect(":memory:") as connection:
            create_database(connection)
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    """
                    INSERT INTO health_checks (
                        endpoint_name, url, checked_at, response_time_ms, state
                    ) VALUES ('Test', 'https://example.com', 'now', 10, 'UNKNOWN')
                    """
                )


if __name__ == "__main__":
    unittest.main()
