"""Rule-based analyzer: offline baseline and fallback (no LLM, no cost).

It recognises the five benchmark scenarios (AI-07) from log patterns and
metrics, cites the matching lines, and is used when no API key is set,
when the daily LLM budget is spent, or when the LLM call fails.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from aiops.models import Action, Category, Confidence, Diagnosis, Evidence, IncidentContext


@dataclass(frozen=True)
class Rule:
    category: Category
    patterns: tuple[re.Pattern[str], ...]
    cause: str
    actions: tuple[Action, ...]


RULES: tuple[Rule, ...] = (
    Rule(
        Category.DISK_FULL,
        (re.compile(r"No space left on device|could not extend file|could not write"),),
        "A filesystem is full: PostgreSQL or Odoo cannot write new data.",
        (
            Action(
                description="Find what filled the disk",
                command="sudo du -xh / --max-depth=2 | sort -h | tail -20",
                risk="low",
            ),
            Action(
                description="Free space by removing the offending file or old backups, then check PostgreSQL recovered",
                command="df -h && sudo journalctl -u postgresql --since -15min",
                risk="medium",
            ),
        ),
    ),
    Rule(
        Category.CONNECTION_SATURATION,
        (re.compile(r"too many clients already|remaining connection slots are reserved|connection pool is full"),),
        "PostgreSQL max_connections is exhausted: new ERP requests cannot get a connection.",
        (
            Action(
                description="List connections by application and state",
                command=(
                    'sudo -u postgres psql -c "SELECT application_name, state, count(*) '
                    'FROM pg_stat_activity GROUP BY 1,2 ORDER BY 3 DESC"'
                ),
                risk="low",
            ),
            Action(
                description="Terminate the idle connections of the non-ERP client that leaks them",
                command=(
                    'sudo -u postgres psql -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity '
                    "WHERE application_name = '<client>' AND state = 'idle'\""
                ),
                risk="medium",
            ),
        ),
    ),
    Rule(
        Category.LOCK_CONTENTION,
        (
            re.compile(
                r"still waiting for \w+Lock|Process holding the lock|deadlock detected"
                r"|lock timeout|canceling statement due to lock"
            ),
        ),
        "A long transaction holds a row or table lock; ERP workers wait on it and requests time out.",
        (
            Action(
                description="Identify the blocking backend and its query",
                command=(
                    'sudo -u postgres psql -d erp -c "SELECT pid, application_name, state, '
                    "now()-xact_start AS age, left(query,120) FROM pg_stat_activity "
                    'WHERE pid = ANY(pg_blocking_pids(<waiting pid>))"'
                ),
                risk="low",
            ),
            Action(
                description="If the blocker is not a legitimate job, end it",
                command='sudo -u postgres psql -c "SELECT pg_terminate_backend(<blocking pid>)"',
                risk="medium",
            ),
        ),
    ),
    Rule(
        Category.TLS_CERTIFICATE,
        (
            re.compile(
                r"certificate (has )?expired|alert (bad|unknown) certificate|certificate unknown"
                r"|SSL_do_handshake\(\) failed|certificate verify failed",
                re.IGNORECASE,
            ),
        ),
        "The TLS certificate served by Nginx is expired or invalid: clients refuse the connection.",
        (
            Action(
                description="Check the certificate served",
                command=(
                    "echo | openssl s_client -connect erp.anasoufkir.com:443 2>/dev/null | openssl x509 -noout -dates"
                ),
                risk="low",
            ),
            Action(
                description="Renew it and reload Nginx",
                command="sudo certbot renew --force-renewal && sudo systemctl reload nginx",
                risk="low",
            ),
        ),
    ),
    Rule(
        Category.APPLICATION_ERROR,
        (
            re.compile(
                r"Traceback|Failed to load registry|ParseError|ValueError|KeyError|AttributeError"
                r"|psycopg2\.errors\.\w+|odoo\.exceptions"
            ),
        ),
        "An Odoo module raises an error: requests that load it fail with HTTP 500.",
        (
            Action(
                description="Read the full traceback of the worker",
                command="docker logs --since 15m erp 2>&1 | grep -A30 Traceback | head -80",
                risk="low",
            ),
            Action(
                description="Roll back to the previous release if the error appeared after a deployment",
                command="make rollback",
                risk="medium",
            ),
        ),
    ),
)


def _metric_hints(ctx: IncidentContext) -> list[tuple[Category, str]]:
    hints: list[tuple[Category, str]] = []
    disk = ctx.metric("disk_free_ratio_min")
    if disk is not None and disk < 0.05:
        hints.append((Category.DISK_FULL, f"disk_free_ratio_min={disk:.3f}"))
    conn = ctx.metric("pg_connections_ratio")
    if conn is not None and conn > 0.9:
        hints.append((Category.CONNECTION_SATURATION, f"pg_connections_ratio={conn:.2f}"))
    idle = ctx.metric("pg_idle_in_tx_max_s")
    if idle is not None and idle > 120:
        hints.append((Category.LOCK_CONTENTION, f"pg_idle_in_tx_max_s={idle:.0f}"))
    tls = ctx.metric("tls_days_left")
    if tls is not None and tls < 0:
        hints.append((Category.TLS_CERTIFICATE, f"tls_days_left={tls:.1f}"))
    if any(b.wait_event_type == "Lock" for b in ctx.backends):
        hints.append((Category.LOCK_CONTENTION, "pg_stat_activity shows backends waiting on Lock"))
    return hints


def _line_weights(ctx: IncidentContext) -> dict[str, float]:
    """Weight of each rendered line: grows with its repeat count (logarithmically, so one
    noisy burst cannot drown everything else) and halves for every ``half_life`` between
    its latest occurrence and the end of the window. The analyzer explains what is
    failing now: a line left by an earlier incident fades out instead of winning."""
    window = (ctx.end - ctx.start).total_seconds()
    half_life = max(60.0, window / 10)
    stamps = {line.ref: line.timestamp for line in ctx.logs if line.ref}
    weights: dict[str, float] = {}
    for ref in ctx.rendered:
        count = max(ctx.repeats.get(ref, 1), 1)
        seen = ctx.last_seen.get(ref) or stamps.get(ref)
        age = max((ctx.end - seen).total_seconds(), 0.0) if seen else window
        weights[ref] = (1.0 + math.log2(count)) * 0.5 ** (age / half_life)
    return weights


def analyze(ctx: IncidentContext) -> Diagnosis:
    scores: dict[Category, list[Evidence]] = {}
    weight: dict[Category, float] = {}
    line_weights = _line_weights(ctx)
    for rule in RULES:
        for ref, text in ctx.rendered.items():
            for pattern in rule.patterns:
                match = pattern.search(text)
                if match:
                    quote = text[max(0, match.start() - 40) : match.end() + 60].strip()
                    scores.setdefault(rule.category, []).append(
                        Evidence(ref=ref, quote=quote, why=f"matches the {rule.category.value} signature")
                    )
                    weight[rule.category] = weight.get(rule.category, 0.0) + line_weights.get(ref, 1.0)
                    break
    hints = _metric_hints(ctx)
    for category, _ in hints:
        scores.setdefault(category, [])

    if not scores:
        return Diagnosis(
            category=Category.UNKNOWN,
            probable_cause="No known failure signature in the collected logs and metrics.",
            confidence=Confidence.LOW,
            evidence=[],
            correlated_pids=[],
            recommended_actions=[
                Action(
                    description="Widen the window and inspect the dashboards",
                    command="aiops diagnose --since 1h",
                    risk="low",
                )
            ],
            engine="rules",
        )

    # Score = weighted matching lines + metric hints; on a tie, rule order encodes
    # priority (a full disk explains lock errors, not the reverse).
    order = [rule.category for rule in RULES]
    hint_count = {c: sum(1 for h, _ in hints if h == c) for c in scores}
    best = max(
        scores,
        key=lambda c: (weight.get(c, 0.0) + 3 * hint_count[c], -order.index(c) if c in order else -99),
    )
    rule = next(r for r in RULES if r.category == best)
    evidence = scores[best][:5]
    confidence = Confidence.HIGH if evidence and hint_count[best] else Confidence.MEDIUM if evidence else Confidence.LOW
    pids = sorted(
        {c.odoo_pid for c in ctx.correlations if c.odoo_pid} | {p for c in ctx.correlations for p in c.blocking_pids}
    )
    notes = [f"metric: {text}" for category, text in hints if category == best]
    return Diagnosis(
        category=best,
        probable_cause=rule.cause,
        confidence=confidence,
        evidence=evidence,
        correlated_pids=pids[:10],
        recommended_actions=list(rule.actions),
        engine="rules",
        guardrail_notes=notes,
    )
