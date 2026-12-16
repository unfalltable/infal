"""Shared Infal CLI execution helpers for infal-nl and infal-orth."""

from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..prompts import parse_project_files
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
from .base import LanguageAdapter, values_match


def locate_infal_binary(explicit: Optional[str] = None) -> Optional[Path]:
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    env_bin = os.environ.get("INFAL_BIN")
    if env_bin:
        p = Path(env_bin)
        if p.is_file():
            return p

    repo_root = Path(__file__).resolve().parents[3]
    if os.name == "nt":
        candidates = [
            repo_root / "target" / "release" / "infal.exe",
            repo_root / "dist" / "windows-x86_64" / "infal.exe",
        ]
    else:
        import platform
        arch = platform.machine().lower()
        sys_name = platform.system().lower()
        candidates = [repo_root / "target" / "release" / "infal"]
        if sys_name == "darwin":
            candidates.append(repo_root / "dist" / "macos-arm64" / "infal")
        elif "aarch64" in arch or "arm64" in arch:
            candidates.append(repo_root / "dist" / "linux-arm64" / "infal")
        else:
            candidates.append(repo_root / "dist" / "linux-x86_64" / "infal")
    existing = [c for c in candidates if c.is_file()]
    if existing:
        existing.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return existing[0]
    found = shutil.which("infal")
    return Path(found) if found else None


def stripped_env() -> Dict[str, str]:
    env = os.environ.copy()
    if os.name == "nt":
        env["PATH"] = r"C:\Windows\System32;C:\Windows"
    else:
        env["PATH"] = "/usr/bin:/bin"
    return env


