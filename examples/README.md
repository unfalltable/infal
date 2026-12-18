# Infal 30-Second Runnable Showcase Demos (`v0.58.0`)

Run all **8** live safety-gate & production-capsule demos in isolated temporary directories (without modifying this repository):

```bash
python scripts/run-demos.py --infal /path/to/infal
```

| Demo | What It Proves Live |
|---|---|
| [`01-nl-requirement-guard`](01-nl-requirement-guard/) | One-line `#req` / `#需求` declarations (runnable English `main_en.infal` and Chinese `main.infal`) automatically verify a 3-parameter cross-module formula AND cross-module DB/HTTP call count, order, and prohibition rules — catching BOTH a formula bug AND an unintended duplicate HTTP call in a single check even with `--no-ai`. |
| [`02-anti-weak-test`](02-anti-weak-test/) | Buggy billing logic (`* 3` instead of `* 2`) passes weak unit tests `100%`, yet `infal progress` & `infal review` (powered by parallel AST mutation testing) catch escaping mutants and block delivery (`BLOCKED`, `80%`, `WEAK`). |
| [`03-deep-patch-guard`](03-deep-patch-guard/) | Semantic AST patch on a shared library passes shallow `mobile/app.infal`, yet `infal verify-patch --apply` auto-discovers 5-level deep `web/src/views/time/form/app.infal`, rejects the patch, and leaves disk untouched. |
| [`04-mcp-taint-firewall`](04-mcp-taint-firewall/) | Auto-discovers a live stdio MCP server via zero-flag workspace `infal.mcp.json` (`mcpServers` format), invokes real MCP tools in `.infal` (both map & positional args), and blocks unsanitized `[UNTRUSTED]` MCP output before `db.exec(...)` can even compile (`TAINT_LEAK`) as well as at runtime (`PLUGIN_TAINT_BLOCK`). |
| [`05-goal-drift-and-progress`](05-goal-drift-and-progress/) | Locks a human-approved Goal Constitution (`infal.goals.json` + Ed25519/SHA-256 `infal.goals.lock.json`), reports exact discrete per-goal progress (`1/3`, `INCOMPLETE`), blocks 5 classes of AI requirement/scope drift in one pass (`DRIFT_BLOCKED`), and executes live showcase calls to emit a Human Outcome Showcase card + hard stop gate (`COMPLETE_READY_TO_STOP`, `3/3`). |
| [`06-polyglot-eco-bridge`](06-polyglot-eco-bridge/) | Wraps an existing Python library in 1 command (`infal caps wrap-py pricing_lib.py --name pricing`), calls it with zero flags from Controlled Natural Language (`PY_SHIPPING_CENTS:2100`), and blocks unsanitized `[UNTRUSTED]` Python output from entering `db.exec(...)` at compile time (`TAINT_LEAK`). |
| [`07-v21-collaborative-clarification`](07-v21-collaborative-clarification/) | Runs the live MCP stdio server (`infal_clarify_scan` / `infal_clarify_propose` / `infal_clarify_status`) + CLI `infal clarify review/confirm`: enforces static `L0`/`L1`/`L2` risk tiers, rejects AI risk downgrades (`RISK_DOWNGRADE_REJECTED`) and forged confirmations (`PERMISSION_DENIED`), surfaces only L2 items in `SUPERVISED` mode, and runs in-policy `L2` `BRAIN_AUTO` with zero stalls in `AUTONOMOUS` robot mode. |
| [`08-production-vault-and-studio`](08-production-vault-and-studio/) | Initializes an Ed25519-signed Production Vault (`infal vault init|stage|promote`), catches a subtle VIP threshold regression via shadow traffic replay (`infal shadow` -> `SHADOW_DIFF_BLOCKED` + exported `shadow_reg.infal`), verifies atomic `rev_0002 -> rev_0001` rollback, and launches the zero-code human delivery console via `infal studio pricing_v1.infal --port 4330 --traffic traffic.json`. |
