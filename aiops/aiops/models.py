"""Data structures shared by collectors, correlation, analyzers and reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


@dataclass
class LogLine:
    service: str
    timestamp: datetime
    text: str
    pid: int | None = None
    level: str = ""
    labels: dict[str, str] = field(default_factory=dict)
    ref: str = ""  # stable evidence id (L001...), assigned when the context is built


@dataclass
class MetricSample:
    name: str
    value: float
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class PgBackend:
    pid: int
    application_name: str
    state: str
    wait_event_type: str | None
    wait_event: str | None
    xact_age_s: float | None
    query: str
    blocked_by: list[int] = field(default_factory=list)

    @property
    def odoo_pid(self) -> int | None:
        name = self.application_name or ""
        if name.startswith("odoo-") and name[5:].isdigit():
            return int(name[5:])
        return None


@dataclass
class Alert:
    name: str
    severity: str = ""
    summary: str = ""
    labels: dict[str, str] = field(default_factory=dict)
    starts_at: datetime | None = None


@dataclass
class Correlation:
    """One request -> worker -> SQL backend -> error chain (AI-03)."""

    odoo_pid: int | None
    backend_pids: list[int]
    blocking_pids: list[int]
    evidence_refs: list[str]
    summary: str


@dataclass
class IncidentContext:
    start: datetime
    end: datetime
    env: str
    alerts: list[Alert] = field(default_factory=list)
    logs: list[LogLine] = field(default_factory=list)
    metrics: list[MetricSample] = field(default_factory=list)
    backends: list[PgBackend] = field(default_factory=list)
    correlations: list[Correlation] = field(default_factory=list)
    collection_errors: list[str] = field(default_factory=list)
    # Anonymised text of each cited line, exactly as the analyzer saw it.
    rendered: dict[str, str] = field(default_factory=dict)
    repeats: dict[str, int] = field(default_factory=dict)  # ref -> occurrences after dedup
    last_seen: dict[str, datetime] = field(default_factory=dict)  # ref -> latest occurrence

    def line(self, ref: str) -> LogLine | None:
        return next((entry for entry in self.logs if entry.ref == ref), None)

    def metric(self, name: str) -> float | None:
        values = [sample.value for sample in self.metrics if sample.name == name]
        return max(values) if values else None


class Category(StrEnum):
    LOCK_CONTENTION = "lock_contention"
    DISK_FULL = "disk_full"
    CONNECTION_SATURATION = "connection_saturation"
    APPLICATION_ERROR = "application_error"
    TLS_CERTIFICATE = "tls_certificate"
    UNKNOWN = "unknown"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ref: str = Field(description="Identifier of a context line, e.g. L012")
    quote: str = Field(description="Exact excerpt of that line supporting the claim")
    why: str = Field(description="What this line proves")


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    command: str = Field(description="Suggested command for a human operator, empty if none")
    risk: str = Field(description="low, medium or high")


class Diagnosis(BaseModel):
    """Structured answer (AI-04). Recommendations only, never executed (AI-05)."""

    model_config = ConfigDict(extra="forbid")

    category: Category
    probable_cause: str
    confidence: Confidence
    evidence: list[Evidence]
    correlated_pids: list[int]
    recommended_actions: list[Action]
    engine: str = "unknown"
    guardrail_notes: list[str] = Field(default_factory=list)


DIAGNOSIS_JSON_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "required": ["category", "probable_cause", "confidence", "evidence", "correlated_pids", "recommended_actions"],
    "properties": {
        "category": {"type": "string", "enum": [c.value for c in Category]},
        "probable_cause": {"type": "string"},
        "confidence": {"type": "string", "enum": [c.value for c in Confidence]},
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["ref", "quote", "why"],
                "properties": {
                    "ref": {"type": "string"},
                    "quote": {"type": "string"},
                    "why": {"type": "string"},
                },
            },
        },
        "correlated_pids": {"type": "array", "items": {"type": "integer"}},
        "recommended_actions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["description", "command", "risk"],
                "properties": {
                    "description": {"type": "string"},
                    "command": {"type": "string"},
                    "risk": {"type": "string", "enum": ["low", "medium", "high"]},
                },
            },
        },
    },
}
