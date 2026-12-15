# Security Policy

Because Infal is designed around capability sandboxing (`#底线` / `policy.cap`),
instruction-level taint firewalls, signed charter locks, and external MCP
plugin isolation, we take security reports seriously.

## Reporting a Vulnerability
Please **do not** open a public GitHub Issue for undisclosed security
vulnerabilities (such as sandbox escapes, taint firewall bypasses, charter
signature bypasses, or MCP plugin privilege escalation).

Instead, report privately via **GitHub Private Vulnerability Reporting**:
https://github.com/unfalltable/infal/security/advisories/new

Please include:
1. Infal version (`infal --version`) and OS (`Windows x86_64` / `Linux x86_64`);
2. Minimal `.pons` / `.infal` reproduction program and exact CLI/MCP command;
3. Observed vs. expected security boundary behavior.

We aim to acknowledge reports within 72 hours and credit reporters in release
notes once a fix ships (unless anonymity is requested).
