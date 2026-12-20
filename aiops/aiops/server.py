"""Alertmanager webhook receiver (AI-01) and Prometheus metrics endpoint."""

from __future__ import annotations

import json
import logging
import threading
import time
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from aiops import pipeline
from aiops.config import Settings
from aiops.models import Alert

log = logging.getLogger("aiops.server")


def parse_alertmanager(payload: dict) -> list[Alert]:
    alerts = []
    for item in payload.get("alerts", []):
        if item.get("status") != "firing":
            continue
        labels = item.get("labels", {})
        starts = item.get("startsAt")
        try:
            started = datetime.fromisoformat(starts.replace("Z", "+00:00")) if starts else None
        except ValueError:
            started = None
        alerts.append(
            Alert(
                name=labels.get("alertname", "unknown"),
                severity=labels.get("severity", ""),
                summary=item.get("annotations", {}).get("summary", ""),
                labels=labels,
                starts_at=started,
            )
        )
    return alerts


class Dispatcher:
    """Runs one diagnosis at a time and ignores repeats of the same alert group."""

    def __init__(self, settings: Settings, cooldown_s: int = 900, runner=pipeline.run) -> None:
        self.settings = settings
        self.cooldown_s = cooldown_s
        self.runner = runner
        self.lock = threading.Lock()
        self.last_run: dict[str, float] = {}
        self.counters: dict[tuple[str, str], int] = {}
        self.last_duration = 0.0

    def key(self, alerts: list[Alert]) -> str:
        return ",".join(sorted({a.name for a in alerts}))

    def submit(self, alerts: list[Alert]) -> str:
        if not alerts:
            return "ignored: no firing alert"
        key = self.key(alerts)
        now = time.monotonic()
        if now - self.last_run.get(key, -1e9) < self.cooldown_s:
            return f"ignored: {key} diagnosed less than {self.cooldown_s} s ago"
        self.last_run[key] = now
        threading.Thread(target=self._run, args=(alerts,), daemon=True).start()
        return f"accepted: {key}"

    def _run(self, alerts: list[Alert]) -> None:
        with self.lock:
            earliest = min((a.starts_at for a in alerts if a.starts_at), default=None)
            since = timedelta(minutes=15)
            if earliest is not None:
                since = max(since, datetime.now(UTC) - earliest + timedelta(minutes=5))
            try:
                outcome = self.runner(self.settings, since=min(since, timedelta(hours=2)), alerts=alerts)
                engine = outcome.diagnosis.engine.split(":")[0]
                self._count(engine, outcome.diagnosis.category.value)
                self.last_duration = outcome.duration_s
                log.info("diagnosis written to %s", outcome.report_path)
            except Exception:
                self._count("error", "error")
                log.exception("diagnosis failed")

    def _count(self, engine: str, category: str) -> None:
        self.counters[(engine, category)] = self.counters.get((engine, category), 0) + 1

    def metrics(self) -> str:
        lines = [
            "# HELP aiops_diagnoses_total Diagnoses produced, by engine and category.",
            "# TYPE aiops_diagnoses_total counter",
        ]
        lines += [
            f'aiops_diagnoses_total{{engine="{e}",category="{c}"}} {n}' for (e, c), n in sorted(self.counters.items())
        ]
        lines += [
            "# HELP aiops_last_diagnosis_duration_seconds Duration of the last diagnosis.",
            "# TYPE aiops_last_diagnosis_duration_seconds gauge",
            f"aiops_last_diagnosis_duration_seconds {self.last_duration:.3f}",
        ]
        return "\n".join(lines) + "\n"


def make_handler(dispatcher: Dispatcher) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "aiops/0.1"

        def _send(self, code: int, body: str, ctype: str = "text/plain; charset=utf-8") -> None:
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.path == "/healthz":
                self._send(200, "ok\n")
            elif self.path == "/metrics":
                self._send(200, dispatcher.metrics(), "text/plain; version=0.0.4")
            else:
                self._send(404, "not found\n")

        def do_POST(self) -> None:
            if self.path != "/alertmanager":
                self._send(404, "not found\n")
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                self._send(400, "bad request\n")
                return
            try:
                payload = json.loads(self.rfile.read(length))
            except json.JSONDecodeError:
                self._send(400, "invalid json\n")
                return
            self._send(202, dispatcher.submit(parse_alertmanager(payload)) + "\n")

        def log_message(self, fmt: str, *args) -> None:
            log.info("%s %s", self.address_string(), fmt % args)

    return Handler


def serve(settings: Settings, listen: str) -> None:
    host, _, port = listen.rpartition(":")
    httpd = ThreadingHTTPServer((host or "127.0.0.1", int(port)), make_handler(Dispatcher(settings)))
    log.info("listening on %s", listen)
    httpd.serve_forever()
