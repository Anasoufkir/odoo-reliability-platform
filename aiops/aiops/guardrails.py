"""Guardrails on analyzer output (AI-05).

* Every evidence item must cite a line that exists in the context, and
  its quote must appear verbatim in that line; otherwise it is dropped.
* A diagnosis without any valid evidence is downgraded to low confidence.
* Actions are recommendations: nothing in this package executes them.
  Commands that look destructive are flagged as high risk.
"""

from __future__ import annotations

import re

from aiops.models import Confidence, Diagnosis, IncidentContext

_DESTRUCTIVE = re.compile(
    r"(?i)\b(rm\s+-rf|drop\s+(table|database)|truncate|mkfs|dd\s+if=|terminate|kill\s+-9|delete\s+from)\b"
)
_WS = re.compile(r"\s+")


def _norm(text: str) -> str:
    return _WS.sub(" ", text).strip().lower()


def apply(diagnosis: Diagnosis, ctx: IncidentContext) -> Diagnosis:
    notes = list(diagnosis.guardrail_notes)
    valid = []
    for item in diagnosis.evidence:
        line = ctx.rendered.get(item.ref)
        if line is None:
            notes.append(f"dropped evidence {item.ref}: no such line in the context")
            continue
        if not item.quote or _norm(item.quote) not in _norm(line):
            notes.append(f"dropped evidence {item.ref}: quote not found verbatim in the line")
            continue
        valid.append(item)

    confidence = diagnosis.confidence
    if not valid and confidence != Confidence.LOW:
        notes.append("confidence set to low: no claim is backed by a real log line")
        confidence = Confidence.LOW

    actions = []
    for action in diagnosis.recommended_actions:
        if _DESTRUCTIVE.search(action.command) and action.risk != "high":
            notes.append(f"risk raised to high for: {action.command[:60]}")
            action = action.model_copy(update={"risk": "high"})
        actions.append(action)

    known_pids = (
        {line.pid for line in ctx.logs if line.pid}
        | {b.pid for b in ctx.backends}
        | {b.odoo_pid for b in ctx.backends if b.odoo_pid}
    )
    pids = [pid for pid in diagnosis.correlated_pids if pid in known_pids]
    if len(pids) != len(diagnosis.correlated_pids):
        notes.append("removed PIDs that do not appear in the context")

    return diagnosis.model_copy(
        update={
            "evidence": valid,
            "confidence": confidence,
            "recommended_actions": actions,
            "correlated_pids": pids,
            "guardrail_notes": notes,
        }
    )
