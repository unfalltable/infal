// Minimal Auditable TCB Verifier — 12-Invariant Red-Team & 10,000-Iteration Adversarial Fuzz Suite
// Zero compiler / VM / network / DB dependencies: directly tests `infal-ir::proof`.

use std::collections::HashMap;

use infal_ir::json::{parse_json, JsonValue};
use infal_ir::proof::{
    audit_pbc_tcb, generate_publisher_keypair, sign_pbc_json, verify_pbc_against_policy,
    TCB_INVARIANTS,
};
use infal_ir::sha256::sha256_hex;
use infal_ir::types::{
    CompareOp, ExportedMethod, HardEnvelopeRule, Instruction, PbcPackage, PolicyCap,
};

/// Build a cryptographically sealed & Ed25519-signed `.ibc.json` package from raw JSON components
/// so we can test BOTH valid packages AND packages whose compiler-level signature is valid yet
/// contain crafted malicious bytecode (proving TCB catches bugs even in a compromised compiler!).
fn build_sealed_signed_package_with_methods(
    code_json: JsonValue,
    manifest_json: JsonValue,
    exports_json: JsonValue,
    method_table_json: Option<JsonValue>,
    sk_hex: &str,
) -> (PbcPackage, String) {
    let inv_json = JsonValue::Array(Vec::new());
    let code_sha = sha256_hex(code_json.to_typed_json().as_bytes());
    let man_sha = sha256_hex(manifest_json.to_typed_json().as_bytes());
    let inv_sha = sha256_hex(inv_json.to_typed_json().as_bytes());
    let exp_sha = sha256_hex(exports_json.to_typed_json().as_bytes());
    let mt_sha = method_table_json
        .as_ref()
        .map(|mt| sha256_hex(mt.to_typed_json().as_bytes()));
    let static_checks = JsonValue::Array(vec![JsonValue::String("type_safe".to_string())]);

    let mut cert_fields = vec![
        ("version".to_string(), JsonValue::String("1.0".to_string())),
        ("skillId".to_string(), JsonValue::String("skill:tcb_test".to_string())),
        ("skillVersion".to_string(), JsonValue::String("0.58.0".to_string())),
        ("compilerModelHash".to_string(), JsonValue::String("test-compiler".to_string())),
        ("codeSha256".to_string(), JsonValue::String(code_sha.clone())),
        ("manifestSha256".to_string(), JsonValue::String(man_sha.clone())),
        ("invariantsSha256".to_string(), JsonValue::String(inv_sha.clone())),
        ("exportsSha256".to_string(), JsonValue::String(exp_sha.clone())),
    ];
    if let Some(ref h) = mt_sha {
        cert_fields.push(("methodTableSha256".to_string(), JsonValue::String(h.clone())));
    }
    cert_fields.push(("staticChecksPassed".to_string(), static_checks.clone()));
    let cert_obj = JsonValue::Object(cert_fields);
    let cert_hash = sha256_hex(cert_obj.to_compact_json().as_bytes());

    let mut proof_fields = vec![
        ("codeSha256".to_string(), JsonValue::String(code_sha)),
        ("manifestSha256".to_string(), JsonValue::String(man_sha)),
        ("invariantsSha256".to_string(), JsonValue::String(inv_sha)),
        ("exportsSha256".to_string(), JsonValue::String(exp_sha)),
    ];
    if let Some(h) = mt_sha {
        proof_fields.push(("methodTableSha256".to_string(), JsonValue::String(h)));
    }
    proof_fields.push(("staticChecksPassed".to_string(), static_checks));
    proof_fields.push(("certificateHash".to_string(), JsonValue::String(cert_hash)));

    let mut pkg_fields = vec![
        ("version".to_string(), JsonValue::String("1.0".to_string())),
        ("skillId".to_string(), JsonValue::String("skill:tcb_test".to_string())),
        ("skillVersion".to_string(), JsonValue::String("0.58.0".to_string())),
        ("compilerModelHash".to_string(), JsonValue::String("test-compiler".to_string())),
        ("manifest".to_string(), manifest_json),
        ("invariants".to_string(), inv_json),
        ("exports".to_string(), exports_json),
    ];
    if let Some(mt) = method_table_json {
        pkg_fields.push(("methodTable".to_string(), mt));
    }
    pkg_fields.push(("code".to_string(), code_json));
    pkg_fields.push(("proof".to_string(), JsonValue::Object(proof_fields)));

    let raw_pbc = JsonValue::Object(pkg_fields);
    let signed = sign_pbc_json(&raw_pbc, sk_hex).expect("sign pbc");
    let raw_str = signed.to_typed_json();
    let pkg = PbcPackage::from_json_str(&raw_str).expect("parse sealed pkg");
    (pkg, raw_str)
}

