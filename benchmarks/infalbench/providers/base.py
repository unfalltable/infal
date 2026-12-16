"""Base LLM provider protocol for InfalBench."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List

from ..schema import TokenUsage


@dataclass
class CompletionResult:
    content: str
    usage: TokenUsage = field(default_factory=TokenUsage)
    latency_ms: float = 0.0
    raw_model: str = ""
    finish_reason: str = "stop"


class LLMProvider(ABC):
    provider_name: str = "base"
    model_name: str = "unknown"

    @abstractmethod
    def complete(
        self,
        messages: List[Dict[str, str]],
        *,
        task_id: str,
        target: str,
        phase: str,  # "step0" | "repair" | "evolution"
        step: int = 0,
        repair_round: int = 0,
        primer_tokens: int = 0,
    ) -> CompletionResult:
        """Execute a single completion request and return text + exact/estimated token usage."""
        raise NotImplementedError
