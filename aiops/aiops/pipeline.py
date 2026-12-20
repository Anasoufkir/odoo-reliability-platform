"""End-to-end diagnosis: collect -> correlate -> reduce -> analyze -> guard -> report."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aiops import context as ctxmod
from aiops import guardrails, report, rules
from aiops.budget import Budget
from aiops.collectors.loki import LokiClient
from aiops.collectors.prometheus import PrometheusClient
from aiops.config import Settings
from aiops.correlate import correlate
from aiops.llm import LlmAnalyzer, LlmUnavailable
from aiops.models import Alert, Diagnosis, IncidentContext

log = logging.getLogger("aiops")


@dataclass
class Outcome:
    diagnosis: Diagnosis
    context: IncidentContext
    report_path: Path | None
    duration_s: float
    context_text: str


def collect(settings: Settings, start: datetime, end: datetime, alerts: list[Alert]) -> IncidentContext:
    ctx = IncidentContext(start=start, end=end, env=settings.env, alerts=list(alerts))
    try:
        ctx.logs = LokiClient(settings.loki_url, settings.http_timeout).incident_logs(start, end)
    except Exception as exc:  # noqa: BLE001 - a missing source must not stop the diagnosis
        ctx.collection_errors.append(f"loki: {exc}")
    try:
        prom = PrometheusClient(settings.prometheus_url, settings.http_timeout)
        ctx.metrics = prom.snapshot(end)
        if not ctx.alerts:
            ctx.alerts = prom.firing_alerts()
    except Exception as exc:  # noqa: BLE001
        ctx.collection_errors.append(f"prometheus: {exc}")
    if settings.pg_dsn:
        try:
            from aiops.collectors.postgres import snapshot

            ctx.backends = snapshot(settings.pg_dsn)
        except Exception as exc:  # noqa: BLE001
            ctx.collection_errors.append(f"postgresql: {exc}")
    return ctx


def analyze(
    ctx: IncidentContext,
    settings: Settings,
    use_llm: bool = True,
    llm_factory: Callable[[Settings], LlmAnalyzer] = LlmAnalyzer,
) -> tuple[Diagnosis, str]:
    correlate(ctx)
    picked = ctxmod.assign_refs(ctx, settings.max_context_lines)
    text = ctxmod.render(ctx, picked)

    diagnosis: Diagnosis | None = None
    if use_llm and settings.llm_enabled:
        budget = Budget(
            settings.incidents_dir / ".llm-budget.json", settings.max_diagnoses_per_day, settings.monthly_budget_usd
        )
        ok, why = budget.allowed()
        if ok:
            try:
                result = llm_factory(settings).analyze(text)
                budget.record(result.cost_usd)
                diagnosis = result.diagnosis
                log.info(
                    "LLM diagnosis: %s tokens in, %s out, %.4f USD",
                    result.input_tokens,
                    result.output_tokens,
                    result.cost_usd,
                )
            except LlmUnavailable as exc:
                log.warning("LLM unavailable, falling back to rules: %s", exc)
                ctx.collection_errors.append(f"llm: {exc} (rule-based fallback used)")
        else:
            ctx.collection_errors.append(f"llm skipped: {why} (rule-based fallback used)")
    if diagnosis is None:
        diagnosis = rules.analyze(ctx)
    return guardrails.apply(diagnosis, ctx), text


def run(
    settings: Settings,
    since: timedelta,
    alerts: list[Alert] | None = None,
    use_llm: bool = True,
    notify: bool = True,
    end: datetime | None = None,
) -> Outcome:
    started = time.monotonic()
    end = end or datetime.now(UTC)
    ctx = collect(settings, end - since, end, alerts or [])
    diagnosis, text = analyze(ctx, settings, use_llm=use_llm)
    duration = time.monotonic() - started
    title = ", ".join(a.name for a in ctx.alerts) or "manual diagnosis"
    content = report.render_markdown(diagnosis, ctx, duration, title)
    path = report.write_markdown(settings.incidents_dir, content, title, end)
    if notify:
        try:
            report.post_chat(settings.chat_webhook_url, report.chat_text(diagnosis, title, path), settings.http_timeout)
        except Exception as exc:  # noqa: BLE001
            log.warning("chat notification failed: %s", exc)
        try:
            report.annotate_grafana(settings.grafana_url, settings.grafana_token, diagnosis, ctx, settings.http_timeout)
        except Exception as exc:  # noqa: BLE001
            log.warning("Grafana annotation failed: %s", exc)
    return Outcome(diagnosis=diagnosis, context=ctx, report_path=path, duration_s=duration, context_text=text)
