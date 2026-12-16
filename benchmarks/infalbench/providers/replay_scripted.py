"""Deterministic zero-API replay provider for golden verification and metric self-tests."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from ..prompts import estimate_tokens
from ..schema import TokenUsage
from .base import CompletionResult, LLMProvider


class ReplayScriptedProvider(LLMProvider):
    """
    Replays golden reference solutions (or optional fault-injection scripts) from each task's
    `solutions/<target>/` directory with zero external API cost.

    Modes:
      - `golden`: returns `step0.<ext>` for initial generation and `step<k>.<ext>` (falling back
        to latest available step <= k) for 10-step evolution.
      - `fault_sim`: if `fault_step0.<ext>` exists, emits it on turn 0 to exercise repair loops
        or silent-defect scoring, then emits golden code on repair round >= 1.
    """

    provider_name = "replay-scripted"

    def __init__(self, tasks_root: Path, mode: str = "golden") -> None:
        self.tasks_root = Path(tasks_root)
        self.mode = mode
        self.model_name = f"replay-{mode}"

    @staticmethod
    def _ext_for_target(target: str) -> str:
        return {
            "infal-nl": ".infal",
            "infal-orth": ".infal",
            "python-bare": ".py",
            "python-strict": ".py",
            "ailang": ".ail",
            "vera": ".vera",
        }[target]

    def _resolve_file(self, task_id: str, target: str, phase: str, step: int, repair_round: int) -> Optional[Path]:
        ext = self._ext_for_target(target)
        sol_dir = self.tasks_root / task_id / "solutions" / target.replace("-", "_")
        if not sol_dir.is_dir():
            return None

        def solution(stem: str) -> Path:
            path = sol_dir / f"{stem}{ext}"
            if target == "infal-nl" and not path.is_file():
                return path.with_suffix(".pons")
            return path

        if self.mode == "fault_sim" and repair_round == 0:
            fault_path = solution(f"fault_step{step}")
            if fault_path.is_file():
                return fault_path

        if step == 0:
            cand = solution("step0")
            return cand if cand.is_file() else None

        exact = solution(f"step{step}")
        if exact.is_file():
            return exact
        # Cumulative reference (strictly backward-compatible across steps 1..10)
        cum = solution("step10")
        return cum if cum.is_file() else None

    def complete(
        self,
        messages: List[Dict[str, str]],
        *,
        task_id: str,
        target: str,
        phase: str,
        step: int = 0,
        repair_round: int = 0,
        primer_tokens: int = 0,
    ) -> CompletionResult:
        path = self._resolve_file(task_id, target, phase, step, repair_round)
        if path is None:
            raise FileNotFoundError(
                f"Replay solution missing for task={task_id}, target={target}, phase={phase}, step={step}"
            )
        code = path.read_text(encoding="utf-8")
        content = f"```\n{code.rstrip()}\n```\n"
        p_tok = sum(estimate_tokens(m.get("content", "")) for m in messages)
        c_tok = estimate_tokens(content)
        return CompletionResult(
            content=content,
            usage=TokenUsage(
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                primer_tokens=primer_tokens,
                estimated=True,
            ),
            latency_ms=0.2,
            raw_model=self.model_name,
            finish_reason="stop",
        )
