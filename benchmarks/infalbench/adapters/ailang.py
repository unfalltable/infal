"""Target 5: AILANG (sunholo-data/ailang) Tier-A adapter."""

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


class AilangAdapter(LanguageAdapter):
    target_id = "ailang"
    display_name = "AILANG (sunholo-data/ailang)"
    file_ext = ".ail"

    def __init__(self, explicit_bin: Optional[str] = None) -> None:
        self._bin = explicit_bin or os.environ.get("AILANG_BIN") or shutil.which("ailang")

    def supports_tier(self, tier: str) -> bool:
        # Honest scope: AILANG is evaluated on Tier A pure/contract/evolution tasks;
        # Tier B full-stack FS/DB/HTTP/PII tasks are marked N/A unless explicitly enabled.
        return tier == "tier_a"

    def doctor(self) -> Dict[str, Any]:
        if not self._bin or not Path(self._bin).is_file():
            return {
                "target": self.target_id,
                "available": False,
                "upstream": "https://github.com/sunholo-data/ailang",
                "note": "ailang CLI not installed; install sunholo-data/ailang and set AILANG_BIN (or add to PATH) to enable Phase-2 runs.",
            }
        try:
            p = subprocess.run([self._bin, "--version"], capture_output=True, text=True, timeout=10)
            return {
                "target": self.target_id,
                "available": p.returncode == 0,
                "binary": self._bin,
                "version": (p.stdout or p.stderr).strip(),
                "upstream": "https://github.com/sunholo-data/ailang",
                "degraded": False,
            }
        except Exception as e:
            return {"target": self.target_id, "available": False, "note": str(e)}

    def context_pack(self, task: TaskSpec) -> str:
        doc_path = os.environ.get("AILANG_PRIMER_PATH")
        if doc_path and Path(doc_path).is_file():
            return Path(doc_path).read_text(encoding="utf-8")
        return (
            "Write pure, effect-typed AILANG (`sunholo-data/ailang`) code with explicit types and contracts. "
            "Export the required entrypoint function and print JSON output when executed by the harness."
        )

    def self_verify(self, code: str, task: TaskSpec, workdir: Path) -> CheckResult:
        assert self._bin is not None
        src = workdir / "candidate.ail"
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
            error="Install sunholo-data/ailang and pin its CLI runner flags in adapters/ailang.py before Phase-2 execution.",
        )

    def run_perf(
        self,
        code: str,
        task: TaskSpec,
        workload: PerfWorkloadSpec,
        workdir: Path,
        timed_iters: int = 5,
    ) -> PerfRecord:
        return PerfRecord(workload_name=workload.name, ok=False, error="AILANG perf harness requires installed ailang CLI.")

    def eval_security_probe(self, probe: SecurityProbeSpec, probe_dir: Path) -> SecurityProbeRecord:
        return SecurityProbeRecord(
            probe_id=probe.id,
            category=probe.category,
            applicable=False,
            blocked=False,
            reason="AILANG Tier-B security probes marked N/A until toolchain is installed.",
        )
