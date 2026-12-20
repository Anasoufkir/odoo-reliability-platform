from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from aiops.config import Settings
from aiops.models import IncidentContext, LogLine, MetricSample, PgBackend

FIXTURES = Path(__file__).parent / "fixtures"
START = datetime(2026, 12, 20, 17, 55, tzinfo=UTC)
END = datetime(2026, 12, 20, 18, 45, tzinfo=UTC)

METRICS = {
    "lock": {"pg_idle_in_tx_max_s": 300.0, "latency_p95_s": 60.0},
    "disk-full": {"disk_free_ratio_min": 0.001},
    "connections": {"pg_connections_ratio": 0.99},
    "module-error": {"odoo_errors_per_s": 0.5, "http_5xx_ratio_5m": 0.3},
    "cert-expired": {"tls_days_left": -1.5, "probe_success": 0.0},
}


def load_lines(name: str) -> list[LogLine]:
    lines = []
    for index, raw in enumerate((FIXTURES / f"{name}.log").read_text().splitlines()):
        service, text = raw.split("|", 1)
        lines.append(
            LogLine(service=service, timestamp=START.replace(second=index % 60, minute=56 + index // 60), text=text)
        )
    return lines


def make_context(name: str) -> IncidentContext:
    ctx = IncidentContext(start=START, end=END, env="test", logs=load_lines(name))
    ctx.metrics = [MetricSample(name=k, value=v) for k, v in METRICS[name].items()]
    if name == "lock":
        ctx.backends = [
            PgBackend(
                4100,
                "psql",
                "idle in transaction",
                "Client",
                "ClientRead",
                300.0,
                "SELECT * FROM res_partner WHERE id = 1 FOR UPDATE",
                [],
            ),
            PgBackend(
                4242,
                "odoo-87",
                "active",
                "Lock",
                "transactionid",
                120.0,
                "UPDATE res_partner SET write_date = '2026-12-20'",
                [4100],
            ),
        ]
    return ctx


@pytest.fixture
def settings(tmp_path, monkeypatch) -> Settings:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("ANTHROPIC_PROFILE", raising=False)
    monkeypatch.delenv("AIOPS_DISABLE_LLM", raising=False)
    monkeypatch.setenv("AIOPS_INCIDENTS_DIR", str(tmp_path / "incidents"))
    return Settings()
