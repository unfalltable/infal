// Native Rust SafeIR Types, TaggedValue (Field-Sensitive Taint), PolicyCap & PbcPackage loader.

use std::collections::HashMap;

use crate::json::{parse_json, JsonValue};

pub const TAINT_CLEAN: u32 = 0;
pub const TAINT_UNTRUSTED: u32 = 1 << 0;
pub const TAINT_PII: u32 = 1 << 1;
pub const TAINT_SECRET: u32 = 1 << 2;
pub const TAINT_MONEY: u32 = 1 << 3;

pub type TaintMask = u32;

pub fn format_taint(mask: TaintMask) -> String {
    if mask == TAINT_CLEAN {
        return "CLEAN".to_string();
    }
    let mut labels = Vec::new();
    if (mask & TAINT_UNTRUSTED) != 0 {
        labels.push("UNTRUSTED");
    }
    if (mask & TAINT_PII) != 0 {
        labels.push("PII");
    }
    if (mask & TAINT_SECRET) != 0 {
        labels.push("SECRET");
    }
    if (mask & TAINT_MONEY) != 0 {
        labels.push("MONEY");
    }
    labels.join("|")
}

pub fn parse_taint_name(raw: &str) -> TaintMask {
    let mut mask = TAINT_CLEAN;
    for part in raw.split('|') {
        match part.trim().to_uppercase().as_str() {
            "UNTRUSTED" => mask |= TAINT_UNTRUSTED,
            "PII" => mask |= TAINT_PII,
            "SECRET" => mask |= TAINT_SECRET,
            "MONEY" => mask |= TAINT_MONEY,
            _ => {}
        }
    }
    mask
}

#[derive(Debug, Clone)]
pub struct TaggedValue {
    pub payload: JsonValue,
    pub taint: TaintMask,
    pub provenance: String,
    pub field_taints: HashMap<String, TaintMask>,
}

impl TaggedValue {
    pub fn clean(payload: JsonValue, provenance: impl Into<String>) -> Self {
        Self {
            payload,
            taint: TAINT_CLEAN,
            provenance: provenance.into(),
            field_taints: HashMap::new(),
        }
    }

