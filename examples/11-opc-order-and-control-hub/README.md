# Flagship #1 — OPC Order Billing, Idempotent Refund & Cyber-Physical Safety Control Hub (`11-opc-order-and-control-hub`)

A **real, deployable multi-module Full-Sentence Controlled Natural-Language (`.infal`) production service** demonstrating how Infal unifies **application-layer commercial services** and **cyber-physical safety control** inside one zero-dependency Rust runtime.

## Architecture

| File | Responsibility | Verified Guarantees |
|---|---|---|
| [`billing_domain.infal`](billing_domain.infal) | Exact-cent commercial quotes, Hamilton largest-remainder split, refund conservation, strict PII masking (`脱敏`) | Formal `前置`/`后置` contracts, zero float drift, raw phone/email never leaves domain |
| [`control_gate.infal`](control_gate.infal) | Sensor heartbeat freshness + monotonic sequence guard, physical safety envelope (`<=85°C`, `±12A`, `±3000 RPM`), low-pass filter, anti-windup PID, controlled monotone E-stop ramp-down, 12-byte IEEE CRC-32 binary frame | Stale or over-envelope frames trigger monotone safe ramp-down instead of uncontrolled torque |
| [`main.infal`](main.infal) | 5 HTTP/JSON endpoints backed by SQLite WAL (`orders`, `refunds`, `device_audit`), `std.tx` fenced idempotency ledger, and M:N virtual-thread batch reconciliation | Explicit `底线：允许表` allowlist, parameterized SQL only, duplicate webhook replay protection |
| [`web/index.html`](web/index.html) | Live zero-dependency operations dashboard served at `GET /` | Real-time `/readyz`, `/_infal/metrics`, `/metrics` (Prometheus 0.0.4) |
| [`deploy.ps1`](deploy.ps1) / [`deploy.sh`](deploy.sh) | 1-command Ed25519 keygen + Production Vault init + `infal serve --vault --rollback-on-errors 3 --drain-timeout 15 --access-log` | Signed promotion, automatic circuit-breaker rollback, graceful `SIGTERM`/`SIGINT` drain |
| [`Dockerfile`](Dockerfile) / [`docker-compose.yml`](docker-compose.yml) / [`systemd/infal-hub.service`](systemd/infal-hub.service) | Container + Prometheus + Linux systemd production deployment templates | `HEALTHCHECK /readyz`, `SIGTERM` drain (`20s` grace), `prometheus.yml` scrape |

## Quickstart (30 Seconds)

```bash
# 1. Static formal check + end-to-end built-in tests (SQLite WAL + std.tx + M:N virtual threads)
infal check examples/11-opc-order-and-control-hub/main.infal --no-ai
infal test  examples/11-opc-order-and-control-hub/main.infal --no-ai

# 2. Launch directly with Web UI, structured JSON access logs, Prometheus /metrics & graceful drain
infal serve examples/11-opc-order-and-control-hub/main.infal \
  --host 127.0.0.1 --port 4320 --workers 4 \
  --sandbox ./data \
  --web examples/11-opc-order-and-control-hub/web \
  --drain-timeout 15 --access-log

# 3. Or launch with Ed25519-signed Production Vault + auto-rollback
# Windows:
.\examples\11-opc-order-and-control-hub\deploy.ps1 -InfalBin .\infal.exe
# Linux / macOS:
INFAL_BIN=./infal ./examples/11-opc-order-and-control-hub/deploy.sh
```

Then open `http://127.0.0.1:4320/` for the interactive operations console, `http://127.0.0.1:4320/readyz` for readiness, and `http://127.0.0.1:4320/metrics` for Prometheus 0.0.4 exposition.

## Unattended Soak & Leak Test (24h / 7×24)

```bash
# 60-second local smoke soak (checks HTTP errors=0, idempotency, M:N reconcile, RSS & handle stability, graceful drain)
python scripts/soak_test.py --infal ./infal --app examples/11-opc-order-and-control-hub/main.infal --duration 60 --concurrency 12

# Multi-hour / 7x24 production soak on your target host
python scripts/soak_test.py --infal ./infal --app examples/11-opc-order-and-control-hub/main.infal --duration 86400 --concurrency 16 --report soak_24h.json
```
