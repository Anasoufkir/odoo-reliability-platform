"""Build the reduced, numbered context sent to the analyzer (AI-04).

Every log line gets a stable reference (L001...). Analyzers must cite
these references; guardrails check the citations against the real lines.
"""

from __future__ import annotations

import re
from collections import OrderedDict
from datetime import datetime

from aiops.anonymize import Anonymizer
from aiops.models import IncidentContext, LogLine

_VOLATILE = re.compile(r"\d+")


def _signature(line: LogLine) -> str:
    body = line.text.split(":", 3)[-1] if line.service in {"erp", "postgresql"} else line.text
    return f"{line.service}|{_VOLATILE.sub('#', body)[:160]}"


def select_lines(lines: list[LogLine], max_lines: int) -> list[tuple[LogLine, int]]:
    """Deduplicate repeated messages and keep the most severe first."""
    groups: OrderedDict[str, list[LogLine]] = OrderedDict()
    for line in lines:
        groups.setdefault(_signature(line), []).append(line)
    weight = {"PANIC": 0, "FATAL": 0, "CRITICAL": 0, "ERROR": 1, "DETAIL": 2, "WARNING": 3, "LOG": 3}
    ordered = sorted(groups.values(), key=lambda g: (weight.get(g[0].level, 4), g[0].timestamp))
    picked = [(group[0], len(group)) for group in ordered[:max_lines]]
    picked.sort(key=lambda item: item[0].timestamp)
    return picked


def assign_refs(ctx: IncidentContext, max_lines: int) -> list[tuple[LogLine, int]]:
    picked = select_lines(ctx.logs, max_lines)
    latest: dict[str, datetime] = {}
    for line in ctx.logs:
        key = _signature(line)
        if key not in latest or line.timestamp > latest[key]:
            latest[key] = line.timestamp
    for index, (line, _) in enumerate(picked, start=1):
        line.ref = f"L{index:03d}"
        ctx.last_seen[line.ref] = latest[_signature(line)]
    kept = {id(line) for line, _ in picked}
    ctx.logs = [line for line in ctx.logs if id(line) in kept]
    return picked


def render(ctx: IncidentContext, picked: list[tuple[LogLine, int]], anonymize: Anonymizer | None = None) -> str:
    anon = anonymize or Anonymizer()
    out: list[str] = []
    out.append(f"# Incident window\n{ctx.start.isoformat()} -> {ctx.end.isoformat()} (env {ctx.env})")

    out.append("\n# Firing alerts")
    out.extend(f"- {a.name} severity={a.severity} {anon(a.summary)}".rstrip() for a in ctx.alerts)
    if not ctx.alerts:
        out.append("- none reported")

    out.append("\n# Metrics at the end of the window")
    out.extend(f"- {m.name} = {m.value:.4g}" for m in ctx.metrics)
    if not ctx.metrics:
        out.append("- unavailable")

    out.append("\n# PostgreSQL backends (pg_stat_activity, non-idle or waiting)")
    for b in ctx.backends:
        out.append(
            f"- backend {b.pid} app={b.application_name or '-'} state={b.state} "
            f"wait={b.wait_event_type or '-'}/{b.wait_event or '-'} xact_age_s={b.xact_age_s or 0:.0f} "
            f"blocked_by={b.blocked_by or '[]'} query={anon(b.query)[:200]}"
        )
    if not ctx.backends:
        out.append("- none or unavailable")

    out.append("\n# PID correlations (request -> worker -> SQL backend -> error)")
    out.extend(f"- {c.summary} [lines: {', '.join(c.evidence_refs[:10])}]" for c in ctx.correlations)
    if not ctx.correlations:
        out.append("- none found")

    out.append("\n# Log lines (cite them by reference)")
    for line, count in picked:
        repeat = f" (x{count})" if count > 1 else ""
        pid = f" pid={line.pid}" if line.pid else ""
        text = anon(line.text)[:400]
        ctx.rendered[line.ref] = text
        ctx.repeats[line.ref] = count
        out.append(f"{line.ref} [{line.service}{pid} {line.level or '-'}]{repeat} {text}")

    if ctx.collection_errors:
        out.append("\n# Collection errors")
        out.extend(f"- {e}" for e in ctx.collection_errors)
    return "\n".join(out)
