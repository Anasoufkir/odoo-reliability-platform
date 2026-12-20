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
