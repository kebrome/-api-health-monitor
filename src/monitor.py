"""Check configured HTTP endpoints and store their health in SQLite."""

from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "endpoints.json"
DB_PATH = ROOT / "api_health.db"


def load_endpoints(path: Path = CONFIG_PATH) -> list[dict]:
    """Load and validate endpoint configuration."""
    with path.open(encoding="utf-8") as file:
        endpoints = json.load(file)

    if not isinstance(endpoints, list):
        raise ValueError("Endpoint configuration must be a list.")

    for endpoint in endpoints:
        if not all(key in endpoint for key in ("name", "url", "timeout_seconds")):
            raise ValueError("Each endpoint needs name, url, and timeout_seconds.")
        if not endpoint["url"].startswith(("http://", "https://")):
            raise ValueError(f"Unsupported URL for {endpoint['name']}.")
        if not isinstance(endpoint["timeout_seconds"], (int, float)) or endpoint["timeout_seconds"] <= 0:
            raise ValueError(f"Invalid timeout for {endpoint['name']}.")

    return endpoints


def check_endpoint(endpoint: dict) -> dict:
    """Make one HTTP request and return a structured health result."""
    started = time.perf_counter()
    checked_at = datetime.now(timezone.utc).isoformat()
    request = Request(endpoint["url"], headers={"User-Agent": "APIHealthMonitor/1.0"})

    try:
        with urlopen(request, timeout=endpoint["timeout_seconds"]) as response:
            status_code = response.status
            state = "UP" if 200 <= status_code < 400 else "DOWN"
            error = None
    except HTTPError as exc:
        status_code = exc.code
        state = "DOWN"
        error = f"HTTP {exc.code}"
    except (URLError, TimeoutError, OSError) as exc:
        status_code = None
        state = "ERROR"
        error = str(exc.reason) if isinstance(exc, URLError) else str(exc)

    response_time_ms = round((time.perf_counter() - started) * 1000, 2)
    return {
        "endpoint_name": endpoint["name"],
        "url": endpoint["url"],
        "checked_at": checked_at,
        "status_code": status_code,
        "response_time_ms": response_time_ms,
        "state": state,
        "error": error,
    }


def create_database(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS health_checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            endpoint_name TEXT NOT NULL,
            url TEXT NOT NULL,
            checked_at TEXT NOT NULL,
            status_code INTEGER,
            response_time_ms REAL NOT NULL,
            state TEXT NOT NULL CHECK (state IN ('UP', 'DOWN', 'ERROR')),
            error TEXT
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_health_endpoint_time "
        "ON health_checks(endpoint_name, checked_at)"
    )


def save_result(connection: sqlite3.Connection, result: dict) -> None:
    connection.execute(
        """
        INSERT INTO health_checks (
            endpoint_name, url, checked_at, status_code,
            response_time_ms, state, error
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            result["endpoint_name"],
            result["url"],
            result["checked_at"],
            result["status_code"],
            result["response_time_ms"],
            result["state"],
            result["error"],
        ),
    )


def get_summary(connection: sqlite3.Connection) -> list[tuple]:
    return connection.execute(
        """
        SELECT endpoint_name,
               COUNT(*) AS total_checks,
               SUM(CASE WHEN state = 'UP' THEN 1 ELSE 0 END) AS successful_checks,
               ROUND(AVG(response_time_ms), 2) AS average_response_ms
        FROM health_checks
        GROUP BY endpoint_name
        ORDER BY endpoint_name
        """
    ).fetchall()


def main() -> None:
    endpoints = load_endpoints()

    with sqlite3.connect(DB_PATH) as connection:
        create_database(connection)

        print("API HEALTH CHECK")
        print("----------------")
        for endpoint in endpoints:
            result = check_endpoint(endpoint)
            save_result(connection, result)
            detail = f"HTTP {result['status_code']}" if result["status_code"] else result["error"]
            print(
                f"{result['endpoint_name']}: {result['state']} | "
                f"{detail} | {result['response_time_ms']} ms"
            )

        print("\nHISTORICAL SUMMARY")
        print("------------------")
        for name, total, successful, average_ms in get_summary(connection):
            availability = (successful / total) * 100
            print(
                f"{name}: {availability:.1f}% successful "
                f"({successful}/{total}), average {average_ms} ms"
            )

    print(f"\nDatabase written to: {DB_PATH}")


if __name__ == "__main__":
    main()
