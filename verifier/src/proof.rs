// Native Rust Microsecond `.pbc` Proof-Carrying Bytecode Verifier.
// Verifies byte-for-byte SHA-256 integrity against `ponsc` certificates, static structural safety,
// and Constitution Supremacy (`CAP_MANIFEST <= policy.cap`).

use std::collections::{HashSet, VecDeque};
use std::time::Instant;

use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};

use crate::json::JsonValue;
use crate::sha256::sha256_hex;
use crate::stdlib_registry::is_valid_stdlib_fn;
use crate::types::{Instruction, PbcPackage, PolicyCap};

fn bytes_to_hex(bytes: &[u8]) -> String {
    let mut s = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        s.push_str(&format!("{:02x}", b));
    }
    s
}

fn hex_to_bytes(hex: &str) -> Result<Vec<u8>, String> {
    let h = hex.trim();
    if h.len() % 2 != 0 {
        return Err("Invalid hex string length (odd).".to_string());
    }
    let mut out = Vec::with_capacity(h.len() / 2);
    let bs = h.as_bytes();
    for i in (0..bs.len()).step_by(2) {
        let pair = std::str::from_utf8(&bs[i..i + 2]).map_err(|_| "Invalid UTF-8 in hex")?;
        let val = u8::from_str_radix(pair, 16).map_err(|_| format!("Invalid hex byte '{}'", pair))?;
        out.push(val);
    }
    Ok(out)
}

/// Generate an OS-CSPRNG Ed25519 publisher keypair returning `(private_key_hex, public_key_hex)`.
pub fn generate_publisher_keypair() -> Result<(String, String), String> {
    let mut seed = [0u8; 32];
    getrandom::getrandom(&mut seed).map_err(|e| format!("CSPRNG error: {}", e))?;
    let sk = SigningKey::from_bytes(&seed);
    let vk = sk.verifying_key();
    Ok((bytes_to_hex(&sk.to_bytes()), bytes_to_hex(&vk.to_bytes())))
}

/// Sign a `.ibc` `certificateHash` with a 32-byte hex Ed25519 private key.
/// Returns `(public_key_hex, signature_hex)`.
pub fn sign_certificate_hash(
    cert_hash: &str,
    private_key_hex: &str,
) -> Result<(String, String), String> {
    let raw = hex_to_bytes(private_key_hex)?;
    let arr: [u8; 32] = raw
        .try_into()
        .map_err(|_| "Ed25519 private key must be exactly 32 bytes (64 hex chars).".to_string())?;
    let sk = SigningKey::from_bytes(&arr);
    let vk = sk.verifying_key();
    let msg = format!("infal-pbc-v1:{}", cert_hash.trim());
    let sig: Signature = sk.sign(msg.as_bytes());
    Ok((bytes_to_hex(&vk.to_bytes()), bytes_to_hex(&sig.to_bytes())))
}

/// Strictly verify an Ed25519 publisher signature over a `.ibc` `certificateHash`.
pub fn verify_publisher_signature(
    cert_hash: &str,
    pubkey_hex: &str,
    sig_hex: &str,
) -> Result<(), String> {
    if pubkey_hex.len() != 64
        || !pubkey_hex
            .bytes()
            .all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
    {
        return Err(
            "Ed25519 public key must be exactly 64 canonical lowercase hex characters.".to_string(),
        );
    }
    if sig_hex.len() != 128
        || !sig_hex
            .bytes()
            .all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
    {
        return Err(
            "Ed25519 signature must be exactly 128 canonical lowercase hex characters.".to_string(),
        );
    }
    let pk_bytes: [u8; 32] = hex_to_bytes(pubkey_hex)?
        .try_into()
        .map_err(|_| "Ed25519 public key must be 32 bytes (64 hex chars).".to_string())?;
    let sig_bytes: [u8; 64] = hex_to_bytes(sig_hex)?
        .try_into()
        .map_err(|_| "Ed25519 signature must be 64 bytes (128 hex chars).".to_string())?;
    let vk = VerifyingKey::from_bytes(&pk_bytes)
        .map_err(|e| format!("Invalid Ed25519 verifying key: {}", e))?;
    let sig = Signature::from_bytes(&sig_bytes);
    let msg = format!("infal-pbc-v1:{}", cert_hash.trim());
    vk.verify_strict(msg.as_bytes(), &sig)
        .map_err(|_| "Ed25519 cryptographic signature verification failed.".to_string())
}

/// Attach `"publisherKey"` and `"publisherSignature"` onto an `.ibc.json` package's `proof` object.
pub fn sign_pbc_json(pbc_json: &JsonValue, private_key_hex: &str) -> Result<JsonValue, String> {
    let mut cloned = pbc_json.clone();
    let cert_hash = cloned
        .get("proof")
        .and_then(|p| p.get("certificateHash"))
        .and_then(|x| x.as_str())
        .ok_or_else(|| "Invalid .ibc/.pbc JSON: missing proof.certificateHash".to_string())?
        .to_string();
    let (pub_hex, sig_hex) = sign_certificate_hash(&cert_hash, private_key_hex)?;
    if let JsonValue::Object(ref mut root_fields) = cloned {
        for (k, v) in root_fields.iter_mut() {
            if k == "proof" {
                if let JsonValue::Object(ref mut pf) = v {
                    pf.retain(|(pk, _)| pk != "publisherKey" && pk != "publisherSignature");
                    pf.push(("publisherKey".to_string(), JsonValue::String(pub_hex.clone())));
                    pf.push(("publisherSignature".to_string(), JsonValue::String(sig_hex.clone())));
                }
            }
        }
    }
    Ok(cloned)
}

