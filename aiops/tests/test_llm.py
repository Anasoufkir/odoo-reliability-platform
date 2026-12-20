import json
from types import SimpleNamespace

import pytest

from aiops import pipeline
from aiops.llm import LlmAnalyzer, LlmUnavailable
from aiops.models import Category
from tests.conftest import make_context


class FakeMessages:
    def __init__(self, payload, stop_reason="end_turn"):
        self.payload = payload
        self.stop_reason = stop_reason
        self.request = None

    def create(self, **request):
        self.request = request
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            model=request["model"],
            content=[SimpleNamespace(type="text", text=json.dumps(self.payload))],
            usage=SimpleNamespace(input_tokens=5000, output_tokens=800),
        )


def fake_client(payload, stop_reason="end_turn"):
    messages = FakeMessages(payload, stop_reason)
    return SimpleNamespace(beta=SimpleNamespace(messages=messages)), messages


GOOD = {
    "category": "disk_full",
    "probable_cause": "The root filesystem is full.",
    "confidence": "high",
    "evidence": [{"ref": "L001", "quote": "No space left on device", "why": "PostgreSQL cannot write"}],
    "correlated_pids": [91],
    "recommended_actions": [{"description": "Check df", "command": "df -h", "risk": "low"}],
}


def test_request_uses_structured_output_and_fallbacks(settings):
    client, messages = fake_client(GOOD)
    result = LlmAnalyzer(settings, client=client).analyze("context")
    assert result.diagnosis.category == Category.DISK_FULL
    assert messages.request["output_config"]["format"]["type"] == "json_schema"
    assert messages.request["model"] == "claude-opus-5-5"
    assert messages.request["fallbacks"] == "default"
    assert result.cost_usd == pytest.approx((5000 * 4 + 800 * 20) / 1e6)


def test_refusal_raises_unavailable(settings):
    client, _ = fake_client(GOOD, stop_reason="refusal")
    with pytest.raises(LlmUnavailable):
        LlmAnalyzer(settings, client=client).analyze("context")


def test_pipeline_falls_back_to_rules_without_credentials(settings):
    ctx = make_context("disk-full")
    diagnosis, text = pipeline.analyze(ctx, settings)
    assert diagnosis.engine == "rules"
    assert diagnosis.category == Category.DISK_FULL
    assert "jane.doe@example.com" not in text


def test_pipeline_uses_llm_and_guardrails(settings, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    from aiops.config import Settings

    s = Settings()
    client, _ = fake_client(GOOD)
    ctx = make_context("disk-full")
    diagnosis, _ = pipeline.analyze(ctx, s, llm_factory=lambda st: LlmAnalyzer(st, client=client))
    assert diagnosis.engine.startswith("llm:claude-opus-5-5")
    assert [e.ref for e in diagnosis.evidence] == ["L001"]


def test_budget_blocks_llm(settings, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("AIOPS_MAX_DIAGNOSES_PER_DAY", "0")
    from aiops.config import Settings

    s = Settings()
    diagnosis, _ = pipeline.analyze(
        make_context("disk-full"), s, llm_factory=lambda st: pytest.fail("LLM must not be called")
    )
    assert diagnosis.engine == "rules"
