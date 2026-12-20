"""LLM spending guard: daily call cap and monthly USD cap, stored on disk."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


class Budget:
    def __init__(self, path: Path, max_per_day: int, monthly_usd: float) -> None:
        self.path = path
        self.max_per_day = max_per_day
        self.monthly_usd = monthly_usd

    def _load(self) -> dict:
        if self.path.exists():
            try:
                return json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return {}
        return {}

    def _keys(self, now: datetime) -> tuple[str, str]:
        return now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")

    def allowed(self, now: datetime | None = None) -> tuple[bool, str]:
        now = now or datetime.now(UTC)
        day, month = self._keys(now)
        data = self._load()
        calls = data.get("days", {}).get(day, 0)
        spent = data.get("months", {}).get(month, 0.0)
        if calls >= self.max_per_day:
            return False, f"daily LLM cap reached ({calls}/{self.max_per_day})"
        if spent >= self.monthly_usd:
            return False, f"monthly LLM budget reached ({spent:.2f}/{self.monthly_usd:.2f} USD)"
        return True, f"{calls}/{self.max_per_day} calls today, {spent:.2f}/{self.monthly_usd:.2f} USD this month"

    def record(self, cost_usd: float, now: datetime | None = None) -> None:
        now = now or datetime.now(UTC)
        day, month = self._keys(now)
        data = self._load()
        data.setdefault("days", {})[day] = data.get("days", {}).get(day, 0) + 1
        data.setdefault("months", {})[month] = round(data.get("months", {}).get(month, 0.0) + cost_usd, 6)
        data["days"] = dict(sorted(data["days"].items())[-40:])
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.path)
