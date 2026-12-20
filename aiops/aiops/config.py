"""Settings read from the environment (never from the repository)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


@dataclass(frozen=True)
class Settings:
    env: str = field(default_factory=lambda: _env("AIOPS_ENV", "demo"))
    loki_url: str = field(default_factory=lambda: _env("AIOPS_LOKI_URL", "http://127.0.0.1:3100"))
    prometheus_url: str = field(default_factory=lambda: _env("AIOPS_PROMETHEUS_URL", "http://127.0.0.1:9090"))
    pg_dsn: str = field(default_factory=lambda: _env("AIOPS_PG_DSN"))
    incidents_dir: Path = field(default_factory=lambda: Path(_env("AIOPS_INCIDENTS_DIR", "incidents")))
    model: str = field(default_factory=lambda: _env("AIOPS_MODEL", "claude-opus-5-5"))
    effort: str = field(default_factory=lambda: _env("AIOPS_EFFORT", "medium"))
    max_diagnoses_per_day: int = field(default_factory=lambda: int(_env("AIOPS_MAX_DIAGNOSES_PER_DAY", "20")))
    # Hard monthly cap on LLM spend, estimated from the token usage the API
    # returns (cahier des charges: LLM < 5 EUR per month).
    monthly_budget_usd: float = field(default_factory=lambda: float(_env("AIOPS_MONTHLY_BUDGET_USD", "5")))
    max_context_lines: int = field(default_factory=lambda: int(_env("AIOPS_MAX_CONTEXT_LINES", "120")))
    grafana_url: str = field(default_factory=lambda: _env("AIOPS_GRAFANA_URL"))
    grafana_token: str = field(default_factory=lambda: _env("AIOPS_GRAFANA_TOKEN"))
    chat_webhook_url: str = field(default_factory=lambda: _env("AIOPS_CHAT_WEBHOOK_URL"))
    http_timeout: float = 10.0

    @property
    def llm_enabled(self) -> bool:
        """An API key, an auth token or a profile from `ant auth login` enables the LLM."""
        return (
            bool(_env("ANTHROPIC_API_KEY") or _env("ANTHROPIC_AUTH_TOKEN") or _env("ANTHROPIC_PROFILE"))
            and _env("AIOPS_DISABLE_LLM") != "1"
        )
