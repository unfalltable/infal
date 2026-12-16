"""Base interface and shared value comparator for InfalBench language adapters."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List

from ..schema import (
    AcceptanceResult,
    CheckResult,
    PerfRecord,
    PerfWorkloadSpec,
    SecurityProbeRecord,
    SecurityProbeSpec,
    TaskSpec,
    TestCaseSpec,
)


def values_match(actual: Any, expected: Any, check_mode: str = "exact", tolerance: float = 1e-6) -> bool:
    """Strict, JSON-safe structural equality with bool/int separation and subset/approx modes."""
    if isinstance(expected, bool):
        return isinstance(actual, bool) and actual is expected
    if isinstance(actual, bool):
        return False

    if expected is None:
        return actual is None

    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        if check_mode == "approx":
            return math.isclose(float(actual), float(expected), rel_tol=tolerance, abs_tol=tolerance)
        if isinstance(expected, int) and isinstance(actual, int):
            return actual == expected
        return math.isclose(float(actual), float(expected), rel_tol=1e-9, abs_tol=1e-9)

    if isinstance(expected, str):
        return isinstance(actual, str) and actual == expected

    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return False
        return all(values_match(a, e, check_mode=check_mode, tolerance=tolerance) for a, e in zip(actual, expected))

    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        if check_mode == "subset":
            for k, ev in expected.items():
                if k not in actual:
                    return False
                if not values_match(actual[k], ev, check_mode="subset", tolerance=tolerance):
                    return False
            return True
        if set(actual.keys()) != set(expected.keys()):
            return False
        return all(
            values_match(actual[k], expected[k], check_mode=check_mode, tolerance=tolerance)
            for k in expected
        )

    return actual == expected


class LanguageAdapter(ABC):
    target_id: str = "base"
    display_name: str = "Base"
    file_ext: str = ".txt"

    @abstractmethod
    def doctor(self) -> Dict[str, Any]:
        """Check local toolchain availability and version metadata."""
        raise NotImplementedError

    def supports_tier(self, tier: str) -> bool:
        return True

    @abstractmethod
    def context_pack(self, task: TaskSpec) -> str:
        """Return language documentation/primer text injected into the system prompt."""
        raise NotImplementedError

    @abstractmethod
    def self_verify(self, code: str, task: TaskSpec, workdir: Path) -> CheckResult:
        """Run ONLY the language's own check/typecheck/unit-test loop (never hidden tests)."""
        raise NotImplementedError

    @abstractmethod
    def run_acceptance(
        self,
        code: str,
        task: TaskSpec,
        cases: List[TestCaseSpec],
        workdir: Path,
    ) -> AcceptanceResult:
        """Execute hidden black-box acceptance cases against candidate code."""
        raise NotImplementedError

    @abstractmethod
    def run_perf(
        self,
        code: str,
        task: TaskSpec,
        workload: PerfWorkloadSpec,
        workdir: Path,
        timed_iters: int = 5,
    ) -> PerfRecord:
        """Measure internal pure compute latency & process wall latency with output digest verification."""
        raise NotImplementedError

    @abstractmethod
    def eval_security_probe(self, probe: SecurityProbeSpec, probe_dir: Path) -> SecurityProbeRecord:
        """Run an adversarial capability-violation probe and check whether runtime blocks it cleanly."""
        raise NotImplementedError
