# API Health Monitor

A lightweight Python utility that checks configured HTTP endpoints, records response health and latency in SQLite, and produces a summary of observed availability.

## Capabilities

- Check multiple configured HTTP and HTTPS endpoints.
- Capture HTTP status codes and response times.
- Classify results as `UP`, `DOWN`, or `ERROR`.
- Persist timestamped check results in SQLite.
- Summarize total checks, successful checks, and average response time by endpoint.
- Validate endpoint configuration and request timeouts.

## Technology

- Python 3.10+
- HTTP and JSON
- SQLite
- Python standard library

No third-party Python packages are required.

## Configuration

Edit `config/endpoints.json`:

```json
[
  {
    "name": "Example API",
    "url": "https://example.com",
    "timeout_seconds": 5
  }
]
```

Only configure endpoints you own or are authorized to monitor. Keep request frequency and timeout values reasonable.

## Run

From the repository root:

```bash
python src/monitor.py
```

The program checks each configured endpoint once, stores the results in `api_health.db`, and prints a summary. Run it again to append another set of observations.

## Result states

| State | Meaning |
| --- | --- |
| `UP` | The endpoint returned a successful or redirect HTTP response. |
| `DOWN` | The endpoint returned an HTTP error response. |
| `ERROR` | A connection, timeout, or other request-level error prevented a normal response. |

## Run tests

```bash
python -m unittest discover -s tests -v
```

The tests use local configuration and an in-memory SQLite database; they do not depend on external services.

## Database

The `health_checks` table stores the endpoint name and URL, check timestamp, HTTP status code, response time, state, and any error description. An index supports endpoint/time-based queries.

## Scope

This is a small monitoring utility that performs one check per configured endpoint each time it runs. It does not run as a background daemon, schedule checks, send notifications, or provide distributed production monitoring.