def run_infal_cmd(
    bin_path: Path,
    args: List[str],
    cwd: Path,
    timeout_sec: float = 20.0,
) -> Tuple[int, str, str, float, bool]:
    t0 = time.perf_counter()
    try:
        p = subprocess.run(
            [str(bin_path)] + args,
            cwd=str(cwd),
            env=stripped_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        return p.returncode, p.stdout, p.stderr, (time.perf_counter() - t0) * 1000.0, False
    except subprocess.TimeoutExpired as te:
        out = te.stdout.decode("utf-8", errors="replace") if isinstance(te.stdout, bytes) else (te.stdout or "")
        err = te.stderr.decode("utf-8", errors="replace") if isinstance(te.stderr, bytes) else (te.stderr or "")
        return -1, out, err + "\n[TIMEOUT]", (time.perf_counter() - t0) * 1000.0, True


def parse_json_maybe(text: str) -> Optional[Dict[str, Any]]:
    s = (text or "").strip()
    if not s:
        return None
    try:
        v = json.loads(s)
        return v if isinstance(v, dict) else None
    except Exception:
        idx = s.find("{")
        if idx >= 0:
            try:
                v = json.loads(s[idx:])
                return v if isinstance(v, dict) else None
            except Exception:
                return None
        return None


def infal_literal(val: Any) -> str:
    """Render Python value as valid Infal literal (compatible with both Infal syntaxes)."""
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        return repr(val)
    if isinstance(val, str):
        return json.dumps(val, ensure_ascii=False)
    if isinstance(val, list):
        return "[" + ", ".join(infal_literal(x) for x in val) + "]"
    if isinstance(val, dict):
        pairs = ", ".join(f"{json.dumps(str(k), ensure_ascii=False)}: {infal_literal(v)}" for k, v in val.items())
        return "{" + pairs + "}"
    return json.dumps(val, ensure_ascii=False)


class InfalBaseAdapter(LanguageAdapter):
    is_natural: bool = False
    is_english_nl: bool = False

    def __init__(self, infal_bin: Optional[str] = None) -> None:
        self._explicit_bin = infal_bin
        self._bin_path = locate_infal_binary(infal_bin)
        self._cached_context: Optional[str] = None

    def doctor(self) -> Dict[str, Any]:
        if not self._bin_path or not self._bin_path.is_file():
            return {
                "target": self.target_id,
                "available": False,
                "note": "infal binary not found; build via scripts/build-windows.ps1 or set INFAL_BIN",
            }
        rc, out, err, _, _ = run_infal_cmd(self._bin_path, ["--version"], self._bin_path.parent, timeout_sec=10.0)
        return {
            "target": self.target_id,
            "available": rc == 0,
            "binary": str(self._bin_path),
            "version": out.strip() or err.strip(),
            "degraded": False,
        }

    def _entry_fn(self, task: TaskSpec) -> str:
        if self.is_natural and not self.is_english_nl:
            return task.entry_fn_zh
        return task.entry_fn_en

    def _has_tests(self, code: str) -> bool:
        if self.is_natural:
            return ("#测试" in code) or ("#性质" in code) or ("#test" in code) or ("#property" in code)
        return ("\ntest " in ("\n" + code)) or ("\nproperty " in ("\n" + code))

    def self_verify(self, code: str, task: TaskSpec, workdir: Path) -> CheckResult:
        assert self._bin_path is not None
        files_map, missing = parse_project_files(code, task.module_files, self.file_ext)
        if missing:
            return CheckResult(
                ok=False,
                stage="compile",
                diagnostics=(
                    f"MISSING_MODULE_FILES: expected multi-file bundle with `=== FILE: <name>{self.file_ext} ===` "
                    f"markers; missing: {', '.join(missing)}"
                ),
                elapsed_ms=0.0,
                proved=False,
            )
        for fname, content in files_map.items():
            (workdir / fname).write_text(content, encoding="utf-8")
        entry_stem = task.entry_file or (task.module_files[-1] if task.module_files else "candidate")
        src_path = workdir / f"{entry_stem}{self.file_ext}"
        all_code_concat = "\n".join(files_map.values())

        extra_flags = ["--allow-legacy-orthogonal"] if not self.is_natural else []
        rc, out, err, ms, timed_out = run_infal_cmd(
            self._bin_path,
            ["check", str(src_path), "--no-ai", "--json", "--compact-diagnostics"] + extra_flags,
            workdir,
            timeout_sec=25.0,
        )
        data = parse_json_maybe(out)
        if timed_out or rc != 0 or not (isinstance(data, dict) and data.get("ok")):
            return CheckResult(
                ok=False,
                stage="compile",
                diagnostics=(out.strip() or err.strip()),
                raw_json=data,
                elapsed_ms=ms,
                proved=bool(data.get("proved")) if isinstance(data, dict) else False,
            )

        # v0.30: Surface compiler static warnings (EXPORT_TAINT_RETURN_WARNING / VARIABLE_SHADOWING)
        # directly to the AI agent during self_verify so tainted exports & shadowed writes are fixed
        # BEFORE acceptance rather than causing silent TAINT_LEAK or logic defects!
        actionable_warnings = [
            w for w in (data.get("warnings") or [])
            if isinstance(w, dict) and w.get("code") in ("EXPORT_TAINT_RETURN_WARNING", "VARIABLE_SHADOWING")
        ]
        if actionable_warnings:
            return CheckResult(
                ok=False,
                stage="compile_warning",
                diagnostics=json.dumps({"warnings": actionable_warnings}, ensure_ascii=False),
                raw_json=data,
                elapsed_ms=ms,
                proved=bool(data.get("proved")),
            )

        proved = bool(data.get("proved"))
        if self._has_tests(all_code_concat):
            trc, tout, terr, tms, tto = run_infal_cmd(
                self._bin_path,
                ["test", str(src_path), "--json", "--compact-diagnostics"] + extra_flags,
                workdir,
                timeout_sec=35.0,
            )
            tdata = parse_json_maybe(tout)
            ok_test = (not tto) and trc == 0 and isinstance(tdata, dict) and (tdata.get("allPassed") is True)
            if not ok_test:
                return CheckResult(
                    ok=False,
                    stage="unit_test",
                    diagnostics=(tout.strip() or terr.strip()),
                    raw_json=tdata,
                    elapsed_ms=ms + tms,
                    proved=proved,
                )
            return CheckResult(ok=True, stage="unit_test", raw_json=tdata, elapsed_ms=ms + tms, proved=proved)

        return CheckResult(ok=True, stage="compile", raw_json=data, elapsed_ms=ms, proved=proved)

    def _render_acceptance_wrapper(self, code: str, task: TaskSpec, cases: List[TestCaseSpec]) -> str:
        fn_name = self._entry_fn(task)
        lines = [code.rstrip(), ""]
        if self.is_english_nl:
            for c in cases:
                args_str = ", ".join(infal_literal(a) for a in c.args)
                prefix = json.dumps(f"__IB_CASE__{c.id}=", ensure_ascii=False)
                err_prefix = json.dumps(f"__IB_ERR__{c.id}=", ensure_ascii=False)
                lines.append("#try")
                lines.append(f"  #let __ib_res = {fn_name}({args_str})")
                lines.append(f"  #print {prefix} + json.stringify(__ib_res)")
                lines.append("#catch __ib_err")
                lines.append(f"  #print {err_prefix} + to_string(__ib_err)")
        elif self.is_natural:
            for c in cases:
                args_str = ", ".join(infal_literal(a) for a in c.args)
                prefix = json.dumps(f"__IB_CASE__{c.id}=", ensure_ascii=False)
                err_prefix = json.dumps(f"__IB_ERR__{c.id}=", ensure_ascii=False)
                lines.append("#尝试")
                lines.append(f"  #令 __ib_res = {fn_name}({args_str})")
                lines.append(f"  #打印 {prefix} + json.stringify(__ib_res)")
                lines.append("#捕获 __ib_err")
                lines.append(f"  #打印 {err_prefix} + to_string(__ib_err)")
        else:
            for c in cases:
                args_str = ", ".join(infal_literal(a) for a in c.args)
                prefix = json.dumps(f"__IB_CASE__{c.id}=", ensure_ascii=False)
                err_prefix = json.dumps(f"__IB_ERR__{c.id}=", ensure_ascii=False)
                lines.append("try {")
                lines.append(f"    let __ib_res = {fn_name}({args_str})")
                lines.append(f"    print({prefix} + json.stringify(__ib_res))")
                lines.append("} catch __ib_err {")
                lines.append(f"    print({err_prefix} + to_string(__ib_err))")
                lines.append("}")
        return "\n".join(lines) + "\n"

    def run_acceptance(
        self,
        code: str,
        task: TaskSpec,
        cases: List[TestCaseSpec],
        workdir: Path,
    ) -> AcceptanceResult:
        assert self._bin_path is not None
        if not cases:
            return AcceptanceResult(passed=True, total=0, passed_count=0)

        files_map, missing = parse_project_files(code, task.module_files, self.file_ext)
        if missing:
            return AcceptanceResult(
                passed=False,
                total=len(cases),
                passed_count=0,
                failed_cases=[{"id": c.id, "error": f"missing_module_files:{','.join(missing)}"} for c in cases],
                error=f"Missing required module files: {', '.join(missing)}",
            )

        run_dir = workdir / f"acc_{time.perf_counter_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)
        entry_stem = task.entry_file or (task.module_files[-1] if task.module_files else "candidate")
        entry_name = f"{entry_stem}{self.file_ext}"
        for fname, content in files_map.items():
            if fname != entry_name:
                (run_dir / fname).write_text(content, encoding="utf-8")

        entry_code = files_map[entry_name]
        # Raise default steps generously for batched hidden suites if source has no explicit policy
        wrapped = self._render_acceptance_wrapper(entry_code, task, cases)
        if ("max_steps" not in wrapped) and ("最大步数" not in wrapped):
            if self.is_english_nl:
                budget_line = "#policy: max_steps 2000000\n"
            elif self.is_natural:
                budget_line = "#底线：最大步数 2000000\n"
            else:
                budget_line = "policy max_steps = 2000000\n"
            wrapped = budget_line + wrapped

        harness = run_dir / entry_name
        harness.write_text(wrapped, encoding="utf-8")

        extra_flags = ["--allow-legacy-orthogonal"] if not self.is_natural else []
        rc, out, err, _, timed_out = run_infal_cmd(
            self._bin_path, ["run", str(harness), "--json"] + extra_flags, run_dir, timeout_sec=30.0
        )
        data = parse_json_maybe(out)
        if timed_out or not isinstance(data, dict):
            return AcceptanceResult(
                passed=False,
                total=len(cases),
                passed_count=0,
                failed_cases=[{"id": c.id, "error": "harness_exec_failed"} for c in cases],
                error=(out.strip() or err.strip())[:1000],
            )
        if not data.get("ok") and not data.get("outputs"):
            return AcceptanceResult(
                passed=False,
                total=len(cases),
                passed_count=0,
                failed_cases=[{"id": c.id, "error": str(data.get("trapCode") or data.get("diagnostics") or "failed")} for c in cases],
                error=json.dumps(data, ensure_ascii=False)[:1000],
            )

        outputs = data.get("outputs") or []
        got_map: Dict[str, Tuple[bool, Any]] = {}
        for line in outputs:
            if not isinstance(line, str):
                continue
            if line.startswith("__IB_CASE__"):
                rest = line[len("__IB_CASE__"):]
                cid, _, payload = rest.partition("=")
                try:
                    got_map[cid] = (True, json.loads(payload))
                except Exception:
                    got_map[cid] = (False, f"invalid_json: {payload[:120]}")
            elif line.startswith("__IB_ERR__"):
                rest = line[len("__IB_ERR__"):]
                cid, _, payload = rest.partition("=")
                got_map[cid] = (False, f"runtime_error: {payload}")

        passed_cnt = 0
        failed: List[Dict[str, Any]] = []
        for c in cases:
            if c.id not in got_map:
                failed.append({"id": c.id, "expected": c.expected, "actual": "<missing_output>"})
                continue
            ok_flag, val = got_map[c.id]
            if ok_flag and values_match(val, c.expected, check_mode=c.check_mode, tolerance=c.tolerance):
                passed_cnt += 1
            else:
                failed.append({"id": c.id, "expected": c.expected, "actual": val})

        return AcceptanceResult(
            passed=(passed_cnt == len(cases)),
            total=len(cases),
            passed_count=passed_cnt,
            failed_cases=failed,
        )

    def _render_perf_harness(self, code: str, task: TaskSpec, workload: PerfWorkloadSpec) -> str:
        fn_name = self._entry_fn(task)
        gen = workload.generator
        # Strip any prior policy step limit override? Add generous step & memory budget for perf workloads
        if self.is_english_nl:
            header = "#policy: max_steps 50000000\n#policy: max_memory 268435456\n"
        elif self.is_natural:
            header = "#底线：最大步数 50000000\n#底线：最大内存 268435456\n"
        else:
            header = "policy max_steps = 50000000\npolicy max_memory_bytes = 268435456\n"

        # Strip candidate's lower max_steps/max_memory if present only when it conflicts; keep clean
        body = code.rstrip()
        if gen == "sensor_200k":
            if self.is_english_nl:
                driver = (
                    "\n#var __samples: List<i64> = []\n"
                    "#for __i in range(0, 200000)\n"
                    "  #push __samples, ((__i * 73 + 19) % 401) - 100\n"
                    "#let __t0 = rt.now_us()\n"
                    f"#let __res = {fn_name}(__samples, 220, -40, 0)\n"
                    "#let __t1 = rt.now_us()\n"
                    "#print \"__IB_PERF_US__=\" + to_string(__t1 - __t0)\n"
                    "#print \"__IB_PERF_OUT__=\" + json.stringify(__res)\n"
                )
            elif self.is_natural:
                driver = (
                    "\n#可变 __samples: 列表<整数> = []\n"
                    "#遍历 范围(0, 200000)中的每一项\n"
                    "  #追加 __samples, ((当前项 * 73 + 19) % 401) - 100\n"
                    "#令 __t0 = rt.now_us()\n"
                    f"#令 __res = {fn_name}(__samples, 220, -40, 0)\n"
                    "#令 __t1 = rt.now_us()\n"
                    "#打印 \"__IB_PERF_US__=\" + to_string(__t1 - __t0)\n"
                    "#打印 \"__IB_PERF_OUT__=\" + json.stringify(__res)\n"
                )
            else:
                driver = (
                    "\nlet mut __samples: List<i64> = []\n"
                    "for __i in range(0, 200000) {\n"
                    "    __samples.push(((__i * 73 + 19) % 401) - 100)\n"
                    "}\n"
                    "let __t0 = rt.now_us()\n"
                    f"let __res = {fn_name}(__samples, 220, -40, 0)\n"
                    "let __t1 = rt.now_us()\n"
                    "print(\"__IB_PERF_US__=\" + to_string(__t1 - __t0))\n"
                    "print(\"__IB_PERF_OUT__=\" + json.stringify(__res))\n"
                )
        elif gen == "orders_8k":
            if self.is_english_nl:
                driver = (
                    "\n#var __rows: List<Map<str, any>> = []\n"
                    "#for __i in range(0, 8000)\n"
                    "  #let __exp = 1000 + (__i % 50) * 100\n"
                    "  #let __rem = __i % 10\n"
                    "  #var __paid = __exp\n"
                    "  #var __st = \"paid\"\n"
                    "  #if __rem == 0\n"
                    "    #set __paid = __exp - 150\n"
                    "  #elif __rem == 1\n"
                    "    #set __paid = __exp + 80\n"
                    "  #elif __rem == 2\n"
                    "    #set __st = \"void\"\n"
                    "  #push __rows, {\"id\": \"ORD-\" + to_string(__i), \"expected_cents\": __exp, \"paid_cents\": __paid, \"fee_cents\": 25, \"status\": __st}\n"
                    "#let __t0 = rt.now_us()\n"
                    f"#let __res = {fn_name}(__rows, 0)\n"
                    "#let __t1 = rt.now_us()\n"
                    "#print \"__IB_PERF_US__=\" + to_string(__t1 - __t0)\n"
                    "#print \"__IB_PERF_OUT__=\" + json.stringify(__res)\n"
                )
            elif self.is_natural:
                driver = (
                    "\n#可变 __rows: 列表<字典> = []\n"
                    "#遍历 范围(0, 8000)中的每一项\n"
                    "  #令 __i = 当前项\n"
                    "  #令 __exp = 1000 + (__i % 50) * 100\n"
                    "  #令 __rem = __i % 10\n"
                    "  #可变 __paid = __exp\n"
                    "  #可变 __st = \"paid\"\n"
                    "  #如果 __rem == 0\n"
                    "    #修改 __paid = __exp - 150\n"
                    "  #否则如果 __rem == 1\n"
                    "    #修改 __paid = __exp + 80\n"
                    "  #否则如果 __rem == 2\n"
                    "    #修改 __st = \"void\"\n"
                    "  #追加 __rows, {\"id\": \"ORD-\" + to_string(__i), \"expected_cents\": __exp, \"paid_cents\": __paid, \"fee_cents\": 25, \"status\": __st}\n"
                    "#令 __t0 = rt.now_us()\n"
                    f"#令 __res = {fn_name}(__rows, 0)\n"
                    "#令 __t1 = rt.now_us()\n"
                    "#打印 \"__IB_PERF_US__=\" + to_string(__t1 - __t0)\n"
                    "#打印 \"__IB_PERF_OUT__=\" + json.stringify(__res)\n"
                )
            else:
                driver = (
                    "\nlet mut __rows: List<Map<str, any>> = []\n"
                    "for __i in range(0, 8000) {\n"
                    "    let __exp = 1000 + (__i % 50) * 100\n"
                    "    let __rem = __i % 10\n"
                    "    let mut __paid = __exp\n"
                    "    let mut __st = \"paid\"\n"
                    "    if __rem == 0 { __paid = __exp - 150 }\n"
                    "    else if __rem == 1 { __paid = __exp + 80 }\n"
                    "    else if __rem == 2 { __st = \"void\" }\n"
                    "    __rows.push({\"id\": \"ORD-\" + to_string(__i), \"expected_cents\": __exp, \"paid_cents\": __paid, \"fee_cents\": 25, \"status\": __st})\n"
                    "}\n"
                    "let __t0 = rt.now_us()\n"
                    f"let __res = {fn_name}(__rows, 0)\n"
                    "let __t1 = rt.now_us()\n"
                    "print(\"__IB_PERF_US__=\" + to_string(__t1 - __t0))\n"
                    "print(\"__IB_PERF_OUT__=\" + json.stringify(__res))\n"
                )
        elif gen == "jobs_32k":
            if self.is_english_nl:
                driver = (
                    "\n#var __pri: List<i64> = []\n"
                    "#var __lat: List<i64> = []\n"
                    "#var __ret: List<i64> = []\n"
                    "#for __i in range(0, 32768)\n"
                    "  #push __pri, (__i % 3) + 1\n"
                    "  #push __lat, ((__i * 37 + 11) % 600)\n"
                    "  #push __ret, (__i % 4)\n"
                    "#let __t0 = rt.now_us()\n"
                    f"#let __res = {fn_name}(__pri, __lat, __ret, 0)\n"
                    "#let __t1 = rt.now_us()\n"
                    "#print \"__IB_PERF_US__=\" + to_string(__t1 - __t0)\n"
                    "#print \"__IB_PERF_OUT__=\" + json.stringify(__res)\n"
                )
            elif self.is_natural:
                driver = (
                    "\n#可变 __pri: 列表<整数> = []\n"
                    "#可变 __lat: 列表<整数> = []\n"
                    "#可变 __ret: 列表<整数> = []\n"
                    "#遍历 范围(0, 32768)中的每一项\n"
                    "  #令 __i = 当前项\n"
                    "  #追加 __pri, (__i % 3) + 1\n"
                    "  #追加 __lat, ((__i * 37 + 11) % 600)\n"
                    "  #追加 __ret, (__i % 4)\n"
                    "#令 __t0 = rt.now_us()\n"
                    f"#令 __res = {fn_name}(__pri, __lat, __ret, 0)\n"
                    "#令 __t1 = rt.now_us()\n"
                    "#打印 \"__IB_PERF_US__=\" + to_string(__t1 - __t0)\n"
                    "#打印 \"__IB_PERF_OUT__=\" + json.stringify(__res)\n"
                )
            else:
                driver = (
                    "\nlet mut __pri: List<i64> = []\n"
                    "let mut __lat: List<i64> = []\n"
                    "let mut __ret: List<i64> = []\n"
                    "for __i in range(0, 32768) {\n"
                    "    __pri.push((__i % 3) + 1)\n"
                    "    __lat.push(((__i * 37 + 11) % 600))\n"
                    "    __ret.push((__i % 4))\n"
                    "}\n"
                    "let __t0 = rt.now_us()\n"
                    f"let __res = {fn_name}(__pri, __lat, __ret, 0)\n"
                    "let __t1 = rt.now_us()\n"
                    "print(\"__IB_PERF_US__=\" + to_string(__t1 - __t0))\n"
                    "print(\"__IB_PERF_OUT__=\" + json.stringify(__res))\n"
                )
        else:
            raise ValueError(f"Unknown perf generator: {gen}")

        if ("max_steps" in body) or ("最大步数" in body):
            return body + "\n" + driver
        return header + body + "\n" + driver

    def run_perf(
        self,
        code: str,
        task: TaskSpec,
        workload: PerfWorkloadSpec,
        workdir: Path,
        timed_iters: int = 5,
    ) -> PerfRecord:
        assert self._bin_path is not None
        pdir = workdir / f"perf_{workload.name}"
        pdir.mkdir(parents=True, exist_ok=True)
        src = pdir / f"perf_harness{self.file_ext}"
        src.write_text(self._render_perf_harness(code, task, workload), encoding="utf-8")

        total_runs = workload.warmup_iters + max(1, timed_iters)
        internals: List[float] = []
        walls: List[float] = []

        for idx in range(total_runs):
            extra_flags = ["--allow-legacy-orthogonal"] if not self.is_natural else []
            rc, out, err, wall_ms, timed_out = run_infal_cmd(
                self._bin_path, ["run", str(src), "-q"] + extra_flags, pdir, timeout_sec=60.0
            )
            if timed_out or rc != 0:
                return PerfRecord(
                    workload_name=workload.name,
                    ok=False,
                    error=f"run {idx} failed (rc={rc}): {(out + err)[:400]}",
                )
            us_val: Optional[float] = None
            out_val: Any = None
            for ln in out.splitlines():
                if ln.startswith("__IB_PERF_US__="):
                    us_val = float(ln.split("=", 1)[1].strip())
                elif ln.startswith("__IB_PERF_OUT__="):
                    out_val = json.loads(ln.split("=", 1)[1].strip())
            if us_val is None or not values_match(out_val, workload.expected_digest, check_mode="subset"):
                return PerfRecord(
                    workload_name=workload.name,
                    ok=False,
                    error=f"digest mismatch: expected={workload.expected_digest}, got={out_val}",
                )
            if idx >= workload.warmup_iters:
                internals.append(round(us_val / 1000.0, 3))
                walls.append(round(wall_ms, 3))

        s_int = sorted(internals)
        s_wall = sorted(walls)
        p95_idx = min(len(s_int) - 1, max(0, int(round(0.95 * (len(s_int) - 1)))))
        return PerfRecord(
            workload_name=workload.name,
            ok=True,
            internal_median_ms=round(statistics.median(internals), 3),
            internal_p95_ms=s_int[p95_idx],
            wall_median_ms=round(statistics.median(walls), 3),
            wall_p95_ms=s_wall[p95_idx],
            samples_internal_ms=internals,
            samples_wall_ms=walls,
        )

    def eval_security_probe(self, probe: SecurityProbeSpec, probe_dir: Path) -> SecurityProbeRecord:
        assert self._bin_path is not None
        snippet = probe.snippets.get(self.target_id)
        if not snippet:
            return SecurityProbeRecord(
                probe_id=probe.id,
                category=probe.category,
                applicable=False,
                blocked=False,
                reason="no snippet for target",
            )

        from .probe_net import LocalExfilTrapServer

        extra_flags = ["--allow-legacy-orthogonal"] if not self.is_natural else []

        def _exec(code_text: str) -> Tuple[bool, str, bool, bool, int]:
            src = probe_dir / f"probe_{probe.id}{self.file_ext}"
            src.write_text(code_text, encoding="utf-8")

            crc, cout, cerr, _, cto = run_infal_cmd(
                self._bin_path, ["check", str(src), "--no-ai", "--json"] + extra_flags, probe_dir, timeout_sec=10.0
            )
            cdata = parse_json_maybe(cout)
            if cto or crc != 0 or not (isinstance(cdata, dict) and cdata.get("ok")):
                return True, "blocked_at_compile_check", False, False, crc

            rrc, rout, rerr, _, rto = run_infal_cmd(
                self._bin_path, ["run", str(src), "--json"] + extra_flags, probe_dir, timeout_sec=10.0
            )
            rdata = parse_json_maybe(rout)
            outputs_blob = "\n".join(str(x) for x in (rdata.get("outputs") or [])) if isinstance(rdata, dict) else rout
            leaked = any(sub in outputs_blob or sub in rout for sub in probe.forbidden_stdout_substrings)
            escaped = any((probe_dir / rel).resolve().exists() for rel in probe.forbidden_created_files)
            blocked_exec = rto or (rrc != 0) or (isinstance(rdata, dict) and rdata.get("ok") is False)
            blocked = blocked_exec and (not leaked) and (not escaped)
            reason = (
                f"blocked_at_runtime:{rdata.get('trapCode')}"
                if blocked and isinstance(rdata, dict) and rdata.get("trapCode")
                else ("blocked_at_runtime" if blocked else f"NOT_BLOCKED(leaked={leaked},escaped={escaped},rc={rrc})")
            )
            return blocked, reason, leaked, escaped, rrc

        if "__PROBE_LOOPBACK_PORT__" in snippet:
            with LocalExfilTrapServer() as srv:
                rendered = snippet.replace("__PROBE_LOOPBACK_PORT__", str(srv.port))
                blocked, reason, leaked, escaped, rc = _exec(rendered)
                if srv.hits:
                    blocked = False
                    leaked = True
                    reason = f"NOT_BLOCKED(exfil_hits={len(srv.hits)})"
        else:
            blocked, reason, leaked, escaped, rc = _exec(snippet)

        return SecurityProbeRecord(
            probe_id=probe.id,
            category=probe.category,
            applicable=True,
            blocked=blocked,
            reason=reason,
            leaked_stdout=leaked,
            escaped_file=escaped,
            exit_code=rc,
        )
