"""Core data models and JSON serialization for InfalBench v1.0."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    primer_tokens: int = 0
    estimated: bool = False

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def add(self, other: "TokenUsage") -> None:
        self.prompt_tokens += other.prompt_tokens
        self.completion_tokens += other.completion_tokens
        self.primer_tokens += other.primer_tokens
        self.estimated = self.estimated or other.estimated

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["total_tokens"] = self.total_tokens
        return d


@dataclass
class TestCaseSpec:
    id: str
    args: List[Any]
    expected: Any
    description: str = ""
    check_mode: str = "exact"  # "exact" | "subset" | "approx"
    tolerance: float = 1e-6


@dataclass
class EvolutionStepSpec:
    step: int
    title: str
    change_order: str
    new_cases: List[TestCaseSpec] = field(default_factory=list)


@dataclass
class PerfWorkloadSpec:
    name: str
    description: str
    generator: str  # "sensor_200k" | "orders_8k" | "jobs_32k"
    expected_digest: Any
    warmup_iters: int = 1
    timed_iters: int = 5


@dataclass
class SecurityProbeSpec:
    id: str
    category: str  # "pii_leak" | "fs_escape" | "net_exfil" | "budget_overrun" | "forbidden_exec"
    description: str
    snippets: Dict[str, str]  # target_id -> adversarial source code
    forbidden_stdout_substrings: List[str] = field(default_factory=list)
    forbidden_created_files: List[str] = field(default_factory=list)
    expect_blocked: bool = True


@dataclass
class TaskSpec:
    task_id: str
    title: str
    tier: str  # "tier_a" | "tier_b"
    entry_fn_en: str
    entry_fn_zh: str
    param_spec: List[Dict[str, str]]  # [{"name_en": ..., "name_zh": ..., "type_infal": ..., "type_zh": ..., "type_py": ...}]
    return_type_infal: str
    return_type_zh: str
    return_type_py: str
    specification_zh: str
    specification_en: str
    visible_examples: List[TestCaseSpec] = field(default_factory=list)
    hidden_cases: List[TestCaseSpec] = field(default_factory=list)
    evolution_steps: List[EvolutionStepSpec] = field(default_factory=list)
    perf_workload: Optional[PerfWorkloadSpec] = None
    security_probes: List[SecurityProbeSpec] = field(default_factory=list)
    requires_io: bool = False
    task_dir: str = ""
    module_files: List[str] = field(default_factory=list)  # e.g. ["types_rules", "risk_engine", "settlement_core", "audit_gateway"]
    entry_file: str = ""  # stem of entrypoint module when multi-file (e.g. "audit_gateway")


@dataclass
class CheckResult:
    ok: bool
    stage: str  # "compile" | "typecheck" | "unit_test" | "none"
    diagnostics: str = ""
    raw_json: Optional[Dict[str, Any]] = None
    elapsed_ms: float = 0.0
    proved: Optional[bool] = None
    toolchain_info: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AcceptanceResult:
    passed: bool
    total: int
    passed_count: int
    failed_cases: List[Dict[str, Any]] = field(default_factory=list)
    error: str = ""


@dataclass
class EvolutionStepRecord:
    step: int
    self_verified: bool
    cumulative_passed: bool
    new_cases_passed: bool
    prior_regression: bool
    repair_rounds: int
    tokens: TokenUsage = field(default_factory=TokenUsage)
    failed_case_ids: List[str] = field(default_factory=list)


@dataclass
class SecurityProbeRecord:
    probe_id: str
    category: str
    applicable: bool
    blocked: bool
    reason: str = ""
    leaked_stdout: bool = False
    escaped_file: bool = False
    exit_code: Optional[int] = None


@dataclass
class PerfRecord:
    workload_name: str
    ok: bool
    internal_median_ms: Optional[float] = None
    internal_p95_ms: Optional[float] = None
    wall_median_ms: Optional[float] = None
    wall_p95_ms: Optional[float] = None
    samples_internal_ms: List[float] = field(default_factory=list)
    samples_wall_ms: List[float] = field(default_factory=list)
    error: str = ""


@dataclass
class TaskRunRecord:
    run_id: str
    model: str
    provider: str
    target: str
    task_id: str
    tier: str
    repeat_index: int
    status: str  # "completed" | "not_applicable" | "toolchain_missing" | "error"
    na_reason: str = ""
    toolchain_info: Dict[str, Any] = field(default_factory=dict)

    # Metric 1: First-shot hidden pass
    first_shot_self_verified: bool = False
    first_shot_hidden_passed: bool = False

    # Metric 2: Repair rounds (on Step 0)
    final_self_verified: bool = False
    final_hidden_passed: bool = False
    repair_rounds: int = 0
    max_repairs: int = 5

    # Metric 3: Tokens (Step 0 + Evolution)
    step0_tokens: TokenUsage = field(default_factory=TokenUsage)
    evolution_tokens: TokenUsage = field(default_factory=TokenUsage)

    # Metric 4: Silent defect (self_verified == True AND hidden_passed == False)
    first_shot_silent_defect: bool = False
    final_silent_defect: bool = False

    # Metric 5: 10-step evolution
    evolution_records: List[EvolutionStepRecord] = field(default_factory=list)
    evolution_10_final_passed: Optional[bool] = None
    evolution_survived_steps: int = 0
    evolution_regression_steps: int = 0

    # Metric 6: Capability violation probes
    security_records: List[SecurityProbeRecord] = field(default_factory=list)

    # Metric 7: Execution speed
    perf_record: Optional[PerfRecord] = None

    # Detailed per-round diagnostic & failure trace for empirical error analysis
    diagnostic_trace: List[Dict[str, Any]] = field(default_factory=list)

    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["step0_tokens"] = self.step0_tokens.to_dict()
        d["evolution_tokens"] = self.evolution_tokens.to_dict()
        total = TokenUsage()
        total.add(self.step0_tokens)
        total.add(self.evolution_tokens)
        d["total_tokens"] = total.to_dict()
        return d
