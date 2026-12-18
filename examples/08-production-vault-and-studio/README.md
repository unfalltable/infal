# Demo 08 — Production Safety Vault, Shadow Traffic Replay & Zero-Code Human Delivery Console (`v0.58.0`)

Demonstrates Infal's end-to-end **AI-to-Production Safety Gate** without requiring the human owner to read code:

1. **Zero-Code Human Delivery Console (`infal studio`)**:
   ```bash
   infal studio pricing_v1.infal --port 4330 --traffic traffic.json
   ```
   Open `http://127.0.0.1:4330` in your browser to inspect:
   - Plain-language `#底线` safety promises (offline/database/PII/step caps)
   - High-risk L2 business choices with 1-click sign-off
   - Interactive live outcome tryout sandbox (`自己填数试算`)
   - Shadow traffic behavioral diff vs the live production revision
   - 1-click **Sign & Ship Live** (Ed25519) & **Instant Rollback** (raw `.infal` source stays hidden in an optional audit drawer).

2. **Shadow Traffic Replay (`infal shadow`)**:
   ```bash
   infal shadow pricing_v1.infal pricing_v2_bug.infal --traffic traffic.json --out-regression shadow_reg.infal
   ```
   Even though `pricing_v2_bug.infal` passes its own unit tests, `infal shadow` catches the silent VIP threshold regression (`3 -> 5`) with `SHADOW_DIFF_BLOCKED` and exports an executable `#测试` regression fixture.

3. **Signed Production Vault & Automatic Circuit-Breaker Rollback (`infal vault` + `infal serve --vault`)**:
   ```bash
   infal vault init --vault .infal-vault
   infal vault stage pricing_v1.infal --vault .infal-vault
   infal vault promote --vault .infal-vault
   infal serve --vault .infal-vault --port 4320 --rollback-on-errors 2 --record-traffic
   ```
   `--record-traffic` captures real production `/api/*` calls into `.infal-vault/recorded_traffic.jsonl` (automatically skipping any sensitive-param, PII/SECRET-tainted, or secret-pattern request) so `infal studio` and `infal shadow` can replay real traffic with zero extra flags. If a newly promoted revision triggers consecutive runtime traps or taint-firewall blocks in production, `infal serve --vault` atomically rolls live traffic back to the previous Ed25519-signed revision in milliseconds and writes a reproducible `#测试` regression block to `.infal-vault/auto_regression.infal`.
