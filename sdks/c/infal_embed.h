#ifndef INFAL_EMBED_H
#define INFAL_EMBED_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Returns static null-terminated Infal version string (do NOT free). */
const char* infal_embed_version(void);

/** Compiles `.infal` source code; enforces 12-invariant TCB + precompiles Cranelift JIT. Returns JSON string. */
char* infal_embed_compile_source(const char* source, const char* file_name);

/** Compiles an `.infal` file from disk; enforces 12-invariant TCB + Cranelift JIT. Returns JSON string. */
char* infal_embed_compile_file(const char* file_path);

/**
 * Loads a precompiled `.ibc.json` capsule, enforcing all 12 TCB invariants & Ed25519 publisher signature
 * BEFORE precompiling bytecode + Cranelift JIT dispatch. `policy_path` and `trusted_pubkey_hex` may be NULL.
 */
char* infal_embed_load_pbc(const char* pbc_path, const char* policy_path, const char* trusted_pubkey_hex);

/**
 * Mounts a signed Production Vault (`.infal-vault/`), verifying the active revision via the 12-invariant
 * TCB + Ed25519 root-of-trust and enabling zero-restart `infal_embed_reload_vault`. `trusted_pubkey_hex` may be NULL.
 */
char* infal_embed_load_vault(const char* vault_dir, const char* trusted_pubkey_hex);

/** Atomically hot-reloads a vault handle to the vault's newly promoted or rolled-back signed revision. */
char* infal_embed_reload_vault(uint64_t handle);

/** Runs the stateless 12-invariant Minimal TCB Verifier on an `.ibc.json` file; returns JSON audit report. */
char* infal_embed_audit_tcb(const char* pbc_path, const char* policy_path, const char* trusted_pubkey_hex);

/** Invokes an exported function on a module handle with JSON object/array args; returns JSON string. */
char* infal_embed_call(uint64_t handle, const char* export_name, const char* args_json, const char* sandbox_dir);

/** Releases a module handle (returns 1 if freed, 0 if unknown). */
int32_t infal_embed_free_handle(uint64_t handle);

/** Frees any JSON string returned by infal_embed_* functions. */
void infal_embed_free_string(char* ptr);

#ifdef __cplusplus
}
#endif

#endif /* INFAL_EMBED_H */
