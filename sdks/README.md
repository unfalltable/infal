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

## Upper-Layer Long-Running Agent & Robot Harness (`sdks/python/infal_harness.py` — Zero Dependencies, SQLite)

Sits **above** the Infal verifiable kernel (`infal` CLI / 943-LOC MIT TCB) to solve long-horizon operation as an autonomous robot or enterprise agent accumulates hundreds of skills and thousands of historical turns — keeping LLM planner context **strictly `O(1)` bounded**:

- **4-Tier Bounded Memory (`MemoryStore`, SQLite WAL)**:
  - **Tier 0 — Live World State**: real-time sensor/perception truth (never overwritten by stale memory).
  - **Tier 1 — Working Memory**: fixed sliding window (`max_working_turns`, auto-pruned).
  - **Tier 2 — Semantic Memory**: upsert-by-key structured facts (`entity_origins`, `user_preferences`, `incident_lessons`).
  - **Tier 3 — Cold Episodic Log**: append-only archive queried on-demand for post-mortems; **never dumped raw into prompts**.
- **Scalable Ed25519 Signed Skill Vault (`SkillVaultManager`)**:
  - Local pure-stdlib **BM25 + CJK-bigram Top-K skill recall** (`~31 ms` over `1,003` skills, target ranked `#1`, planner prompt bounded at `~2,413` chars), with optional **`embed_fn` Reciprocal Rank Fusion (RRF)** for zero-lexical-overlap semantic synonym recall.
  - **High-Frequency Fast-Path**: deterministic `0 ms` LLM routing for verified high-reuse commands.
  - **Fail-Closed Execution**: verifies SHA-256 + Ed25519 + 12/12 MIT TCB + constitution version before running any skill.
  - **Lifecycle Governance**: `gc_cold_skills()` archival, `find_duplicate_candidates()` cluster scanner, **Fail-Closed atomic `consolidate_skills()`** (verifies merged skill via 4-stage gate + TCB `12/12` before inheriting reuse count & archiving old fragments; rolls back untouched on failure), and automatic invalidation cascade when the safety constitution upgrades.
- **L1 / L2 / L3 Constitution Governor (`ConstitutionGovernor`)**:
  - Enforces **Separation of Powers** in code: `approve_upgrade(..., human_confirmed=False)` raises `PermissionError("SEPARATION_OF_POWERS_BLOCKED")`.
  - Human sign-off runs `infal check` + `infal test` + Ed25519/TCB signing and automatically invalidates violating cached skills.

```python
from infal_harness import InfalHarness

with InfalHarness("./agent_workspace", "./constitution.infal") as harness:
    harness.memory.set_world_state({"objects": [{"id": "bottle", "x": 160, "y": 235, "z": 70}]})
    harness.memory.set_entity_origin("bottle", {"x": 295, "y": -25, "z": 70})

    # Always O(1) bounded even with 1,000+ skills and 500+ cold episodes
    pkg = harness.build_planner_context("帮我把桌上的绿色小水瓶放回原位", top_k_skills=6)
    print(pkg["telemetry"])  # context_chars, retrieval_ms, recalled_skills, fast_path_hit
```

Verify locally (`7/7 PASS`, including 1,003-skill scale, RRF semantic recall, atomic consolidation & governance tests):

```bash
python sdks/python/test_infal_harness.py
```
