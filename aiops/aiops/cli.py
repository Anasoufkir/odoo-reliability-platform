"""Command line: aiops diagnose | serve."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aiops import pipeline
from aiops.config import Settings

SCENARIOS = {
    "lock": "lock_contention",
    "disk-full": "disk_full",
    "connections": "connection_saturation",
    "module-error": "application_error",
    "cert-expired": "tls_certificate",
}
CHAOS_STATE_DIR = Path(os.environ.get("AIOPS_CHAOS_STATE_DIR", "/var/lib/erp-chaos"))
# Lines logged just before the scenario marker still belong to it (the fault is
# injected first, then the marker is written).
SCENARIO_LEAD = timedelta(seconds=10)


def parse_duration(text: str) -> timedelta:
    match = re.fullmatch(r"(\d+)([smhd])", text.strip())
    if not match:
        raise argparse.ArgumentTypeError("use a duration such as 30s, 15m, 2h or 1d")
    value, unit = int(match[1]), match[2]
    units = {"s": "seconds", "m": "minutes", "h": "hours", "d": "days"}
    return timedelta(**{units[unit]: value})


def record_benchmark(settings: Settings, scenario: str, outcome: pipeline.Outcome, started_at: datetime | None) -> dict:
    expected = SCENARIOS[scenario]
    found = outcome.diagnosis.category.value
    now = datetime.now(UTC)
    row = {
        "date": now.isoformat(timespec="seconds"),
        "scenario": scenario,
        "expected": expected,
        "found": found,
        "correct": found == expected,
        "confidence": outcome.diagnosis.confidence.value,
        "engine": outcome.diagnosis.engine,
        "time_to_diagnosis_s": round((now - started_at).total_seconds(), 1) if started_at else "",
        "analysis_duration_s": round(outcome.duration_s, 1),
        "report": outcome.report_path.name if outcome.report_path else "",
    }
    path = settings.incidents_dir / "benchmark.csv"
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)
    return row


def scenario_start(scenario: str) -> datetime | None:
    marker = CHAOS_STATE_DIR / f"{scenario}.started"
    if marker.exists():
        return datetime.fromtimestamp(float(marker.read_text().strip()), tz=UTC)
    return None


def diagnosis_window(since: timedelta, started_at: datetime | None, now: datetime) -> timedelta:
    """In benchmark mode the window starts at the scenario, not ``since`` ago:
    leftovers of the previous scenario must not be scored as this incident."""
    if started_at is None or started_at > now:
        return since
    return min(since, now - started_at + SCENARIO_LEAD)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aiops", description="ERP incident diagnosis (recommendations only)")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    diag = sub.add_parser("diagnose", help="diagnose the last N minutes")
    diag.add_argument("--since", type=parse_duration, default=timedelta(minutes=15))
    diag.add_argument("--no-llm", action="store_true", help="use the rule-based analyzer only")
    diag.add_argument("--no-notify", action="store_true", help="do not post to chat or Grafana")
    diag.add_argument(
        "--scenario", choices=sorted(SCENARIOS), help="benchmark mode (AI-07): compare with the expected cause"
    )
    diag.add_argument("--json", action="store_true", help="print the diagnosis as JSON")
    diag.add_argument("--show-context", action="store_true", help="print the anonymised context sent to the analyzer")

    srv = sub.add_parser("serve", help="Alertmanager webhook receiver")
    srv.add_argument("--listen", default="127.0.0.1:9095")

    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    if not args.verbose:
        logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = Settings()

    if args.command == "serve":
        from aiops.server import serve

        serve(settings, args.listen)
        return 0

    started_at = scenario_start(args.scenario) if args.scenario else None
    now = datetime.now(UTC)
    since = diagnosis_window(args.since, started_at, now)
    outcome = pipeline.run(settings, since=since, end=now, use_llm=not args.no_llm, notify=not args.no_notify)
    if args.show_context:
        print(outcome.context_text, file=sys.stderr)
    if args.json:
        print(outcome.diagnosis.model_dump_json(indent=2))
    else:
        d = outcome.diagnosis
        print(f"[{d.category.value} / confidence {d.confidence.value} / {d.engine}] {d.probable_cause}")
        for item in d.evidence:
            print(f"  {item.ref}: {outcome.context.rendered.get(item.ref, '')[:160]}")
        print(f"report: {outcome.report_path} ({outcome.duration_s:.1f} s)")
    if args.scenario:
        row = record_benchmark(settings, args.scenario, outcome, started_at)
        print(json.dumps(row, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
