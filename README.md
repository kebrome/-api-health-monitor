# API Health Monitor

A lightweight Python tool for checking HTTP endpoints, recording response health, and identifying service availability issues over time.

## Features

- Checks configured HTTP and HTTPS endpoints.
- Records status codes, response times, and check timestamps in SQLite.
- Classifies checks as `UP`, `DOWN`, or `ERROR`.
- Reports historical availability and average response time.
- Supports configurable request timeouts.
- Includes automated tests using Python's standard library.

## Requirements

- Python 3.10+
- No third-party packages required.

## Configuration

Edit `config/endpoints.json` to add the endpoints you want to monitor:

```json
[
  {
    "name": "Example API",
    "url": "https://example.com",
    "timeout_seconds": 5
  }
]
```

Use endpoints that you own or are authorized to monitor. Keep the check interval reasonable.

## Run

From the project root:

```bash
python src/monitor.py
```

The program checks each configured endpoint once, stores the result in `api_health.db`, and prints a summary.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Database

The `health_checks` table stores endpoint name and URL, check timestamp, HTTP status code, response time, health state, and any error description.

## Design notes

The tool uses Python's standard-library `urllib` for HTTP requests and `sqlite3` for persistence. HTTP error responses such as 404 and 500 are recorded as completed checks with a `DOWN` state; connection and timeout failures are recorded as `ERROR`.

This is a small monitoring utility. It does not run continuously as a daemon, send external notifications, or provide production-grade distributed monitoring.