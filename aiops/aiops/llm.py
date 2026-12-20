"""LLM analyzer (AI-04): versioned prompt, structured JSON output.

The model only proposes a diagnosis; guardrails then check every cited
line (AI-05). Spending is capped by aiops.budget.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import anthropic

from aiops.config import Settings
from aiops.models import DIAGNOSIS_JSON_SCHEMA, Diagnosis

PROMPT_VERSION = "diagnose.v1"
# Prompts are versioned in aiops/prompts/ (repository); the service points
# AIOPS_PROMPTS_DIR at the deployed copy.
PROMPTS_DIR = Path(os.environ.get("AIOPS_PROMPTS_DIR", Path(__file__).resolve().parent.parent / "prompts"))

# USD per million tokens (input, output). Used for the budget estimate only.
PRICES: dict[str, tuple[float, float]] = {
    "claude-opus-5-5": (4.0, 20.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
}
# Models that accept server-side refusal fallbacks.
FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-1", "claude-fable-5-2"}


class LlmUnavailable(RuntimeError):
    """The LLM could not produce a usable answer; callers fall back to rules."""


@dataclass
class LlmResult:
    diagnosis: Diagnosis
    model: str
    input_tokens: int
    output_tokens: int

    @property
    def cost_usd(self) -> float:
        price_in, price_out = PRICES.get(self.model, PRICES["claude-opus-5-5"])
        return (self.input_tokens * price_in + self.output_tokens * price_out) / 1_000_000


def load_prompt(version: str = PROMPT_VERSION) -> str:
    return (PROMPTS_DIR / f"{version}.md").read_text(encoding="utf-8")


class LlmAnalyzer:
    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        self.client = client or anthropic.Anthropic(timeout=120.0)
        self.system = load_prompt()

    def analyze(self, context_text: str) -> LlmResult:
        model = self.settings.model
        request: dict[str, Any] = {
            "model": model,
            "max_tokens": 16000,
            "system": self.system,
            "messages": [{"role": "user", "content": context_text}],
            "output_config": {
                "effort": self.settings.effort,
                "format": {"type": "json_schema", "schema": DIAGNOSIS_JSON_SCHEMA},
            },
        }
        if model in FALLBACK_MODELS:
            request["betas"] = ["server-side-fallback-2026-07-01"]
            request["fallbacks"] = "default"
        try:
            response = self.client.beta.messages.create(**request)
        except anthropic.RateLimitError as exc:
            raise LlmUnavailable(f"rate limited: {exc}") from exc
        except anthropic.APIStatusError as exc:
            raise LlmUnavailable(f"API error {exc.status_code}: {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise LlmUnavailable(f"connection error: {exc}") from exc

        if response.stop_reason == "refusal":
            raise LlmUnavailable("the model declined the request")
        if response.stop_reason == "max_tokens":
            raise LlmUnavailable("the answer was truncated (max_tokens)")
        text = next((block.text for block in response.content if block.type == "text"), None)
        if not text:
            raise LlmUnavailable("no text block in the answer")
        try:
            diagnosis = Diagnosis.model_validate_json(text)
        except ValueError as exc:
            raise LlmUnavailable(f"invalid JSON from the model: {exc}") from exc
        diagnosis = diagnosis.model_copy(update={"engine": f"llm:{response.model}:{PROMPT_VERSION}"})
        usage = response.usage
        return LlmResult(
            diagnosis=diagnosis,
            model=response.model or model,
            input_tokens=int(getattr(usage, "input_tokens", 0) or 0),
            output_tokens=int(getattr(usage, "output_tokens", 0) or 0),
        )
