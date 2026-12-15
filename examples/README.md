# Infal 30-Second Runnable Showcase Demos

Run all three live demos in isolated temporary directories (without modifying this repo):

```bash
python scripts/run-demos.py --infal /path/to/infal
```

| Demo | What It Proves Live |
|---|---|
| [`01-anti-weak-test`](01-anti-weak-test/) | Buggy code (`* 3` instead of `* 2`) passes weak unit tests `2/2`, yet `infal progress` & `infal review` catch escaping mutants and block delivery (`BLOCKED`, `80%`, `WEAK`). |
| [`02-deep-patch-guard`](02-deep-patch-guard/) | Semantic AST patch on a shared library passes shallow `mobile/app.pons`, yet `infal verify-patch --apply` auto-discovers 5-level deep `web/src/views/time/form/app.pons`, rejects the patch, and leaves disk untouched. |
| [`03-mcp-taint-firewall`](03-mcp-taint-firewall/) | Mounts a live stdio MCP server via `--plugin`, invokes real MCP tools in `.pons` (both map & positional args), and blocks unsanitized MCP output from flowing into SQL via `TAINT_UNTRUSTED`. |