/// Hard upper bound on verified instruction count per `.ibc.json` package (anti-DoS bomb).
pub const MAX_VERIFIED_INSTRUCTIONS: usize = 1_000_000;
/// Hard upper bound on a single `CAP_CALL` timeout in milliseconds (10 minutes).
pub const MAX_CAP_TIMEOUT_MS: u64 = 600_000;
/// Hard upper bound on parallel tasks inside a single `PAR_EXEC` instruction.
pub const MAX_PAR_EXEC_TASKS: usize = 1_024;

/// Static catalog of the 12 compiler-independent TCB security invariants enforced by `infal-ir::proof`.
pub const TCB_INVARIANTS: &[(&str, &str)] = &[
    ("TCB-01", "Cryptographic SHA-256 integrity of code, manifest, invariants, exports, method_table, fn_effects & certificateHash"),
    ("TCB-02", "Strict Ed25519 publisher signature verification (RFC 8032 / malleability-resistant) & trustedPublishers root pinning"),
    ("TCB-03", "Package metadata & instruction count bounds (1..=1_000_000 instructions, mandatory HALT)"),
    ("TCB-04", "Complete control-flow PC bounds across all jumps, calls, closures, par-tasks, try/defer, tx-compensate, watch & failsafe"),
    ("TCB-05", "Anti-trivial-self-loop & concurrency arity/task-limit sanity"),
    ("TCB-06", "Numeric finiteness & non-negativity across budgets, watch thresholds, telemetry & hard envelopes (blocks NaN/Inf/negative)"),
    ("TCB-07", "Manifest maxSteps & declaredBudgets ceiling supremacy against PolicyCap budgets"),
    ("TCB-08", "Constitution Supremacy & defense-in-depth CapCall verification against allowedCaps & deniedCaps"),
    ("TCB-09", "Mandatory bounded capability timeout (1..=600_000 ms) on every CapCall"),
    ("TCB-10", "Strict stdlib_registry whitelist on every StdCall"),
    ("TCB-11", "Export table uniqueness, parameter uniqueness & requiredParams arity soundness"),
    ("TCB-12", "Compiler-independent CFG reachability proof (direct calls, closures, CallIndirect & CallMethod): readonly exports can only reach strict allowlisted readonly CapCalls"),
];

#[derive(Debug, Clone)]
pub struct VerificationResult {
    pub valid: bool,
    pub errors: Vec<String>,
    pub elapsed_us: u128,
}

#[derive(Debug, Clone)]
pub struct TcbAuditReport {
    pub valid: bool,
    pub errors: Vec<String>,
    pub elapsed_us: u128,
    pub skill_id: String,
    pub certificate_hash: String,
    pub checked_instructions: usize,
    pub checked_exports: usize,
    pub checked_capabilities: usize,
    pub ed25519_signed: bool,
    pub ed25519_verified: bool,
    pub readonly_exports_checked: usize,
    pub invariants_enforced: usize,
}

impl TcbAuditReport {
    pub fn to_json(&self) -> JsonValue {
        let invs: Vec<JsonValue> = TCB_INVARIANTS
            .iter()
            .map(|(id, desc)| {
                JsonValue::Object(vec![
                    ("id".to_string(), JsonValue::String((*id).to_string())),
                    ("description".to_string(), JsonValue::String((*desc).to_string())),
                ])
            })
            .collect();
        JsonValue::Object(vec![
            ("ok".to_string(), JsonValue::Bool(self.valid)),
            ("valid".to_string(), JsonValue::Bool(self.valid)),
            ("tcbCrate".to_string(), JsonValue::String("infal-ir::proof".to_string())),
            ("tcbExternalDeps".to_string(), JsonValue::Array(vec![
                JsonValue::String("ed25519-dalek".to_string()),
                JsonValue::String("getrandom".to_string()),
            ])),
            ("invariantsEnforced".to_string(), JsonValue::Int(self.invariants_enforced as i64)),
            ("skillId".to_string(), JsonValue::String(self.skill_id.clone())),
            ("certificateHash".to_string(), JsonValue::String(self.certificate_hash.clone())),
            ("checkedInstructions".to_string(), JsonValue::Int(self.checked_instructions as i64)),
            ("checkedExports".to_string(), JsonValue::Int(self.checked_exports as i64)),
            ("checkedCapabilities".to_string(), JsonValue::Int(self.checked_capabilities as i64)),
            ("ed25519Signed".to_string(), JsonValue::Bool(self.ed25519_signed)),
            ("ed25519Verified".to_string(), JsonValue::Bool(self.ed25519_verified)),
            ("readonlyExportsChecked".to_string(), JsonValue::Int(self.readonly_exports_checked as i64)),
            ("elapsedUs".to_string(), JsonValue::Int(self.elapsed_us as i64)),
            (
                "errors".to_string(),
                JsonValue::Array(self.errors.iter().cloned().map(JsonValue::String).collect()),
            ),
            ("invariants".to_string(), JsonValue::Array(invs)),
        ])
    }