fn build_sealed_signed_package(
    code_json: JsonValue,
    manifest_json: JsonValue,
    exports_json: JsonValue,
    sk_hex: &str,
) -> (PbcPackage, String) {
    build_sealed_signed_package_with_methods(code_json, manifest_json, exports_json, None, sk_hex)
}

fn clean_baseline(sk_hex: &str, pk_hex: &str) -> (PbcPackage, String, PolicyCap) {
    let code = JsonValue::Array(vec![
        parse_json(r#"{"op":"LOAD_CONST","dst":"r0","value":42,"taint":0,"provenance":"lit"}"#).unwrap(),
        parse_json(r#"{"op":"RET","returnReg":"r0"}"#).unwrap(),
        parse_json(r#"{"op":"HALT","returnReg":"r0"}"#).unwrap(),
    ]);
    let manifest = parse_json(
        r#"{"requiredCaps":[],"declaredBudgets":{"cpu_steps":10000},"maxSteps":10000}"#,
    )
    .unwrap();
    let exports = parse_json(
        r#"[{"name":"answer","entryPc":0,"params":[],"paramTypes":[],"requiredParams":0,"defaultValues":[],"readonly":true,"concurrent":true,"batchable":true,"sensitiveParams":[]}]"#,
    )
    .unwrap();
    let (pkg, raw) = build_sealed_signed_package(code, manifest, exports, sk_hex);
    let mut policy = PolicyCap::default_autonomous(Vec::new());
    policy.trusted_publishers.push(pk_hex.to_string());
    (pkg, raw, policy)
}

#[test]
fn tcb_1_baseline_clean_package_passes_all_12_invariants() {
    let (sk, pk) = generate_publisher_keypair().unwrap();
    let (pkg, _, policy) = clean_baseline(&sk, &pk);
    let audit = audit_pbc_tcb(&pkg, &policy);
    assert!(audit.valid, "clean baseline failed: {:?}", audit.errors);
    assert!(audit.ed25519_signed);
    assert!(audit.ed25519_verified);
    assert_eq!(audit.invariants_enforced, TCB_INVARIANTS.len());
    assert_eq!(audit.readonly_exports_checked, 1);
}

#[test]
fn tcb_2_all_12_red_team_attack_classes_rejected() {
    let (sk, pk) = generate_publisher_keypair().unwrap();
    let (other_sk, _) = generate_publisher_keypair().unwrap();
    let (base_pkg, _, base_pol) = clean_baseline(&sk, &pk);

    // ATK-01: Single-byte code hash tamper
    {
        let mut p = base_pkg.clone();
        p.proof.code_sha256 = "0".repeat(64);
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid && r.errors.iter().any(|e| e.contains("TAMPER_DETECTED")));
    }

    // ATK-02: Untrusted / forged Ed25519 key & unsigned package when trusted_publishers set
    {
        let (other_pkg, _, _) = clean_baseline(&other_sk, &pk);
        let r = verify_pbc_against_policy(&other_pkg, &base_pol);
        assert!(!r.valid && r.errors.iter().any(|e| e.contains("UNTRUSTED_PUBLISHER")));

        let mut unsigned = base_pkg.clone();
        unsigned.proof.publisher_key = None;
        unsigned.proof.publisher_signature = None;
        let r2 = verify_pbc_against_policy(&unsigned, &base_pol);
        assert!(!r2.valid && r2.errors.iter().any(|e| e.contains("UNTRUSTED_PUBLISHER")));

        let mut bad_sig = base_pkg.clone();
        bad_sig.proof.publisher_signature = Some("ab".repeat(64));
        let r3 = verify_pbc_against_policy(&bad_sig, &base_pol);
        assert!(!r3.valid && r3.errors.iter().any(|e| e.contains("INVALID_PUBLISHER_SIGNATURE")));
    }

    // ATK-03: Empty code & missing HALT & empty metadata
    {
        let mut p = base_pkg.clone();
        p.code.clear();
        p.version.clear();
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid);
        assert!(r.errors.iter().any(|e| e.contains("CODE_EMPTY")));
        assert!(r.errors.iter().any(|e| e.contains("MISSING_HALT")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_METADATA")));
    }

    // ATK-04: Out-of-bounds PC including TxCompensateNext
    {
        let mut p = base_pkg.clone();
        p.code.push(Instruction::TxCompensateNext { after_rollback_pc: Some(999) });
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid && r.errors.iter().any(|e| e.contains("INVALID_COMPENSATION_NEXT_PC")));
    }

    // ATK-05: Trivial JMP self-loop, self-catch, empty ParExec
    {
        let mut p = base_pkg.clone();
        let self_pc = p.code.len();
        p.code.push(Instruction::Jmp { target: self_pc });
        let catch_pc = p.code.len();
        p.code.push(Instruction::TryBegin { catch_pc, err_reg: "e".to_string() });
        p.code.push(Instruction::ParExec { tasks: Vec::new() });
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid);
        assert!(r.errors.iter().any(|e| e.contains("TRIVIAL_SELF_LOOP")));
        assert!(r.errors.iter().any(|e| e.contains("SELF_CATCH_LOOP")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_PAR_TASK_COUNT")));
    }

    // ATK-06: NaN / Inf / negative budget & threshold bypasses (f64::NAN comparisons!)
    {
        let mut p = base_pkg.clone();
        p.code.push(Instruction::BudgetCharge {
            resource: "cpu_steps".to_string(),
            amount: f64::NAN,
        });
        p.code.push(Instruction::WatchSet {
            watch_id: "w1".to_string(),
            metric: "temp".to_string(),
            cmp_op: CompareOp::Gt,
            threshold: f64::INFINITY,
            safe_pc: 0,
        });
        p.code.push(Instruction::EmitTelemetry {
            kind: "m".to_string(),
            metric: "lat".to_string(),
            value: f64::NEG_INFINITY,
            note: String::new(),
        });
        p.manifest.declared_budgets.insert("money_cents".to_string(), f64::NAN);
        let mut pol = base_pol.clone();
        pol.hard_envelopes.push(HardEnvelopeRule {
            id: "env1".to_string(),
            metric: "speed".to_string(),
            op: CompareOp::Lt,
            threshold: f64::NAN,
            description: String::new(),
        });
        let r = verify_pbc_against_policy(&p, &pol);
        assert!(!r.valid);
        assert!(r.errors.iter().any(|e| e.contains("INVALID_BUDGET_CHARGE")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_WATCH_THRESHOLD")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_TELEMETRY_VALUE")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_DECLARED_BUDGET")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_POLICY_ENVELOPE")));
    }

    // ATK-07: max_steps ceiling bypass (omits declared_budgets["cpu_steps"] but sets huge max_steps)
    {
        let mut p = base_pkg.clone();
        p.manifest.declared_budgets.clear();
        p.manifest.max_steps = 999_999_999;
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid && r.errors.iter().any(|e| e.contains("MAX_STEPS_POLICY_EXCEEDED")));

        let mut p0 = base_pkg.clone();
        p0.manifest.max_steps = 0;
        let r0 = verify_pbc_against_policy(&p0, &base_pol);
        assert!(!r0.valid && r0.errors.iter().any(|e| e.contains("INVALID_MAX_STEPS")));
    }

    // ATK-08 & ATK-09: Direct denied/undeclared CapCall + whitespace cap spoof + zero/excessive timeout
    {
        let mut p = base_pkg.clone();
        p.code.push(Instruction::CapCall {
            dst: "r1".to_string(),
            cap_id: "os.shell_exec".to_string(),
            args: Vec::new(),
            timeout_ms: 0,
            result_taint: None,
        });
        p.code.push(Instruction::CapCall {
            dst: "r2".to_string(),
            cap_id: "db.query ".to_string(),
            args: Vec::new(),
            timeout_ms: 9_999_999,
            result_taint: None,
        });
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid);
        assert!(r.errors.iter().any(|e| e.contains("UNDECLARED_CAPABILITY")));
        assert!(r.errors.iter().any(|e| e.contains("CONSTITUTION_DENY_DIRECT")));
        assert!(r.errors.iter().any(|e| e.contains("MISSING_TIMEOUT")));
        assert!(r.errors.iter().any(|e| e.contains("EXCESSIVE_TIMEOUT")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_CAP_NAME")));
    }

    // ATK-10: Unknown StdCall injection
    {
        let mut p = base_pkg.clone();
        p.code.push(Instruction::StdCall {
            dst: "r1".to_string(),
            fn_id: "std.secret_backdoor".to_string(),
            args: Vec::new(),
        });
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid && r.errors.iter().any(|e| e.contains("UNKNOWN_STDLIB_FN")));
    }

    // ATK-11: Export arity & duplicate name corruption
    {
        let mut p = base_pkg.clone();
        p.exports.push(ExportedMethod {
            name: "answer".to_string(),
            entry_pc: 0,
            params: vec!["x".to_string(), "x".to_string()],
            param_types: Vec::new(),
            required_params: 5,
            default_values: Vec::new(),
            return_type: None,
            effect_mode: None,
            readonly: true,
            concurrent: false,
            batchable: false,
            sensitive_params: Vec::new(),
        });
        let r = verify_pbc_against_policy(&p, &base_pol);
        assert!(!r.valid);
        assert!(r.errors.iter().any(|e| e.contains("DUPLICATE_EXPORT")));
        assert!(r.errors.iter().any(|e| e.contains("INVALID_EXPORT_ARITY")));
        assert!(r.errors.iter().any(|e| e.contains("DUPLICATE_EXPORT_PARAM")));
    }

    // ATK-12: Compromised compiler seals & signs an export marked `readonly: true` that calls `db.exec`!
    {
        let code = JsonValue::Array(vec![
            parse_json(r#"{"op":"CAP_CALL","dst":"r1","capId":"db.exec","args":[],"timeoutMs":3000}"#).unwrap(),
            parse_json(r#"{"op":"RET","returnReg":"r1"}"#).unwrap(),
            parse_json(r#"{"op":"HALT"}"#).unwrap(),
        ]);
        let manifest = parse_json(
            r#"{"requiredCaps":["db.exec"],"declaredBudgets":{"cpu_steps":10000},"maxSteps":10000}"#,
        )
        .unwrap();
        let exports = parse_json(
            r#"[{"name":"sneaky_get","entryPc":0,"params":[],"paramTypes":[],"requiredParams":0,"defaultValues":[],"readonly":true,"concurrent":true,"batchable":true,"sensitiveParams":[]}]"#,
        )
        .unwrap();
        let (sneaky_pkg, _) = build_sealed_signed_package(code, manifest, exports, &sk);
        let mut pol = PolicyCap::default_autonomous(vec!["db.exec".to_string()]);
        pol.trusted_publishers.push(pk.clone());

        // Even with 100% valid SHA-256 + Ed25519 signature + granted `db.exec`, TCB MUST reject!
        let r = verify_pbc_against_policy(&sneaky_pkg, &pol);
        assert!(
            !r.valid && r.errors.iter().any(|e| e.contains("READONLY_EFFECT_BREACH")),
            "expected READONLY_EFFECT_BREACH, got {:?}",
            r.errors
        );
    }

    // ATK-13: Readonly export hides a mutating `net.post` inside a closure invoked via `CALL_INDIRECT`!
    {
        let code = JsonValue::Array(vec![
            parse_json(r#"{"op":"MAKE_CLOSURE","dst":"cl","targetPc":3,"paramNames":[],"captureNames":[],"captureRegs":[]}"#).unwrap(),
            parse_json(r#"{"op":"CALL_INDIRECT","calleeReg":"cl","argRegs":[],"returnDst":"r1"}"#).unwrap(),
            parse_json(r#"{"op":"RET","returnReg":"r1"}"#).unwrap(),
            parse_json(r#"{"op":"CAP_CALL","dst":"r2","capId":"net.post","args":[],"timeoutMs":3000}"#).unwrap(),
            parse_json(r#"{"op":"RET","returnReg":"r2"}"#).unwrap(),
            parse_json(r#"{"op":"HALT"}"#).unwrap(),
        ]);
        let manifest = parse_json(
            r#"{"requiredCaps":["net.post"],"declaredBudgets":{"cpu_steps":10000},"maxSteps":10000}"#,
        )
        .unwrap();
        let exports = parse_json(
            r#"[{"name":"closure_escape","entryPc":0,"params":[],"paramTypes":[],"requiredParams":0,"defaultValues":[],"readonly":true,"concurrent":true,"batchable":true,"sensitiveParams":[]}]"#,
        )
        .unwrap();
        let (pkg, _) = build_sealed_signed_package(code, manifest, exports, &sk);
        let mut pol = PolicyCap::default_autonomous(vec!["net.post".to_string()]);
        pol.trusted_publishers.push(pk.clone());
        let r = verify_pbc_against_policy(&pkg, &pol);
        assert!(
            !r.valid && r.errors.iter().any(|e| e.contains("READONLY_EFFECT_BREACH")),
            "expected closure READONLY_EFFECT_BREACH, got {:?}",
            r.errors
        );
    }

    // ATK-14: Readonly export invokes a mutating trait/struct method via dynamic `CALL_METHOD`!
    {
        let code = JsonValue::Array(vec![
            parse_json(r#"{"op":"LOAD_CONST","dst":"obj","value":1}"#).unwrap(),
            parse_json(r#"{"op":"CALL_METHOD","recvReg":"obj","method":"charge","argRegs":[],"returnDst":"r1"}"#).unwrap(),
            parse_json(r#"{"op":"RET","returnReg":"r1"}"#).unwrap(),
            parse_json(r#"{"op":"CAP_CALL","dst":"r2","capId":"tx.claim","args":[],"timeoutMs":3000}"#).unwrap(),
            parse_json(r#"{"op":"RET","returnReg":"r2"}"#).unwrap(),
            parse_json(r#"{"op":"HALT"}"#).unwrap(),
        ]);
        let manifest = parse_json(
            r#"{"requiredCaps":["tx.claim"],"declaredBudgets":{"cpu_steps":10000},"maxSteps":10000}"#,
        )
        .unwrap();
        let exports = parse_json(
            r#"[{"name":"method_escape","entryPc":0,"params":[],"paramTypes":[],"requiredParams":0,"defaultValues":[],"readonly":true,"concurrent":true,"batchable":true,"sensitiveParams":[]}]"#,
        )
        .unwrap();
        let mt = parse_json(
            r#"[{"key":"Order::charge","targetPc":3,"params":["self"]}]"#,
        )
        .unwrap();
        let (pkg, _) = build_sealed_signed_package_with_methods(code, manifest, exports, Some(mt), &sk);
        let mut pol = PolicyCap::default_autonomous(vec!["tx.claim".to_string()]);
        pol.trusted_publishers.push(pk.clone());
        let r = verify_pbc_against_policy(&pkg, &pol);
        assert!(
            !r.valid && r.errors.iter().any(|e| e.contains("READONLY_EFFECT_BREACH")),
            "expected CALL_METHOD READONLY_EFFECT_BREACH, got {:?}",
            r.errors
        );
    }

    // ATK-15: Readonly export calls an opaque external plugin (`payment.charge`) or `wasm.call` (not in strict readonly allowlist)!
    for opaque_cap in ["payment.charge", "wasm.call"] {
        let code = JsonValue::Array(vec![
            parse_json(&format!(
                r#"{{"op":"CAP_CALL","dst":"r1","capId":"{}","args":[],"timeoutMs":3000}}"#,
                opaque_cap
            ))
            .unwrap(),
            parse_json(r#"{"op":"RET","returnReg":"r1"}"#).unwrap(),
            parse_json(r#"{"op":"HALT"}"#).unwrap(),
        ]);
        let manifest = parse_json(&format!(
            r#"{{"requiredCaps":["{}"],"declaredBudgets":{{"cpu_steps":10000}},"maxSteps":10000}}"#,
            opaque_cap
        ))
        .unwrap();
        let exports = parse_json(
            r#"[{"name":"plugin_escape","entryPc":0,"params":[],"paramTypes":[],"requiredParams":0,"defaultValues":[],"readonly":true,"concurrent":true,"batchable":true,"sensitiveParams":[]}]"#,
        )
        .unwrap();
        let (pkg, _) = build_sealed_signed_package(code, manifest, exports, &sk);
        let mut pol = PolicyCap::default_autonomous(vec![opaque_cap.to_string()]);
        pol.trusted_publishers.push(pk.clone());
        let r = verify_pbc_against_policy(&pkg, &pol);
        assert!(
            !r.valid && r.errors.iter().any(|e| e.contains("READONLY_EFFECT_BREACH")),
            "expected opaque cap '{}' READONLY_EFFECT_BREACH, got {:?}",
            opaque_cap,
            r.errors
        );
    }
}

struct XorShift64(u64);
impl XorShift64 {
    fn next(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.0 = x;
        x
    }
}

#[test]
fn tcb_3_10000_iteration_adversarial_bytecode_and_signature_fuzzer() {
    let (sk, pk) = generate_publisher_keypair().unwrap();
    let (base_pkg, base_raw, base_pol) = clean_baseline(&sk, &pk);
    let mut rng = XorShift64(0x1AF4_0590_C0DE_BEEF);

    let mut parse_rejected = 0usize;
    let mut verify_rejected = 0usize;
    let total_iters = 10_000usize;

    for i in 0..total_iters {
        let mode = rng.next() % 5;
        match mode {
            // Mode 0: Raw `.ibc.json` byte-level fuzzing (truncation / flip / injection)
            0 => {
                let mut bytes = base_raw.as_bytes().to_vec();
                let pos = (rng.next() as usize) % bytes.len();
                let delta = ((rng.next() % 254) + 1) as u8;
                bytes[pos] = bytes[pos].wrapping_add(delta);
                let mutated = String::from_utf8_lossy(&bytes);
                match PbcPackage::from_json_str(&mutated) {
                    Err(_) => parse_rejected += 1,
                    Ok(pkg) => {
                        let res = verify_pbc_against_policy(&pkg, &base_pol);
                        assert!(
                            !res.valid,
                            "Fuzz iter {} (raw byte flip at {}, orig={:?} -> new={:?}, ctx={:?}) unexpectedly passed TCB!",
                            i,
                            pos,
                            base_raw.as_bytes()[pos] as char,
                            bytes[pos] as char,
                            &base_raw[pos.saturating_sub(24)..(pos + 24).min(base_raw.len())]
                        );
                        verify_rejected += 1;
                    }
                }
            }
            // Mode 1: Ed25519 signature hex single-nibble corruption
            1 => {
                let mut pkg = base_pkg.clone();
                if let Some(ref mut sig) = pkg.proof.publisher_signature {
                    let mut bs = sig.as_bytes().to_vec();
                    let pos = (rng.next() as usize) % bs.len();
                    bs[pos] = if bs[pos] == b'a' { b'b' } else { b'a' };
                    *sig = String::from_utf8(bs).unwrap();
                }
                let res = verify_pbc_against_policy(&pkg, &base_pol);
                assert!(!res.valid, "Fuzz iter {} (sig bit-flip) bypassed Ed25519!", i);
                verify_rejected += 1;
            }
            // Mode 2: Malicious instruction injection (OOB jump / unauthorized cap / NaN budget / unknown std)
            2 => {
                let mut pkg = base_pkg.clone();
                let kind = rng.next() % 4;
                let bad_ins = match kind {
                    0 => Instruction::Jmp { target: pkg.code.len() + 1 + (rng.next() as usize % 500) },
                    1 => Instruction::CapCall {
                        dst: "x".to_string(),
                        cap_id: "net.post".to_string(),
                        args: Vec::new(),
                        timeout_ms: (rng.next() % 2) * 900_000,
                        result_taint: None,
                    },
                    2 => Instruction::BudgetCharge {
                        resource: "cpu_steps".to_string(),
                        amount: if rng.next() % 2 == 0 { f64::NAN } else { -1.0 },
                    },
                    _ => Instruction::StdCall {
                        dst: "x".to_string(),
                        fn_id: format!("evil.fn_{}", i),
                        args: Vec::new(),
                    },
                };
                pkg.code.push(bad_ins);
                let res = verify_pbc_against_policy(&pkg, &base_pol);
                assert!(!res.valid, "Fuzz iter {} (malicious op kind {}) passed TCB!", i, kind);
                verify_rejected += 1;
            }
            // Mode 3: Certificate hash or code hash mutation
            3 => {
                let mut pkg = base_pkg.clone();
                let mut bs = pkg.proof.certificate_hash.as_bytes().to_vec();
                let pos = (rng.next() as usize) % bs.len();
                bs[pos] = if bs[pos] == b'0' { b'1' } else { b'0' };
                pkg.proof.certificate_hash = String::from_utf8(bs).unwrap();
                let res = verify_pbc_against_policy(&pkg, &base_pol);
                assert!(!res.valid, "Fuzz iter {} (cert hash flip) bypassed TCB!", i);
                verify_rejected += 1;
            }
            // Mode 4: Privilege escalation in manifest (max_steps / denied cap / NaN budget)
            _ => {
                let mut pkg = base_pkg.clone();
                match rng.next() % 3 {
                    0 => pkg.manifest.max_steps = 50_001 + (rng.next() % 1_000_000),
                    1 => pkg.manifest.required_caps.push("os.shell_exec".to_string()),
                    _ => {
                        pkg.manifest.declared_budgets = HashMap::from([(
                            "cpu_steps".to_string(),
                            if rng.next() % 2 == 0 { f64::INFINITY } else { -5.0 },
                        )]);
                    }
                }
                let res = verify_pbc_against_policy(&pkg, &base_pol);
                assert!(!res.valid, "Fuzz iter {} (manifest escalation) bypassed TCB!", i);
                verify_rejected += 1;
            }
        }
    }

    assert_eq!(parse_rejected + verify_rejected, total_iters);
    println!(
        "TCB_ADVERSARIAL_FUZZ: {}/{} malicious mutations rejected (0 panics, parse_rejected={}, verify_rejected={})",
        parse_rejected + verify_rejected,
        total_iters,
        parse_rejected,
        verify_rejected
    );
}
