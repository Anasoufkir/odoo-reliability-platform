from aiops import context as ctxmod
from aiops.correlate import correlate, enrich
from aiops.models import LogLine
from tests.conftest import START, make_context


def test_enrich_parses_postgres_prefix():
    line = enrich(
        LogLine(
            "postgresql",
            START,
            "2026-12-20 18:00:12.450 UTC [4242] odoo@erp app=odoo-87 LOG:  process 4242 still waiting",
        )
    )
    assert line.pid == 4242
    assert line.level == "LOG"
    assert line.labels["app"] == "odoo-87"


def test_enrich_parses_odoo_prefix():
    line = enrich(LogLine("erp", START, "2026-12-20 18:02:11,530 87 ERROR erp odoo.http: boom"))
    assert line.pid == 87 and line.level == "ERROR"


def test_lock_chain_worker_backend_blocker():
    ctx = make_context("lock")
    ctxmod.assign_refs(ctx, 50)
    correlations = correlate(ctx)
    chain = next(c for c in correlations if c.odoo_pid == 87)
    assert 4242 in chain.backend_pids
    assert chain.blocking_pids == [4100]
    assert "blocked by 4100 (psql)" in chain.summary
