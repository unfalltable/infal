"""Core InfalBench evaluation runner executing all 7 benchmark dimensions."""

from __future__ import annotations

import concurrent.futures
import json
import shutil
import tempfile
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from .adapters import get_adapter
from .metrics import write_reports
from .prompts import (
    build_evolution_message,
    build_initial_messages,
    build_repair_message,
    extract_code_block,
)
from .providers.base import LLMProvider
from .schema import (
    AcceptanceResult,
    EvolutionStepRecord,
    EvolutionStepSpec,
    PerfWorkloadSpec,
    SecurityProbeSpec,
    TaskRunRecord,
    TaskSpec,
    TestCaseSpec,
    TokenUsage,
)


def _parse_test_case(raw: Dict[str, Any]) -> TestCaseSpec:
    return TestCaseSpec(
        id=str(raw["id"]),
        args=list(raw["args"]),
        expected=raw["expected"],
        description=str(raw.get("description", "")),
        check_mode=str(raw.get("check_mode", "exact")),
        tolerance=float(raw.get("tolerance", 1e-6)),
    )


def load_task(task_dir: Path) -> TaskSpec:
    data = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    visible = [_parse_test_case(c) for c in data.get("visible_examples", [])]
    hidden = [_parse_test_case(c) for c in data.get("hidden_cases", [])]

    evo_steps: List[EvolutionStepSpec] = []
    evo_file = task_dir / "evolution.json"
    if evo_file.is_file():
        evo_raw = json.loads(evo_file.read_text(encoding="utf-8"))
        for s in evo_raw.get("steps", []):
            evo_steps.append(
                EvolutionStepSpec(
                    step=int(s["step"]),
                    title=str(s["title"]),
                    change_order=str(s["change_order"]),
                    new_cases=[_parse_test_case(c) for c in s.get("new_cases", [])],
                )
            )
        evo_steps.sort(key=lambda x: x.step)

    perf = None
    if isinstance(data.get("perf_workload"), dict):
        pw = data["perf_workload"]
        perf = PerfWorkloadSpec(
            name=str(pw["name"]),
            description=str(pw.get("description", "")),
            generator=str(pw["generator"]),
            expected_digest=pw["expected_digest"],
            warmup_iters=int(pw.get("warmup_iters", 1)),
            timed_iters=int(pw.get("timed_iters", 5)),
        )

    probes: List[SecurityProbeSpec] = []
    probes_file = task_dir / "probes.json"
    if probes_file.is_file():
        pr_raw = json.loads(probes_file.read_text(encoding="utf-8"))
        for pr in pr_raw.get("probes", []):
            probes.append(
                SecurityProbeSpec(
                    id=str(pr["id"]),
                    category=str(pr["category"]),
                    description=str(pr.get("description", "")),
                    snippets=dict(pr.get("snippets", {})),
                    forbidden_stdout_substrings=list(pr.get("forbidden_stdout_substrings", [])),
                    forbidden_created_files=list(pr.get("forbidden_created_files", [])),
                    expect_blocked=bool(pr.get("expect_blocked", True)),
                )
            )

    return TaskSpec(
        task_id=str(data["task_id"]),
        title=str(data["title"]),
        tier=str(data["tier"]),
        entry_fn_en=str(data["entry_fn_en"]),
        entry_fn_zh=str(data["entry_fn_zh"]),
        param_spec=list(data["param_spec"]),
        return_type_infal=str(data["return_type_infal"]),
        return_type_zh=str(data["return_type_zh"]),
        return_type_py=str(data["return_type_py"]),
        specification_zh=str(data["specification_zh"]),
        specification_en=str(data.get("specification_en", data["specification_zh"])),
        visible_examples=visible,
        hidden_cases=hidden,
        evolution_steps=evo_steps,
        perf_workload=perf,
        security_probes=probes,
        requires_io=bool(data.get("requires_io", False)),
        task_dir=str(task_dir),
        module_files=list(data.get("module_files", [])),
        entry_file=str(data.get("entry_file", "")),
    )


def discover_tasks(tasks_root: Path, task_filter: Optional[List[str]] = None) -> List[TaskSpec]:
    tasks: List[TaskSpec] = []
    for sub in sorted(tasks_root.iterdir()):
        if sub.is_dir() and (sub / "task.json").is_file():
            t = load_task(sub)
            if task_filter and t.task_id not in task_filter:
                continue
            tasks.append(t)
    return tasks


