"""Reproducible InfalBench v2.0 head-to-head multi-model runner (v0.49.0).

Reads API keys strictly from environment variables (NEVER hardcoded):
  - VOLCENGINE_API_KEY (enables `doubao` = doubao-seed-2-1-lite-260915 and `glm` = glm-5-3-flash-260828)
  - DEEPSEEK_API_KEY   (optional; enables `deepseek` = deepseek-chat)

Usage:
  py -m benchmarks.infalbench.run_v049_head_to_head --models doubao,glm --out benchmarks/infalbench/results/v049_head_to_head
  py -m benchmarks.infalbench.run_v049_head_to_head --merge-only --out benchmarks/infalbench/results/v049_head_to_head
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

from .metrics import write_reports
from .providers import OpenAICompatibleProvider
from .runner import BenchmarkConfig, InfalBenchRunner

PKG_ROOT = Path(__file__).resolve().parent
DEFAULT_TASKS_ROOT = PKG_ROOT / "tasks"
DEFAULT_TARGETS = ["infal-nl", "infal-en", "python-strict", "typescript"]

_WIN_USER_RE = re.compile(r"[A-Za-z]:\\{1,4}Users\\{1,4}[^\\\"/\s]+", re.IGNORECASE)
_WIN_USER_FWD_RE = re.compile(r"[A-Za-z]:/Users/[^\"/\s]+", re.IGNORECASE)
_POSIX_USER_RE = re.compile(r"/(?:Users|home)/[^/\"\s]+")


def _sanitize_value(obj: Any) -> Any:
    if isinstance(obj, str):
        s = _WIN_USER_RE.sub("<user_home>", obj)
        s = _WIN_USER_FWD_RE.sub("<user_home>", s)
        s = _POSIX_USER_RE.sub("<user_home>", s)
        return s
    if isinstance(obj, list):
        return [_sanitize_value(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _sanitize_value(v) for k, v in obj.items()}
    return obj


def _sanitize_toolchain_paths(rec: Dict[str, Any]) -> Dict[str, Any]:
    clean = _sanitize_value(rec)
    ti = clean.get("toolchain_info")
    if isinstance(ti, dict) and isinstance(ti.get("binary"), str):
        ti["binary"] = Path(ti["binary"]).name
    return clean


def merge_and_write(out_dir: Path) -> int:
    combined: List[Dict[str, Any]] = []
    for sub in sorted(out_dir.iterdir()):
        jl = sub / "results.jsonl"
        if sub.is_dir() and jl.is_file():
            for ln in jl.read_text(encoding="utf-8").splitlines():
                if ln.strip():
                    combined.append(_sanitize_toolchain_paths(json.loads(ln)))
    combined_jsonl = out_dir / "results.jsonl"
    with combined_jsonl.open("w", encoding="utf-8") as f:
        for r in combined:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    paths = write_reports(combined, out_dir)
    print(json.dumps({"totalRecords": len(combined), "paths": {k: str(v) for k, v in paths.items()}}, indent=2))
    return 0


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run reproducible InfalBench v2.0 multi-model head-to-head evaluation")
    ap.add_argument("--out", default=str(PKG_ROOT / "results" / "v049_head_to_head"))
    ap.add_argument("--targets", default=",".join(DEFAULT_TARGETS))
    ap.add_argument("--tasks", default=None, help="Optional comma-separated subset of task IDs")
    ap.add_argument("--max-repairs", type=int, default=4)
    ap.add_argument("--max-evolution-steps", type=int, default=3)
    ap.add_argument("--max-evolution-repairs", type=int, default=2)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--perf-iters", type=int, default=5)
    ap.add_argument("--infal-bin", default=None)
    ap.add_argument("--resume", action="store_true", default=True)
    ap.add_argument("--models", default="doubao,glm", help="Comma-separated: doubao,glm,deepseek")
    ap.add_argument("--merge-only", action="store_true", help="Merge existing model subdirectories into unified sanitized report")
    args = ap.parse_args(argv)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.merge_only:
        return merge_and_write(out_dir)

    targets = [x.strip() for x in args.targets.split(",") if x.strip()]
    task_filter = [x.strip() for x in args.tasks.split(",") if x.strip()] if args.tasks else None
    wanted_models = [x.strip().lower() for x in args.models.split(",") if x.strip()]

    providers: List[tuple[str, OpenAICompatibleProvider]] = []
    ark_key = os.environ.get("VOLCENGINE_API_KEY", "").strip()
    ark_url = os.environ.get("VOLCENGINE_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")

    if "doubao" in wanted_models:
        if ark_key:
            providers.append(
                (
                    "doubao_seed_2_1_lite",
                    OpenAICompatibleProvider(
                        model=os.environ.get("VOLCENGINE_DOUBAO_MODEL", "doubao-seed-2-1-lite-260915"),
                        api_key=ark_key,
                        base_url=ark_url,
                        temperature=0.0,
                        max_tokens=4096,
                        seed=42,
                        timeout_sec=180.0,
                    ),
                )
            )
        else:
            print("WARNING: VOLCENGINE_API_KEY not set; skipping doubao.", file=sys.stderr)

    if "glm" in wanted_models:
        if ark_key:
            providers.append(
                (
                    "glm_5_3_flash",
                    OpenAICompatibleProvider(
                        model=os.environ.get("VOLCENGINE_GLM_MODEL", "glm-5-3-flash-260828"),
                        api_key=ark_key,
                        base_url=ark_url,
                        temperature=0.0,
                        max_tokens=4096,
                        seed=42,
                        timeout_sec=180.0,
                        reasoning_effort="low",
                    ),
                )
            )
        else:
            print("WARNING: VOLCENGINE_API_KEY not set; skipping glm.", file=sys.stderr)

    if "deepseek" in wanted_models:
        ds_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if ds_key:
            providers.append(
                (
                    "deepseek_chat",
                    OpenAICompatibleProvider(
                        model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
                        api_key=ds_key,
                        base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
                        temperature=0.0,
                        max_tokens=4096,
                        seed=42,
                        timeout_sec=180.0,
                    ),
                )
            )
        else:
            print("WARNING: DEEPSEEK_API_KEY not set; skipping deepseek.", file=sys.stderr)

    if not providers:
        print("ERROR: No provider API keys found in environment.", file=sys.stderr)
        return 2

    for slug, prov in providers:
        sub_dir = out_dir / slug
        print(f"\n=== Running InfalBench v2.0: {prov.model_name} ({slug}) ===", flush=True)
        cfg = BenchmarkConfig(
            tasks_root=DEFAULT_TASKS_ROOT,
            out_dir=sub_dir,
            targets=targets,
            task_filter=task_filter,
            repeats=1,
            max_repairs=args.max_repairs,
            max_evolution_repairs=args.max_evolution_repairs,
            max_evolution_steps=args.max_evolution_steps,
            run_evolution=True,
            run_probes=True,
            run_perf=True,
            perf_iters=args.perf_iters,
            prompt_lang="zh",
            infal_bin=args.infal_bin,
            resume=args.resume,
            workers=args.workers,
        )
        InfalBenchRunner(cfg, prov).run_all()

    return merge_and_write(out_dir)


if __name__ == "__main__":
    raise SystemExit(main())
