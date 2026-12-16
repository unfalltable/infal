"""Target 6: Vera (aallan/vera) Tier-A adapter (De Bruijn slots + Z3 SMT + WASI)."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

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
from .base import LanguageAdapter


class VeraAdapter(LanguageAdapter):
    target_id = "vera"
    display_name = "Vera (aallan/vera)"
    file_ext = ".vera"

    def __init__(self, explicit_bin: Optional[str] = None) -> None:
        self._bin = explicit_bin or os.environ.get("VERA_BIN") or shutil.which("vera")

    def supports_tier(self, tier: str) -> bool:
        # Vera targets WASI Preview 2 with Z3 SMT contracts; Tier B full-stack FS/DB/HTTP is N/A.
        return tier == "tier_a"

    def doctor(self) -> Dict[str, Any]:
        if not self._bin or not Path(self._bin).is_file():
            return {
                "target": self.target_id,
                "available": False,
                "upstream": "https://github.com/aallan/vera",
                "note": "vera CLI not installed; install aallan/vera + wasmtime and set VERA_BIN (or add to PATH) to enable Phase-2 runs.",
            }
        try:
            p = subprocess.run([self._bin, "--version"], capture_output=True, text=True, timeout=10)
            return {
                "target": self.target_id,
                "available": p.returncode == 0,
                "binary": self._bin,
                "version": (p.stdout or p.stderr).strip(),
                "upstream": "https://github.com/aallan/vera",
                "degraded": False,
            }
        except Exception as e:
            return {"target": self.target_id, "available": False, "note": str(e)}

    def context_pack(self, task: TaskSpec) -> str:
        doc_path = os.environ.get("VERA_PRIMER_PATH")
        if doc_path and Path(doc_path).is_file():
            return Path(doc_path).read_text(encoding="utf-8")
        return (
            "Write Vera (`aallan/vera`) code using typed De Bruijn slot references (`@Int.0`, etc.), "
            "explicit `requires`, `ensures`, and effects clauses verifiable by Vera's SMT checker."
        )

    def self_verify(self, code: str, task: TaskSpec, workdir: Path) -> CheckResult:
        assert self._bin is not None
        src = workdir / "candidate.vera"
        src.write_text(code, encoding="utf-8")
        t0 = time.perf_counter()
        p = subprocess.run([self._bin, "check", str(src)], cwd=str(workdir), capture_output=True, text=True, timeout=30)
        return CheckResult(
            ok=(p.returncode == 0),
            stage="compile",
            diagnostics=(p.stdout + "\n" + p.stderr).strip(),
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        )

    def run_acceptance(
        self,
        code: str,
        task: TaskSpec,
        cases: List[TestCaseSpec],
        workdir: Path,
    ) -> AcceptanceResult:
        return AcceptanceResult(
            passed=False,
            total=len(cases),
            passed_count=0,
            error="Install aallan/vera + WASI runtime and pin CLI flags in adapters/vera.py before Phase-2 execution.",
        )

    def run_perf(
        self,
        code: str,
        task: TaskSpec,
        workload: PerfWorkloadSpec,
        workdir: Path,
        timed_iters: int = 5,
    ) -> PerfRecord:
        return PerfRecord(workload_name=workload.name, ok=False, error="Vera perf harness requires installed vera + WASI runtime.")

    def eval_security_probe(self, probe: SecurityProbeSpec, probe_dir: Path) -> SecurityProbeRecord:
        return SecurityProbeRecord(
            probe_id=probe.id,
            category=probe.category,
            applicable=False,
            blocked=False,
            reason="Vera Tier-B security probes marked N/A until toolchain is installed.",
        )
