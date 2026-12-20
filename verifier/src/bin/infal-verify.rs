// Standalone Minimal TCB CLI (`infal-verify`)
// Audit any `.ibc.json` capsule against its PolicyCap and optional pinned Ed25519 public key
// using ONLY the open-source MIT `infal-ir` verifier crate (zero compiler, VM, or network crates).

use std::env;
use std::fs;
use std::path::Path;
use std::process;

use infal_ir::proof::{audit_pbc_tcb, resolve_pubkey_hex};
use infal_ir::types::{PbcPackage, PolicyCap};

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.is_empty() || args.iter().any(|a| a == "-h" || a == "--help") {
        eprintln!("Usage: infal-verify <artifact.ibc.json> [--policy <policy.json> | --allow-declared-caps] [--pubkey <hex|file>] [--json]");
        process::exit(0);
    }

    let pbc_path = &args[0];
    let policy_path = args.windows(2).find(|w| w[0] == "--policy").map(|w| w[1].clone());
    let pubkey_arg = args.windows(2).find(|w| w[0] == "--pubkey").map(|w| w[1].clone());
    let allow_declared_caps = args.iter().any(|a| a == "--allow-declared-caps");
    let as_json = args.iter().any(|a| a == "--json");

    let raw_pbc = match fs::read_to_string(pbc_path) {
        Ok(s) => s,
        Err(e) => {
            eprintln!("ERROR reading '{}': {}", pbc_path, e);
            process::exit(2);
        }
    };
    let pkg = match PbcPackage::from_json_str(&raw_pbc) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("TCB_PARSE_REJECTED: {}", e);
            process::exit(1);
        }
    };
    let mut policy = if let Some(ref pp) = policy_path {
        match fs::read_to_string(pp).and_then(|s| {
            PolicyCap::from_json_str(&s)
                .map_err(|e| std::io::Error::new(std::io::ErrorKind::InvalidData, e))
        }) {
            Ok(pol) => pol,
            Err(e) => {
                eprintln!("ERROR loading policy '{}': {}", pp, e);
                process::exit(2);
            }
        }
    } else if allow_declared_caps {
        PolicyCap::default_autonomous(pkg.manifest.required_caps.clone())
    } else {
        // Fail-closed by default: deny all external capabilities unless explicitly granted via --policy
        // (or opted into via --allow-declared-caps for structural inspection).
        PolicyCap::default_autonomous(Vec::new())
    };
    if let Some(ref pk_raw) = pubkey_arg {
        let base = Path::new(pbc_path).parent().unwrap_or_else(|| Path::new("."));
        match resolve_pubkey_hex(pk_raw, base) {
            Ok(hex) => {
                if !policy.trusted_publishers.iter().any(|p| p.eq_ignore_ascii_case(&hex)) {
                    policy.trusted_publishers.push(hex);
                }
            }
            Err(e) => {
                eprintln!("ERROR resolving pubkey: {}", e);
                process::exit(2);
            }
        }
    }

    let report = audit_pbc_tcb(&pkg, &policy);
    if as_json {
        println!("{}", report.to_json().to_pretty_json(0));
    } else {
        println!("{}", report.to_markdown());
    }
    process::exit(if report.valid { 0 } else { 1 });
}
