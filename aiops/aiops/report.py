"""Restitution (AI-06): Markdown file in incidents/, Grafana annotation, chat message."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import httpx

from aiops.models import Diagnosis, IncidentContext


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "incident"


def render_markdown(diagnosis: Diagnosis, ctx: IncidentContext, duration_s: float, title: str) -> str:
    lines = [
        f"# Incident diagnosis: {title}",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Window | {ctx.start.isoformat()} to {ctx.end.isoformat()} |",
        f"| Environment | {ctx.env} |",
        f"| Category | {diagnosis.category.value} |",
        f"| Confidence | {diagnosis.confidence.value} |",
        f"| Engine | {diagnosis.engine} |",
        f"| Diagnosis time | {duration_s:.1f} s |",
        f"| Alerts | {', '.join(a.name for a in ctx.alerts) or 'none'} |",
        "",
        "## Probable cause",
        "",
        diagnosis.probable_cause,
        "",
        "## Evidence (real log lines)",
        "",
    ]
    if diagnosis.evidence:
        for item in diagnosis.evidence:
            line = ctx.rendered.get(item.ref, "")
            lines += [f"- **{item.ref}**: {item.why}", "", f"  ```text\n  {line}\n  ```", ""]
    else:
        lines += ["No verified evidence: treat this diagnosis as a hypothesis.", ""]

    lines += ["## PID correlation", ""]
    lines += [f"- {c.summary}" for c in ctx.correlations] or ["- none found"]
    if diagnosis.correlated_pids:
        lines += ["", f"PIDs in the failure chain: {', '.join(map(str, diagnosis.correlated_pids))}"]

    lines += ["", "## Recommended actions (not executed, human decision required)", ""]
    for index, action in enumerate(diagnosis.recommended_actions, start=1):
        lines.append(f"{index}. {action.description} (risk: {action.risk})")
        if action.command:
            lines += ["", f"    ```bash\n    {action.command}\n    ```", ""]

    if diagnosis.guardrail_notes:
        lines += ["", "## Guardrail notes", ""]
        lines += [f"- {note}" for note in diagnosis.guardrail_notes]
    if ctx.collection_errors:
        lines += ["", "## Collection errors", ""]
        lines += [f"- {error}" for error in ctx.collection_errors]
    return "\n".join(lines) + "\n"


def write_markdown(directory: Path, content: str, title: str, now: datetime) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{now.strftime('%Y%m%dT%H%M%SZ')}-{slug(title)}.md"
    path.write_text(content, encoding="utf-8")
    return path


def chat_text(diagnosis: Diagnosis, title: str, path: Path) -> str:
    first = diagnosis.recommended_actions[0].description if diagnosis.recommended_actions else "see the report"
    refs = ", ".join(e.ref for e in diagnosis.evidence) or "none"
    return (
        f":mag: *AIOps diagnosis* for {title}\n"
        f"*Cause* ({diagnosis.category.value}, confidence {diagnosis.confidence.value}): {diagnosis.probable_cause}\n"
        f"*Evidence*: {refs}\n*First step* (not executed): {first}\n*Report*: {path.name}"
    )


def post_chat(url: str, text: str, timeout: float = 10.0) -> None:
    if url:
        httpx.post(url, json={"text": text}, timeout=timeout).raise_for_status()


def annotate_grafana(
    base_url: str, token: str, diagnosis: Diagnosis, ctx: IncidentContext, timeout: float = 10.0
) -> None:
    if not (base_url and token):
        return
    httpx.post(
        f"{base_url.rstrip('/')}/api/annotations",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "time": int(ctx.start.timestamp() * 1000),
            "timeEnd": int(ctx.end.timestamp() * 1000),
            "tags": ["aiops", diagnosis.category.value, diagnosis.confidence.value],
            "text": f"AIOps: {diagnosis.probable_cause}",
        },
        timeout=timeout,
    ).raise_for_status()
