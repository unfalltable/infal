# Infal Host Embedding SDKs (`infal_embed` C ABI · Python · Node.js)

Embed verified Infal `.ibc.json` modules directly inside existing **Python, Node.js, C, C++, Go, or Robotics** processes — **zero code rewrite**, full **12-invariant Minimal TCB + Ed25519 signature verification**, **Cranelift JIT** on load, **zero-restart Production Vault hot reload**, and constitutional **PII/SECRET exit firewall**.

## Python (`sdks/python/infal_embed.py` — Zero Dependencies, `ctypes`)

```python
from infal_embed import InfalModule

# 1. Mount an Ed25519-signed Production Vault (verifies all 12 TCB invariants + precompiles JIT)
with InfalModule.from_vault("./.infal-vault", lib_path="./infal_embed.dll") as capsule:
    print("Active revision:", capsule.revision_id, "JIT fns:", capsule.jit_compiled_fns)
    print("Fee:", capsule.call("算运费", 件数=6))

    # 2. After human approves & promotes rev_0002 in `infal studio`, hot-reload in-process:
    capsule.reload_vault()
    print("Reloaded to:", capsule.revision_id)

# 3. Stateless 12-invariant TCB audit on any `.ibc.json` artifact
report = InfalModule.audit_tcb("./.infal-vault/revisions/rev_0001.ibc.json", lib_path="./infal_embed.dll")
assert report["valid"] and report["invariantsEnforced"] == 12
```

## C / C++ (`sdks/c/infal_embed.h`)

Link `infal_embed.dll` / `libinfal_embed.so` / `libinfal_embed.dylib` (from [GitHub Releases](https://github.com/unfalltable/infal/releases)):

- `infal_embed_load_vault(vault_dir, trusted_pubkey_hex)` — mounts active signed vault revision (TCB + Ed25519 + JIT)
- `infal_embed_reload_vault(handle)` — atomic zero-restart hot swap to newly promoted/rolled-back revision
- `infal_embed_load_pbc(pbc_path, policy_path, trusted_pubkey_hex)` — loads standalone signed `.ibc.json`
- `infal_embed_audit_tcb(pbc_path, policy_path, trusted_pubkey_hex)` — returns 12-invariant JSON audit report
- `infal_embed_call(handle, export_name, args_json, sandbox_dir)` — executes export inside PolicyCap + PII firewall
- `infal_embed_free_handle(handle)` / `infal_embed_free_string(ptr)` — cleanup

## Node.js (`sdks/node/infal_embed.mjs`)

Supports zero-dependency `infal mcp` JSON-RPC bridge (`checkSource`, `runSource`, `goalShowcase`, `shadowDiff`, `vaultStatus`, `auditTcb`) as well as locating the native `infal_embed` shared library for `koffi` / N-API hosts.

---

## Standalone Agent & Runtime Harness (`infal-harness v0.2.0`)

`sdks/` in this repository is strictly for **host embedding (`infal_embed`)**. The verifiable runtime, bounded agent memory, skill distillation, multi-step atomic composition, strict `RuntimeSignal` / `DecisionGate` guard, and constitutional governance harness is maintained in its own dedicated MIT repository:

- **Repository**: [https://github.com/unfalltable/infal-harness](https://github.com/unfalltable/infal-harness) (see [`CONTRACT.md`](https://github.com/unfalltable/infal-harness/blob/main/CONTRACT.md) for strict adapter contracts & explicit non-goals)
- **Install (Zero Third-Party Dependencies — Pure Python 3 Stdlib + SQLite WAL)**:

```bash
pip install git+https://github.com/unfalltable/infal-harness.git
```

Core capabilities verified in `infal-harness v0.2.0` (`23/23` tests `H01–H23` + `7/7` `minimal_agent.py`):
- **4-Tier Bounded SQLite Memory (`MemoryStore`)**: Tier 0 live world state, Tier 1 bounded sliding working window, Tier 2 upsert semantic facts/origins, Tier 3 cold episodic archive (keeps Cloud/Local LLM planner prompts strictly `O(1)`).
- **Scalable Ed25519 Signed Skill Vault (`SkillVaultManager`)**: Sub-2ms cached inverted-index BM25 + CJK-bigram Top-K recall over `1,000+` skills, optional `embed_fn` Hybrid RRF semantic recall, high-frequency Fast-Path, Fail-Closed SHA-256 + Ed25519 + 12/12 MIT TCB verification, Cold-skill GC, and atomic fail-closed skill consolidation.
- **Task ≠ Skill Distillation & Anti-Hardcoding (`SkillDistiller`, `audit_no_hardcoded_literals`)**: Statically rejects hardcoded literals in reusable skills; distinguishes `atomic_reusable` skills from `ephemeral_once` one-off runs.
- **Multi-Step Atomic Composition (`PlanComposer` / `COMPOSE`)**: Decomposes composite tasks into ordered atomic steps with **per-step live world-state re-sensing** (`arg_resolver`), fail-fast stopping, and zero composite-skill Vault bloat.
- **Thin Strictly-Typed Runtime Guards & Decision Gate (`ExecutionGuardPipeline`, `RuntimeSignal`, `DecisionGate`)**: Process preemption (`ExecutionCancelToken`), multiset incident tracking, Phase-0 transient continuity, governance-bounded retry, and fail-closed `ADAPTER_CONTRACT_VIOLATION` rejection on malformed adapter payloads.
- **Self-Hosted `.infal` Governance Kernel & Audit Chain (`GovernanceKernelBridge`, `ConstitutionGovernor`)**: Separation of Powers (`human_confirmed=True` required) adjudicated by an Ed25519 + TCB-verified `.infal` kernel with a SHA-256 hash-chained SQLite audit log.
