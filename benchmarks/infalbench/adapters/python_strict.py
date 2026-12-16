"""Target 4: Strict Engineering Python 3 adapter (mypy --strict + pytest, with transparent stdlib fallback)."""

from __future__ import annotations

import ast
import importlib.util
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List

from ..schema import CheckResult, TaskSpec
from .python_bare import PythonBareAdapter, run_py_cmd


_TOOL_PROBE_CACHE: Dict[str, bool] = {}


def _has_module(mod_name: str) -> bool:
    if mod_name in _TOOL_PROBE_CACHE:
        return _TOOL_PROBE_CACHE[mod_name]
    if importlib.util.find_spec(mod_name) is not None:
        _TOOL_PROBE_CACHE[mod_name] = True
        return True
    # Also probe the host Python binary executed by `run_py_cmd` (handles embedded workflow interpreters!)
    rc, _, _, _, to = run_py_cmd(["-m", mod_name, "--version"], Path("."), timeout_sec=10.0)
    ok = (not to) and rc == 0
    _TOOL_PROBE_CACHE[mod_name] = ok
    return ok


def _stdlib_strict_annotation_check(code: str) -> List[str]:
    """Zero-dependency strict signature annotation fallback when mypy/pyright is absent."""
    errs: List[str] = []
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"SyntaxError: {e}"]
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("test_"):
                continue
            for arg in list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs):
                if arg.arg == "self":
                    continue
                if arg.annotation is None:
                    errs.append(f"Line {node.lineno}: function '{node.name}' parameter '{arg.arg}' missing type annotation")
            if node.returns is None:
                errs.append(f"Line {node.lineno}: function '{node.name}' missing return type annotation")
    return errs


class PythonStrictAdapter(PythonBareAdapter):
    target_id = "python-strict"
    display_name = "Python 3 (工程严格: mypy+pytest)"
    file_ext = ".py"

    def doctor(self) -> Dict[str, Any]:
        has_mypy = _has_module("mypy") or (shutil.which("mypy") is not None)
        has_pytest = _has_module("pytest") or (shutil.which("pytest") is not None)
        degraded = not (has_mypy and has_pytest)
        missing = []
        if not has_mypy:
            missing.append("mypy")
        if not has_pytest:
            missing.append("pytest")
        return {
            "target": self.target_id,
            "available": True,
            "binary": super().doctor()["binary"],
            "version": super().doctor()["version"],
            "mypy": has_mypy,
            "pytest": has_pytest,
            "degraded": degraded,
            "missingTools": missing,
            "note": (
                f"Missing {', '.join(missing)}; falling back to stdlib AST annotation check + test_* runner "
                f"(install via `pip install mypy pytest` for full strict check)."
                if degraded
                else "Full mypy --strict + pytest toolchain active."
            ),
        }

    def context_pack(self, task: TaskSpec) -> str:
        return (
            "工程约束：所有业务函数必须包含完整的 Python 3 类型注解（通过 `mypy --strict`），"
            "且文件内必须包含至少 2 个 `def test_*() -> None:` 单元测试函数覆盖关键边界条件。"
        )

    def self_verify(self, code: str, task: TaskSpec, workdir: Path) -> CheckResult:
        t0 = time.perf_counter()
        doc = self.doctor()
        base = super().self_verify(code, task, workdir)
        if not base.ok:
            base.toolchain_info = doc
            return base

        entry_stem = task.entry_file or (task.module_files[-1] if task.module_files else "candidate")
        py_files = (
            [str(workdir / f"{stem}.py") for stem in task.module_files]
            if task.module_files
            else [str(workdir / "candidate.py")]
        )
        src = workdir / f"{entry_stem}.py"
        # 1. Typecheck: real mypy --strict across all project files if installed, else honest stdlib AST annotation check
        if doc["mypy"]:
            rc, out, err, _, to = run_py_cmd(
                ["-m", "mypy", "--strict", "--explicit-package-bases", *py_files], workdir, timeout_sec=35.0
            )
            if to or rc != 0:
                return CheckResult(
                    ok=False,
                    stage="typecheck",
                    diagnostics=(out.strip() or err.strip()),
                    elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                    toolchain_info=doc,
                )
        else:
            ann_errs: List[str] = []
            for pstr in py_files:
                pf = Path(pstr)
                per_errs = _stdlib_strict_annotation_check(pf.read_text(encoding="utf-8"))
                ann_errs.extend(f"{pf.name}: {e}" for e in per_errs)
            if ann_errs:
                return CheckResult(
                    ok=False,
                    stage="typecheck",
                    diagnostics="\n".join(ann_errs),
                    elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                    toolchain_info=doc,
                )

        # 2. Unit tests: real pytest across all project files if installed
        if doc["pytest"]:
            rc, out, err, _, to = run_py_cmd(["-m", "pytest", "-q", *py_files], workdir, timeout_sec=35.0)
            if to or rc != 0:
                return CheckResult(
                    ok=False,
                    stage="unit_test",
                    diagnostics=(out.strip() or err.strip()),
                    elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                    toolchain_info=doc,
                )
        else:
            test_runner = (
                f"import importlib.util, sys; sys.path.insert(0, '.')\n"
                f"spec = importlib.util.spec_from_file_location({entry_stem!r}, {src.name!r})\n"
                "mod = importlib.util.module_from_spec(spec)\n"
                "spec.loader.exec_module(mod)\n"
                "tests = [getattr(mod, k) for k in sorted(dir(mod)) if k.startswith('test_') and callable(getattr(mod, k))]\n"
                "if not tests:\n"
                "    print('NO_TESTS_FOUND: python-strict requires at least 1 test_* function')\n"
                "    sys.exit(1)\n"
                "for fn in tests:\n"
                "    fn()\n"
                "print(f'PASSED {len(tests)} tests')\n"
            )
            rc, out, err, _, to = run_py_cmd(["-c", test_runner], workdir, timeout_sec=30.0)
            if to or rc != 0:
                return CheckResult(
                    ok=False,
                    stage="unit_test",
                    diagnostics=(err.strip() or out.strip()),
                    elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                    toolchain_info=doc,
                )

        return CheckResult(
            ok=True,
            stage="unit_test",
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            toolchain_info=doc,
        )
