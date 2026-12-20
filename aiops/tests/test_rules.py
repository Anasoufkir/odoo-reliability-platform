import pytest

from aiops import context as ctxmod
from aiops import guardrails, rules
from aiops.correlate import correlate
from aiops.models import Category, Confidence
from tests.conftest import make_context

EXPECTED = {
    "lock": Category.LOCK_CONTENTION,
    "disk-full": Category.DISK_FULL,
    "connections": Category.CONNECTION_SATURATION,
    "module-error": Category.APPLICATION_ERROR,
    "cert-expired": Category.TLS_CERTIFICATE,
}


@pytest.mark.parametrize("scenario", sorted(EXPECTED))
def test_rule_engine_finds_each_benchmark_cause(scenario):
    ctx = make_context(scenario)
    correlate(ctx)
    ctxmod.render(ctx, ctxmod.assign_refs(ctx, 50))
    diagnosis = guardrails.apply(rules.analyze(ctx), ctx)
    assert diagnosis.category == EXPECTED[scenario]
    assert diagnosis.evidence, "every diagnosis must cite real lines"
    assert diagnosis.confidence in (Confidence.HIGH, Confidence.MEDIUM)


def test_unknown_when_nothing_matches():
    ctx = make_context("lock")
    ctx.logs, ctx.metrics, ctx.backends = [], [], []
    ctxmod.render(ctx, ctxmod.assign_refs(ctx, 50))
    diagnosis = guardrails.apply(rules.analyze(ctx), ctx)
    assert diagnosis.category == Category.UNKNOWN
    assert diagnosis.confidence == Confidence.LOW


def test_lock_diagnosis_lists_worker_and_blocker_pids():
    ctx = make_context("lock")
    correlate(ctx)
    ctxmod.render(ctx, ctxmod.assign_refs(ctx, 50))
    diagnosis = guardrails.apply(rules.analyze(ctx), ctx)
    assert 87 in diagnosis.correlated_pids and 4100 in diagnosis.correlated_pids


def test_fresh_error_burst_beats_stale_lock_line(settings):
    """Real local run: a lock line left by the previous scenario must not win
    over twenty fresh tracebacks of the module-error scenario."""
    from datetime import timedelta

    from aiops import pipeline
    from aiops.models import Category, IncidentContext, LogLine

    from .conftest import END, START

    stale = LogLine(
        service="postgresql",
        timestamp=START + timedelta(seconds=10),
        text="LOG:  process 130 still waiting for AccessShareLock on relation 16510 after 1000.074 ms",
        pid=130,
    )
    burst = [
        LogLine(
            service="erp",
            timestamp=END - timedelta(seconds=30 - i),
            text="ERROR erp odoo.http: Exception during request handling. KeyError: 'chaos_missing_field'",
            pid=17,
            level="ERROR",
        )
        for i in range(20)
    ]
    ctx = IncidentContext(start=START, end=END, env="test", logs=[stale, *burst])
    diagnosis, _ = pipeline.analyze(ctx, settings, use_llm=False)
    assert diagnosis.category == Category.APPLICATION_ERROR


TOO_MANY = "sorry, too many clients already"


def test_fresh_tracebacks_beat_older_connection_burst(settings):
    """Real local run (2026-12-20): 64 'too many clients' lines left by the connections
    scenario, last seen two minutes before the end, must not win over the twenty
    tracebacks of the module-error scenario that followed it."""
    from datetime import timedelta

    from aiops import pipeline
    from aiops.models import Category, IncidentContext, LogLine

    from .conftest import END

    rejected = [
        LogLine(
            service="postgresql",
            timestamp=END - timedelta(seconds=150 - i),
            text=f"2026-12-20 23:03:27.965 UTC [{400 + i}] odoo@erp app=[unknown] FATAL:  {TOO_MANY}",
            pid=400 + i,
            level="FATAL",
        )
        for i in range(64)
    ]
    tracebacks = [
        LogLine(
            service="erp",
            timestamp=END - timedelta(seconds=40 - i),
            text="ERROR erp odoo.http: Exception during request handling.\nTraceback (most recent call last):",
            pid=17,
            level="ERROR",
        )
        for i in range(20)
    ]
    # Same ten-minute window as `make local-diagnose`.
    ctx = IncidentContext(start=END - timedelta(minutes=10), end=END, env="test", logs=[*rejected, *tracebacks])
    diagnosis, _ = pipeline.analyze(ctx, settings, use_llm=False)
    assert diagnosis.category == Category.APPLICATION_ERROR


def test_ongoing_burst_keeps_its_weight(settings):
    """A burst that is still going on at the end of the window is not faded out."""
    from datetime import timedelta

    from aiops import pipeline
    from aiops.models import Category, IncidentContext, LogLine

    from .conftest import END, START

    old_traceback = LogLine(
        service="erp",
        timestamp=START + timedelta(seconds=5),
        text="ERROR erp odoo.http: Exception during request handling.\nTraceback (most recent call last):",
        pid=17,
        level="ERROR",
    )
    rejected = [
        LogLine(
            service="postgresql",
            timestamp=END - timedelta(seconds=30 - i),
            text=f"2026-12-20 23:03:27.965 UTC [{400 + i}] odoo@erp app=[unknown] FATAL:  {TOO_MANY}",
            pid=400 + i,
            level="FATAL",
        )
        for i in range(30)
    ]
    ctx = IncidentContext(start=START, end=END, env="test", logs=[old_traceback, *rejected])
    diagnosis, _ = pipeline.analyze(ctx, settings, use_llm=False)
    assert diagnosis.category == Category.CONNECTION_SATURATION
