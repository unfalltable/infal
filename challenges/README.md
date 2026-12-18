# Infal Public Challenges (`challenges/`, MIT Open Source)

Rather than asking anyone to take our benchmark claims on faith, we host **two 5-minute public challenges** that any engineer, security researcher, or AI-coding user can run locally and submit honest results (wins **and** failures) for:

| Challenge | What You Test | Time Needed | Proprietary Binary Required? |
|---|---|---|---|
| **[A. Break the 943-LOC MIT Gatekeeper](break-the-gatekeeper/README.md)** | Try to bypass `TCB-01`..`TCB-12` or panic our MIT open-source `.ibc.json` verifier (`verifier/`) against a real Ed25519-signed refund capsule. | ~5 min | **No** (100% MIT Rust source) |
| **[B. AI Production Showdown (BYO Agent)](ai-production-showdown/README.md)** | Give your own **Claude Code / Cursor / Codex** the exact same 3 ambiguous production tasks in **Raw Python** vs **Infal MCP**, score both with `score_showdown.py`, and report both catches **and** misses / extra token overhead. | ~10 min | Yes (free 15 MB binary or `npx -y infal-mcp`) |