    pub fn effective_taint(&self) -> TaintMask {
        let mut t = self.taint;
        for &ft in self.field_taints.values() {
            t |= ft;
        }
        t
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CompareOp {
    Lt,
    Lte,
    Gt,
    Gte,
    Eq,
    Neq,
}

impl CompareOp {
    pub fn parse(s: &str) -> Result<Self, String> {
        match s {
            "lt" => Ok(Self::Lt),
            "lte" => Ok(Self::Lte),
            "gt" => Ok(Self::Gt),
            "gte" => Ok(Self::Gte),
            "eq" => Ok(Self::Eq),
            "neq" => Ok(Self::Neq),
            _ => Err(format!("Unknown CompareOp '{}'", s)),
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            Self::Lt => "lt",
            Self::Lte => "lte",
            Self::Gt => "gt",
            Self::Gte => "gte",
            Self::Eq => "eq",
            Self::Neq => "neq",
        }
    }

    pub fn eval_f64(self, a: f64, b: f64) -> bool {
        match self {
            Self::Lt => a < b,
            Self::Lte => a <= b,
            Self::Gt => a > b,
            Self::Gte => a >= b,
            Self::Eq => (a - b).abs() == 0.0,
            Self::Neq => (a - b).abs() != 0.0,
        }
    }
}

#[derive(Debug, Clone)]
pub struct HardEnvelopeRule {
    pub id: String,
    pub metric: String,
    pub op: CompareOp,
    pub threshold: f64,
    pub description: String,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AutonomousMode {
    ZeroStall,
    Interactive,
}

#[derive(Debug, Clone)]
pub struct PolicyCap {
    pub policy_id: String,
    pub domain: String,
    pub allowed_caps: Vec<String>,
    pub denied_caps: Vec<String>,
    pub allowed_domains: Vec<String>,
    pub allowed_listen: Vec<String>,
    pub allowed_fs_roots: Vec<String>,
    pub allowed_tables: Vec<String>,
    pub allow_ddl: bool,
    pub checked_overflow: bool,
    pub allowed_procs: Vec<String>,
    pub allowed_env_keys: Vec<String>,
    pub allowed_ffi: Vec<String>,
    pub allowed_wasm: Vec<String>,
    pub allowed_redis_prefixes: Vec<String>,
    pub trusted_publishers: Vec<String>,
    pub plugin_grants: HashMap<String, Vec<String>>,
    pub budgets: HashMap<String, f64>,
    pub hard_envelopes: Vec<HardEnvelopeRule>,
    pub forbid_untrusted_control_flow: bool,
    pub autonomous_mode: AutonomousMode,
}

/// Default budget ceiling for local in-process runtime/concurrency operations
/// (`task.*`, `chan.*`, `sync.*`, `rt.*`) so multi-worker channel pipelines do not exhaust
/// the external I/O `api_calls` budget.
pub const DEFAULT_MAX_LOCAL_OPS: f64 = 100_000.0;

/// Returns `true` for in-process local concurrency / real-time runtime capabilities
/// that charge the `local_ops` budget rather than external `api_calls`.
pub fn is_local_concurrency_cap(cap_id: &str) -> bool {
    cap_id.starts_with("task.")
        || cap_id.starts_with("chan.")
        || cap_id.starts_with("sync.")
        || cap_id.starts_with("rt.")
}

impl PolicyCap {
    pub fn default_autonomous(allowed_caps: Vec<String>) -> Self {
        let mut budgets = HashMap::new();
        budgets.insert("cpu_steps".to_string(), 50_000.0);
        budgets.insert("api_calls".to_string(), 100.0);
        budgets.insert("local_ops".to_string(), DEFAULT_MAX_LOCAL_OPS);
        budgets.insert("money_cents".to_string(), 500_000.0);
        budgets.insert("battery_pct".to_string(), 100.0);
        Self {
            policy_id: "policy:rust-default-autonomous".to_string(),
            domain: "general".to_string(),
            allowed_caps,
            denied_caps: vec![
                "os.shell_exec".to_string(),
                "db.drop_table".to_string(),
                "net.outbound_arbitrary".to_string(),
            ],
            allowed_domains: Vec::new(),
            allowed_listen: Vec::new(),
            allowed_fs_roots: Vec::new(),
            allowed_tables: Vec::new(),
            allow_ddl: false,
            checked_overflow: false,
            allowed_procs: Vec::new(),
            allowed_env_keys: Vec::new(),
            allowed_ffi: Vec::new(),
            allowed_wasm: Vec::new(),
            allowed_redis_prefixes: Vec::new(),
            trusted_publishers: Vec::new(),
            plugin_grants: HashMap::new(),
            budgets,
            hard_envelopes: Vec::new(),
            forbid_untrusted_control_flow: true,
            autonomous_mode: AutonomousMode::ZeroStall,
        }
    }

    pub fn from_json_str(src: &str) -> Result<Self, String> {
        let val = parse_json(src)?;
        Self::from_json(&val)
    }

    pub fn from_json(v: &JsonValue) -> Result<Self, String> {
        let policy_id = req_str(v, "policyId")?;
        let domain = v
            .get("domain")
            .and_then(|x| x.as_str())
            .unwrap_or("general")
            .to_string();
        let allowed_caps = opt_str_vec(v.get("allowedCaps"));
        let denied_caps = opt_str_vec(v.get("deniedCaps"));
        let allowed_domains = opt_str_vec(v.get("allowedDomains"));
        let allowed_listen = opt_str_vec(v.get("allowedListen"));
        let allowed_fs_roots = opt_str_vec(v.get("allowedFsRoots"));
        let allowed_tables = opt_str_vec(v.get("allowedTables"));
        let allow_ddl = v
            .get("allowDdl")
            .and_then(|x| x.as_bool())
            .unwrap_or(false);
        let checked_overflow = v
            .get("checkedOverflow")
            .and_then(|x| x.as_bool())
            .unwrap_or(false);
        let allowed_procs = opt_str_vec(v.get("allowedProcs"));
        let allowed_env_keys = opt_str_vec(v.get("allowedEnvKeys"));
        let allowed_ffi = opt_str_vec(v.get("allowedFfi"));
        let allowed_wasm = opt_str_vec(v.get("allowedWasm"));
        let allowed_redis_prefixes = opt_str_vec(v.get("allowedRedisPrefixes"));
        let trusted_publishers = opt_str_vec(v.get("trustedPublishers"));
        let mut plugin_grants = HashMap::new();
        if let Some(entries) = v.get("pluginGrants").and_then(|x| x.as_object()) {
            for (k, val) in entries {
                plugin_grants.insert(k.clone(), opt_str_vec(Some(val)));
            }
        }
        let budgets = opt_f64_map(v.get("budgets"));

        let mut hard_envelopes = Vec::new();
        if let Some(arr) = v.get("hardEnvelopes").and_then(|x| x.as_array()) {
            for item in arr {
                hard_envelopes.push(HardEnvelopeRule {
                    id: req_str(item, "id")?,
                    metric: req_str(item, "metric")?,
                    op: CompareOp::parse(&req_str(item, "op")?)?,
                    threshold: req_f64(item, "threshold")?,
                    description: item
                        .get("description")
                        .and_then(|x| x.as_str())
                        .unwrap_or("")
                        .to_string(),
                });
            }
        }

        let forbid_untrusted_control_flow = v
            .get("forbidUntrustedControlFlow")
            .and_then(|x| x.as_bool())
            .unwrap_or(true);
        let autonomous_mode = match v.get("autonomousMode").and_then(|x| x.as_str()) {
            Some("INTERACTIVE") => AutonomousMode::Interactive,
            _ => AutonomousMode::ZeroStall,
        };

        Ok(Self {
            policy_id,
            domain,
            allowed_caps,
            denied_caps,
            allowed_domains,
            allowed_listen,
            allowed_fs_roots,
            allowed_tables,
            allow_ddl,
            checked_overflow,
            allowed_procs,
            allowed_env_keys,
            allowed_ffi,
            allowed_wasm,
            allowed_redis_prefixes,
            trusted_publishers,
            plugin_grants,
            budgets,
            hard_envelopes,
            forbid_untrusted_control_flow,
            autonomous_mode,
        })
    }

    pub fn to_json(&self) -> JsonValue {
        let str_arr = |xs: &[String]| -> JsonValue {
            JsonValue::Array(xs.iter().map(|s| JsonValue::String(s.clone())).collect())
        };
        let mut pg_entries: Vec<(String, JsonValue)> = self
            .plugin_grants
            .iter()
            .map(|(k, v)| (k.clone(), str_arr(v)))
            .collect();
        pg_entries.sort_by(|a, b| a.0.cmp(&b.0));
        let mut b_entries: Vec<(String, JsonValue)> = self
            .budgets
            .iter()
            .map(|(k, v)| (k.clone(), JsonValue::Number(*v)))
            .collect();
        b_entries.sort_by(|a, b| a.0.cmp(&b.0));
        let env_arr = JsonValue::Array(
            self.hard_envelopes
                .iter()
                .map(|r| {
                    JsonValue::Object(vec![
                        ("id".to_string(), JsonValue::String(r.id.clone())),
                        ("metric".to_string(), JsonValue::String(r.metric.clone())),
                        ("op".to_string(), JsonValue::String(r.op.as_str().to_string())),
                        ("threshold".to_string(), JsonValue::Number(r.threshold)),
                        ("description".to_string(), JsonValue::String(r.description.clone())),
                    ])
                })
                .collect(),
        );
        let mode_str = match self.autonomous_mode {
            AutonomousMode::Interactive => "INTERACTIVE",
            AutonomousMode::ZeroStall => "ZERO_STALL",
        };
        JsonValue::Object(vec![
            ("policyId".to_string(), JsonValue::String(self.policy_id.clone())),
            ("domain".to_string(), JsonValue::String(self.domain.clone())),
            ("allowedCaps".to_string(), str_arr(&self.allowed_caps)),
            ("deniedCaps".to_string(), str_arr(&self.denied_caps)),
            ("allowedDomains".to_string(), str_arr(&self.allowed_domains)),
            ("allowedListen".to_string(), str_arr(&self.allowed_listen)),
            ("allowedFsRoots".to_string(), str_arr(&self.allowed_fs_roots)),
            ("allowedTables".to_string(), str_arr(&self.allowed_tables)),
            ("allowDdl".to_string(), JsonValue::Bool(self.allow_ddl)),
            ("checkedOverflow".to_string(), JsonValue::Bool(self.checked_overflow)),
            ("allowedProcs".to_string(), str_arr(&self.allowed_procs)),
            ("allowedEnvKeys".to_string(), str_arr(&self.allowed_env_keys)),
            ("allowedFfi".to_string(), str_arr(&self.allowed_ffi)),
            ("allowedWasm".to_string(), str_arr(&self.allowed_wasm)),
            ("allowedRedisPrefixes".to_string(), str_arr(&self.allowed_redis_prefixes)),
            ("trustedPublishers".to_string(), str_arr(&self.trusted_publishers)),
            ("pluginGrants".to_string(), JsonValue::Object(pg_entries)),
            ("budgets".to_string(), JsonValue::Object(b_entries)),
            ("hardEnvelopes".to_string(), env_arr),
            (
                "forbidUntrustedControlFlow".to_string(),
                JsonValue::Bool(self.forbid_untrusted_control_flow),
            ),
            ("autonomousMode".to_string(), JsonValue::String(mode_str.to_string())),
        ])
    }
}

#[derive(Debug, Clone)]
pub struct CapManifest {
    pub required_caps: Vec<String>,
    pub declared_budgets: HashMap<String, f64>,
    pub max_steps: u64,
}

#[derive(Debug, Clone)]
pub struct ProofCertificate {
    pub code_sha256: String,
    pub manifest_sha256: String,
    pub invariants_sha256: String,
    pub exports_sha256: String,
    pub fn_symbols_sha256: Option<String>,
    pub method_table_sha256: Option<String>,
    pub fn_effects_sha256: Option<String>,
    pub static_checks_passed: Vec<String>,
    pub certificate_hash: String,
    pub publisher_key: Option<String>,
    pub publisher_signature: Option<String>,
}

#[derive(Debug, Clone)]
pub struct MethodEntry {
    pub target_pc: usize,
    pub param_names: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RuntimeFnEffect {
    Pure,
    ReadOnly,
    AllowedCaps(Vec<String>),
}

/// Per-function, per-capability invocation count bounds (`min..=max`), enforced at runtime
/// across retries and child `task.spawn` / `parallel` tasks.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FnCapBudget {
    pub cap: String,
    pub min: u64,
    pub max: u64,
}

#[derive(Debug, Clone)]
pub struct MapEntryInstr {
    pub key: String,
    pub val_reg: String,
}

#[derive(Debug, Clone)]
pub struct ParTaskSpec {
    pub target_pc: usize,
    pub return_dst: Option<String>,
    pub capture_names: Vec<String>,
    pub capture_regs: Vec<String>,
}

#[derive(Debug, Clone)]
pub enum Instruction {
    LoadConst {
        dst: String,
        value: JsonValue,
        taint: TaintMask,
        provenance: String,
    },
    Copy { dst: String, src: String },
    Add { dst: String, a: String, b: String },
    Sub { dst: String, a: String, b: String },
    Mul { dst: String, a: String, b: String },
    Div { dst: String, a: String, b: String },
    Mod { dst: String, a: String, b: String },
    Neg { dst: String, src: String },
    And { dst: String, a: String, b: String },
    Or { dst: String, a: String, b: String },
    Not { dst: String, src: String },
    Concat { dst: String, a: String, b: String },
    Cmp { dst: String, cmp_op: CompareOp, a: String, b: String },
    Jmp { target: usize },
    JmpIf { cond: String, target: usize },
    JmpIfNot { cond: String, target: usize },
    TaintMark { reg: String, mask: TaintMask },
    TaintAssertClean { reg: String, forbidden_mask: TaintMask, reason: String },
    AssertContract { cond: String, kind: String, message: String },
    Sanitize { dst: String, src: String, rule: String },
    BudgetCharge { resource: String, amount: f64 },
    CapCall {
        dst: String,
        cap_id: String,
        args: Vec<String>,
        timeout_ms: u64,
        result_taint: Option<TaintMask>,
    },
    TxBegin { idempotency_key_reg: String },
    TxCompensate { handler_pc: usize },
    TxCompensateNext { after_rollback_pc: Option<usize> },
    TxCommit,
    WatchSet {
        watch_id: String,
        metric: String,
        cmp_op: CompareOp,
        threshold: f64,
        safe_pc: usize,
    },
    WatchClear { watch_id: String },
    FailsafeSet { handler_pc: usize },
    DeferPush { handler_pc: usize },
    DeferScopeBegin,
    DeferScopeEnd,
    DeferEnd,
    Escalate { risk_level: String, reason: String, resume_reg: String },
    EmitTelemetry { kind: String, metric: String, value: f64, note: String },
    LoadList { dst: String, items: Vec<JsonValue>, taint: TaintMask, provenance: String },
    ListLen { dst: String, list_reg: String },
    ListGet { dst: String, list_reg: String, index_reg: String },
    ListSet { list_reg: String, index_reg: String, value_reg: String },
    ListPush { list_reg: String, value_reg: String },
    ListFilter {
        dst: String,
        src_list_reg: String,
        mode: String,
        patterns: Vec<String>,
        limit: Option<usize>,
        take_from: String,
    },
    MapNew {
        dst: String,
        entries: Vec<MapEntryInstr>,
        taint: TaintMask,
        provenance: String,
    },
    MakeStruct {
        dst: String,
        struct_name: String,
        entries: Vec<MapEntryInstr>,
    },
    MapGet { dst: String, map_reg: String, key_reg: String },
    MapSet { map_reg: String, key_reg: String, value_reg: String },
    MapHas { dst: String, map_reg: String, key_reg: String },
    MapKeys { dst: String, map_reg: String },
    TryBegin { catch_pc: usize, err_reg: String },
    TryEnd,
    Throw { msg_reg: String },
    ParScopeBegin {
        scope_id: String,
        concurrency_limit: usize,
        timeout_ms: u64,
        cancel_on_failure: bool,
    },
    ParScopeEnd { scope_id: String },
    StdCall { dst: String, fn_id: String, args: Vec<String> },
    MakeAdt {
        dst: String,
        enum_name: String,
        tag: String,
        arg_regs: Vec<String>,
    },
    AdtTag { dst: String, adt_reg: String },
    AdtField { dst: String, adt_reg: String, index: usize },
    MakeClosure {
        dst: String,
        target_pc: usize,
        param_names: Vec<String>,
        capture_names: Vec<String>,
        capture_regs: Vec<String>,
    },
    CellNew {
        dst: String,
        init_reg: String,
    },
    CellGet {
        dst: String,
        cell_reg: String,
    },
    CellSet {
        cell_reg: String,
        val_reg: String,
    },
    ParExec {
        tasks: Vec<ParTaskSpec>,
    },
    CallIndirect {
        callee_reg: String,
        arg_regs: Vec<String>,
        return_dst: Option<String>,
    },
    CallMethod {
        recv_reg: String,
        trait_name: Option<String>,
        method: String,
        arg_regs: Vec<String>,
        return_dst: Option<String>,
    },
    Call {
        target_pc: usize,
        arg_regs: Vec<String>,
        param_names: Vec<String>,
        return_dst: Option<String>,
    },
    Ret { return_reg: Option<String> },
    Print { src: String, forbid_taint: Option<TaintMask> },
    Halt { return_reg: Option<String> },
}

#[derive(Debug, Clone)]
pub struct SourceMapEntry {
    pub pc: usize,
    pub file: String,
    pub line: usize,
    pub action: String,
}

impl SourceMapEntry {
    pub fn format_loc(&self) -> String {
        format!("{}:{} ({})", self.file, self.line, self.action)
    }
}

#[derive(Debug, Clone)]
pub struct ExportedMethod {
    pub name: String,
    pub entry_pc: usize,
    pub params: Vec<String>,
    pub param_types: Vec<String>,
    pub required_params: usize,
    pub default_values: Vec<Option<JsonValue>>,
    pub return_type: Option<String>,
    pub effect_mode: Option<String>,
    pub sensitive_params: Vec<String>,
    pub readonly: bool,
    pub concurrent: bool,
    pub batchable: bool,
}

impl ExportedMethod {
    /// Canonical machine-readable export contract shared by `infal-serve` (`/_infal/health`)
    /// and MCP (`infal_list_exports`) so HTTP and MCP metadata never drift.
    pub fn to_contract_json(&self, include_http_routes: bool) -> JsonValue {
        let mut fields = vec![("name".to_string(), JsonValue::String(self.name.clone()))];
        if include_http_routes {
            fields.push(("route".to_string(), JsonValue::String(format!("/api/{}", self.name))));
            fields.push((
                "methods".to_string(),
                JsonValue::Array(if self.readonly {
                    vec![
                        JsonValue::String("GET".to_string()),
                        JsonValue::String("POST".to_string()),
                    ]
                } else {
                    vec![JsonValue::String("POST".to_string())]
                }),
            ));
        } else {
            fields.push(("entryPc".to_string(), JsonValue::Int(self.entry_pc as i64)));
        }
        fields.push((
            "params".to_string(),
            JsonValue::Array(
                self.params
                    .iter()
                    .map(|p| JsonValue::String(p.clone()))
                    .collect(),
            ),
        ));
        fields.push((
            "paramTypes".to_string(),
            JsonValue::Array(
                self.param_types
                    .iter()
                    .map(|t| JsonValue::String(t.clone()))
                    .collect(),
            ),
        ));
        fields.push((
            "requiredParams".to_string(),
            JsonValue::Int(self.required_params as i64),
        ));
        fields.push((
            "returnType".to_string(),
            self.return_type
                .clone()
                .map(JsonValue::String)
                .unwrap_or(JsonValue::Null),
        ));
        fields.push((
            "effectMode".to_string(),
            self.effect_mode
                .clone()
                .map(JsonValue::String)
                .unwrap_or(JsonValue::Null),
        ));
        fields.push(("readonly".to_string(), JsonValue::Bool(self.readonly)));
        fields.push(("concurrent".to_string(), JsonValue::Bool(self.concurrent)));
        fields.push(("batchable".to_string(), JsonValue::Bool(self.batchable)));
        if !self.default_values.is_empty() {
            let defs_j: Vec<JsonValue> = self
                .default_values
                .iter()
                .map(|d| match d {
                    Some(v) => JsonValue::Object(vec![("value".to_string(), v.clone())]),
                    None => JsonValue::Null,
                })
                .collect();
            fields.push(("defaultValues".to_string(), JsonValue::Array(defs_j)));
        }
        JsonValue::Object(fields)
    }
}

#[derive(Debug, Clone)]
pub struct PbcPackage {
    pub version: String,
    pub skill_id: String,
    pub skill_version: String,
    pub compiler_model_hash: String,
    pub manifest: CapManifest,
    pub code: Vec<Instruction>,
    pub source_map: HashMap<usize, SourceMapEntry>,
    pub exports: Vec<ExportedMethod>,
    pub fn_symbols: HashMap<usize, String>,
    pub method_table: HashMap<String, MethodEntry>,
    pub fn_effects: HashMap<usize, RuntimeFnEffect>,
    pub fn_cap_budgets: HashMap<usize, Vec<FnCapBudget>>,
    pub fn_timeouts: HashMap<usize, u64>,
    pub proof: ProofCertificate,
    // Exact parsed JSON subtrees preserved in original key order for byte-identical SHA-256 verification!
    pub raw_code_json: JsonValue,
    pub raw_manifest_json: JsonValue,
    pub raw_invariants_json: JsonValue,
    pub raw_exports_json: JsonValue,
    pub raw_fn_symbols_json: Option<JsonValue>,
    pub raw_method_table_json: Option<JsonValue>,
    pub raw_fn_effects_json: Option<JsonValue>,
}

impl PbcPackage {
    pub fn from_json_str(src: &str) -> Result<Self, String> {
        let root = parse_json(src)?;
        Self::from_json(&root)
    }

    pub fn from_json(root: &JsonValue) -> Result<Self, String> {
        let root_entries = root
            .as_object()
            .ok_or_else(|| "Root .ibc/.pbc package must be a JSON object".to_string())?;
        let mut seen_root_keys: std::collections::HashSet<&str> = std::collections::HashSet::new();
        for (k, _) in root_entries {
            if !matches!(
                k.as_str(),
                "version"
                    | "skillId"
                    | "skillVersion"
                    | "compilerModelHash"
                    | "manifest"
                    | "invariants"
                    | "code"
                    | "sourceMap"
                    | "exports"
                    | "fnSymbols"
                    | "methodTable"
                    | "fnEffects"
                    | "proof"
            ) {
                return Err(format!("UNKNOWN_PACKAGE_FIELD: unexpected top-level key '{}'", k));
            }
            if !seen_root_keys.insert(k.as_str()) {
                return Err(format!("DUPLICATE_PACKAGE_FIELD: duplicate top-level key '{}'", k));
            }
        }

        let version = req_str(root, "version")?;
        let skill_id = req_str(root, "skillId")?;
        let skill_version = req_str(root, "skillVersion")?;
        let compiler_model_hash = req_str(root, "compilerModelHash")?;

        let raw_manifest_json = root
            .get("manifest")
            .ok_or_else(|| "Missing 'manifest'".to_string())?
            .clone();
        let raw_invariants_json = root
            .get("invariants")
            .cloned()
            .unwrap_or_else(|| JsonValue::Array(Vec::new()));
        let raw_code_json = root
            .get("code")
            .ok_or_else(|| "Missing 'code'".to_string())?
            .clone();
        let raw_exports_json = root
            .get("exports")
            .cloned()
            .unwrap_or_else(|| JsonValue::Array(Vec::new()));
        let raw_fn_symbols_json = root.get("fnSymbols").cloned();
        let raw_method_table_json = root.get("methodTable").cloned();
        let raw_fn_effects_json = root.get("fnEffects").cloned();

        let manifest = CapManifest {
            required_caps: opt_str_vec(raw_manifest_json.get("requiredCaps")),
            declared_budgets: opt_f64_map(raw_manifest_json.get("declaredBudgets")),
            max_steps: raw_manifest_json
                .get("maxSteps")
                .and_then(|x| x.as_u64())
                .unwrap_or(5000),
        };

        let proof_obj = root
            .get("proof")
            .ok_or_else(|| "Missing 'proof'".to_string())?;
        if let Some(proof_entries) = proof_obj.as_object() {
            let mut seen_proof_keys: std::collections::HashSet<&str> = std::collections::HashSet::new();
            for (k, _) in proof_entries {
                if !matches!(
                    k.as_str(),
                    "codeSha256"
                        | "manifestSha256"
                        | "invariantsSha256"
                        | "exportsSha256"
                        | "fnSymbolsSha256"
                        | "methodTableSha256"
                        | "fnEffectsSha256"
                        | "staticChecksPassed"
                        | "certificateHash"
                        | "publisherKey"
                        | "publisherSignature"
                ) {
                    return Err(format!("UNKNOWN_PROOF_FIELD: unexpected proof key '{}'", k));
                }
                if !seen_proof_keys.insert(k.as_str()) {
                    return Err(format!("DUPLICATE_PROOF_FIELD: duplicate proof key '{}'", k));
                }
            }
        }
        let proof = ProofCertificate {
            code_sha256: req_str(proof_obj, "codeSha256")?,
            manifest_sha256: req_str(proof_obj, "manifestSha256")?,
            invariants_sha256: req_str(proof_obj, "invariantsSha256")?,
            exports_sha256: req_str(proof_obj, "exportsSha256")?,
            fn_symbols_sha256: proof_obj
                .get("fnSymbolsSha256")
                .and_then(|x| x.as_str())
                .map(|s| s.to_string()),
            method_table_sha256: proof_obj
                .get("methodTableSha256")
                .and_then(|x| x.as_str())
                .map(|s| s.to_string()),
            fn_effects_sha256: proof_obj
                .get("fnEffectsSha256")
                .and_then(|x| x.as_str())
                .map(|s| s.to_string()),
            static_checks_passed: opt_str_vec(proof_obj.get("staticChecksPassed")),
            certificate_hash: req_str(proof_obj, "certificateHash")?,
            publisher_key: proof_obj
                .get("publisherKey")
                .and_then(|x| x.as_str())
                .map(|s| s.to_string()),
            publisher_signature: proof_obj
                .get("publisherSignature")
                .and_then(|x| x.as_str())
                .map(|s| s.to_string()),
        };

        let code_arr = raw_code_json
            .as_array()
            .ok_or_else(|| "'code' must be a JSON array".to_string())?;
        let mut code = Vec::with_capacity(code_arr.len());
        for (idx, item) in code_arr.iter().enumerate() {
            code.push(
                parse_instruction(item)
                    .map_err(|e| format!("Instruction decode error at pc={}: {}", idx, e))?,
            );
        }

        let mut source_map = HashMap::new();
        if let Some(sm_arr) = root.get("sourceMap").and_then(|x| x.as_array()) {
            for item in sm_arr {
                if let (Some(pc), Some(file), Some(line), Some(action)) = (
                    item.get("pc").and_then(|x| x.as_u64()),
                    item.get("file").and_then(|x| x.as_str()),
                    item.get("line").and_then(|x| x.as_u64()),
                    item.get("action").and_then(|x| x.as_str()),
                ) {
                    source_map.insert(
                        pc as usize,
                        SourceMapEntry {
                            pc: pc as usize,
                            file: file.to_string(),
                            line: line as usize,
                            action: action.to_string(),
                        },
                    );
                }
            }
        }

        let mut exports = Vec::new();
        if let Some(exp_arr) = root.get("exports").and_then(|x| x.as_array()) {
            for item in exp_arr {
                if let (Some(name), Some(entry_pc)) = (
                    item.get("name").and_then(|x| x.as_str()),
                    item.get("entryPc").and_then(|x| x.as_u64()),
                ) {
                    let params = opt_str_vec(item.get("params"));
                    let param_types = opt_str_vec(item.get("paramTypes"));
                    let required_params = item
                        .get("requiredParams")
                        .and_then(|x| x.as_u64())
                        .map(|n| n as usize)
                        .unwrap_or(params.len());
                    let default_values: Vec<Option<JsonValue>> = item
                        .get("defaultValues")
                        .and_then(|x| x.as_array())
                        .map(|arr| {
                            arr.iter()
                                .map(|entry| match entry {
                                    JsonValue::Null => None,
                                    JsonValue::Object(_) => entry.get("value").cloned(),
                                    other => Some(other.clone()),
                                })
                                .collect()
                        })
                        .unwrap_or_default();
                    let return_type = item
                        .get("returnType")
                        .and_then(|x| x.as_str())
                        .map(|s| s.to_string());
                    let effect_mode = item
                        .get("effectMode")
                        .and_then(|x| x.as_str())
                        .map(|s| s.to_string());
                    exports.push(ExportedMethod {
                        name: name.to_string(),
                        entry_pc: entry_pc as usize,
                        params,
                        param_types,
                        required_params,
                        default_values,
                        return_type,
                        effect_mode,
                        sensitive_params: opt_str_vec(item.get("sensitiveParams")),
                        readonly: item.get("readonly").and_then(|x| x.as_bool()).unwrap_or(false),
                        concurrent: item.get("concurrent").and_then(|x| x.as_bool()).unwrap_or(false),
                        batchable: item.get("batchable").and_then(|x| x.as_bool()).unwrap_or(false),
                    });
                }
            }
        }

        let mut fn_symbols = HashMap::new();
        if let Some(sym_arr) = root.get("fnSymbols").and_then(|x| x.as_array()) {
            for item in sym_arr {
                if let (Some(name), Some(entry_pc)) = (
                    item.get("name").and_then(|x| x.as_str()),
                    item.get("entryPc").and_then(|x| x.as_u64()),
                ) {
                    fn_symbols.insert(entry_pc as usize, name.to_string());
                }
            }
        }

        let mut method_table = HashMap::new();
        if let Some(ref mt_raw) = raw_method_table_json {
            let mt_arr = mt_raw
                .as_array()
                .ok_or_else(|| "Invalid PBC JSON: 'methodTable' must be an array".to_string())?;
            for item in mt_arr {
                let key = item
                    .get("key")
                    .and_then(|x| x.as_str())
                    .ok_or_else(|| "Invalid PBC JSON: methodTable entry missing string 'key'".to_string())?;
                let target_pc = item
                    .get("targetPc")
                    .and_then(|x| x.as_u64())
                    .ok_or_else(|| "Invalid PBC JSON: methodTable entry missing u64 'targetPc'".to_string())?;
                method_table.insert(
                    key.to_string(),
                    MethodEntry {
                        target_pc: target_pc as usize,
                        param_names: opt_str_vec(item.get("params")),
                    },
                );
            }
        }

        let mut fn_effects = HashMap::new();
        let mut fn_cap_budgets: HashMap<usize, Vec<FnCapBudget>> = HashMap::new();
        let mut fn_timeouts: HashMap<usize, u64> = HashMap::new();
        if let Some(fe_arr) = raw_fn_effects_json.as_ref().and_then(|x| x.as_array()) {
            for item in fe_arr {
                if let (Some(entry_pc), Some(mode)) = (
                    item.get("entryPc").and_then(|x| x.as_u64()),
                    item.get("mode").and_then(|x| x.as_str()),
                ) {
                    let eff = match mode {
                        "pure" => Some(RuntimeFnEffect::Pure),
                        "readonly" => Some(RuntimeFnEffect::ReadOnly),
                        "caps" => Some(RuntimeFnEffect::AllowedCaps(opt_str_vec(item.get("caps")))),
                        _ => None,
                    };
                    if let Some(e) = eff {
                        fn_effects.insert(entry_pc as usize, e);
                    }
                    if let Some(cb_arr) = item.get("capBudgets").and_then(|x| x.as_array()) {
                        let mut rules = Vec::new();
                        for cb in cb_arr {
                            if let (Some(cap), Some(min), Some(max)) = (
                                cb.get("cap").and_then(|x| x.as_str()),
                                cb.get("min").and_then(|x| x.as_u64()),
                                cb.get("max").and_then(|x| x.as_u64()),
                            ) {
                                rules.push(FnCapBudget {
                                    cap: cap.to_string(),
                                    min,
                                    max,
                                });
                            }
                        }
                        if !rules.is_empty() {
                            fn_cap_budgets.insert(entry_pc as usize, rules);
                        }
                    }
                    if let Some(tms) = item.get("timeoutMs").and_then(|x| x.as_u64()) {
                        if tms > 0 {
                            fn_timeouts.insert(entry_pc as usize, tms);
                        }
                    }
                }
            }
        }

        Ok(Self {
            version,
            skill_id,
            skill_version,
            compiler_model_hash,
            manifest,
            code,
            source_map,
            exports,
            fn_symbols,
            method_table,
            fn_effects,
            fn_cap_budgets,
            fn_timeouts,
            proof,
            raw_code_json,
            raw_manifest_json,
            raw_invariants_json,
            raw_exports_json,
            raw_fn_symbols_json,
            raw_method_table_json,
            raw_fn_effects_json,
        })
    }
}

fn parse_instruction(v: &JsonValue) -> Result<Instruction, String> {
    let op = req_str(v, "op")?;
    match op.as_str() {
        "LOAD_CONST" => Ok(Instruction::LoadConst {
            dst: req_str(v, "dst")?,
            value: v.get("value").cloned().unwrap_or(JsonValue::Null),
            taint: v.get("taint").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            provenance: v
                .get("provenance")
                .and_then(|x| x.as_str())
                .unwrap_or("const")
                .to_string(),
        }),
        "COPY" => Ok(Instruction::Copy { dst: req_str(v, "dst")?, src: req_str(v, "src")? }),
        "ADD" => Ok(Instruction::Add { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "SUB" => Ok(Instruction::Sub { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "MUL" => Ok(Instruction::Mul { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "DIV" => Ok(Instruction::Div { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "MOD" => Ok(Instruction::Mod { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "NEG" => Ok(Instruction::Neg { dst: req_str(v, "dst")?, src: req_str(v, "src")? }),
        "AND" => Ok(Instruction::And { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "OR" => Ok(Instruction::Or { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "NOT" => Ok(Instruction::Not { dst: req_str(v, "dst")?, src: req_str(v, "src")? }),
        "CONCAT" => Ok(Instruction::Concat { dst: req_str(v, "dst")?, a: req_str(v, "a")?, b: req_str(v, "b")? }),
        "CMP" => Ok(Instruction::Cmp {
            dst: req_str(v, "dst")?,
            cmp_op: CompareOp::parse(&req_str(v, "cmpOp")?)?,
            a: req_str(v, "a")?,
            b: req_str(v, "b")?,
        }),
        "JMP" => Ok(Instruction::Jmp { target: req_usize(v, "target")? }),
        "JMP_IF" => Ok(Instruction::JmpIf { cond: req_str(v, "cond")?, target: req_usize(v, "target")? }),
        "JMP_IF_NOT" => Ok(Instruction::JmpIfNot { cond: req_str(v, "cond")?, target: req_usize(v, "target")? }),
        "TAINT_MARK" => Ok(Instruction::TaintMark {
            reg: req_str(v, "reg")?,
            mask: req_u64(v, "mask")? as u32,
        }),
        "TAINT_ASSERT_CLEAN" => Ok(Instruction::TaintAssertClean {
            reg: req_str(v, "reg")?,
            forbidden_mask: req_u64(v, "forbiddenMask")? as u32,
            reason: v.get("reason").and_then(|x| x.as_str()).unwrap_or("").to_string(),
        }),
        "ASSERT_CONTRACT" => Ok(Instruction::AssertContract {
            cond: req_str(v, "cond")?,
            kind: req_str(v, "kind")?,
            message: v.get("message").and_then(|x| x.as_str()).unwrap_or("").to_string(),
        }),
        "SANITIZE" => Ok(Instruction::Sanitize {
            dst: req_str(v, "dst")?,
            src: req_str(v, "src")?,
            rule: req_str(v, "rule")?,
        }),
        "BUDGET_CHARGE" => Ok(Instruction::BudgetCharge {
            resource: req_str(v, "resource")?,
            amount: req_f64(v, "amount")?,
        }),
        "CAP_CALL" => Ok(Instruction::CapCall {
            dst: req_str(v, "dst")?,
            cap_id: req_str(v, "capId")?,
            args: opt_str_vec(v.get("args")),
            timeout_ms: req_u64(v, "timeoutMs")?,
            result_taint: v.get("resultTaint").and_then(|x| x.as_u64()).map(|n| n as u32),
        }),
        "TX_BEGIN" => Ok(Instruction::TxBegin { idempotency_key_reg: req_str(v, "idempotencyKeyReg")? }),
        "TX_COMPENSATE" => Ok(Instruction::TxCompensate { handler_pc: req_usize(v, "handlerPc")? }),
        "TX_COMPENSATE_NEXT" => Ok(Instruction::TxCompensateNext {
            after_rollback_pc: v.get("afterRollbackPc").and_then(|x| x.as_u64()).map(|n| n as usize),
        }),
        "TX_COMMIT" => Ok(Instruction::TxCommit),
        "WATCH_SET" => Ok(Instruction::WatchSet {
            watch_id: req_str(v, "watchId")?,
            metric: req_str(v, "metric")?,
            cmp_op: CompareOp::parse(&req_str(v, "cmpOp")?)?,
            threshold: req_f64(v, "threshold")?,
            safe_pc: req_usize(v, "safePc")?,
        }),
        "WATCH_CLEAR" => Ok(Instruction::WatchClear { watch_id: req_str(v, "watchId")? }),
        "FAILSAFE_SET" => Ok(Instruction::FailsafeSet { handler_pc: req_usize(v, "handlerPc")? }),
        "DEFER_PUSH" => Ok(Instruction::DeferPush {
            handler_pc: req_usize(v, "handlerPc")?,
        }),
        "DEFER_SCOPE_BEGIN" => Ok(Instruction::DeferScopeBegin),
        "DEFER_SCOPE_END" => Ok(Instruction::DeferScopeEnd),
        "DEFER_END" => Ok(Instruction::DeferEnd),
        "ESCALATE" => Ok(Instruction::Escalate {
            risk_level: req_str(v, "riskLevel")?,
            reason: req_str(v, "reason")?,
            resume_reg: req_str(v, "resumeReg")?,
        }),
        "EMIT_TELEMETRY" => Ok(Instruction::EmitTelemetry {
            kind: req_str(v, "kind")?,
            metric: req_str(v, "metric")?,
            value: req_f64(v, "value")?,
            note: v.get("note").and_then(|x| x.as_str()).unwrap_or("").to_string(),
        }),
        "LOAD_LIST" => Ok(Instruction::LoadList {
            dst: req_str(v, "dst")?,
            items: v.get("items").and_then(|x| x.as_array()).cloned().unwrap_or_default(),
            taint: v.get("taint").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            provenance: v.get("provenance").and_then(|x| x.as_str()).unwrap_or("const_list").to_string(),
        }),
        "LIST_LEN" => Ok(Instruction::ListLen { dst: req_str(v, "dst")?, list_reg: req_str(v, "listReg")? }),
        "LIST_GET" => Ok(Instruction::ListGet {
            dst: req_str(v, "dst")?,
            list_reg: req_str(v, "listReg")?,
            index_reg: req_str(v, "indexReg")?,
        }),
        "LIST_SET" => Ok(Instruction::ListSet {
            list_reg: req_str(v, "listReg")?,
            index_reg: req_str(v, "indexReg")?,
            value_reg: req_str(v, "valueReg")?,
        }),
        "LIST_PUSH" => Ok(Instruction::ListPush {
            list_reg: req_str(v, "listReg")?,
            value_reg: req_str(v, "valueReg")?,
        }),
        "LIST_FILTER" => Ok(Instruction::ListFilter {
            dst: req_str(v, "dst")?,
            src_list_reg: req_str(v, "srcListReg")?,
            mode: req_str(v, "mode")?,
            patterns: opt_str_vec(v.get("patterns")),
            limit: v.get("limit").and_then(|x| x.as_u64()).map(|n| n as usize),
            take_from: v.get("takeFrom").and_then(|x| x.as_str()).unwrap_or("tail").to_string(),
        }),
        "MAP_NEW" => {
            let mut entries = Vec::new();
            if let Some(arr) = v.get("entries").and_then(|x| x.as_array()) {
                for item in arr {
                    entries.push(MapEntryInstr {
                        key: req_str(item, "key")?,
                        val_reg: req_str(item, "valReg")?,
                    });
                }
            }
            Ok(Instruction::MapNew {
                dst: req_str(v, "dst")?,
                entries,
                taint: v.get("taint").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
                provenance: v.get("provenance").and_then(|x| x.as_str()).unwrap_or("map_new").to_string(),
            })
        }
        "MAKE_STRUCT" => {
            let mut entries = Vec::new();
            if let Some(arr) = v.get("entries").and_then(|x| x.as_array()) {
                for item in arr {
                    entries.push(MapEntryInstr {
                        key: req_str(item, "key")?,
                        val_reg: req_str(item, "valReg")?,
                    });
                }
            }
            Ok(Instruction::MakeStruct {
                dst: req_str(v, "dst")?,
                struct_name: req_str(v, "structName")?,
                entries,
            })
        }
        "MAP_GET" => Ok(Instruction::MapGet {
            dst: req_str(v, "dst")?,
            map_reg: req_str(v, "mapReg")?,
            key_reg: req_str(v, "keyReg")?,
        }),
        "MAP_SET" => Ok(Instruction::MapSet {
            map_reg: req_str(v, "mapReg")?,
            key_reg: req_str(v, "keyReg")?,
            value_reg: req_str(v, "valueReg")?,
        }),
        "MAP_HAS" => Ok(Instruction::MapHas {
            dst: req_str(v, "dst")?,
            map_reg: req_str(v, "mapReg")?,
            key_reg: req_str(v, "keyReg")?,
        }),
        "MAP_KEYS" => Ok(Instruction::MapKeys { dst: req_str(v, "dst")?, map_reg: req_str(v, "mapReg")? }),
        "TRY_BEGIN" => Ok(Instruction::TryBegin {
            catch_pc: req_usize(v, "catchPc")?,
            err_reg: req_str(v, "errReg")?,
        }),
        "TRY_END" => Ok(Instruction::TryEnd),
        "THROW" => Ok(Instruction::Throw { msg_reg: req_str(v, "msgReg")? }),
        "PAR_SCOPE_BEGIN" => Ok(Instruction::ParScopeBegin {
            scope_id: req_str(v, "scopeId")?,
            concurrency_limit: req_usize(v, "concurrencyLimit")?,
            timeout_ms: req_u64(v, "timeoutMs")?,
            cancel_on_failure: v.get("cancelOnFailure").and_then(|x| x.as_bool()).unwrap_or(true),
        }),
        "PAR_SCOPE_END" => Ok(Instruction::ParScopeEnd { scope_id: req_str(v, "scopeId")? }),
        "STD_CALL" => Ok(Instruction::StdCall {
            dst: req_str(v, "dst")?,
            fn_id: req_str(v, "fn")?,
            args: opt_str_vec(v.get("args")),
        }),
        "MAKE_ADT" => Ok(Instruction::MakeAdt {
            dst: req_str(v, "dst")?,
            enum_name: req_str(v, "enumName")?,
            tag: req_str(v, "tag")?,
            arg_regs: opt_str_vec(v.get("argRegs")),
        }),
        "ADT_TAG" => Ok(Instruction::AdtTag {
            dst: req_str(v, "dst")?,
            adt_reg: req_str(v, "adtReg")?,
        }),
        "ADT_FIELD" => Ok(Instruction::AdtField {
            dst: req_str(v, "dst")?,
            adt_reg: req_str(v, "adtReg")?,
            index: req_usize(v, "index")?,
        }),
        "MAKE_CLOSURE" => Ok(Instruction::MakeClosure {
            dst: req_str(v, "dst")?,
            target_pc: req_usize(v, "targetPc")?,
            param_names: opt_str_vec(v.get("paramNames")),
            capture_names: opt_str_vec(v.get("captureNames")),
            capture_regs: opt_str_vec(v.get("captureRegs")),
        }),
        "CELL_NEW" => Ok(Instruction::CellNew {
            dst: req_str(v, "dst")?,
            init_reg: req_str(v, "initReg")?,
        }),
        "CELL_GET" => Ok(Instruction::CellGet {
            dst: req_str(v, "dst")?,
            cell_reg: req_str(v, "cellReg")?,
        }),
        "CELL_SET" => Ok(Instruction::CellSet {
            cell_reg: req_str(v, "cellReg")?,
            val_reg: req_str(v, "valReg")?,
        }),
        "PAR_EXEC" => {
            let mut tasks = Vec::new();
            if let Some(arr) = v.get("tasks").and_then(|x| x.as_array()) {
                for item in arr {
                    tasks.push(ParTaskSpec {
                        target_pc: req_usize(item, "targetPc")?,
                        return_dst: item
                            .get("returnDst")
                            .and_then(|x| x.as_str())
                            .map(|s| s.to_string()),
                        capture_names: opt_str_vec(item.get("captureNames")),
                        capture_regs: opt_str_vec(item.get("captureRegs")),
                    });
                }
            }
            Ok(Instruction::ParExec { tasks })
        }
        "CALL_INDIRECT" => Ok(Instruction::CallIndirect {
            callee_reg: req_str(v, "calleeReg")?,
            arg_regs: opt_str_vec(v.get("argRegs")),
            return_dst: v.get("returnDst").and_then(|x| x.as_str()).map(|s| s.to_string()),
        }),
        "CALL_METHOD" => Ok(Instruction::CallMethod {
            recv_reg: req_str(v, "recvReg")?,
            trait_name: v.get("traitName").and_then(|x| x.as_str()).map(|s| s.to_string()),
            method: req_str(v, "method")?,
            arg_regs: opt_str_vec(v.get("argRegs")),
            return_dst: v.get("returnDst").and_then(|x| x.as_str()).map(|s| s.to_string()),
        }),
        "CALL" => Ok(Instruction::Call {
            target_pc: req_usize(v, "targetPc")?,
            arg_regs: opt_str_vec(v.get("argRegs")),
            param_names: opt_str_vec(v.get("paramNames")),
            return_dst: v.get("returnDst").and_then(|x| x.as_str()).map(|s| s.to_string()),
        }),
        "RET" => Ok(Instruction::Ret {
            return_reg: v.get("returnReg").and_then(|x| x.as_str()).map(|s| s.to_string()),
        }),
        "PRINT" => Ok(Instruction::Print {
            src: req_str(v, "src")?,
            forbid_taint: v.get("forbidTaint").and_then(|x| x.as_u64()).map(|n| n as u32),
        }),
        "HALT" => Ok(Instruction::Halt {
            return_reg: v.get("returnReg").and_then(|x| x.as_str()).map(|s| s.to_string()),
        }),
        other => Err(format!("Unknown SafeIR op '{}'", other)),
    }
}

fn req_str(v: &JsonValue, key: &str) -> Result<String, String> {
    v.get(key)
        .and_then(|x| x.as_str())
        .map(|s| s.to_string())
        .ok_or_else(|| format!("Missing string field '{}'", key))
}

fn req_f64(v: &JsonValue, key: &str) -> Result<f64, String> {
    v.get(key)
        .and_then(|x| x.as_f64())
        .ok_or_else(|| format!("Missing numeric field '{}'", key))
}

fn req_u64(v: &JsonValue, key: &str) -> Result<u64, String> {
    v.get(key)
        .and_then(|x| x.as_u64())
        .ok_or_else(|| format!("Missing unsigned integer field '{}'", key))
}

fn req_usize(v: &JsonValue, key: &str) -> Result<usize, String> {
    req_u64(v, key).map(|n| n as usize)
}

fn opt_str_vec(v: Option<&JsonValue>) -> Vec<String> {
    v.and_then(|x| x.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|i| i.as_str().map(|s| s.to_string()))
                .collect()
        })
        .unwrap_or_default()
}

fn opt_f64_map(v: Option<&JsonValue>) -> HashMap<String, f64> {
    let mut m = HashMap::new();
    if let Some(entries) = v.and_then(|x| x.as_object()) {
        for (k, val) in entries {
            if let Some(n) = val.as_f64() {
                m.insert(k.clone(), n);
            }
        }
    }
    m
}

#[derive(Debug, Clone)]
pub struct DeferredTicket {
    pub ticket_id: String,
    pub tick: u64,
    pub skill_id: String,
    pub risk_level: String,
    pub reason: String,
}

#[derive(Debug, Clone)]
pub enum BlackBoxEvent {
    LoadVerified { tick: u64, skill_id: String, cert_hash: String },
    CapCall {
        tick: u64,
        cap_id: String,
        ok: bool,
        result: Option<JsonValue>,
        result_taint: Option<TaintMask>,
        error: Option<String>,
        args_digest: Option<String>,
        args_preview: Option<String>,
    },
    Print { tick: u64, text: String },
    SensorTick { tick: u64, readings: HashMap<String, f64> },
    WatchBreach { tick: u64, watch_id: String, metric: String, observed: f64, jumped_to_pc: usize },
    FailsafeTriggered { tick: u64, reason: String, handler_pc: usize },
    TxEvent { tick: u64, action: String, idempotency_key: String, detail: String },
    DeferredTicket { tick: u64, ticket_id: String, reason: String },
    ParallelScope { tick: u64, action: String, scope_id: String, concurrency_limit: usize },
    TryCatch { tick: u64, code: String, message: String, jumped_to_pc: usize },
    Trap { tick: u64, code: String, message: String },
    Halt { tick: u64, return_value: JsonValue },
}

/// Recursively redact any PII/SECRET tainted payload or map field before hashing/recording
/// capability arguments in offline black-box traces (zero secret leakage into trace files).
pub fn redact_tagged_value_for_digest(tv: &TaggedValue) -> JsonValue {
    if (tv.taint & (TAINT_SECRET | TAINT_PII)) != 0 {
        return JsonValue::String("[REDACTED]".to_string());
    }
    if tv.field_taints.is_empty() {
        return tv.payload.clone();
    }
    fn redact_nested(v: &JsonValue, ft: &HashMap<String, TaintMask>) -> JsonValue {
        match v {
            JsonValue::Object(entries) => JsonValue::Object(
                entries
                    .iter()
                    .map(|(k, val)| {
                        let mask = ft.get(k).copied().unwrap_or(TAINT_CLEAN);
                        if (mask & (TAINT_SECRET | TAINT_PII)) != 0 {
                            (k.clone(), JsonValue::String("[REDACTED]".to_string()))
                        } else {
                            (k.clone(), val.clone())
                        }
                    })
                    .collect(),
            ),
            JsonValue::Struct(boxed) => JsonValue::struct_val(
                boxed.0.clone(),
                boxed
                    .1
                    .iter()
                    .map(|(k, val)| {
                        let mask = ft.get(k).copied().unwrap_or(TAINT_CLEAN);
                        if (mask & (TAINT_SECRET | TAINT_PII)) != 0 {
                            (k.clone(), JsonValue::String("[REDACTED]".to_string()))
                        } else {
                            (k.clone(), val.clone())
                        }
                    })
                    .collect(),
            ),
            other => other.clone(),
        }
    }
    redact_nested(&tv.payload, &tv.field_taints)
}

/// Compute canonical SHA-256 digest and compact redacted preview of capability arguments.
pub fn compute_redacted_cap_args_digest(args: &[TaggedValue]) -> (String, String) {
    let redacted: Vec<JsonValue> = args.iter().map(redact_tagged_value_for_digest).collect();
    let arr = JsonValue::Array(redacted);
    let canonical = arr.to_typed_json();
    let digest = crate::sha256::sha256_hex(canonical.as_bytes());
    let compact = arr.to_compact_json();
    let preview = if compact.chars().count() > 160 {
        let mut s: String = compact.chars().take(157).collect();
        s.push_str("...");
        s
    } else {
        compact
    };
    (digest, preview)
}

/// Recursively convert serialized `{"__pons_bytes": "<hex>"}` JSON objects back into native
/// `JsonValue::Bytes` so offline black-box replay preserves exact binary payloads (e.g. UDP/TCP frames).
pub fn revive_json_bytes(v: JsonValue) -> JsonValue {
    match v {
        JsonValue::Object(entries) => {
            if entries.len() == 1 && entries[0].0 == "__pons_bytes" {
                if let JsonValue::String(ref hex) = entries[0].1 {
                    if hex.len() % 2 == 0 {
                        let bytes = hex.as_bytes();
                        let mut raw = Vec::with_capacity(bytes.len() / 2);
                        let mut valid = true;
                        for chunk in bytes.chunks_exact(2) {
                            let h = |c: u8| -> Option<u8> {
                                match c {
                                    b'0'..=b'9' => Some(c - b'0'),
                                    b'a'..=b'f' => Some(c - b'a' + 10),
                                    b'A'..=b'F' => Some(c - b'A' + 10),
                                    _ => None,
                                }
                            };
                            if let (Some(hi), Some(lo)) = (h(chunk[0]), h(chunk[1])) {
                                raw.push((hi << 4) | lo);
                            } else {
                                valid = false;
                                break;
                            }
                        }
                        if valid {
                            return JsonValue::Bytes(std::sync::Arc::from(raw));
                        }
                    }
                }
            }
            JsonValue::Object(
                entries
                    .into_iter()
                    .map(|(k, val)| (k, revive_json_bytes(val)))
                    .collect(),
            )
        }
        JsonValue::Struct(s) => {
            let (name, entries) = *s;
            JsonValue::struct_val(
                name,
                entries
                    .into_iter()
                    .map(|(k, val)| (k, revive_json_bytes(val)))
                    .collect(),
            )
        }
        JsonValue::Array(items) => {
            JsonValue::Array(items.into_iter().map(revive_json_bytes).collect())
        }
        other => other,
    }
}

impl BlackBoxEvent {
    pub fn to_json(&self) -> JsonValue {
        match self {
            BlackBoxEvent::LoadVerified { tick, skill_id, cert_hash } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("LoadVerified".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("skillId".to_string(), JsonValue::String(skill_id.clone())),
                ("certHash".to_string(), JsonValue::String(cert_hash.clone())),
            ]),
            BlackBoxEvent::CapCall { tick, cap_id, ok, result, result_taint, error, args_digest, args_preview } => {
                let mut fields = vec![
                    ("kind".to_string(), JsonValue::String("CapCall".to_string())),
                    ("tick".to_string(), JsonValue::Int(*tick as i64)),
                    ("capId".to_string(), JsonValue::String(cap_id.clone())),
                    ("ok".to_string(), JsonValue::Bool(*ok)),
                ];
                if let Some(r) = result {
                    fields.push(("result".to_string(), r.clone()));
                }
                if let Some(t) = result_taint {
                    fields.push(("resultTaint".to_string(), JsonValue::Int(*t as i64)));
                }
                if let Some(e) = error {
                    fields.push(("error".to_string(), JsonValue::String(e.clone())));
                }
                if let Some(d) = args_digest {
                    fields.push(("argsDigest".to_string(), JsonValue::String(d.clone())));
                }
                if let Some(p) = args_preview {
                    fields.push(("argsPreview".to_string(), JsonValue::String(p.clone())));
                }
                JsonValue::Object(fields)
            }
            BlackBoxEvent::Print { tick, text } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("Print".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("text".to_string(), JsonValue::String(text.clone())),
            ]),
            BlackBoxEvent::SensorTick { tick, readings } => {
                let mut r_entries: Vec<(String, JsonValue)> = readings
                    .iter()
                    .map(|(k, v)| (k.clone(), JsonValue::Number(*v)))
                    .collect();
                r_entries.sort_by(|a, b| a.0.cmp(&b.0));
                JsonValue::Object(vec![
                    ("kind".to_string(), JsonValue::String("SensorTick".to_string())),
                    ("tick".to_string(), JsonValue::Int(*tick as i64)),
                    ("readings".to_string(), JsonValue::Object(r_entries)),
                ])
            }
            BlackBoxEvent::WatchBreach { tick, watch_id, metric, observed, jumped_to_pc } => {
                JsonValue::Object(vec![
                    ("kind".to_string(), JsonValue::String("WatchBreach".to_string())),
                    ("tick".to_string(), JsonValue::Int(*tick as i64)),
                    ("watchId".to_string(), JsonValue::String(watch_id.clone())),
                    ("metric".to_string(), JsonValue::String(metric.clone())),
                    ("observed".to_string(), JsonValue::Number(*observed)),
                    ("jumpedToPc".to_string(), JsonValue::Int(*jumped_to_pc as i64)),
                ])
            }
            BlackBoxEvent::FailsafeTriggered { tick, reason, handler_pc } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("FailsafeTriggered".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("reason".to_string(), JsonValue::String(reason.clone())),
                ("handlerPc".to_string(), JsonValue::Int(*handler_pc as i64)),
            ]),
            BlackBoxEvent::TxEvent { tick, action, idempotency_key, detail } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("TxEvent".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("action".to_string(), JsonValue::String(action.clone())),
                ("idempotencyKey".to_string(), JsonValue::String(idempotency_key.clone())),
                ("detail".to_string(), JsonValue::String(detail.clone())),
            ]),
            BlackBoxEvent::DeferredTicket { tick, ticket_id, reason } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("DeferredTicket".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("ticketId".to_string(), JsonValue::String(ticket_id.clone())),
                ("reason".to_string(), JsonValue::String(reason.clone())),
            ]),
            BlackBoxEvent::ParallelScope { tick, action, scope_id, concurrency_limit } => {
                JsonValue::Object(vec![
                    ("kind".to_string(), JsonValue::String("ParallelScope".to_string())),
                    ("tick".to_string(), JsonValue::Int(*tick as i64)),
                    ("action".to_string(), JsonValue::String(action.clone())),
                    ("scopeId".to_string(), JsonValue::String(scope_id.clone())),
                    ("concurrencyLimit".to_string(), JsonValue::Int(*concurrency_limit as i64)),
                ])
            }
            BlackBoxEvent::TryCatch { tick, code, message, jumped_to_pc } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("TryCatch".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("code".to_string(), JsonValue::String(code.clone())),
                ("message".to_string(), JsonValue::String(message.clone())),
                ("jumpedToPc".to_string(), JsonValue::Int(*jumped_to_pc as i64)),
            ]),
            BlackBoxEvent::Trap { tick, code, message } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("Trap".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("code".to_string(), JsonValue::String(code.clone())),
                ("message".to_string(), JsonValue::String(message.clone())),
            ]),
            BlackBoxEvent::Halt { tick, return_value } => JsonValue::Object(vec![
                ("kind".to_string(), JsonValue::String("Halt".to_string())),
                ("tick".to_string(), JsonValue::Int(*tick as i64)),
                ("returnValue".to_string(), return_value.clone()),
            ]),
        }
    }

    pub fn from_json(v: &JsonValue) -> Result<Self, String> {
        let kind = req_str(v, "kind")?;
        let tick = v.get("tick").and_then(|x| x.as_u64()).unwrap_or(0);
        match kind.as_str() {
            "LoadVerified" => Ok(BlackBoxEvent::LoadVerified {
                tick,
                skill_id: req_str(v, "skillId")?,
                cert_hash: req_str(v, "certHash")?,
            }),
            "CapCall" => Ok(BlackBoxEvent::CapCall {
                tick,
                cap_id: req_str(v, "capId")?,
                ok: v.get("ok").and_then(|x| x.as_bool()).unwrap_or(false),
                result: v.get("result").cloned().map(revive_json_bytes),
                result_taint: v.get("resultTaint").and_then(|x| x.as_u64()).map(|n| n as TaintMask),
                error: v.get("error").and_then(|x| x.as_str()).map(|s| s.to_string()),
                args_digest: v.get("argsDigest").and_then(|x| x.as_str()).map(|s| s.to_string()),
                args_preview: v.get("argsPreview").and_then(|x| x.as_str()).map(|s| s.to_string()),
            }),
            "Print" => Ok(BlackBoxEvent::Print {
                tick,
                text: v.get("text").and_then(|x| x.as_str()).unwrap_or("").to_string(),
            }),
            "SensorTick" => Ok(BlackBoxEvent::SensorTick {
                tick,
                readings: opt_f64_map(v.get("readings")),
            }),
            "WatchBreach" => Ok(BlackBoxEvent::WatchBreach {
                tick,
                watch_id: req_str(v, "watchId")?,
                metric: req_str(v, "metric")?,
                observed: v.get("observed").and_then(|x| x.as_f64()).unwrap_or(0.0),
                jumped_to_pc: v.get("jumpedToPc").and_then(|x| x.as_u64()).unwrap_or(0) as usize,
            }),
            "FailsafeTriggered" => Ok(BlackBoxEvent::FailsafeTriggered {
                tick,
                reason: req_str(v, "reason")?,
                handler_pc: v.get("handlerPc").and_then(|x| x.as_u64()).unwrap_or(0) as usize,
            }),
            "TxEvent" => Ok(BlackBoxEvent::TxEvent {
                tick,
                action: req_str(v, "action")?,
                idempotency_key: v.get("idempotencyKey").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                detail: v.get("detail").and_then(|x| x.as_str()).unwrap_or("").to_string(),
            }),
            "DeferredTicket" => Ok(BlackBoxEvent::DeferredTicket {
                tick,
                ticket_id: v.get("ticketId").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                reason: v.get("reason").and_then(|x| x.as_str()).unwrap_or("").to_string(),
            }),
            "ParallelScope" => Ok(BlackBoxEvent::ParallelScope {
                tick,
                action: v.get("action").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                scope_id: v.get("scopeId").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                concurrency_limit: v.get("concurrencyLimit").and_then(|x| x.as_u64()).unwrap_or(0) as usize,
            }),
            "TryCatch" => Ok(BlackBoxEvent::TryCatch {
                tick,
                code: v.get("code").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                message: v.get("message").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                jumped_to_pc: v.get("jumpedToPc").and_then(|x| x.as_u64()).unwrap_or(0) as usize,
            }),
            "Trap" => Ok(BlackBoxEvent::Trap {
                tick,
                code: v.get("code").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                message: v.get("message").and_then(|x| x.as_str()).unwrap_or("").to_string(),
            }),
            "Halt" => Ok(BlackBoxEvent::Halt {
                tick,
                return_value: v
                    .get("returnValue")
                    .cloned()
                    .map(revive_json_bytes)
                    .unwrap_or(JsonValue::Null),
            }),
            other => Err(format!("Unknown BlackBoxEvent kind '{}'", other)),
        }
    }
}

#[derive(Debug, Clone)]
pub struct HalCallResult {
    pub ok: bool,
    pub value: Option<JsonValue>,
    pub error: Option<String>,
    pub taint: Option<TaintMask>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum VmStatus {
    Halted,
    Suspended,
    Trapped,
}

#[derive(Debug, Clone)]
pub struct StackFrameInfo {
    pub func_name: String,
    pub file: String,
    pub line: usize,
    pub pc: usize,
    pub action: String,
}

#[derive(Debug, Clone)]
pub struct LocalVarSnapshot {
    pub name: String,
    pub value: String,
    pub taint: String,
    pub redacted: bool,
}

#[derive(Debug, Clone)]
pub struct BudgetUsageEntry {
    pub resource: String,
    pub used: f64,
    pub limit: Option<f64>,
    pub remaining: Option<f64>,
    pub limit_source: String,
}

impl BudgetUsageEntry {
    pub fn to_json(&self) -> JsonValue {
        JsonValue::Object(vec![
            ("resource".to_string(), JsonValue::String(self.resource.clone())),
            ("used".to_string(), JsonValue::Number(self.used)),
            (
                "limit".to_string(),
                self.limit.map(JsonValue::Number).unwrap_or(JsonValue::Null),
            ),
            (
                "remaining".to_string(),
                self.remaining.map(JsonValue::Number).unwrap_or(JsonValue::Null),
            ),
            (
                "limitSource".to_string(),
                JsonValue::String(self.limit_source.clone()),
            ),
        ])
    }
}

#[derive(Debug, Clone)]
pub struct BudgetViolation {
    pub resource: String,
    pub used: f64,
    pub limit: f64,
    pub remaining: f64,
    pub limit_source: String,
    pub call_site: Option<String>,
    pub suggestion: String,
}

impl BudgetViolation {
    pub fn to_json(&self) -> JsonValue {
        JsonValue::Object(vec![
            ("resource".to_string(), JsonValue::String(self.resource.clone())),
            ("used".to_string(), JsonValue::Number(self.used)),
            ("limit".to_string(), JsonValue::Number(self.limit)),
            ("remaining".to_string(), JsonValue::Number(self.remaining)),
            (
                "limitSource".to_string(),
                JsonValue::String(self.limit_source.clone()),
            ),
            (
                "callSite".to_string(),
                self.call_site
                    .clone()
                    .map(JsonValue::String)
                    .unwrap_or(JsonValue::Null),
            ),
            ("suggestion".to_string(), JsonValue::String(self.suggestion.clone())),
        ])
    }
}

pub fn budget_suggestion_for_resource(resource: &str) -> &'static str {
    match resource {
        "cpu_steps" => "Reduce loop work/algorithmic complexity, hoist repeated expressions, or raise `policy max_steps`.",
        "api_calls" => "Batch external I/O/DB/network calls or raise `policy max_api_calls`.",
        "local_ops" => "Increase batch size per channel message/task, reduce fine-grained local concurrency calls, or raise `policy max_local_ops`.",
        "max_memory_bytes" | "memory_bytes" => "Process large datasets in chunks/streams or raise `policy max_memory_bytes`.",
        "max_handles" | "handles" => "Close handles promptly via `defer *.close(id)` or raise `policy max_handles`.",
        _ => "Reduce consumption of this budgeted resource or raise its declared policy limit.",
    }
}

#[derive(Debug, Clone)]
pub struct VmRunResult {
    pub status: VmStatus,
    pub return_value: Option<TaggedValue>,
    pub trap_code: Option<String>,
    pub trap_message: Option<String>,
    pub trap_location: Option<String>,
    pub stack_trace: Vec<StackFrameInfo>,
    pub locals_snapshot: Vec<LocalVarSnapshot>,
    pub budgets_used: HashMap<String, f64>,
    pub budget_status: Vec<BudgetUsageEntry>,
    pub budget_violation: Option<BudgetViolation>,
    pub outputs: Vec<String>,
    pub deferred_tickets: Vec<DeferredTicket>,
    pub black_box: Vec<BlackBoxEvent>,
    pub verify_us: u128,
    pub exec_us: u128,
    pub state_hash: String,
}

impl VmRunResult {
    pub fn budgets_json(&self) -> JsonValue {
        JsonValue::Array(self.budget_status.iter().map(|b| b.to_json()).collect())
    }

    /// Render a concise, token-efficient, LLM-parseable Markdown failure report
    /// with full call stack and auto-redacted local variable snapshot.
    pub fn format_trap_markdown(&self) -> String {
        let mut s = String::new();
        s.push_str("# Infal Runtime Trap Report\n\n");
        s.push_str(&format!(
            "- **Trap Code**: `{}`\n",
            self.trap_code.as_deref().unwrap_or("UNKNOWN")
        ));
        if let Some(ref loc) = self.trap_location {
            s.push_str(&format!("- **Location**: `{}`\n", loc.strip_prefix("\\\\?\\").unwrap_or(loc)));
        }
        if let Some(ref msg) = self.trap_message {
            s.push_str(&format!("- **Message**: {}\n", msg.replace("\\\\?\\", "")));
        }
        if let Some(ref bv) = self.budget_violation {
            s.push_str(&format!(
                "- **Budget Resource**: `{}` (used `{}` / limit `{}` from `{}`)\n- **Suggestion**: {}\n",
                bv.resource, bv.used, bv.limit, bv.limit_source, bv.suggestion
            ));
        }
        if !self.stack_trace.is_empty() {
            s.push_str("\n## Call Stack (0 = Innermost Failure)\n\n");
            s.push_str("| # | Function | Location | Action |\n|---|---|---|---|\n");
            for (idx, fr) in self.stack_trace.iter().enumerate() {
                let clean_file = fr.file.strip_prefix("\\\\?\\").unwrap_or(&fr.file);
                s.push_str(&format!(
                    "| {} | `{}` | `{}:{}` (pc={}) | `{}` |\n",
                    idx, fr.func_name, clean_file, fr.line, fr.pc, fr.action
                ));
            }
        }
        if !self.locals_snapshot.is_empty() {
            s.push_str("\n## Local Variables Snapshot (PII/SECRET Auto-Redacted)\n\n");
            s.push_str("| Variable | Value | Taint |\n|---|---|---|\n");
            for lv in &self.locals_snapshot {
                let safe_val = lv.value.replace('|', "\\|").replace('\n', "\\n");
                s.push_str(&format!("| `{}` | `{}` | `{}` |\n", lv.name, safe_val, lv.taint));
            }
        }
        s
    }
}

/// Thread-local execution context propagated from `FastVM` (`std.task` workers and `failsafe`
/// handlers) down into blocking `std.*` capabilities (`net.*`, `time.sleep_ms`) so `task.cancel`
/// and `failsafe` wall-clock deadlines interrupt blocking I/O and sleeps cleanly!
#[derive(Clone, Default)]
struct ThreadTaskContext {
    cancel_flag: Option<std::sync::Arc<std::sync::atomic::AtomicBool>>,
    hard_deadline: Option<std::time::Instant>,
}

thread_local! {
    static THREAD_TASK_CTX: std::cell::RefCell<ThreadTaskContext> =
        const { std::cell::RefCell::new(ThreadTaskContext { cancel_flag: None, hard_deadline: None }) };
}

pub struct TaskContextGuard {
    prev: ThreadTaskContext,
}

impl TaskContextGuard {
    pub fn install(
        cancel_flag: Option<std::sync::Arc<std::sync::atomic::AtomicBool>>,
        hard_deadline: Option<std::time::Instant>,
    ) -> Self {
        let prev = THREAD_TASK_CTX.with(|c| {
            let mut slot = c.borrow_mut();
            let old = slot.clone();
            slot.cancel_flag = cancel_flag;
            slot.hard_deadline = hard_deadline;
            old
        });
        Self { prev }
    }
}

impl Drop for TaskContextGuard {
    fn drop(&mut self) {
        THREAD_TASK_CTX.with(|c| {
            *c.borrow_mut() = self.prev.clone();
        });
    }
}

pub fn is_current_task_cancelled() -> bool {
    THREAD_TASK_CTX.with(|c| {
        let ctx = c.borrow();
        if let Some(ref flag) = ctx.cancel_flag {
            if flag.load(std::sync::atomic::Ordering::Relaxed) {
                return true;
            }
        }
        if let Some(dl) = ctx.hard_deadline {
            if std::time::Instant::now() >= dl {
                return true;
            }
        }
        false
    })
}

pub fn current_hard_deadline() -> Option<std::time::Instant> {
    THREAD_TASK_CTX.with(|c| c.borrow().hard_deadline)
}

/// One-shot wake closure registered by a virtual thread (`VmFiber`) onto the OS Netpoller.
/// Returns `true` iff this call claimed the waker (skipping already-disarmed wakers).
pub type SharedFiberWakeFn = std::sync::Arc<dyn Fn() -> bool + Send + Sync>;

/// Outcome recorded by an async-capable HAL handler (`std.net`) during an inline fiber call.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FiberNetPollAction {
    /// Operation finished inline; use the returned `HalCallResult`.
    Ready,
    /// Socket would block (`WouldBlock`); fd/handle was registered with the OS Netpoller reactor
    /// and the VM should park this virtual thread until socket readiness, cancellation, or `Instant`.
    ParkUntil(std::time::Instant),
    /// Handle cannot use the non-blocking Netpoller (e.g. Windows Named Pipe / blocking TLS/DNS);
    /// VM should seamlessly fall back to `BlockingPool` (`OffloadBlocking`).
    OffloadBlocking,
}

#[derive(Clone)]
struct FiberNetPollSlot {
    active: bool,
    fiber_id: u64,
    wake_fn: Option<SharedFiberWakeFn>,
    existing_deadline: Option<std::time::Instant>,
    action: FiberNetPollAction,
}

impl Default for FiberNetPollSlot {
    fn default() -> Self {
        Self {
            active: false,
            fiber_id: 0,
            wake_fn: None,
            existing_deadline: None,
            action: FiberNetPollAction::Ready,
        }
    }
}

thread_local! {
    static THREAD_FIBER_NETPOLL: std::cell::RefCell<FiberNetPollSlot> =
        std::cell::RefCell::new(FiberNetPollSlot::default());
}

/// RAII guard installed by `FastVM` around an inline `std.net` call on a virtual-thread carrier.
/// Allows `infal-std` to register non-blocking sockets with the OS Netpoller without adding any
/// external crates to `infal-vm` or changing `CapPlugin` / `ArcHalFn` signatures.
pub struct FiberNetPollGuard {
    prev: FiberNetPollSlot,
}

impl FiberNetPollGuard {
    pub fn install(
        fiber_id: u64,
        wake_fn: SharedFiberWakeFn,
        existing_deadline: Option<std::time::Instant>,
    ) -> Self {
        let prev = THREAD_FIBER_NETPOLL.with(|c| {
            let mut slot = c.borrow_mut();
            let old = slot.clone();
            slot.active = true;
            slot.fiber_id = fiber_id;
            slot.wake_fn = Some(wake_fn);
            slot.existing_deadline = existing_deadline;
            slot.action = FiberNetPollAction::Ready;
            old
        });
        Self { prev }
    }

    pub fn take_action(&self) -> FiberNetPollAction {
        THREAD_FIBER_NETPOLL.with(|c| {
            let mut slot = c.borrow_mut();
            let act = slot.action;
            slot.action = FiberNetPollAction::Ready;
            act
        })
    }
}

impl Drop for FiberNetPollGuard {
    fn drop(&mut self) {
        let prev = self.prev.clone();
        THREAD_FIBER_NETPOLL.with(|c| {
            *c.borrow_mut() = prev;
        });
    }
}

#[inline]
pub fn is_fiber_netpoll_active() -> bool {
    THREAD_FIBER_NETPOLL.with(|c| c.borrow().active)
}

#[inline]
pub fn current_fiber_netpoll_id() -> u64 {
    THREAD_FIBER_NETPOLL.with(|c| c.borrow().fiber_id)
}

#[inline]
pub fn fiber_netpoll_existing_deadline() -> Option<std::time::Instant> {
    THREAD_FIBER_NETPOLL.with(|c| c.borrow().existing_deadline)
}

#[inline]
pub fn clone_fiber_netpoll_waker() -> Option<SharedFiberWakeFn> {
    THREAD_FIBER_NETPOLL.with(|c| c.borrow().wake_fn.clone())
}

#[inline]
pub fn request_fiber_netpoll_park(deadline: std::time::Instant) {
    THREAD_FIBER_NETPOLL.with(|c| {
        c.borrow_mut().action = FiberNetPollAction::ParkUntil(deadline);
    });
}

#[inline]
pub fn request_fiber_netpoll_offload() {
    THREAD_FIBER_NETPOLL.with(|c| {
        c.borrow_mut().action = FiberNetPollAction::OffloadBlocking;
    });
}
