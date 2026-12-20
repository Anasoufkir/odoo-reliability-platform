from datetime import UTC, datetime

from aiops import context as ctxmod
from aiops import guardrails, report, rules
from aiops.correlate import correlate
from tests.conftest import make_context


def test_markdown_report_cites_real_lines(tmp_path):
    ctx = make_context("lock")
    correlate(ctx)
    ctxmod.render(ctx, ctxmod.assign_refs(ctx, 50))
    diagnosis = guardrails.apply(rules.analyze(ctx), ctx)
    content = report.render_markdown(diagnosis, ctx, 2.5, "PostgresIdleInTransaction")
    assert "lock_contention" in content
    assert "still waiting for ShareLock" in content
    assert "not executed" in content
    path = report.write_markdown(tmp_path, content, "PostgresIdleInTransaction", datetime(2026, 12, 20, tzinfo=UTC))
    assert path.name == "20261220T000000Z-postgresidleintransaction.md"
