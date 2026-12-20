from types import SimpleNamespace

from aiops.models import Category
from aiops.server import Dispatcher, parse_alertmanager

PAYLOAD = {
    "status": "firing",
    "alerts": [
        {
            "status": "firing",
            "labels": {"alertname": "PostgresIdleInTransaction", "severity": "page"},
            "annotations": {"summary": "idle"},
            "startsAt": "2026-12-20T18:00:00Z",
        },
        {"status": "resolved", "labels": {"alertname": "ErpDown"}},
    ],
}


def test_parse_keeps_firing_alerts_only():
    alerts = parse_alertmanager(PAYLOAD)
    assert [a.name for a in alerts] == ["PostgresIdleInTransaction"]
    assert alerts[0].starts_at.year == 2026


def test_dispatcher_debounces_same_alert_group(settings):
    calls = []

    def runner(_settings, since, alerts):
        calls.append(alerts)
        return SimpleNamespace(
            diagnosis=SimpleNamespace(engine="rules", category=Category.LOCK_CONTENTION),
            duration_s=1.0,
            report_path="x.md",
        )

    dispatcher = Dispatcher(settings, cooldown_s=900, runner=runner)
    alerts = parse_alertmanager(PAYLOAD)
    assert dispatcher.submit(alerts).startswith("accepted")
    assert dispatcher.submit(alerts).startswith("ignored")
    dispatcher._run(alerts)
    assert 'aiops_diagnoses_total{engine="rules",category="lock_contention"}' in dispatcher.metrics()
