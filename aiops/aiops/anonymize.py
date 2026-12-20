"""Reduce and anonymise the context before it leaves the server (AI-04).

Removes personal or secret data while keeping what a diagnosis needs:
PIDs, SQL structure, error codes, timings, module and table names.
"""

from __future__ import annotations

import functools
import re

_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("secret", re.compile(r"(?i)(password|passwd|pwd|secret|token|api[_-]?key)(\s*[=:]\s*)('[^']*'|\"[^\"]*\"|\S+)")),
    ("dsn", re.compile(r"postgres(?:ql)?://[^\s'\"]+")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("bearer", re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/-]+=*")),
    ("ipv4", re.compile(r"\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("ipv6", re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{1,4}\b")),
    ("longhex", re.compile(r"\b[0-9a-fA-F]{32,}\b")),
]
# SQL string literals: keep the query shape, drop the values.
_SQL_LITERAL = re.compile(r"'(?:[^']|'')*'")
_SQL_HINT = re.compile(r"(?i)\b(select|insert|update|delete|where|values)\b")


class Anonymizer:
    """Deterministic placeholders: the same value always maps to the same token."""

    def __init__(self) -> None:
        self._seen: dict[tuple[str, str], str] = {}
        self._counters: dict[str, int] = {}

    def _token(self, kind: str, value: str) -> str:
        key = (kind, value)
        if key not in self._seen:
            self._counters[kind] = self._counters.get(kind, 0) + 1
            self._seen[key] = f"<{kind}-{self._counters[kind]}>"
        return self._seen[key]

    def _replace(self, kind: str, match: re.Match[str]) -> str:
        return self._token(kind, match.group(0))

    def __call__(self, text: str) -> str:
        for kind, pattern in _RULES:
            if kind == "secret":
                text = pattern.sub(lambda m: f"{m.group(1)}{m.group(2)}<redacted>", text)
            else:
                text = pattern.sub(functools.partial(self._replace, kind), text)
        if _SQL_HINT.search(text):
            text = _SQL_LITERAL.sub("'?'", text)
        return text
