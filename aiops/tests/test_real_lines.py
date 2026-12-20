"""Lines captured from a real PostgreSQL 16 / Odoo 18 run (local Docker test of
the lock and module-error scenarios, 2026-12-20), to keep the regexes honest."""

from aiops.correlate import BLOCKED_BY, WAITING_FOR

REAL_WAIT = (
    "2026-12-20 19:43:01.048 UTC [103] LOG:  process 103 still waiting for AccessShareLock "
    "on relation 16515 of database 16389 after 1000.096 ms at character 30"
)
REAL_DETAIL = "2026-12-20 19:43:01.048 UTC [103] DETAIL:  Process holding the lock: 113. Wait queue: 103."


def test_real_lock_wait_line():
    match = WAITING_FOR.search(REAL_WAIT)
    assert match is not None
    assert match["waiter"] == "103" and match["lock"] == "AccessShareLock"


def test_real_lock_holder_line():
    match = BLOCKED_BY.search(REAL_DETAIL)
    assert match is not None
    assert match["holders"].strip() == "113"
