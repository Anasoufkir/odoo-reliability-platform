from aiops import context as ctxmod
from aiops import guardrails
from aiops.correlate import correlate
from aiops.models import Action, Category, Confidence, Diagnosis, Evidence
from tests.conftest import make_context


def _ctx():
    ctx = make_context("disk-full")
    correlate(ctx)
    ctxmod.render(ctx, ctxmod.assign_refs(ctx, 50))
    return ctx


def _diag(evidence, actions=None, pids=None):
    return Diagnosis(
        category=Category.DISK_FULL,
        probable_cause="disk full",
        confidence=Confidence.HIGH,
        evidence=evidence,
        correlated_pids=pids or [],
        recommended_actions=actions or [],
    )


def test_invented_line_is_dropped_and_confidence_lowered():
    ctx = _ctx()
    out = guardrails.apply(_diag([Evidence(ref="L999", quote="anything", why="x")]), ctx)
    assert out.evidence == []
    assert out.confidence == Confidence.LOW
    assert any("L999" in n for n in out.guardrail_notes)


def test_misquoted_line_is_dropped():
    ctx = _ctx()
    ref = next(iter(ctx.rendered))
    out = guardrails.apply(_diag([Evidence(ref=ref, quote="this text is not in the line", why="x")]), ctx)
    assert out.evidence == []


def test_exact_quote_is_kept():
    ctx = _ctx()
    ref, text = next((r, t) for r, t in ctx.rendered.items() if "No space left" in t)
    out = guardrails.apply(_diag([Evidence(ref=ref, quote="No space left on device", why="x")]), ctx)
    assert [e.ref for e in out.evidence] == [ref]
    assert out.confidence == Confidence.HIGH
    assert "No space left" in text


def test_destructive_command_is_flagged_high_risk():
    ctx = _ctx()
    out = guardrails.apply(
        _diag([], actions=[Action(description="clean", command="sudo rm -rf /var/lib/x", risk="low")]), ctx
    )
    assert out.recommended_actions[0].risk == "high"


def test_unknown_pids_are_removed():
    ctx = _ctx()
    out = guardrails.apply(_diag([], pids=[91, 123456]), ctx)
    assert out.correlated_pids == [91]