    pub fn to_markdown(&self) -> String {
        let icon = if self.valid { "✅" } else { "🚫" };
        let mut md = format!(
            "# {} Infal Minimal TCB Verifier Audit (`infal-ir::proof`)\n\n\
            - **Verdict**: `{}` ({} µs)\n\
            - **Skill**: `{}` | **Cert**: `{}`\n\
            - **TCB Dependencies**: `ed25519-dalek`, `getrandom` (zero compiler / VM / network / DB crates)\n\
            - **Checked**: {} instructions, {} exports ({} readonly CFG-verified), {} declared capabilities\n\
            - **Ed25519 Signature**: signed=`{}`, verified=`{}`\n\
            - **Invariants Enforced**: {}/{}\n",
            icon,
            if self.valid { "TCB_VERIFIED" } else { "TCB_REJECTED" },
            self.elapsed_us,
            self.skill_id,
            &self.certificate_hash[..24.min(self.certificate_hash.len())],
            self.checked_instructions,
            self.checked_exports,
            self.readonly_exports_checked,
            self.checked_capabilities,
            self.ed25519_signed,
            self.ed25519_verified,
            self.invariants_enforced,
            TCB_INVARIANTS.len(),
        );
        if !self.errors.is_empty() {
            md.push_str("\n## Violations\n\n");
            for e in &self.errors {
                md.push_str(&format!("- `{}`\n", e));
            }
        }
        md
    }
}

/// Strict allowlist of capabilities provably free of external state mutation.
/// Unknown third-party plugins, `wasm.call`, `ffi.call`, `mcp.*`, and all write/exec caps are denied in `readonly` exports.
fn is_readonly_safe_capability(cap_id: &str) -> bool {
    matches!(
        cap_id,
        "db.query"
            | "pg.query"
            | "mysql.query"
            | "store.get"
            | "tx.status"
            | "fs.read_file"
            | "fs.read_bytes"
            | "fs.list_dir"
            | "fs.exists"
            | "fs.stat"
            | "fs.read_chunk"
            | "fs.seek"
            | "http.get"
            | "http.header"
            | "http.headers"
            | "http.method"
            | "http.path"
            | "net.get"
            | "net.poll"
            | "net.accept"
            | "net.read"
            | "net.http_read_request"
            | "net.ws_recv"
            | "net.udp_recv"
            | "net.ipc_accept"
            | "net.open_handles"
            | "proc.env"
            | "proc.args"
            | "proc.stdin"
            | "proc.stdin_line"
            | "proc.stdout_read"
            | "proc.stdout_line"
            | "proc.stderr_read"
            | "proc.signal_received"
            | "proc.pid"
            | "proc.cwd"
            | "proc.cpu_count"
            | "proc.os"
            | "time.now_ms"
            | "time.sleep_ms"
            | "wasm.list"
            | "redis.get"
            | "redis.hget"
            | "redis.hgetall"
            | "redis.ttl"
            | "redis.ping"
            | "chan.len"
            | "sync.atomic_load"
            | "sync.rwlock_read"
            | "task.is_done"
            | "task.is_cancelled"
            | "rt.now_us"
            | "rt.wait_period"
            | "rt.last_event"
            | "crypto.random_bytes"
            | "crypto.uuid_v4"
            | "crypto.aes_gcm_encrypt"
            | "crypto.aes_gcm_decrypt"
            | "crypto.ed25519_keygen"
            | "crypto.ed25519_sign"
            | "crypto.ed25519_verify"
            | "crypto.sha512"
            | "crypto.hmac_sha512"
            | "crypto.hkdf_sha256"
            | "crypto.pbkdf2_sha256"
            | "crypto.ecdsa_p256_keygen"
            | "crypto.ecdsa_p256_sign"
            | "crypto.ecdsa_p256_verify"
            | "crypto.constant_time_eq"
            | "compress.deflate_encode"
            | "compress.deflate_decode"
            | "compress.zlib_encode"
            | "compress.zlib_decode"
            | "compress.gzip_encode"
            | "compress.gzip_decode"
    )
}

