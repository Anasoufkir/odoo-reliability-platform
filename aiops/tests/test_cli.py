from datetime import UTC, datetime, timedelta

from aiops.cli import SCENARIO_LEAD, diagnosis_window

NOW = datetime(2026, 12, 20, 23, 1, 47, tzinfo=UTC)


def test_window_starts_at_the_scenario_marker():
    """Real local run: module-error started at 23:01:36, the previous scenario's
    errors at 23:01:06 must stay out of the window."""
    started = datetime(2026, 12, 20, 23, 1, 36, tzinfo=UTC)
    window = diagnosis_window(timedelta(minutes=10), started, NOW)
    assert window == timedelta(seconds=11) + SCENARIO_LEAD
    assert NOW - window > datetime(2026, 12, 20, 23, 1, 6, tzinfo=UTC)


def test_window_without_marker_uses_since():
    assert diagnosis_window(timedelta(minutes=10), None, NOW) == timedelta(minutes=10)


def test_window_never_grows_beyond_since():
    started = NOW - timedelta(hours=2)
    assert diagnosis_window(timedelta(minutes=10), started, NOW) == timedelta(minutes=10)


def test_marker_in_the_future_is_ignored():
    assert diagnosis_window(timedelta(minutes=10), NOW + timedelta(minutes=1), NOW) == timedelta(minutes=10)
