"""Loki client: error lines of the incident window."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx

from aiops.models import LogLine

QUERIES: dict[str, str] = {
    "erp": '{service="erp", level=~"ERROR|CRITICAL|WARNING"}',
    "postgresql": (
        '{service="postgresql"} |~ "ERROR|FATAL|PANIC|still waiting|deadlock'
        '|too many clients|No space left|remaining connection slots"'
    ),
    "nginx": '{service="nginx", stream!="error"} | json | status >= 500',
    "nginx_error": '{service="nginx", stream="error"}',
}


def _ns(ts: datetime) -> str:
    return str(int(ts.timestamp() * 1e9))


class LokiClient:
    def __init__(self, base_url: str, timeout: float = 10.0, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.http = client or httpx.Client(timeout=timeout)

    def query_range(self, logql: str, start: datetime, end: datetime, limit: int = 300) -> list[LogLine]:
        response = self.http.get(
            f"{self.base_url}/loki/api/v1/query_range",
            params={"query": logql, "start": _ns(start), "end": _ns(end), "limit": limit, "direction": "forward"},
        )
        response.raise_for_status()
        return parse_streams(response.json())

    def incident_logs(self, start: datetime, end: datetime) -> list[LogLine]:
        lines: list[LogLine] = []
        for query in QUERIES.values():
            lines.extend(self.query_range(query, start, end))
        lines.sort(key=lambda entry: entry.timestamp)
        return lines


def parse_streams(payload: dict) -> list[LogLine]:
    lines: list[LogLine] = []
    for stream in payload.get("data", {}).get("result", []):
        labels: dict[str, str] = stream.get("stream", {})
        pid = labels.get("pid")
        for ts_ns, text in stream.get("values", []):
            lines.append(
                LogLine(
                    service=labels.get("service", "unknown"),
                    timestamp=datetime.fromtimestamp(int(ts_ns) / 1e9, tz=UTC),
                    text=text.rstrip("\n"),
                    pid=int(pid) if pid and pid.isdigit() else None,
                    level=labels.get("level", ""),
                    labels=labels,
                )
            )
    return lines
