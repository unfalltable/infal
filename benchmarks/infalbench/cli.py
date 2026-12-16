"""Command-line entrypoint for InfalBench v1.0.

Usage examples:
  py -m benchmarks.infalbench.cli doctor
  py -m benchmarks.infalbench.cli list
  py -m benchmarks.infalbench.cli run --provider replay-golden --out benchmarks/infalbench/results/golden
  py -m benchmarks.infalbench.cli run --provider openai --model gpt-4.1 --targets infal-nl,infal-orth,python-bare,python-strict --out results/run1
  py -m benchmarks.infalbench.cli report benchmarks/infalbench/results/golden/results.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List

from .adapters import ALL_TARGETS, get_adapter
from .metrics import write_reports
from .providers import OpenAICompatibleProvider, ReplayScriptedProvider
from .runner import BenchmarkConfig, InfalBenchRunner, discover_tasks

PKG_ROOT = Path(__file__).resolve().parent
DEFAULT_TASKS_ROOT = PKG_ROOT / "tasks"


def cmd_doctor(args: argparse.Namespace) -> int:
    report = []
    for t in ALL_TARGETS:
        ad = get_adapter(t, infal_bin=args.infal_bin)
        info = ad.doctor()
        info["supportsTierA"] = ad.supports_tier("tier_a")
        info["supportsTierB"] = ad.supports_tier("tier_b")
        report.append(info)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("InfalBench Toolchain Doctor:")
        for r in report:
            icon = "OK" if r.get("available") else "MISSING"
            deg = " [degraded]" if r.get("degraded") else ""
            tiers = "TierA+TierB" if r["supportsTierB"] else "TierA-only"
            detail = r.get("version") or r.get("note") or ""
            print(f"  - {r['target']:14s} [{icon}{deg}] ({tiers}) {detail}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    tasks = discover_tasks(Path(args.tasks_root))
    if args.json:
        out = [
            {
                "task_id": t.task_id,
                "title": t.title,
                "tier": t.tier,
                "visible_examples": len(t.visible_examples),
                "hidden_cases": len(t.hidden_cases),
                "evolution_steps": len(t.evolution_steps),
                "security_probes": len(t.security_probes),
                "perf_workload": t.perf_workload.name if t.perf_workload else None,
            }
            for t in tasks
        ]
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"InfalBench Tasks ({len(tasks)} total):")
        for t in tasks:
            perf_s = t.perf_workload.name if t.perf_workload else "-"
            print(
                f"  - {t.task_id:28s} [{t.tier}] hidden={len(t.hidden_cases):2d} "
                f"evo={len(t.evolution_steps):2d} probes={len(t.security_probes)} perf={perf_s}  {t.title}"
            )
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    targets: List[str] = [x.strip() for x in args.targets.split(",") if x.strip()]
    task_filter = [x.strip() for x in args.tasks.split(",") if x.strip()] if args.tasks else None
    tasks_root = Path(args.tasks_root)

    if args.provider == "replay-golden":
        provider = ReplayScriptedProvider(tasks_root, mode="golden")
    elif args.provider == "replay-fault":
        provider = ReplayScriptedProvider(tasks_root, mode="fault_sim")
    elif args.provider == "openai":
        if not args.model:
            print("ERROR: --model is required when --provider=openai", file=sys.stderr)
            return 2
        provider = OpenAICompatibleProvider(
            model=args.model,
            api_key=args.api_key,
            base_url=args.base_url,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            seed=args.seed,
            reasoning_effort=args.reasoning_effort,
        )
    else:
        print(f"ERROR: unknown provider {args.provider}", file=sys.stderr)
        return 2

    cfg = BenchmarkConfig(
        tasks_root=tasks_root,
        out_dir=Path(args.out),
        targets=targets,
        task_filter=task_filter,
        repeats=args.repeats,
        max_repairs=args.max_repairs,
        max_evolution_repairs=args.max_evolution_repairs,
        max_evolution_steps=args.max_evolution_steps,
        run_evolution=not args.no_evolution,
        run_probes=not args.no_probes,
        run_perf=not args.no_perf,
        perf_iters=args.perf_iters,
        prompt_lang=args.prompt_lang,
        infal_bin=args.infal_bin,
        keep_workspaces=args.keep_workspaces,
        resume=args.resume,
        workers=args.workers,
    )
    runner = InfalBenchRunner(cfg, provider)
    res = runner.run_all()
    print(json.dumps({"completedRecords": len(res["records"]), "artifacts": res["paths"]}, ensure_ascii=False, indent=2))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    jsonl_path = Path(args.jsonl)
    records = [json.loads(ln) for ln in jsonl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    out_dir = Path(args.out) if args.out else jsonl_path.parent
    paths = write_reports(records, out_dir)
    print(json.dumps({k: str(v) for k, v in paths.items()}, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="infalbench", description="InfalBench v1.0 multi-language AI coding benchmark")
    p.add_argument("--tasks-root", default=str(DEFAULT_TASKS_ROOT))
    p.add_argument("--infal-bin", default=None)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_doc = sub.add_parser("doctor", help="Check availability of all 6 target language toolchains")
    p_doc.add_argument("--json", action="store_true")
    p_doc.set_defaults(func=cmd_doctor)

    p_ls = sub.add_parser("list", help="List benchmark tasks and dimensions")
    p_ls.add_argument("--json", action="store_true")
    p_ls.set_defaults(func=cmd_list)

    p_run = sub.add_parser("run", help="Run benchmark matrix")
    p_run.add_argument("--provider", choices=["replay-golden", "replay-fault", "openai"], default="replay-golden")
    p_run.add_argument("--model", default=None, help="Model name for --provider=openai")
    p_run.add_argument("--base-url", default=None, help="OpenAI-compatible base URL (or OPENAI_BASE_URL)")
    p_run.add_argument("--api-key", default=None, help="API key (or OPENAI_API_KEY)")
    p_run.add_argument("--temperature", type=float, default=0.0)
    p_run.add_argument("--max-tokens", type=int, default=4096)
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--reasoning-effort", default=None, help="Optional reasoning_effort hint (low/medium/high/max)")
    p_run.add_argument("--targets", default="infal-nl,infal-orth,python-bare,python-strict,ailang,vera")
    p_run.add_argument("--tasks", default=None, help="Comma-separated task_id filter")
    p_run.add_argument("--repeats", type=int, default=1)
    p_run.add_argument("--max-repairs", type=int, default=5)
    p_run.add_argument("--max-evolution-repairs", type=int, default=3)
    p_run.add_argument("--max-evolution-steps", type=int, default=None, help="Limit sequential evolution turns per task (default: all steps)")
    p_run.add_argument("--no-evolution", action="store_true")
    p_run.add_argument("--no-probes", action="store_true")
    p_run.add_argument("--no-perf", action="store_true")
    p_run.add_argument("--perf-iters", type=int, default=None)
    p_run.add_argument("--prompt-lang", choices=["zh", "en"], default="zh")
    p_run.add_argument("--keep-workspaces", action="store_true")
    p_run.add_argument("--resume", action="store_true", help="Resume from existing results.jsonl, skipping completed records")
    p_run.add_argument("--workers", type=int, default=1, help="Concurrent task workers (each isolated in its own temp dir)")
    p_run.add_argument("--out", required=True)
    p_run.set_defaults(func=cmd_run)

    p_rep = sub.add_parser("report", help="Regenerate summary.json, summary.csv, and report.md from results.jsonl")
    p_rep.add_argument("jsonl")
    p_rep.add_argument("--out", default=None)
    p_rep.set_defaults(func=cmd_report)
    return p


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
