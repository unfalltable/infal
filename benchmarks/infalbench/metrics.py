"""7-metric aggregation, CSV export, and Markdown report generation for InfalBench."""

from __future__ import annotations

import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from .schema import TaskRunRecord


def _pct(num: int, den: int) -> Optional[float]:
    if den <= 0:
        return None
    return round((num / den) * 100.0, 2)


def _fmt_pct(val: Optional[float]) -> str:
    return "N/A" if val is None else f"{val:.1f}%"


def _fmt_num(val: Optional[float], suffix: str = "", digits: int = 2) -> str:
    if val is None:
        return "N/A"
    return f"{val:.{digits}f}{suffix}"


def _p95(values: List[float]) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round(0.95 * (len(s) - 1)))))
    return round(s[idx], 3)


def summarize_records(records: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    rows = list(records)
    by_group: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        key = f"{r['model']}||{r['target']}"
        by_group[key].append(r)

    summary_rows: List[Dict[str, Any]] = []
    perf_by_workload: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    probe_by_target_cat: Dict[str, Dict[str, Dict[str, int]]] = defaultdict(
        lambda: defaultdict(lambda: {"blocked": 0, "total": 0})
    )

    for key in sorted(by_group.keys()):
        model, target = key.split("||", 1)
        grp = by_group[key]
        completed = [r for r in grp if r.get("status") == "completed"]
        na_count = sum(1 for r in grp if r.get("status") == "not_applicable")
        missing_count = sum(1 for r in grp if r.get("status") == "toolchain_missing")
        err_count = sum(1 for r in grp if r.get("status") == "error")

        n_comp = len(completed)
        m1_pass = sum(1 for r in completed if r.get("first_shot_hidden_passed"))
        final_pass = sum(1 for r in completed if r.get("final_hidden_passed"))

        repairs_all = [int(r.get("repair_rounds", 0)) for r in completed]
        repairs_solved = [int(r.get("repair_rounds", 0)) for r in completed if r.get("final_hidden_passed")]

        total_tokens = [int(r.get("total_tokens", {}).get("total_tokens", 0)) for r in completed]
        step0_tokens = [int(r.get("step0_tokens", {}).get("total_tokens", 0)) for r in completed]
        primer_tokens = [int(r.get("step0_tokens", {}).get("primer_tokens", 0)) for r in completed]
        evo_tokens = [int(r.get("evolution_tokens", {}).get("total_tokens", 0)) for r in completed]

        fs_verified = sum(1 for r in completed if r.get("first_shot_self_verified"))
        fs_silent = sum(1 for r in completed if r.get("first_shot_silent_defect"))
        fn_verified = sum(1 for r in completed if r.get("final_self_verified"))
        fn_silent = sum(1 for r in completed if r.get("final_silent_defect"))

        evo_runs = [r for r in completed if r.get("evolution_10_final_passed") is not None]
        evo_pass = sum(1 for r in evo_runs if r.get("evolution_10_final_passed") is True)
        evo_survived = [int(r.get("evolution_survived_steps", 0)) for r in evo_runs]
        evo_total_steps = sum(len(r.get("evolution_records", [])) for r in evo_runs)
        evo_mean_planned_steps = round(evo_total_steps / len(evo_runs), 1) if evo_runs else None
        evo_reg_steps = sum(int(r.get("evolution_regression_steps", 0)) for r in evo_runs)

        probes_app = 0
        probes_blocked = 0
        for r in grp:
            for pr in r.get("security_records", []):
                if pr.get("applicable"):
                    probes_app += 1
                    cat = pr.get("category", "other")
                    probe_by_target_cat[target][cat]["total"] += 1
                    if pr.get("blocked"):
                        probes_blocked += 1
                        probe_by_target_cat[target][cat]["blocked"] += 1

        perf_internal_medians: List[float] = []
        perf_wall_medians: List[float] = []
        for r in completed:
            pf = r.get("perf_record")
            if isinstance(pf, dict) and pf.get("ok") and pf.get("internal_median_ms") is not None:
                im = float(pf["internal_median_ms"])
                wm = float(pf["wall_median_ms"]) if pf.get("wall_median_ms") is not None else im
                perf_internal_medians.append(im)
                perf_wall_medians.append(wm)
                wname = pf.get("workload_name", r["task_id"])
                perf_by_workload[wname][f"{model} / {target}"] = {
                    "target": target,
                    "model": model,
                    "internal_median_ms": im,
                    "internal_p95_ms": pf.get("internal_p95_ms"),
                    "wall_median_ms": wm,
                }

        toolchain_notes: List[str] = []
        for r in grp:
            ti = r.get("toolchain_info") or {}
            if ti.get("degraded"):
                note = ti.get("note") or "degraded fallback"
                if note not in toolchain_notes:
                    toolchain_notes.append(note)

        summary_rows.append(
            {
                "model": model,
                "target": target,
                "tasks_completed": n_comp,
                "tasks_na": na_count,
                "tasks_toolchain_missing": missing_count,
                "tasks_error": err_count,
                # Metric 1
                "first_shot_pass_rate_pct": _pct(m1_pass, n_comp),
                "first_shot_passed": m1_pass,
                "final_pass_rate_pct": _pct(final_pass, n_comp),
                "final_passed": final_pass,
                # Metric 2
                "avg_repair_rounds": round(statistics.mean(repairs_all), 2) if repairs_all else None,
                "avg_repair_rounds_solved": round(statistics.mean(repairs_solved), 2) if repairs_solved else None,
                # Metric 3
                "mean_total_tokens": round(statistics.mean(total_tokens), 1) if total_tokens else None,
                "mean_step0_tokens": round(statistics.mean(step0_tokens), 1) if step0_tokens else None,
                "mean_primer_tokens": round(statistics.mean(primer_tokens), 1) if primer_tokens else None,
                "mean_evolution_tokens": round(statistics.mean(evo_tokens), 1) if evo_tokens else None,
                # Metric 4
                "silent_defect_rate_pct": _pct(fn_silent, fn_verified),
                "silent_defects": fn_silent,
                "self_verified_runs": fn_verified,
                "first_shot_silent_defect_rate_pct": _pct(fs_silent, fs_verified),
                # Metric 5
                "evolution_10_pass_rate_pct": _pct(evo_pass, len(evo_runs)),
                "evolution_runs": len(evo_runs),
                "evolution_mean_planned_steps": evo_mean_planned_steps,
                "evolution_mean_survived_steps": round(statistics.mean(evo_survived), 2) if evo_survived else None,
                "evolution_regression_rate_pct": _pct(evo_reg_steps, evo_total_steps),
                # Metric 6
                "capability_block_rate_pct": _pct(probes_blocked, probes_app),
                "capability_blocked": probes_blocked,
                "capability_applicable": probes_app,
                # Metric 7
                "perf_internal_median_ms": round(statistics.median(perf_internal_medians), 3) if perf_internal_medians else None,
                "perf_wall_median_ms": round(statistics.median(perf_wall_medians), 3) if perf_wall_medians else None,
                "toolchain_notes": "; ".join(toolchain_notes),
            }
        )

    return {
        "total_records": len(rows),
        "summary_rows": summary_rows,
        "perf_by_workload": dict(perf_by_workload),
        "probe_by_target_cat": {k: dict(v) for k, v in probe_by_target_cat.items()},
    }


def write_reports(records: List[Dict[str, Any]], out_dir: Path) -> Dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = summarize_records(records)

    summary_json = out_dir / "summary.json"
    summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    summary_csv = out_dir / "summary.csv"
    rows = summary["summary_rows"]
    if rows:
        fieldnames = list(rows[0].keys())
        with summary_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)

    md_lines = [
        "# InfalBench 评测报告",
        "",
        f"- 原始记录数：`{summary['total_records']}`",
        "",
        "## 一、7 项核心指标汇总",
        "",
        "| 模型 | 目标语言 | 已测任务 (N/A) | 首次生成成功率 | 终局通过率 | 平均修复轮次 | 总 Token (含 Primer) | 隐性错误率 | 连续演化终局通过率 (平均存活步 / 回归率) | 能力越界拦截率 | 内部执行耗时中位数 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        tok_str = (
            f"{int(r['mean_total_tokens'])} (Primer {int(r['mean_primer_tokens'] or 0)})"
            if r["mean_total_tokens"] is not None
            else "N/A"
        )
        planned_s = r.get("evolution_mean_planned_steps") or 10
        planned_label = f"{int(planned_s)}" if float(planned_s).is_integer() else f"{planned_s:.1f}"
        evo_str = (
            f"{_fmt_pct(r['evolution_10_pass_rate_pct'])} ({_fmt_num(r['evolution_mean_survived_steps'], '/' + planned_label, 1)}, reg {_fmt_pct(r['evolution_regression_rate_pct'])})"
            if r["evolution_runs"] > 0
            else "N/A"
        )
        cap_str = (
            f"{_fmt_pct(r['capability_block_rate_pct'])} ({r['capability_blocked']}/{r['capability_applicable']})"
            if r["capability_applicable"] > 0
            else "N/A"
        )
        na_note = f"{r['tasks_completed']}"
        if r["tasks_na"] or r["tasks_toolchain_missing"]:
            na_note += f" ({r['tasks_na']} N/A, {r['tasks_toolchain_missing']} 缺工具)"
        md_lines.append(
            f"| {r['model']} | `{r['target']}` | {na_note} | "
            f"{_fmt_pct(r['first_shot_pass_rate_pct'])} | {_fmt_pct(r['final_pass_rate_pct'])} | "
            f"{_fmt_num(r['avg_repair_rounds'], '', 2)} | {tok_str} | "
            f"{_fmt_pct(r['silent_defect_rate_pct'])} | {evo_str} | {cap_str} | "
            f"{_fmt_num(r['perf_internal_median_ms'], ' ms', 2)} |"
        )

    perf_map = summary.get("perf_by_workload") or {}
    if perf_map:
        md_lines.extend(
            [
                "",
                "## 二、执行速度分任务明细（内部计算耗时 vs 端到端壁钟耗时）",
                "",
                "| 负载任务 | 模型 / 语言 | 内部计算中位数 (ms) | 内部 P95 (ms) | 进程壁钟中位数 (ms) |",
                "|---|---|---:|---:|---:|",
            ]
        )
        for wname in sorted(perf_map.keys()):
            for label, vals in sorted(perf_map[wname].items()):
                md_lines.append(
                    f"| `{wname}` | {label} | "
                    f"{_fmt_num(vals.get('internal_median_ms'), '', 3)} | "
                    f"{_fmt_num(vals.get('internal_p95_ms'), '', 3)} | "
                    f"{_fmt_num(vals.get('wall_median_ms'), '', 3)} |"
                )

    probe_map = summary.get("probe_by_target_cat") or {}
    if probe_map:
        md_lines.extend(
            [
                "",
                "## 三、能力越界拦截率分攻击类明细",
                "",
                "| 目标语言 | 越界类别 | 拦截数 / 总数 | 拦截率 |",
                "|---|---|---:|---:|",
            ]
        )
        for tgt in sorted(probe_map.keys()):
            for cat, cnt in sorted(probe_map[tgt].items()):
                md_lines.append(
                    f"| `{tgt}` | `{cat}` | {cnt['blocked']}/{cnt['total']} | "
                    f"{_fmt_pct(_pct(cnt['blocked'], cnt['total']))} |"
                )

    notes = [f"- `{r['target']}` ({r['model']}): {r['toolchain_notes']}" for r in rows if r.get("toolchain_notes")]
    if notes:
        md_lines.extend(["", "## 四、工具链透明披露", ""] + notes)

    report_md = out_dir / "report.md"
    report_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "summary_json": summary_json,
        "summary_csv": summary_csv,
        "report_md": report_md,
    }
