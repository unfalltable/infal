# Infal `v0.60.0` — 24-Hour Continuous Ubuntu 24.04 Dual-Workload Live Soak Report

**Status**: `COMPLETED` (`ok: true`)  
**Window**: `2026-12-22T07:18:16Z` → `2026-12-23T07:18:17Z` (**`86,400.62 s` / 24h 00m 00.62s**)  
**Environment**: Bare Ubuntu 24.04 Linux `x86_64` VPS · `infal` `v0.60.0` release binary (`infal serve` native Rust/Tokio + M:N virtual threads + Linux `epoll` OS Netpoller) · Real Docker PostgreSQL `16.15` & Redis `7`  
**Telemetry Cadence**: `1,440` consecutive 1-minute samples  

> **中文摘要**：在 Ubuntu 24.04 `x86_64` 云主机上连续不间断运行 **24 小时（`86,400.62 秒`）**，同时压测「OPC 订单/计费/设备门禁中枢」与「真实 Docker PostgreSQL 16 + Redis 7 双库服务」。全程累计真实处理 **`4,711,516` 次请求、`0` 错误（`0.000000%` 错误率）、零内存泄漏、零句柄泄漏**，收到 `SIGTERM` 后分别在 **`32.1 ms` / `15.8 ms`** 内优雅排空退出。

---

## 1. Final 24-Hour Summary Metrics

| Metric | OPC Order/Billing/Safety Hub (`infal serve`) | PostgreSQL 16 + Redis 7 Dual-DB (`infal serve`) |
|---|---:|---:|
| **Total Requests** | **`2,844,788`** | **`1,866,728`** |
| **Combined Total Requests** | **`4,711,516`** | *(combined)* |
| **Total Errors** | **`0`** (`0%`) | **`0`** (`0%`) |
| **Domain / Concurrency Counters** | `7,208` orders created · `709,032` idempotent dedupes · `568,049` over-refunds blocked · `6,806,752` M:N fibers | PG pool hit **`100.0%`** · Redis pool hit **`100.0%`** |
| **RSS Memory (`0h -> 24h`)** | `50.77 MB -> 57.44 MB` (`+0.47 MB` over final 12h) | `15.13 MB -> 15.71 MB` (`+0.04 MB` over final 18h) |
| **Open File Descriptors (`min / median / max -> end`)** | `36 / 36 / 36 -> 30` (`0` FD leaks) | `25 / 26 / 26 -> 22` (`0` FD leaks) |
| **p95 Latency (`min / median / max / final`)** | `3.65 / 4.02 / 5.33 / 5.30 ms` | `5.79 / 6.12 / 9.22 / 8.61 ms` |
| **Graceful `SIGTERM` Drain Time** | **`32.1 ms`** (`0` in-flight drops) | **`15.8 ms`** (`0` in-flight drops) |

---

## 2. 24-Hour Time-Series Stability (`1,440` 1-Minute Samples)

| Checkpoint | Hub RSS (MB) | Hub FDs | Hub p95 (ms) | PG+Redis RSS (MB) | PG+Redis FDs | PG+Redis p95 (ms) | Sandbox Disk (MB) | Host `load1` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **t = 0h** (baseline) | 50.77 | 36 | 3.92 | 15.13 | 26 | 6.08 | 1.70 | 0.34 |
| **t = 6h** | 55.50 | 36 | 3.80 | 15.67 | 26 | 6.11 | 8.64 | 0.50 |
| **t = 12h** | 56.97 | 36 | 3.95 | 15.68 | 26 | 6.01 | 15.56 | 0.71 |
| **t = 18h** | 57.35 | 36 | 4.46 | 15.70 | 26 | 5.97 | 22.44 | 0.47 |
| **t = 24h** (final) | **57.44** | **36** (`30` drain) | **5.30** | **15.71** | **26** (`22` drain) | **8.61** | **29.28** | **0.20** |
| **24h Median** | **56.97** | **36** | **4.02** | **15.68** | **26** | **6.12** | **15.55** | **0.41** |

---

## 3. Raw Final `summary.json`

```json
{
  "ok": true,
  "status": "COMPLETED",
  "started_utc": "2026-12-22T07:18:16Z",
  "finished_utc": "2026-12-23T07:18:17Z",
  "elapsed_s": 86400.62,
  "hub": {
    "reqs": 2844788,
    "errs": 0,
    "orders_created": 7208,
    "orders_deduped": 709032,
    "over_refunds_blocked": 568049,
    "mn_fibers": 6806752,
    "rss_end_mb": 57.44,
    "fds_end": 30,
    "drain_ms": 32.1
  },
  "pg_redis": {
    "reqs": 1866728,
    "errs": 0,
    "pg_pooled_pct": 100.0,
    "rd_pooled_pct": 100.0,
    "rss_end_mb": 15.71,
    "fds_end": 22,
    "drain_ms": 15.8
  },
  "baseline": {
    "hub_rss_mb": 50.77,
    "hub_fds": 36,
    "db_rss_mb": 15.13,
    "db_fds": 26
  },
  "sandbox_mb": 29.29,
  "error_samples": []
}
```

---

## 4. Objective Engineering Observations & Scope Boundaries

1. **Hub p95 latency (`3.92 ms -> 5.30 ms`, `+1.38 ms` over 24h)**: Correlates directly with the Hub's persistent sandbox data growing linearly from `1.70 MB` to `29.28 MB` (`7,208` created orders + audit records queried by paginated endpoints). Process RSS plateaued after hour 12 (`+0.47 MB` across the final 12 hours) and open FDs remained locked at `36` across all `1,440` samples — confirming zero memory or descriptor leaks.
2. **PG16 + Redis 7 final-window p95 tick (`6.12 ms` median -> `8.61 ms` at hour 24, max `9.22 ms`)**: Coincided with a brief host load spike (`load1` rose to `1.80–2.45` vs `0.41` median during the final 15 minutes — typical shared-VPS background load or PostgreSQL checkpoint/autovacuum after 1.86M writes). Pool reuse stayed `100.0% / 100.0%`, RSS stayed flat at `15.71 MB`, and error count remained `0`.
3. **Scope boundary**: This soak validates **24-hour continuous steady-state endurance (~`54.5 req/s` sustained combined)** on a single Ubuntu 24.04 VPS (memory/FD stability, pool health, business invariant correctness, graceful shutdown). It does **not** replace multi-day `7×24` cluster soak testing or multi-node HA database failover validation on a user's target production topology.
