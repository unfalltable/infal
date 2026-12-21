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