fn verify_readonly_export_reachability(pkg: &PbcPackage, errors: &mut Vec<String>) -> usize {
    let len = pkg.code.len();
    // Pre-collect every closure body target in the package for sound CallIndirect over-approximation.
    let all_closure_targets: Vec<usize> = pkg
        .code
        .iter()
        .filter_map(|ins| match ins {
            Instruction::MakeClosure { target_pc, .. } => Some(*target_pc),
            _ => None,
        })
        .collect();

    let mut checked = 0usize;
    for exp in &pkg.exports {
        if !exp.readonly || exp.entry_pc >= len {
            continue;
        }
        checked += 1;
        let mut visited = vec![false; len];
        let mut q = VecDeque::new();
        visited[exp.entry_pc] = true;
        q.push_back(exp.entry_pc);

        let enqueue = |pc: usize, visited: &mut [bool], q: &mut VecDeque<usize>| {
            if pc < len && !visited[pc] {
                visited[pc] = true;
                q.push_back(pc);
            }
        };

        while let Some(pc) = q.pop_front() {
            match &pkg.code[pc] {
                Instruction::CapCall { cap_id, .. } => {
                    if !is_readonly_safe_capability(cap_id) {
                        errors.push(format!(
                            "READONLY_EFFECT_BREACH: readonly export '{}' reaches non-readonly CAP_CALL '{}' at pc={}.",
                            exp.name, cap_id, pc
                        ));
                    }
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::Jmp { target } => {
                    enqueue(*target, &mut visited, &mut q);
                }
                Instruction::JmpIf { target, .. } | Instruction::JmpIfNot { target, .. } => {
                    enqueue(*target, &mut visited, &mut q);
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::Call { target_pc, .. } => {
                    enqueue(*target_pc, &mut visited, &mut q);
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::MakeClosure { target_pc, .. } => {
                    enqueue(*target_pc, &mut visited, &mut q);
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::CallIndirect { .. } => {
                    for &ct in &all_closure_targets {
                        enqueue(ct, &mut visited, &mut q);
                    }
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::CallMethod { method, .. } => {
                    let suffix = format!("::{}", method);
                    for (k, m) in &pkg.method_table {
                        if k == method || k.ends_with(&suffix) {
                            enqueue(m.target_pc, &mut visited, &mut q);
                        }
                    }
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::TryBegin { catch_pc, .. } => {
                    enqueue(*catch_pc, &mut visited, &mut q);
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::DeferPush { handler_pc }
                | Instruction::TxCompensate { handler_pc }
                | Instruction::FailsafeSet { handler_pc } => {
                    enqueue(*handler_pc, &mut visited, &mut q);
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::TxCompensateNext { after_rollback_pc } => {
                    if let Some(arp) = after_rollback_pc {
                        enqueue(*arp, &mut visited, &mut q);
                    }
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::WatchSet { safe_pc, .. } => {
                    enqueue(*safe_pc, &mut visited, &mut q);
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::ParExec { tasks } => {
                    for t in tasks {
                        enqueue(t.target_pc, &mut visited, &mut q);
                    }
                    enqueue(pc + 1, &mut visited, &mut q);
                }
                Instruction::Ret { .. } | Instruction::Halt { .. } | Instruction::Throw { .. } => {}
                _ => {
                    enqueue(pc + 1, &mut visited, &mut q);
                }
            }
        }
    }
    checked
}

pub fn run_static_bytecode_checks(pkg: &PbcPackage) -> Vec<String> {
    let mut errors = Vec::new();
    let declared_caps: HashSet<&str> = pkg.manifest.required_caps.iter().map(|s| s.as_str()).collect();
    let len = pkg.code.len();

    if pkg.version.trim().is_empty() {
        errors.push("INVALID_METADATA: Package version must not be empty.".to_string());
    }
    if pkg.skill_id.trim().is_empty() {
        errors.push("INVALID_METADATA: Package skillId must not be empty.".to_string());
    }

    if len == 0 {
        errors.push("CODE_EMPTY: Program contains zero instructions.".to_string());
    } else if len > MAX_VERIFIED_INSTRUCTIONS {
        errors.push(format!(
            "CODE_TOO_LARGE: Program contains {} instructions (max {}).",
            len, MAX_VERIFIED_INSTRUCTIONS
        ));
    }

    if pkg.manifest.max_steps == 0 {
        errors.push("INVALID_MAX_STEPS: CAP_MANIFEST maxSteps must be > 0.".to_string());
    }
    for cap in &pkg.manifest.required_caps {
        if cap.is_empty() || cap.trim() != cap.as_str() {
            errors.push(format!(
                "INVALID_CAP_NAME: CAP_MANIFEST required cap '{}' must be non-empty without surrounding whitespace.",
                cap
            ));
        }
    }
    for (res, &val) in &pkg.manifest.declared_budgets {
        if !val.is_finite() || val < 0.0 {
            errors.push(format!(
                "INVALID_DECLARED_BUDGET: Declared budget '{}={}' must be finite and >= 0.",
                res, val
            ));
        }
    }

    let mut has_halt = false;
    for (pc, ins) in pkg.code.iter().enumerate() {
        match ins {
            Instruction::Jmp { target } => {
                if *target >= len {
                    errors.push(format!("INVALID_JUMP at pc={}: target={} out of range.", pc, target));
                } else if *target == pc {
                    errors.push(format!("TRIVIAL_SELF_LOOP at pc={}: unconditional JMP to self.", pc));
                }
            }
            Instruction::JmpIf { target, .. } | Instruction::JmpIfNot { target, .. } => {
                if *target >= len {
                    errors.push(format!("INVALID_JUMP at pc={}: target={} out of range.", pc, target));
                }
            }
            Instruction::TxCompensate { handler_pc } => {
                if *handler_pc >= len {
                    errors.push(format!("INVALID_COMPENSATION_PC at pc={}: handlerPc={} out of range.", pc, handler_pc));
                }
            }
            Instruction::TxCompensateNext { after_rollback_pc } => {
                if let Some(arp) = after_rollback_pc {
                    if *arp >= len {
                        errors.push(format!(
                            "INVALID_COMPENSATION_NEXT_PC at pc={}: afterRollbackPc={} out of range.",
                            pc, arp
                        ));
                    }
                }
            }
            Instruction::WatchSet { safe_pc, threshold, .. } => {
                if *safe_pc >= len {
                    errors.push(format!("INVALID_WATCH_SAFE_PC at pc={}: safePc={} out of range.", pc, safe_pc));
                }
                if !threshold.is_finite() {
                    errors.push(format!("INVALID_WATCH_THRESHOLD at pc={}: threshold must be finite.", pc));
                }
            }
            Instruction::EmitTelemetry { value, .. } => {
                if !value.is_finite() {
                    errors.push(format!("INVALID_TELEMETRY_VALUE at pc={}: value must be finite.", pc));
                }
            }
            Instruction::FailsafeSet { handler_pc } => {
                if *handler_pc >= len {
                    errors.push(format!("INVALID_FAILSAFE_PC at pc={}: handlerPc={} out of range.", pc, handler_pc));
                }
            }
            Instruction::Call { target_pc, arg_regs, param_names, .. } => {
                if *target_pc >= len {
                    errors.push(format!("INVALID_CALL_TARGET at pc={}: targetPc={} out of range.", pc, target_pc));
                }
                if arg_regs.len() != param_names.len() {
                    errors.push(format!("ARITY_MISMATCH at pc={}: CALL arity mismatch.", pc));
                }
            }
            Instruction::MakeClosure { target_pc, capture_names, capture_regs, .. } => {
                if *target_pc >= len {
                    errors.push(format!(
                        "INVALID_CLOSURE_TARGET at pc={}: targetPc={} out of range.",
                        pc, target_pc
                    ));
                }
                if capture_names.len() != capture_regs.len() {
                    errors.push(format!(
                        "CLOSURE_CAPTURE_MISMATCH at pc={}: captureNames/captureRegs length mismatch.",
                        pc
                    ));
                }
            }
            Instruction::ParExec { tasks } => {
                if tasks.is_empty() || tasks.len() > MAX_PAR_EXEC_TASKS {
                    errors.push(format!(
                        "INVALID_PAR_TASK_COUNT at pc={}: {} tasks (allowed 1..={}).",
                        pc,
                        tasks.len(),
                        MAX_PAR_EXEC_TASKS
                    ));
                }
                for (tidx, t) in tasks.iter().enumerate() {
                    if t.target_pc >= len {
                        errors.push(format!(
                            "INVALID_PAR_TASK_TARGET at pc={} task={}: targetPc={} out of range.",
                            pc, tidx, t.target_pc
                        ));
                    }
                    if t.capture_names.len() != t.capture_regs.len() {
                        errors.push(format!(
                            "PAR_CAPTURE_MISMATCH at pc={} task={}: captureNames/captureRegs length mismatch.",
                            pc, tidx
                        ));
                    }
                }
            }
            Instruction::CapCall { cap_id, timeout_ms, .. } => {
                if cap_id.is_empty() || cap_id.trim() != cap_id.as_str() {
                    errors.push(format!("INVALID_CAP_NAME at pc={}: '{}'.", pc, cap_id));
                }
                if !declared_caps.contains(cap_id.as_str()) {
                    errors.push(format!("UNDECLARED_CAPABILITY at pc={}: '{}' missing from CAP_MANIFEST.", pc, cap_id));
                }
                if *timeout_ms == 0 {
                    errors.push(format!("MISSING_TIMEOUT at pc={}: CAP_CALL '{}' requires timeoutMs > 0.", pc, cap_id));
                } else if *timeout_ms > MAX_CAP_TIMEOUT_MS {
                    errors.push(format!(
                        "EXCESSIVE_TIMEOUT at pc={}: CAP_CALL '{}' timeoutMs={} exceeds {}ms cap.",
                        pc, cap_id, timeout_ms, MAX_CAP_TIMEOUT_MS
                    ));
                }
            }
            Instruction::BudgetCharge { resource, amount } => {
                if !amount.is_finite() || *amount < 0.0 {
                    errors.push(format!(
                        "INVALID_BUDGET_CHARGE at pc={}: resource '{}' amount={} must be finite and >= 0.",
                        pc, resource, amount
                    ));
                }
            }
            Instruction::TryBegin { catch_pc, .. } => {
                if *catch_pc >= len {
                    errors.push(format!("INVALID_CATCH_PC at pc={}: catchPc={} out of range.", pc, catch_pc));
                } else if *catch_pc == pc {
                    errors.push(format!("SELF_CATCH_LOOP at pc={}: TryBegin catchPc equals self.", pc));
                }
            }
            Instruction::DeferPush { handler_pc } => {
                if *handler_pc >= len {
                    errors.push(format!("INVALID_DEFER_PC at pc={}: handlerPc={} out of range.", pc, handler_pc));
                }
            }
            Instruction::StdCall { fn_id, .. } => {
                if !is_valid_stdlib_fn(fn_id) {
                    errors.push(format!("UNKNOWN_STDLIB_FN at pc={}: '{}'.", pc, fn_id));
                }
            }
            Instruction::Halt { .. } => {
                has_halt = true;
            }
            _ => {}
        }
    }

    if !has_halt {
        errors.push("MISSING_HALT: Program must contain at least one HALT instruction.".to_string());
    }

    for (&sym_pc, sym_name) in &pkg.fn_symbols {
        if sym_pc >= len {
            errors.push(format!(
                "INVALID_FN_SYMBOL_PC: fnSymbol '{}' entryPc={} out of range (code len={}).",
                sym_name, sym_pc, len
            ));
        }
    }

    let mut seen_exports: HashSet<&str> = HashSet::new();
    for exp in &pkg.exports {
        if exp.name.trim().is_empty() {
            errors.push("INVALID_EXPORT_NAME: exported method name must not be empty.".to_string());
        } else if !seen_exports.insert(exp.name.as_str()) {
            errors.push(format!("DUPLICATE_EXPORT: exported method '{}' declared more than once.", exp.name));
        }
        if exp.entry_pc >= len {
            errors.push(format!(
                "INVALID_EXPORT_PC: exported method '{}' entryPc={} out of range.",
                exp.name, exp.entry_pc
            ));
        }
        if exp.required_params > exp.params.len() {
            errors.push(format!(
                "INVALID_EXPORT_ARITY: exported method '{}' requiredParams={} > params.len()={}.",
                exp.name,
                exp.required_params,
                exp.params.len()
            ));
        }
        let mut seen_params: HashSet<&str> = HashSet::new();
        for p in &exp.params {
            if !seen_params.insert(p.as_str()) {
                errors.push(format!(
                    "DUPLICATE_EXPORT_PARAM: exported method '{}' has duplicate param '{}'.",
                    exp.name, p
                ));
            }
        }
    }

    for (k, m) in &pkg.method_table {
        if m.target_pc >= len {
            errors.push(format!(
                "INVALID_METHOD_TARGET: method '{}' targetPc={} out of range.",
                k, m.target_pc
            ));
        }
    }

    for (&entry_pc, _) in &pkg.fn_effects {
        if entry_pc >= len {
            errors.push(format!(
                "INVALID_FN_EFFECT_PC: fnEffects entryPc={} out of range.",
                entry_pc
            ));
        }
    }

    for (&entry_pc, rules) in &pkg.fn_cap_budgets {
        if entry_pc >= len {
            errors.push(format!(
                "INVALID_FN_CAP_BUDGET_PC: fnCapBudgets entryPc={} out of range.",
                entry_pc
            ));
        }
        for r in rules {
            if r.min > r.max {
                errors.push(format!(
                    "INVALID_FN_CAP_BUDGET_BOUNDS: fn entryPc={} cap '{}' has min={} > max={}.",
                    entry_pc, r.cap, r.min, r.max
                ));
            }
        }
    }

    for (&entry_pc, _) in &pkg.fn_timeouts {
        if entry_pc >= len {
            errors.push(format!(
                "INVALID_FN_TIMEOUT_PC: fnTimeouts entryPc={} out of range.",
                entry_pc
            ));
        }
    }

    verify_readonly_export_reachability(pkg, &mut errors);

    errors
}

pub fn verify_pbc_against_policy(pkg: &PbcPackage, policy: &PolicyCap) -> VerificationResult {
    let start = Instant::now();
    let mut errors = Vec::new();

    // 1. Cryptographic SHA-256 tamper checks using lossless typed JSON (`Int` vs `Number` distinct!)
    let expected_code_hash = sha256_hex(pkg.raw_code_json.to_typed_json().as_bytes());
    if expected_code_hash != pkg.proof.code_sha256 {
        errors.push("TAMPER_DETECTED: Bytecode SHA-256 does not match PROOF_CERT.".to_string());
    }

    let expected_manifest_hash = sha256_hex(pkg.raw_manifest_json.to_typed_json().as_bytes());
    if expected_manifest_hash != pkg.proof.manifest_sha256 {
        errors.push("TAMPER_DETECTED: CAP_MANIFEST SHA-256 does not match PROOF_CERT.".to_string());
    }

    let expected_inv_hash = sha256_hex(pkg.raw_invariants_json.to_typed_json().as_bytes());
    if expected_inv_hash != pkg.proof.invariants_sha256 {
        errors.push("TAMPER_DETECTED: INVARIANT_TABLE SHA-256 does not match PROOF_CERT.".to_string());
    }

    let expected_exports_hash = sha256_hex(pkg.raw_exports_json.to_typed_json().as_bytes());
    if expected_exports_hash != pkg.proof.exports_sha256 {
        errors.push("TAMPER_DETECTED: EXPORTS SHA-256 does not match PROOF_CERT.".to_string());
    }

    match (&pkg.raw_fn_symbols_json, &pkg.proof.fn_symbols_sha256) {
        (Some(raw), Some(cert_fs)) => {
            let expected_fs = sha256_hex(raw.to_typed_json().as_bytes());
            if expected_fs != *cert_fs {
                errors.push("TAMPER_DETECTED: FN_SYMBOLS SHA-256 does not match PROOF_CERT.".to_string());
            }
        }
        (Some(_), None) | (None, Some(_)) => {
            errors.push("TAMPER_DETECTED: FN_SYMBOLS presence mismatch with PROOF_CERT.".to_string());
        }
        (None, None) => {}
    }

    match (&pkg.raw_method_table_json, &pkg.proof.method_table_sha256) {
        (Some(raw), Some(cert_mt)) => {
            let expected_mt = sha256_hex(raw.to_typed_json().as_bytes());
            if expected_mt != *cert_mt {
                errors.push("TAMPER_DETECTED: METHOD_TABLE SHA-256 does not match PROOF_CERT.".to_string());
            }
        }
        (Some(_), None) | (None, Some(_)) => {
            errors.push("TAMPER_DETECTED: METHOD_TABLE presence mismatch with PROOF_CERT.".to_string());
        }
        (None, None) => {}
    }

    match (&pkg.raw_fn_effects_json, &pkg.proof.fn_effects_sha256) {
        (Some(raw), Some(cert_fe)) => {
            let expected_fe = sha256_hex(raw.to_typed_json().as_bytes());
            if expected_fe != *cert_fe {
                errors.push("TAMPER_DETECTED: FN_EFFECTS SHA-256 does not match PROOF_CERT.".to_string());
            }
        }
        (Some(_), None) | (None, Some(_)) => {
            errors.push("TAMPER_DETECTED: FN_EFFECTS presence mismatch with PROOF_CERT.".to_string());
        }
        (None, None) => {}
    }

    // Reconstruct certificate payload covering code, manifest, invariants, exports, optional method/effect tables, and static checks.
    let mut cert_fields = vec![
        ("version".to_string(), JsonValue::String(pkg.version.clone())),
        ("skillId".to_string(), JsonValue::String(pkg.skill_id.clone())),
        ("skillVersion".to_string(), JsonValue::String(pkg.skill_version.clone())),
        ("compilerModelHash".to_string(), JsonValue::String(pkg.compiler_model_hash.clone())),
        ("codeSha256".to_string(), JsonValue::String(pkg.proof.code_sha256.clone())),
        ("manifestSha256".to_string(), JsonValue::String(pkg.proof.manifest_sha256.clone())),
        ("invariantsSha256".to_string(), JsonValue::String(pkg.proof.invariants_sha256.clone())),
        ("exportsSha256".to_string(), JsonValue::String(pkg.proof.exports_sha256.clone())),
    ];
    if let Some(ref fs_hash) = pkg.proof.fn_symbols_sha256 {
        cert_fields.push(("fnSymbolsSha256".to_string(), JsonValue::String(fs_hash.clone())));
    }
    if let Some(ref mt) = pkg.proof.method_table_sha256 {
        cert_fields.push(("methodTableSha256".to_string(), JsonValue::String(mt.clone())));
    }
    if let Some(ref fe) = pkg.proof.fn_effects_sha256 {
        cert_fields.push(("fnEffectsSha256".to_string(), JsonValue::String(fe.clone())));
    }
    cert_fields.push((
        "staticChecksPassed".to_string(),
        JsonValue::Array(
            pkg.proof
                .static_checks_passed
                .iter()
                .map(|s| JsonValue::String(s.clone()))
                .collect(),
        ),
    ));
    let cert_obj = JsonValue::Object(cert_fields);
    let expected_cert_hash = sha256_hex(cert_obj.to_compact_json().as_bytes());
    if expected_cert_hash != pkg.proof.certificate_hash {
        errors.push("INVALID_CERTIFICATE: PROOF_CERT certificateHash mismatch.".to_string());
    }

    // 1b. Ed25519 Cryptographic Publisher Signature & Trust-Store Enforcement
    match (&pkg.proof.publisher_key, &pkg.proof.publisher_signature) {
        (Some(pk), Some(sig)) => {
            if let Err(e) = verify_publisher_signature(&pkg.proof.certificate_hash, pk, sig) {
                errors.push(format!("INVALID_PUBLISHER_SIGNATURE: {}", e));
            } else if !policy.trusted_publishers.is_empty() {
                let pk_lc = pk.trim().to_ascii_lowercase();
                let trusted = policy
                    .trusted_publishers
                    .iter()
                    .any(|tp| tp.trim().to_ascii_lowercase() == pk_lc);
                if !trusted {
                    errors.push(format!(
                        "UNTRUSTED_PUBLISHER: Ed25519 key '{}' is not in policy '{}' trustedPublishers.",
                        pk, policy.policy_id
                    ));
                }
            }
        }
        (Some(_), None) | (None, Some(_)) => {
            errors.push(
                "INVALID_PUBLISHER_SIGNATURE: Incomplete publisherKey / publisherSignature pair."
                    .to_string(),
            );
        }
        (None, None) => {
            if !policy.trusted_publishers.is_empty() {
                errors.push(format!(
                    "UNTRUSTED_PUBLISHER: Policy '{}' requires a signed package from trustedPublishers, but package is unsigned.",
                    policy.policy_id
                ));
            }
        }
    }

    // 2. Static structural bytecode checks
    errors.extend(run_static_bytecode_checks(pkg));

    // 3. Constitution Supremacy: CAP_MANIFEST <= policy.cap + defense-in-depth per-instruction CapCall check
    let allowed: HashSet<&str> = policy.allowed_caps.iter().map(|s| s.as_str()).collect();
    let denied: HashSet<&str> = policy.denied_caps.iter().map(|s| s.as_str()).collect();
    for cap in &pkg.manifest.required_caps {
        if denied.contains(cap.as_str()) {
            errors.push(format!(
                "CONSTITUTION_DENY: Required capability '{}' is explicitly forbidden by policy '{}'.",
                cap, policy.policy_id
            ));
        } else if !allowed.contains(cap.as_str()) {
            errors.push(format!(
                "CONSTITUTION_UNAUTHORIZED: Required capability '{}' is not granted by policy '{}'.",
                cap, policy.policy_id
            ));
        }
    }
    for (pc, ins) in pkg.code.iter().enumerate() {
        if let Instruction::CapCall { cap_id, .. } = ins {
            if denied.contains(cap_id.as_str()) {
                errors.push(format!(
                    "CONSTITUTION_DENY_DIRECT at pc={}: CAP_CALL '{}' is explicitly forbidden by policy '{}'.",
                    pc, cap_id, policy.policy_id
                ));
            } else if !allowed.contains(cap_id.as_str()) {
                errors.push(format!(
                    "CONSTITUTION_UNAUTHORIZED_DIRECT at pc={}: CAP_CALL '{}' is not granted by policy '{}'.",
                    pc, cap_id, policy.policy_id
                ));
            }
        }
    }

    // 4. Budget & hard-envelope finiteness + ceiling compliance (blocks NaN / Inf / negative bypasses)
    for (res, &policy_max) in &policy.budgets {
        if !policy_max.is_finite() || policy_max < 0.0 {
            errors.push(format!(
                "INVALID_POLICY_BUDGET: Policy budget '{}={}' must be finite and >= 0.",
                res, policy_max
            ));
        }
    }
    for env in &policy.hard_envelopes {
        if !env.threshold.is_finite() {
            errors.push(format!(
                "INVALID_POLICY_ENVELOPE: Hard envelope '{}' threshold must be finite.",
                env.id
            ));
        }
    }
    if let Some(&policy_cpu) = policy.budgets.get("cpu_steps") {
        if policy_cpu.is_finite() && (pkg.manifest.max_steps as f64) > policy_cpu {
            errors.push(format!(
                "MAX_STEPS_POLICY_EXCEEDED: CAP_MANIFEST maxSteps={} exceeds policy cpu_steps ceiling {}.",
                pkg.manifest.max_steps, policy_cpu
            ));
        }
    }
    for (res, &declared_max) in &pkg.manifest.declared_budgets {
        if !declared_max.is_finite() || declared_max < 0.0 {
            errors.push(format!(
                "INVALID_DECLARED_BUDGET: Declared budget '{}={}' must be finite and >= 0.",
                res, declared_max
            ));
            continue;
        }
        if let Some(&policy_max) = policy.budgets.get(res) {
            if policy_max.is_finite() && declared_max > policy_max {
                errors.push(format!(
                    "BUDGET_POLICY_EXCEEDED: Declared budget '{}={}' exceeds policy ceiling {}.",
                    res, declared_max, policy_max
                ));
            }
        }
    }

    VerificationResult {
        valid: errors.is_empty(),
        errors,
        elapsed_us: start.elapsed().as_micros(),
    }
}

/// Run the full 12-invariant Minimal Auditable TCB Verifier and return a structured audit certificate.
pub fn audit_pbc_tcb(pkg: &PbcPackage, policy: &PolicyCap) -> TcbAuditReport {
    let ver = verify_pbc_against_policy(pkg, policy);
    let ed25519_signed =
        pkg.proof.publisher_key.is_some() && pkg.proof.publisher_signature.is_some();
    let ed25519_verified = ed25519_signed
        && !ver.errors.iter().any(|e| {
            e.starts_with("INVALID_PUBLISHER_SIGNATURE") || e.starts_with("UNTRUSTED_PUBLISHER")
        });
    let readonly_exports_checked = pkg.exports.iter().filter(|e| e.readonly).count();
    TcbAuditReport {
        valid: ver.valid,
        errors: ver.errors,
        elapsed_us: ver.elapsed_us,
        skill_id: pkg.skill_id.clone(),
        certificate_hash: pkg.proof.certificate_hash.clone(),
        checked_instructions: pkg.code.len(),
        checked_exports: pkg.exports.len(),
        checked_capabilities: pkg.manifest.required_caps.len(),
        ed25519_signed,
        ed25519_verified,
        readonly_exports_checked,
        invariants_enforced: TCB_INVARIANTS.len(),
    }
}

/// Resolve an Ed25519 public key argument that may be EITHER a 64-character hex string
/// OR a path (absolute or relative to `base_dir`) to a file containing the hex public key.
/// Shared single source of truth across CLI (`progress`/`review`/`verify-patch`/`charter`) and MCP.
pub fn resolve_pubkey_hex(raw: &str, base_dir: &std::path::Path) -> Result<String, String> {
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return Err("INVALID_PUBKEY: public key is empty".to_string());
    }
    if trimmed.len() == 64 && trimmed.chars().all(|c| c.is_ascii_hexdigit()) {
        return Ok(trimmed.to_ascii_lowercase());
    }
    let direct = std::path::Path::new(trimmed);
    let candidate = if direct.is_file() {
        Some(direct.to_path_buf())
    } else {
        let joined = base_dir.join(trimmed);
        if joined.is_file() {
            Some(joined)
        } else {
            None
        }
    };
    if let Some(p) = candidate {
        let content = std::fs::read_to_string(&p)
            .map_err(|e| format!("INVALID_PUBKEY: failed reading pubkey file '{}': {}", p.display(), e))?;
        let hex = content.trim();
        if hex.len() == 64 && hex.chars().all(|c| c.is_ascii_hexdigit()) {
            return Ok(hex.to_ascii_lowercase());
        }
        return Err(format!(
            "INVALID_PUBKEY: pubkey file '{}' does not contain a valid 64-char hex Ed25519 public key",
            p.display()
        ));
    }
    Err(format!(
        "INVALID_PUBKEY: '{}' is neither a valid 64-char hex Ed25519 public key nor an existing pubkey file",
        trimmed
    ))
}
