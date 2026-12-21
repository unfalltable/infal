pub mod json;
pub mod proof;
pub mod sha256;
pub mod spec_catalog;
pub mod stdlib_registry;
pub mod types;

#[cfg(test)]
mod tests {
    use crate::sha256::sha256_hex;
    use crate::types::{parse_taint_name, TAINT_CLEAN, TAINT_MONEY, TAINT_PII, TAINT_SECRET, TAINT_UNTRUSTED};

    #[test]
    fn ir_sha256_nist_vectors() {
        assert_eq!(
            sha256_hex(b""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );
        assert_eq!(
            sha256_hex(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }

    #[test]
    fn ir_taint_name_parser() {
        assert_eq!(parse_taint_name("CLEAN"), TAINT_CLEAN);
        assert_eq!(parse_taint_name("UNTRUSTED"), TAINT_UNTRUSTED);
        assert_eq!(parse_taint_name("PII"), TAINT_PII);
        assert_eq!(parse_taint_name("SECRET"), TAINT_SECRET);
        assert_eq!(parse_taint_name("MONEY"), TAINT_MONEY);
        assert_eq!(parse_taint_name("PII|SECRET"), TAINT_PII | TAINT_SECRET);
    }

    #[test]
    fn ir_ed25519_publisher_signing_tamper_and_trust_store() {
        use crate::json::JsonValue;
        use crate::proof::{
            generate_publisher_keypair, sign_pbc_json, verify_pbc_against_policy,
        };
        use crate::types::{PbcPackage, PolicyCap};

        let (sk_a, pk_a) = generate_publisher_keypair().expect("keygen A");
        let (_sk_b, pk_b) = generate_publisher_keypair().expect("keygen B");
        assert_eq!(sk_a.len(), 64);
        assert_eq!(pk_a.len(), 64);

        let code = JsonValue::Array(vec![JsonValue::Object(vec![(
            "op".to_string(),
            JsonValue::String("HALT".to_string()),
        )])]);
        let manifest = JsonValue::Object(vec![
            ("requiredCaps".to_string(), JsonValue::Array(Vec::new())),
            ("declaredBudgets".to_string(), JsonValue::Object(Vec::new())),
            ("maxSteps".to_string(), JsonValue::Number(1000.0)),
        ]);
        let inv = JsonValue::Array(Vec::new());
        let exports = JsonValue::Array(Vec::new());
        let code_sha = sha256_hex(code.to_typed_json().as_bytes());
        let man_sha = sha256_hex(manifest.to_typed_json().as_bytes());
        let inv_sha = sha256_hex(inv.to_typed_json().as_bytes());
        let exp_sha = sha256_hex(exports.to_typed_json().as_bytes());
        let checks = JsonValue::Array(vec![JsonValue::String("TERMINATION_HALT_PRESENT".to_string())]);
        let cert_obj = JsonValue::Object(vec![
            ("version".to_string(), JsonValue::String("0.1.0".to_string())),
            ("skillId".to_string(), JsonValue::String("infal.sig_test".to_string())),
            ("skillVersion".to_string(), JsonValue::String("1.0.0".to_string())),
            ("compilerModelHash".to_string(), JsonValue::String("infalc-v0.3".to_string())),
            ("codeSha256".to_string(), JsonValue::String(code_sha.clone())),
            ("manifestSha256".to_string(), JsonValue::String(man_sha.clone())),
            ("invariantsSha256".to_string(), JsonValue::String(inv_sha.clone())),
            ("exportsSha256".to_string(), JsonValue::String(exp_sha.clone())),
            ("staticChecksPassed".to_string(), checks.clone()),
        ]);
        let cert_hash = sha256_hex(cert_obj.to_compact_json().as_bytes());
        let raw_pbc = JsonValue::Object(vec![
            ("version".to_string(), JsonValue::String("0.1.0".to_string())),
            ("skillId".to_string(), JsonValue::String("infal.sig_test".to_string())),
            ("skillVersion".to_string(), JsonValue::String("1.0.0".to_string())),
            ("compilerModelHash".to_string(), JsonValue::String("infalc-v0.3".to_string())),
            ("manifest".to_string(), manifest),
            ("invariants".to_string(), inv),
            ("code".to_string(), code),
            ("sourceMap".to_string(), JsonValue::Array(Vec::new())),
            ("exports".to_string(), exports),
            (
                "proof".to_string(),
                JsonValue::Object(vec![
                    ("codeSha256".to_string(), JsonValue::String(code_sha)),
                    ("manifestSha256".to_string(), JsonValue::String(man_sha)),
                    ("invariantsSha256".to_string(), JsonValue::String(inv_sha)),
                    ("exportsSha256".to_string(), JsonValue::String(exp_sha)),
                    ("staticChecksPassed".to_string(), checks),
                    ("certificateHash".to_string(), JsonValue::String(cert_hash)),
                ]),
            ),
        ]);

        // 1. Unsigned fails when policy demands trusted publisher
        let mut strict_policy = PolicyCap::default_autonomous(Vec::new());
        strict_policy.trusted_publishers.push(pk_a.clone());
        let unsigned_pkg = PbcPackage::from_json(&raw_pbc).unwrap();
        let res_u = verify_pbc_against_policy(&unsigned_pkg, &strict_policy);
        assert!(!res_u.valid && res_u.errors.iter().any(|e| e.contains("UNTRUSTED_PUBLISHER")));

        // 2. Signed by trusted key A passes!
        let signed_json = sign_pbc_json(&raw_pbc, &sk_a).unwrap();
        let signed_pkg = PbcPackage::from_json(&signed_json).unwrap();
        let res_ok = verify_pbc_against_policy(&signed_pkg, &strict_policy);
        assert!(res_ok.valid, "Expected valid signed pkg, got: {:?}", res_ok.errors);

        // 3. Untrusted publisher key B rejects A's signature!
        let mut other_policy = PolicyCap::default_autonomous(Vec::new());
        other_policy.trusted_publishers.push(pk_b);
        let res_other = verify_pbc_against_policy(&signed_pkg, &other_policy);
        assert!(!res_other.valid && res_other.errors.iter().any(|e| e.contains("UNTRUSTED_PUBLISHER")));

        // 4. 1-byte signature tamper is rejected even with open policy!
        let mut tampered = signed_pkg.clone();
        let mut sig_bytes = tampered.proof.publisher_signature.clone().unwrap();
        let flip = if sig_bytes.starts_with('0') { '1' } else { '0' };
        sig_bytes.replace_range(0..1, &flip.to_string());
        tampered.proof.publisher_signature = Some(sig_bytes);
        let open_policy = PolicyCap::default_autonomous(Vec::new());
        let res_tamper = verify_pbc_against_policy(&tampered, &open_policy);
        assert!(
            !res_tamper.valid && res_tamper.errors.iter().any(|e| e.contains("INVALID_PUBLISHER_SIGNATURE")),
            "Expected INVALID_PUBLISHER_SIGNATURE, got: {:?}",
            res_tamper.errors
        );
    }

    #[test]
    fn ir_spec_catalog_zero_drift_and_describe_queries() {
        use std::collections::HashSet;
        use crate::spec_catalog::{
            describe_symbol_json, describe_symbol_markdown, full_spec_json, primer_list_markdown,
            primer_topic_md, ALL_SYMBOL_SPECS, CONCURRENCY_LIFECYCLE_SPEC_MD, INFAL_V2_EBNF,
        };
        use crate::stdlib_registry::{is_valid_stdlib_fn, PURE_STDLIB_FNS};

        // 1. Every entry in PURE_STDLIB_FNS is accepted by is_valid_stdlib_fn AND documented in ALL_SYMBOL_SPECS (zero drift!)
        let mut seen = HashSet::new();
        for &sym in PURE_STDLIB_FNS {
            assert!(is_valid_stdlib_fn(sym), "PURE_STDLIB_FNS '{}' not in is_valid_stdlib_fn", sym);
            assert!(seen.insert(sym), "duplicate '{}' in PURE_STDLIB_FNS", sym);
            assert!(
                ALL_SYMBOL_SPECS.iter().any(|s| s.symbol == sym && s.kind == "stdlib_pure"),
                "stdlib '{}' missing from spec_catalog::ALL_SYMBOL_SPECS",
                sym
            );
        }
        // Every `stdlib_pure` entry in ALL_SYMBOL_SPECS must also be valid in is_valid_stdlib_fn
        let mut seen_all = HashSet::new();
        for sp in ALL_SYMBOL_SPECS {
            assert!(seen_all.insert(sp.symbol), "duplicate '{}' in ALL_SYMBOL_SPECS", sp.symbol);
            if sp.kind == "stdlib_pure" {
                assert!(
                    is_valid_stdlib_fn(sp.symbol),
                    "spec_catalog stdlib_pure '{}' not in is_valid_stdlib_fn",
                    sp.symbol
                );
            }
        }

        // 2. Symbol, namespace, method-suffix & didYouMean fuzzy lookup
        let j_sym = describe_symbol_json("std.net.post");
        assert_eq!(j_sym.get("ok").and_then(|v| v.as_bool()), Some(true));
        assert_eq!(j_sym.get("matchKind").and_then(|v| v.as_str()), Some("symbol"));
        assert_eq!(
            j_sym.get("spec").unwrap().get("requiredPolicy").and_then(|v| v.as_str()),
            Some("allow_domain")
        );

        let j_ns = describe_symbol_json("std.rt");
        assert_eq!(j_ns.get("ok").and_then(|v| v.as_bool()), Some(true));
        assert_eq!(j_ns.get("matchKind").and_then(|v| v.as_str()), Some("namespace"));
        assert_eq!(j_ns.get("count").and_then(|v| v.as_i64()), Some(9));

        let j_bad = describe_symbol_json("map.gett");
        assert_eq!(j_bad.get("ok").and_then(|v| v.as_bool()), Some(false));
        let sugs = j_bad.get("didYouMean").unwrap().as_array().unwrap();
        assert!(sugs.iter().any(|v| v.as_str() == Some("map.get")));

        let (md_ok, md_txt) = describe_symbol_markdown("map.get");
        assert!(md_ok && md_txt.contains("Option<V>"));

        // 3. Full machine-readable spec + EBNF + Concurrency/Lifecycle spec + low-token primer slices
        let spec = full_spec_json("0.18.0");
        assert_eq!(spec.get("schemaVersion").and_then(|v| v.as_str()), Some("infal.spec.v1"));
        assert!(INFAL_V2_EBNF.contains("fn_decl") && INFAL_V2_EBNF.contains("charter_decl"));
        assert!(CONCURRENCY_LIFECYCLE_SPEC_MD.contains("TaskScope::drop"));
        let core_md = primer_topic_md("core").unwrap();
        assert!(
            core_md.len() < 14_000 && core_md.contains("```infal"),
            "core primer should stay well-structured (<14KB with golden example), got {}",
            core_md.len()
        );
        assert!(primer_list_markdown().contains("std.net"));

        // 4. v0.20 INF-08 & INF-10 alignment: dynamic version headers, accurate zip/entries/merge/sum types, canonical fatal child trap list
        assert!(
            INFAL_V2_EBNF.contains(env!("CARGO_PKG_VERSION")),
            "EBNF header must inject CARGO_PKG_VERSION"
        );
        assert!(
            CONCURRENCY_LIFECYCLE_SPEC_MD.contains(env!("CARGO_PKG_VERSION")),
            "Concurrency spec header must inject CARGO_PKG_VERSION"
        );
        let j_zip = describe_symbol_json("list.zip");
        assert_eq!(
            j_zip.get("spec").unwrap().get("returns").and_then(|v| v.as_str()),
            Some("List<(A, B)>")
        );
        let j_ent = describe_symbol_json("map.entries");
        assert_eq!(
            j_ent.get("spec").unwrap().get("returns").and_then(|v| v.as_str()),
            Some("List<(K, V)>")
        );
        assert!(crate::spec_catalog::is_fatal_child_trap_code("EFFECT_VIOLATION"));
        for code in crate::spec_catalog::FATAL_CHILD_TRAP_CODES {
            assert!(
                CONCURRENCY_LIFECYCLE_SPEC_MD.contains(code),
                "Concurrency spec must list canonical fatal child trap '{}'",
                code
            );
        }
        let diag_cat = crate::spec_catalog::diagnostic_catalog_json();
        let budget_rule = diag_cat
            .as_array()
            .unwrap()
            .iter()
            .find(|e| e.get("code").and_then(|v| v.as_str()) == Some("BUDGET_EXCEEDED"))
            .unwrap()
            .get("repairRule")
            .and_then(|v| v.as_str())
            .unwrap();
        assert!(budget_rule.contains("max_api_calls") && budget_rule.contains("max_local_ops"));

        // 5. v0.26/v0.27 P2-9 & P1-6: Single-Source-of-Truth controlled Natural-Language spec catalog
        let nl_cat = crate::spec_catalog::nl_syntax_catalog_json();
        assert_eq!(
            nl_cat.get("failClosedUnmarkedProse").and_then(|v| v.as_bool()),
            Some(true)
        );
        assert_eq!(
            nl_cat.get("singleSourceOfTruth").and_then(|v| v.as_bool()),
            Some(true)
        );
        assert!(
            crate::spec_catalog::ALL_NL_ACTION_SPECS.len() >= 40,
            "ALL_NL_ACTION_SPECS must cover every executable action group"
        );
        let mut seen_kw = std::collections::HashSet::new();
        for sp in crate::spec_catalog::ALL_NL_ACTION_SPECS {
            assert!(!sp.example.trim().is_empty(), "empty example for {}", sp.primary);
            for &kw in sp.keywords {
                assert!(
                    seen_kw.insert(kw),
                    "duplicate NL action keyword '{}' in ALL_NL_ACTION_SPECS",
                    kw
                );
                assert_eq!(
                    crate::spec_catalog::lookup_nl_action_kind(kw),
                    Some(sp.kind)
                );
            }
        }
        let spec_v27 = full_spec_json("0.27.0");
        assert!(spec_v27.get("naturalLanguage").is_some());
        let nl_md = primer_topic_md("nl").unwrap();
        assert!(nl_md.contains("#延迟") && nl_md.contains("能力预算") && nl_md.contains("创建通道"));
        for code in [
            "UNMARKED_NATURAL_LANGUAGE",
            "UNCLOSED_BLOCK_COMMENT",
            "UNKNOWN_FN_QUALIFIER",
            "CAP_BUDGET_UNDERFLOW",
        ] {
            assert!(
                diag_cat
                    .as_array()
                    .unwrap()
                    .iter()
                    .any(|e| e.get("code").and_then(|v| v.as_str()) == Some(code)),
                "diagnostic catalog missing '{}'",
                code
            );
        }
    }

    #[test]
    fn ir_v039_describe_chinese_aliases_zero_drift() {
        use crate::spec_catalog::{
            describe_symbol_json, describe_symbol_markdown, ALL_SYMBOL_SPECS, SYMBOL_ALIAS_TABLE,
        };

        // 1. Every alias target in SYMBOL_ALIAS_TABLE must exist in ALL_SYMBOL_SPECS (zero drift!)
        for &(alias, canonical) in SYMBOL_ALIAS_TABLE {
            assert!(
                ALL_SYMBOL_SPECS.iter().any(|s| s.symbol == canonical),
                "alias '{}' maps to unknown canonical symbol '{}'",
                alias,
                canonical
            );
        }

        // 2. Chinese stdlib & capability aliases resolve cleanly via describe_symbol_json & markdown
        for (alias, expected_sym) in [
            ("去空格", "str.trim"),
            ("幂等认领", "tx.claim"),
            ("幂等完成", "tx.complete"),
            ("整除", "math.idiv"),
            ("脱敏", "mask_pii"),
            ("净化", "clean"),
            ("校验字符集", "validate.chars"),
            ("创建通道", "chan.new"),
            ("当前毫秒", "time.now_ms"),
        ] {
            let j = describe_symbol_json(alias);
            assert_eq!(j.get("ok").and_then(|v| v.as_bool()), Some(true), "alias={}", alias);
            assert_eq!(
                j.get("matchKind").and_then(|v| v.as_str()),
                Some("symbol"),
                "alias={}",
                alias
            );
            assert_eq!(
                j.get("resolvedFromAlias").and_then(|v| v.as_str()),
                Some(alias)
            );
            assert_eq!(
                j.get("spec")
                    .and_then(|s| s.get("symbol"))
                    .and_then(|v| v.as_str()),
                Some(expected_sym),
                "alias={}",
                alias
            );
            let (ok_md, md) = describe_symbol_markdown(alias);
            assert!(ok_md && md.contains(expected_sym) && md.contains(alias));
        }

        // 3. Partial Chinese query suggests matching Chinese aliases in didYouMean
        let miss = describe_symbol_json("幂等认");
        assert_eq!(miss.get("ok").and_then(|v| v.as_bool()), Some(false));
        let sugs = miss.get("didYouMean").and_then(|v| v.as_array()).unwrap();
        assert!(
            sugs.iter()
                .any(|x| x.as_str().unwrap_or("").contains("幂等认领")),
            "expected 幂等认领 suggestion, got {:?}",
            sugs
        );
    }
}