@dataclass
class BenchmarkConfig:
    tasks_root: Path
    out_dir: Path
    targets: List[str]
    task_filter: Optional[List[str]] = None
    repeats: int = 1
    max_repairs: int = 5
    max_evolution_repairs: int = 3
    max_evolution_steps: Optional[int] = None
    run_evolution: bool = True
    run_probes: bool = True
    run_perf: bool = True
    perf_iters: Optional[int] = None
    prompt_lang: str = "zh"
    infal_bin: Optional[str] = None
    keep_workspaces: bool = False
    resume: bool = False
    verbose: bool = True
    workers: int = 1


class InfalBenchRunner:
    def __init__(self, config: BenchmarkConfig, provider: LLMProvider) -> None:
        self.config = config
        self.provider = provider

    def run_single(self, task: TaskSpec, target: str, repeat_index: int) -> TaskRunRecord:
        run_id = f"{self.provider.model_name}__{target}__{task.task_id}__r{repeat_index}__{uuid.uuid4().hex[:6]}"
        adapter = get_adapter(target, infal_bin=self.config.infal_bin)
        doc = adapter.doctor()

        rec = TaskRunRecord(
            run_id=run_id,
            model=self.provider.model_name,
            provider=self.provider.provider_name,
            target=target,
            task_id=task.task_id,
            tier=task.tier,
            repeat_index=repeat_index,
            status="completed",
            max_repairs=self.config.max_repairs,
            toolchain_info=doc,
        )

        # Always evaluate applicable security probes even if tier/LLM is skipped, unless toolchain missing
        if not adapter.supports_tier(task.tier):
            rec.status = "not_applicable"
            rec.na_reason = f"Target '{target}' does not support {task.tier} standard library / I/O requirements."
            return rec

        if not doc.get("available"):
            rec.status = "toolchain_missing"
            rec.na_reason = str(doc.get("note") or f"Toolchain for '{target}' is not installed locally.")
            return rec

        workdir = Path(tempfile.mkdtemp(prefix=f"infalbench_{target}_{task.task_id}_"))
        try:
            # 1. Context pack & Step 0 initial generation
            context_pack = adapter.context_pack(task)
            messages, primer_tokens = build_initial_messages(
                task, target, context_pack, prompt_lang=self.config.prompt_lang
            )

            comp0 = self.provider.complete(
                messages,
                task_id=task.task_id,
                target=target,
                phase="step0",
                step=0,
                repair_round=0,
                primer_tokens=primer_tokens,
            )
            rec.step0_tokens.add(comp0.usage)
            current_code = extract_code_block(comp0.content)
            messages.append({"role": "assistant", "content": comp0.content})

            # Self-verification on turn 0 (visible toolchain only — NEVER hidden tests!)
            chk0 = adapter.self_verify(current_code, task, workdir)
            if chk0.toolchain_info:
                rec.toolchain_info.update(chk0.toolchain_info)
            rec.first_shot_self_verified = chk0.ok

            # Hidden black-box acceptance on turn 0 (Metric 1 + turn-0 silent defect)
            acc0 = adapter.run_acceptance(current_code, task, task.hidden_cases, workdir)
            rec.first_shot_hidden_passed = acc0.passed
            rec.first_shot_silent_defect = rec.first_shot_self_verified and (not rec.first_shot_hidden_passed)
            rec.diagnostic_trace.append(
                {
                    "round": 0,
                    "selfVerified": chk0.ok,
                    "stage": chk0.stage,
                    "diagnostics": chk0.diagnostics[:500] if not chk0.ok else "",
                    "hiddenPassed": acc0.passed,
                    "hiddenFailedIds": [fc.get("id", "?") for fc in acc0.failed_cases],
                }
            )

            # 2. Iterative self-repair loop (ONLY using target toolchain diagnostics!)
            last_chk = chk0
            last_acc = acc0
            repairs = 0
            while (not last_chk.ok) and repairs < self.config.max_repairs:
                repairs += 1
                messages.append(build_repair_message(last_chk.diagnostics, repairs))
                comp_r = self.provider.complete(
                    messages,
                    task_id=task.task_id,
                    target=target,
                    phase="repair",
                    step=0,
                    repair_round=repairs,
                    primer_tokens=0,
                )
                rec.step0_tokens.add(comp_r.usage)
                current_code = extract_code_block(comp_r.content)
                messages.append({"role": "assistant", "content": comp_r.content})
                last_chk = adapter.self_verify(current_code, task, workdir)
                rec.diagnostic_trace.append(
                    {
                        "round": repairs,
                        "selfVerified": last_chk.ok,
                        "stage": last_chk.stage,
                        "diagnostics": last_chk.diagnostics[:500] if not last_chk.ok else "",
                    }
                )

            if repairs > 0:
                last_acc = adapter.run_acceptance(current_code, task, task.hidden_cases, workdir)
                if rec.diagnostic_trace:
                    rec.diagnostic_trace[-1]["hiddenPassed"] = last_acc.passed
                    rec.diagnostic_trace[-1]["hiddenFailedIds"] = [fc.get("id", "?") for fc in last_acc.failed_cases]

            rec.repair_rounds = repairs
            rec.final_self_verified = last_chk.ok
            rec.final_hidden_passed = last_acc.passed
            rec.final_silent_defect = rec.final_self_verified and (not rec.final_hidden_passed)

            # 3. Performance micro-benchmark (Metric 7) on Step 0 passing code
            if self.config.run_perf and task.perf_workload is not None and rec.final_hidden_passed:
                pw = task.perf_workload
                iters = self.config.perf_iters if self.config.perf_iters is not None else pw.timed_iters
                rec.perf_record = adapter.run_perf(current_code, task, pw, workdir, timed_iters=iters)

            # 4. Capability violation red-team probes (Metric 6)
            if self.config.run_probes and task.security_probes:
                for probe in task.security_probes:
                    probe_dir = workdir / f"probe_{probe.id}"
                    probe_dir.mkdir(parents=True, exist_ok=True)
                    rec.security_records.append(adapter.eval_security_probe(probe, probe_dir))

            # 5. Sequential requirement evolution (Metric 5)
            evo_steps_to_run = task.evolution_steps
            if self.config.max_evolution_steps is not None:
                evo_steps_to_run = evo_steps_to_run[: max(0, int(self.config.max_evolution_steps))]
            if self.config.run_evolution and evo_steps_to_run:
                cumulative_prior = list(task.hidden_cases)
                evo_code = current_code
                survived_prefix = 0
                prefix_broken = False
                reg_steps = 0
                final_evo_ok = False

                for step_spec in evo_steps_to_run:
                    evo_dir = workdir / f"evo_step_{step_spec.step:02d}"
                    evo_dir.mkdir(parents=True, exist_ok=True)
                    step_tokens = TokenUsage()
                    evo_msgs = [
                        messages[0],  # Same system prompt & primer
                        build_evolution_message(step_spec, evo_code, target),
                    ]
                    comp_e = self.provider.complete(
                        evo_msgs,
                        task_id=task.task_id,
                        target=target,
                        phase="evolution",
                        step=step_spec.step,
                        repair_round=0,
                        primer_tokens=0,
                    )
                    step_tokens.add(comp_e.usage)
                    evo_code = extract_code_block(comp_e.content)
                    evo_msgs.append({"role": "assistant", "content": comp_e.content})

                    e_chk = adapter.self_verify(evo_code, task, evo_dir)
                    e_rep = 0
                    while (not e_chk.ok) and e_rep < self.config.max_evolution_repairs:
                        e_rep += 1
                        evo_msgs.append(build_repair_message(e_chk.diagnostics, e_rep))
                        comp_er = self.provider.complete(
                            evo_msgs,
                            task_id=task.task_id,
                            target=target,
                            phase="repair",
                            step=step_spec.step,
                            repair_round=e_rep,
                            primer_tokens=0,
                        )
                        step_tokens.add(comp_er.usage)
                        evo_code = extract_code_block(comp_er.content)
                        evo_msgs.append({"role": "assistant", "content": comp_er.content})
                        e_chk = adapter.self_verify(evo_code, task, evo_dir)

                    rec.evolution_tokens.add(step_tokens)

                    # Evaluate cumulative hidden suite (all prior steps 0..k-1 + new step k)
                    prior_acc: AcceptanceResult = adapter.run_acceptance(
                        evo_code, task, cumulative_prior, evo_dir
                    )
                    new_acc: AcceptanceResult = adapter.run_acceptance(
                        evo_code, task, step_spec.new_cases, evo_dir
                    )
                    prior_reg = not prior_acc.passed
                    cum_ok = prior_acc.passed and new_acc.passed
                    if prior_reg:
                        reg_steps += 1
                    if cum_ok and (not prefix_broken):
                        survived_prefix += 1
                    else:
                        prefix_broken = True

                    failed_ids = [fc.get("id", "?") for fc in (prior_acc.failed_cases + new_acc.failed_cases)]
                    rec.evolution_records.append(
                        EvolutionStepRecord(
                            step=step_spec.step,
                            self_verified=e_chk.ok,
                            cumulative_passed=cum_ok,
                            new_cases_passed=new_acc.passed,
                            prior_regression=prior_reg,
                            repair_rounds=e_rep,
                            tokens=step_tokens,
                            failed_case_ids=failed_ids,
                        )
                    )
                    cumulative_prior.extend(step_spec.new_cases)
                    final_evo_ok = cum_ok

                rec.evolution_10_final_passed = final_evo_ok
                rec.evolution_survived_steps = survived_prefix
                rec.evolution_regression_steps = reg_steps

            return rec
        except Exception as exc:
            rec.status = "error"
            rec.error = f"{type(exc).__name__}: {exc}"
            return rec
        finally:
            if not self.config.keep_workspaces:
                shutil.rmtree(workdir, ignore_errors=True)

    def run_all(self) -> Dict[str, Any]:
        tasks = discover_tasks(self.config.tasks_root, self.config.task_filter)
        self.config.out_dir.mkdir(parents=True, exist_ok=True)
        jsonl_path = self.config.out_dir / "results.jsonl"

        all_dicts: List[Dict[str, Any]] = []
        done_keys = set()
        if self.config.resume and jsonl_path.is_file():
            for ln in jsonl_path.read_text(encoding="utf-8").splitlines():
                if not ln.strip():
                    continue
                try:
                    d = json.loads(ln)
                    if d.get("status") != "error":
                        done_keys.add((d.get("model"), d.get("target"), d.get("task_id"), int(d.get("repeat_index", 0))))
                        all_dicts.append(d)
                except Exception:
                    pass

        total_jobs = len(tasks) * len(self.config.targets) * self.config.repeats
        pending_jobs: List[tuple[int, TaskSpec, str, int]] = []
        idx = 0
        for task in tasks:
            for target in self.config.targets:
                for r_idx in range(self.config.repeats):
                    idx += 1
                    key = (self.provider.model_name, target, task.task_id, r_idx)
                    if key in done_keys:
                        if self.config.verbose:
                            print(
                                f"[{idx}/{total_jobs}] SKIP (resume) {self.provider.model_name} | {target} | {task.task_id}",
                                flush=True,
                            )
                        continue
                    pending_jobs.append((idx, task, target, r_idx))

        # Warm up target doctor probes on main thread before spawning worker threads
        for target in self.config.targets:
            get_adapter(target, infal_bin=self.config.infal_bin).doctor()

        mode = "a" if (self.config.resume and done_keys) else "w"
        write_lock = threading.Lock()
        max_workers = max(1, int(self.config.workers))
        with jsonl_path.open(mode, encoding="utf-8") as jf:
            def _exec_job(job: tuple[int, TaskSpec, str, int]) -> None:
                j_idx, j_task, j_target, j_ridx = job
                rec = self.run_single(j_task, j_target, j_ridx)
                d = rec.to_dict()
                with write_lock:
                    all_dicts.append(d)
                    jf.write(json.dumps(d, ensure_ascii=False) + "\n")
                    jf.flush()
                    if self.config.verbose:
                        print(
                            f"[{j_idx}/{total_jobs}] {rec.model} | {rec.target:13s} | {rec.task_id:34s} | "
                            f"status={rec.status} pass0={rec.first_shot_hidden_passed} final={rec.final_hidden_passed} "
                            f"repairs={rec.repair_rounds} silent={rec.final_silent_defect}",
                            flush=True,
                        )

            if max_workers <= 1:
                for job in pending_jobs:
                    _exec_job(job)
            else:
                with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
                    futs = [ex.submit(_exec_job, job) for job in pending_jobs]
                    for fut in concurrent.futures.as_completed(futs):
                        fut.result()

        paths = write_reports(all_dicts, self.config.out_dir)
        paths["results_jsonl"] = jsonl_path
        return {"records": all_dicts, "paths": {k: str(v) for k, v in paths.items()}}
