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

## Upper-Layer Long-Running Agent & Robot Harness (`infal-harness`)

The upper-layer cognitive, memory, skill distillation, multi-step atomic composition, closed-loop guard, and constitutional governance SDK is now maintained in its own dedicated standalone repository:

- **Repository**: [https://github.com/unfalltable/infal-harness](https://github.com/unfalltable/infal-harness)
- **Install (Zero Third-Party Dependencies — Pure Python 3 Stdlib + SQLite WAL)**:

```bash
pip install git+https://github.com/unfalltable/infal-harness.git
```

Core capabilities verified in `infal-harness` (`11/11` tests `H01–H11`):
- **4-Tier Bounded SQLite Memory (`MemoryStore`)**: Tier 0 live world state, Tier 1 bounded sliding working window, Tier 2 upsert semantic facts/origins, Tier 3 cold episodic archive (keeps planner prompts strictly `O(1)` over months of operation).
- **Scalable Ed25519 Signed Skill Vault (`SkillVaultManager`)**: Sub-50ms BM25 + CJK-bigram Top-K recall (`~31–36 ms` over `1,003` skills, prompt `~2,415` chars), optional `embed_fn` Hybrid RRF semantic recall, high-frequency Fast-Path, Fail-Closed SHA-256 + Ed25519 + 12/12 MIT TCB verification, Cold-skill GC, and atomic fail-closed skill consolidation.
- **Task ≠ Skill Distillation & Anti-Hardcoding (`SkillDistiller`, `audit_no_hardcoded_literals`)**: Statically rejects hardcoded coordinates/entity literals in reusable skills; distinguishes `atomic_reusable` skills from `ephemeral_once` one-off runs (verified & auto-cleaned without polluting the Vault).
- **Multi-Step Atomic Composition (`PlanComposer` / `COMPOSE`)**: Decomposes composite tasks into ordered atomic steps with **per-step live world-state re-sensing** (`arg_resolver`), fail-fast stopping, and zero composite-skill Vault bloat.
- **Pluggable Closed-Loop Guards (`ExecutionGuardPipeline`)**: Composable `pre_interlocks` (zero-execution hard block) + `post_verifiers` + bounded `before_retry` auto-recovery.
- **L1 / L2 / L3 Constitution Governor (`ConstitutionGovernor`)**: Enforces Separation of Powers (`human_confirmed=True` required), live `infal check/test` + Ed25519/TCB signing, and automatic Vault invalidation cascade.
