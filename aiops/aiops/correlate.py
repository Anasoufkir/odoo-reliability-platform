"""PID correlation (AI-03).

Odoo logs carry the worker PID; Odoo names its PostgreSQL connections
``odoo-<worker pid>`` (application_name); PostgreSQL logs carry the
backend PID and ``app=<application_name>``. This rebuilds the flow
request -> worker -> SQL backend -> error, and follows lock waits to the
blocking backend.
"""

from __future__ import annotations

import re
from collections import defaultdict

from aiops.models import Correlation, IncidentContext, LogLine

PG_PREFIX = re.compile(r"\[(?P<pid>\d+)\] (?:(?P<user>\S+)@(?P<db>\S+) app=(?P<app>\S*) )?(?P<level>[A-Z]+\d?):")
ODOO_PREFIX = re.compile(r"^\S+ \S+ (?P<pid>\d+) (?P<level>[A-Z]+) (?P<db>\S+) (?P<logger>[^:]+):")
WAITING_FOR = re.compile(r"process (?P<waiter>\d+) still waiting for (?P<lock>\w+) on .*?after [\d.]+ ms")
BLOCKED_BY = re.compile(r"Process(?:es)? holding the lock: (?P<holders>[\d, ]+)\.")
ODOO_APP = re.compile(r"^odoo-(\d+)$")


def enrich(line: LogLine) -> LogLine:
    """Fill pid/level from the raw text when Loki labels are missing."""
    if line.service == "postgresql":
        match = PG_PREFIX.search(line.text)
        if match:
            line.pid = line.pid or int(match["pid"])
            line.level = line.level or match["level"]
            if match["app"]:
                line.labels.setdefault("app", match["app"])
    elif line.service == "erp":
        match = ODOO_PREFIX.search(line.text)
        if match:
            line.pid = line.pid or int(match["pid"])
            line.level = line.level or match["level"]
            line.labels.setdefault("logger", match["logger"])
    return line


def backend_to_worker(ctx: IncidentContext) -> dict[int, int]:
    """Map PostgreSQL backend PID -> Odoo worker PID."""
    mapping: dict[int, int] = {}
    for backend in ctx.backends:
        if backend.odoo_pid is not None:
            mapping[backend.pid] = backend.odoo_pid
    for line in ctx.logs:
        if line.service != "postgresql" or line.pid is None:
            continue
        match = ODOO_APP.match(line.labels.get("app", ""))
        if match:
            mapping[line.pid] = int(match.group(1))
    return mapping


def correlate(ctx: IncidentContext) -> list[Correlation]:
    for line in ctx.logs:
        enrich(line)

    b2w = backend_to_worker(ctx)
    blockers: dict[int, set[int]] = defaultdict(set)
    for backend in ctx.backends:
        for holder in backend.blocked_by:
            blockers[backend.pid].add(holder)
    # "still waiting" (LOG) and "Process holding the lock" (DETAIL) are
    # two lines emitted by the same backend: pair them by backend PID.
    waiting_by_backend: dict[int, int] = {}
    for line in ctx.logs:
        if line.service != "postgresql":
            continue
        waiting = WAITING_FOR.search(line.text)
        if waiting:
            waiter = int(waiting["waiter"])
            waiting_by_backend[line.pid or waiter] = waiter
            blockers.setdefault(waiter, set())
        holders = BLOCKED_BY.search(line.text)
        if holders:
            waiter = waiting_by_backend.get(line.pid or -1, line.pid or -1)
            for holder_id in holders["holders"].replace(" ", "").split(","):
                if holder_id.isdigit():
                    blockers.setdefault(waiter, set()).add(int(holder_id))

    refs_by_worker: dict[int | None, list[str]] = defaultdict(list)
    backends_by_worker: dict[int | None, set[int]] = defaultdict(set)
    for line in ctx.logs:
        if line.service == "erp" and line.pid is not None:
            refs_by_worker[line.pid].append(line.ref)
        elif line.service == "postgresql" and line.pid is not None:
            worker = b2w.get(line.pid)
            refs_by_worker[worker].append(line.ref)
            backends_by_worker[worker].add(line.pid)
    for backend_pid, worker in b2w.items():
        backends_by_worker[worker].add(backend_pid)

    correlations: list[Correlation] = []
    for worker in sorted(set(refs_by_worker) | set(backends_by_worker), key=lambda w: (w is None, w or 0)):
        backend_pids = sorted(backends_by_worker.get(worker, set()))
        blocking = sorted({h for b in backend_pids for h in blockers.get(b, set())})
        refs = [r for r in refs_by_worker.get(worker, []) if r]
        if not refs and not blocking:
            continue
        parts = []
        parts.append(f"Odoo worker {worker}" if worker is not None else "No Odoo worker identified")
        if backend_pids:
            parts.append(f"PostgreSQL backend(s) {', '.join(map(str, backend_pids))}")
        if blocking:
            holder_desc = []
            for holder in blocking:
                owner = b2w.get(holder)
                app = next((b.application_name for b in ctx.backends if b.pid == holder), "")
                holder_desc.append(
                    f"{holder} (worker {owner})" if owner else f"{holder} ({app or 'not an Odoo worker'})"
                )
            parts.append("blocked by " + ", ".join(holder_desc))
        correlations.append(
            Correlation(
                odoo_pid=worker,
                backend_pids=backend_pids,
                blocking_pids=blocking,
                evidence_refs=refs[:20],
                summary=" -> ".join(parts),
            )
        )
    ctx.correlations = correlations
    return correlations
