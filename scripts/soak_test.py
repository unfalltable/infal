#!/usr/bin/env python3
"""
Infal Production Soak & Leak-Detection Harness (Windows / Linux / macOS — Zero Dependencies)

Continuously exercises a live `infal serve` instance over HTTP/1.1 Keep-Alive across:
  1. Idempotent order creation + intentional duplicate webhook replay + PII masking check
  2. Idempotent partial refund + duplicate replay + over-refund conservation block
  3. Concurrent SQLite WAL paginated reads under active writes
  4. Cyber-physical telemetry safety gate (NOMINAL + OVER_TEMP E-stop + HEARTBEAT_EXPIRED E-stop)
  5. M:N virtual-thread concurrent batch reconciliation inside live HTTP handlers
  6. Periodic Prometheus `/metrics` scrape, `/readyz` probe, OS RSS memory & open FD/handle tracking
  7. Graceful shutdown signal & clean exit verification

Examples:
  # 60s local verification soak
  python scripts/soak_test.py --infal ./infal --app examples/11-opc-order-and-control-hub/main.infal --duration 60 --concurrency 12

  # Real 24h / 7x24 unattended soak on target Linux/macOS/Windows host
  python scripts/soak_test.py --infal ./infal --app examples/11-opc-order-and-control-hub/main.infal --duration 86400 --concurrency 16 --report soak_24h.json
"""

from __future__ import annotations

import argparse
import ctypes
import http.client
import json
import os
import platform
import random
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# --- Native Cross-Platform OS Memory (RSS) & Handle/FD Sampling (Zero Dependencies) ---

def sample_os_rss_and_handles(pid: int) -> Tuple[Optional[float], Optional[int]]:
    """Returns (rss_mb, open_handles_or_fds) for the target child PID."""
    sys_name = platform.system()
    if sys_name == "Windows":
        try:
            kernel32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi

            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            PROCESS_VM_READ = 0x0010
            h_proc = kernel32.OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, int(pid)
            )
            if not h_proc:
                h_proc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            if not h_proc:
                return None, None
            try:
                class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                    _fields_ = [
                        ("cb", ctypes.c_ulong),
                        ("PageFaultCount", ctypes.c_ulong),
                        ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t),
                    ]

                pmc = PROCESS_MEMORY_COUNTERS()
                pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
                rss_mb: Optional[float] = None
                if psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(pmc), pmc.cb):
                    rss_mb = round(pmc.WorkingSetSize / (1024.0 * 1024.0), 2)

                h_count = ctypes.c_ulong(0)
                handles: Optional[int] = None
                if kernel32.GetProcessHandleCount(h_proc, ctypes.byref(h_count)):
                    handles = int(h_count.value)
                return rss_mb, handles
            finally:
                kernel32.CloseHandle(h_proc)
        except Exception:
            return None, None

    if sys_name == "Linux":
        rss_mb = None
        fds = None
        try:
            with open(f"/proc/{pid}/status", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        kb = int(line.split()[1])
                        rss_mb = round(kb / 1024.0, 2)
                        break
        except Exception:
            pass
        try:
            fds = len(os.listdir(f"/proc/{pid}/fd"))
        except Exception:
            pass
        return rss_mb, fds

    # macOS / BSD
    rss_mb = None
    fds = None
    try:
        out = subprocess.check_output(["ps", "-o", "rss=", "-p", str(pid)], text=True, timeout=3)
        kb = int(out.strip())
        rss_mb = round(kb / 1024.0, 2)
    except Exception:
        pass
    try:
        out = subprocess.check_output(["lsof", "-n", "-P", "-p", str(pid)], text=True, timeout=5, stderr=subprocess.DEVNULL)
        lines = [ln for ln in out.splitlines() if ln.strip()]
        fds = max(0, len(lines) - 1)
    except Exception:
        pass
    return rss_mb, fds


def pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def parse_prometheus_metrics(text: str) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) >= 2 and "{" not in parts[0]:
            try:
                out[parts[0]] = float(parts[1])
            except ValueError:
                pass
    return out


def http_json(conn: http.client.HTTPConnection, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
    headers = {"Connection": "keep-alive"}
    body_bytes = None
    if payload is not None:
        body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    conn.request(method, path, body=body_bytes, headers=headers)
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8", errors="replace")
    try:
        parsed = json.loads(raw) if raw.strip() else None
    except json.JSONDecodeError:
        parsed = raw
    return resp.status, parsed


def main() -> int:
    ap = argparse.ArgumentParser(description="Infal Production Soak & Leak-Detection Harness")
    ap.add_argument("--infal", required=True, help="Path to infal binary")
    ap.add_argument("--app", required=True, help="Path to flagship main.infal")
    ap.add_argument("--duration", type=int, default=30, help="Soak duration in seconds (use 86400 for 24h, 604800 for 7x24)")
    ap.add_argument("--concurrency", type=int, default=8, help="Concurrent Keep-Alive HTTP worker threads")
    ap.add_argument("--workers", type=int, default=4, help="infal serve Tokio worker threads")
    ap.add_argument("--sample-interval", type=float, default=5.0, help="Seconds between RSS/FD/Prometheus samples")
    ap.add_argument("--max-rss-growth-mb", type=float, default=96.0, help="Fail if RSS grows more than this many MB above post-warmup steady state")
    ap.add_argument("--max-handle-growth", type=int, default=160, help="Fail if open handles/FDs grow monotonically more than this above post-warmup steady state")
    ap.add_argument("--report", default="", help="Optional path to write JSON soak report")
    args = ap.parse_args()

    infal_bin = str(Path(args.infal).resolve())
    app_path = str(Path(args.app).resolve())
    web_dir = str((Path(app_path).parent / "web").resolve())
    port = pick_free_port()
    sandbox_dir = tempfile.mkdtemp(prefix="infal-soak-")

    cmd = [
        infal_bin,
        "serve",
        app_path,
        "--host", "127.0.0.1",
        "--port", str(port),
        "--workers", str(args.workers),
        "--sandbox", sandbox_dir,
        "--drain-timeout", "10",
    ]
    if Path(web_dir).is_dir():
        cmd.extend(["--web", web_dir])

    print(f"[soak] Platform: {platform.system()} {platform.machine()} | Duration: {args.duration}s | Concurrency: {args.concurrency}")
    print(f"[soak] Launching: {' '.join(cmd)}")

    creationflags = 0
    if platform.system() == "Windows":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=creationflags,
    )

    # Drain child stdout in background so pipe never fills during 24h/7x24 soak
    tail_logs: List[str] = []
    def _drain_logs() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            tail_logs.append(line.rstrip())
            if len(tail_logs) > 80:
                del tail_logs[0]

    log_thread = threading.Thread(target=_drain_logs, daemon=True)
    log_thread.start()

    try:
        # 1. Wait for /readyz 200 OK
        ready = False
        t0 = time.monotonic()
        while time.monotonic() - t0 < 25.0:
            if proc.poll() is not None:
                raise RuntimeError(f"infal serve exited prematurely ({proc.returncode}):\n" + "\n".join(tail_logs[-20:]))
            try:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=2.0)
                st, body = http_json(c, "GET", "/readyz")
                c.close()
                if st == 200 and isinstance(body, dict) and body.get("ready") is True:
                    ready = True
                    break
            except Exception:
                time.sleep(0.15)
        if not ready:
            raise RuntimeError("Timed out waiting for /readyz 200 OK")

        # Verify Web UI static serving if present
        if Path(web_dir).is_dir():
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
            c.request("GET", "/")
            r = c.getresponse()
            html = r.read().decode("utf-8", errors="replace")
            c.close()
            assert r.status == 200 and "Infal" in html, f"Web UI check failed: status={r.status}"

        ep_order = "/api/" + urllib.parse.quote("创建幂等订单")
        ep_refund = "/api/" + urllib.parse.quote("执行幂等退款")
        ep_list = "/api/" + urllib.parse.quote("分页查询订单")
        ep_ctrl = "/api/" + urllib.parse.quote("提交设备遥测门禁")
        ep_batch = "/api/" + urllib.parse.quote("并发批量对账")

        stop_evt = threading.Event()
        stats_lock = threading.Lock()
        stats = {
            "total_requests": 0,
            "http_errors": 0,
            "assertion_errors": 0,
            "orders_created": 0,
            "orders_deduped": 0,
            "refunds_applied": 0,
            "over_refunds_blocked": 0,
            "telemetry_nominal": 0,
            "telemetry_estop": 0,
            "mn_batches": 0,
            "mn_virtual_threads_total": 0,
            "latencies_ms": [],  # bounded reservoir for P50/P95/P99
            "error_samples": [],
        }

        def record_err(msg: str, is_http: bool = False) -> None:
            with stats_lock:
                if is_http:
                    stats["http_errors"] += 1
                else:
                    stats["assertion_errors"] += 1
                if len(stats["error_samples"]) < 15:
                    stats["error_samples"].append(msg)

        def worker(wid: int) -> None:
            rng = random.Random(1000 + wid)
            conn: Optional[http.client.HTTPConnection] = None
            seq = 1
            created_orders: List[Tuple[str, str]] = []
            req_in_conn = 0

            def ensure_conn() -> http.client.HTTPConnection:
                nonlocal conn, req_in_conn
                if conn is None or req_in_conn >= 180:
                    if conn is not None:
                        try:
                            conn.close()
                        except Exception:
                            pass
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10.0)
                    req_in_conn = 0
                return conn

            while not stop_evt.is_set():
                op_roll = rng.random()
                t_req = time.monotonic()
                try:
                    c = ensure_conn()
                    req_in_conn += 1
                    if op_roll < 0.28:
                        # Create order OR replay existing webhook (30% chance)
                        if created_orders and rng.random() < 0.30:
                            ik, oid = rng.choice(created_orders)
                            expect_dedup = True
                        else:
                            ik = f"IK-W{wid}-{seq}"
                            oid = f"ORD-W{wid}-{seq}"
                            expect_dedup = False
                        st, data = http_json(c, "POST", ep_order, {
                            "幂等键": ik,
                            "订单号": oid,
                            "客户手机": "13800138000",
                            "客户邮箱": f"user{wid}@opc.example.com",
                            "单价分": 4000,
                            "数量": 2,
                            "是否会员": True,
                        })
                        if st != 200 or not isinstance(data, dict) or not data.get("ok"):
                            record_err(f"order HTTP {st}: {data}", is_http=(st != 200))
                        else:
                            res = data.get("result", {})
                            if not res.get("ok"):
                                record_err(f"order logic err: {res}")
                            elif "****" not in str(res.get("receipt", {}).get("maskedPhone", "")):
                                record_err(f"PII leak in receipt: {res}")
                            elif expect_dedup and not res.get("deduplicated"):
                                record_err(f"expected deduplicated=true for {ik}: {res}")
                            elif not expect_dedup and res.get("deduplicated"):
                                record_err(f"unexpected deduplicated=true for fresh {ik} (sandbox collision?): {res}")
                            else:
                                if not expect_dedup:
                                    created_orders.append((ik, oid))
                                    if len(created_orders) > 40:
                                        del created_orders[0]
                                with stats_lock:
                                    if res.get("deduplicated"):
                                        stats["orders_deduped"] += 1
                                    else:
                                        stats["orders_created"] += 1
                    elif op_roll < 0.48 and created_orders:
                        # Refund: either valid small partial refund or over-refund block check
                        _, oid = rng.choice(created_orders)
                        over = rng.random() < 0.40
                        rk = f"RF-W{wid}-{seq}"
                        amt = 999999 if over else 500
                        st, data = http_json(c, "POST", ep_refund, {
                            "退款键": rk,
                            "订单号": oid,
                            "退款分": amt,
                        })
                        if st != 200 or not isinstance(data, dict) or not data.get("ok"):
                            record_err(f"refund HTTP {st}: {data}", is_http=(st != 200))
                        else:
                            res = data.get("result", {})
                            if over:
                                if res.get("ok") or res.get("errorCode") != "REFUND_EXCEEDS_PAYABLE":
                                    record_err(f"over-refund not blocked: {res}")
                                else:
                                    with stats_lock:
                                        stats["over_refunds_blocked"] += 1
                            else:
                                # Either succeeds or hits conservation limit after repeated partials on same order
                                if res.get("ok"):
                                    with stats_lock:
                                        stats["refunds_applied"] += 1
                                elif res.get("errorCode") == "REFUND_EXCEEDS_PAYABLE":
                                    with stats_lock:
                                        stats["over_refunds_blocked"] += 1
                                else:
                                    record_err(f"unexpected refund err: {res}")
                    elif op_roll < 0.68:
                        st, data = http_json(c, "POST", ep_list, {"页码": 1, "每页条数": 10})
                        if st != 200 or not isinstance(data, dict) or not data.get("ok"):
                            record_err(f"list HTTP {st}: {data}", is_http=(st != 200))
                        elif not data.get("result", {}).get("ok"):
                            record_err(f"list logic err: {data}")
                    elif op_roll < 0.88:
                        fault_roll = rng.random()
                        temp = 95000 if fault_roll < 0.20 else 43000
                        now_ms = 2200 if (0.20 <= fault_roll < 0.35) else 1020
                        st, data = http_json(c, "POST", ep_ctrl, {
                            "设备号": f"arm-{wid}",
                            "温度毫度": temp,
                            "电流毫安": 3200,
                            "转速每分": 1100,
                            "当前输出": 500,
                            "目标值": 600,
                            "测量值": 240,
                            "前次毫秒": 1000,
                            "采集毫秒": now_ms,
                            "上次序号": seq,
                            "本次序号": seq + 1,
                        })
                        if st != 200 or not isinstance(data, dict) or not data.get("ok"):
                            record_err(f"ctrl HTTP {st}: {data}", is_http=(st != 200))
                        else:
                            dec = data.get("result", {}).get("decision", {})
                            act = dec.get("action")
                            if temp > 85000 and act != "ESTOP_ENVELOPE_VIOLATION":
                                record_err(f"over-temp missed estop: {dec}")
                            elif temp <= 85000 and now_ms > 1500 and act != "ESTOP_STALE_SENSOR":
                                record_err(f"stale heartbeat missed estop: {dec}")
                            elif temp <= 85000 and now_ms <= 1500 and act != "NOMINAL":
                                record_err(f"nominal frame unexpected action: {dec}")
                            else:
                                with stats_lock:
                                    if act == "NOMINAL":
                                        stats["telemetry_nominal"] += 1
                                    else:
                                        stats["telemetry_estop"] += 1
                    else:
                        n_fibers = 16
                        st, data = http_json(c, "POST", ep_batch, {"任务数": n_fibers})
                        if st != 200 or not isinstance(data, dict) or not data.get("ok"):
                            record_err(f"batch HTTP {st}: {data}", is_http=(st != 200))
                        else:
                            res = data.get("result", {})
                            if not res.get("ok") or res.get("virtualThreads") != n_fibers:
                                record_err(f"batch logic err: {res}")
                            else:
                                with stats_lock:
                                    stats["mn_batches"] += 1
                                    stats["mn_virtual_threads_total"] += n_fibers

                    dt_ms = (time.monotonic() - t_req) * 1000.0
                    with stats_lock:
                        stats["total_requests"] += 1
                        if len(stats["latencies_ms"]) < 20000:
                            stats["latencies_ms"].append(dt_ms)
                        elif rng.random() < 0.05:
                            stats["latencies_ms"][rng.randrange(20000)] = dt_ms
                    seq += 1
                except Exception as exc:
                    record_err(f"worker-{wid} conn/exc: {exc}", is_http=True)
                    if conn is not None:
                        try:
                            conn.close()
                        except Exception:
                            pass
                        conn = None
                    time.sleep(0.05)

            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

        threads = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(args.concurrency)]
        t_start = time.monotonic()
        for th in threads:
            th.start()

        samples: List[Dict[str, Any]] = []
        next_sample = t_start + min(2.0, args.sample_interval)
        while time.monotonic() - t_start < args.duration:
            if proc.poll() is not None:
                raise RuntimeError(f"infal serve crashed mid-soak (code={proc.returncode}):\n" + "\n".join(tail_logs[-20:]))
            now = time.monotonic()
            if now >= next_sample:
                elapsed = round(now - t_start, 1)
                rss_mb, handles = sample_os_rss_and_handles(proc.pid)
                prom: Dict[str, float] = {}
                try:
                    mc = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
                    mc.request("GET", "/metrics")
                    mr = mc.getresponse()
                    mtxt = mr.read().decode("utf-8", errors="replace")
                    mc.close()
                    if mr.status == 200:
                        prom = parse_prometheus_metrics(mtxt)
                except Exception:
                    pass
                with stats_lock:
                    tot = stats["total_requests"]
                    errs = stats["http_errors"] + stats["assertion_errors"]
                sample = {
                    "elapsed_s": elapsed,
                    "client_requests": tot,
                    "client_errors": errs,
                    "rss_mb": rss_mb,
                    "handles": handles,
                    "prom_requests": int(prom.get("infal_http_requests_total", 0)),
                    "prom_traps": int(prom.get("infal_http_traps_total", 0)),
                    "prom_active_conns": int(prom.get("infal_http_active_connections", 0)),
                    "prom_in_flight": int(prom.get("infal_http_in_flight_requests", 0)),
                }
                samples.append(sample)
                print(
                    f"[soak t={elapsed:>6.1f}s] reqs={tot:<7d} errs={errs} "
                    f"rss={rss_mb if rss_mb is not None else 'n/a'}MB "
                    f"handles={handles if handles is not None else 'n/a'} "
                    f"conns={sample['prom_active_conns']} traps={sample['prom_traps']}"
                )
                next_sample = now + args.sample_interval
            time.sleep(0.2)

        # Stop load workers and wait for all Keep-Alive sockets to close cleanly
        stop_evt.set()
        for th in threads:
            th.join(timeout=10.0)
        elapsed_total = max(0.001, time.monotonic() - t_start)

        # Give server 300ms to observe socket closes, then scrape final post-drain metrics
        time.sleep(0.3)
        rss_final, handles_final = sample_os_rss_and_handles(proc.pid)
        mc = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
        mc.request("GET", "/metrics", headers={"Connection": "close"})
        mr = mc.getresponse()
        final_prom_raw = mr.read().decode("utf-8", errors="replace")
        mc.close()
        final_prom = parse_prometheus_metrics(final_prom_raw)

        # Graceful shutdown verification
        t_shut = time.monotonic()
        if platform.system() == "Windows":
            try:
                proc.send_signal(signal.CTRL_BREAK_EVENT)
                proc.wait(timeout=8.0)
            except Exception:
                proc.terminate()
                proc.wait(timeout=5.0)
        else:
            proc.send_signal(signal.SIGTERM)
            proc.wait(timeout=12.0)
        shutdown_ms = round((time.monotonic() - t_shut) * 1000.0, 1)

        lats = sorted(stats["latencies_ms"])
        def pct(p: float) -> float:
            if not lats:
                return 0.0
            return round(lats[min(len(lats) - 1, int(len(lats) * p))], 2)

        # Leak analysis (compare post-warmup baseline vs final sample)
        rss_vals = [s["rss_mb"] for s in samples if s["rss_mb"] is not None]
        if rss_final is not None:
            rss_vals.append(rss_final)
        handle_vals = [s["handles"] for s in samples if s["handles"] is not None]
        if handles_final is not None:
            handle_vals.append(handles_final)

        rss_baseline = rss_vals[min(1, len(rss_vals) - 1)] if rss_vals else None
        rss_growth = round(rss_vals[-1] - rss_baseline, 2) if (rss_vals and rss_baseline is not None) else 0.0
        handle_baseline = handle_vals[min(1, len(handle_vals) - 1)] if handle_vals else None
        handle_growth = (handle_vals[-1] - handle_baseline) if (handle_vals and handle_baseline is not None) else 0

        report = {
            "ok": True,
            "platform": f"{platform.system()} {platform.machine()}",
            "duration_s": round(elapsed_total, 2),
            "concurrency": args.concurrency,
            "total_requests": stats["total_requests"],
            "throughput_rps": round(stats["total_requests"] / elapsed_total, 1),
            "latency_ms": {"p50": pct(0.50), "p95": pct(0.95), "p99": pct(0.99)},
            "http_errors": stats["http_errors"],
            "assertion_errors": stats["assertion_errors"],
            "prom_traps": int(final_prom.get("infal_http_traps_total", 0)),
            "prom_post_idle_conns": int(final_prom.get("infal_http_active_connections", 0)),
            "prom_post_in_flight": int(final_prom.get("infal_http_in_flight_requests", 0)),
            "business_breakdown": {
                "orders_created": stats["orders_created"],
                "orders_deduped": stats["orders_deduped"],
                "refunds_applied": stats["refunds_applied"],
                "over_refunds_blocked": stats["over_refunds_blocked"],
                "telemetry_nominal": stats["telemetry_nominal"],
                "telemetry_estop": stats["telemetry_estop"],
                "mn_batches": stats["mn_batches"],
                "mn_virtual_threads_total": stats["mn_virtual_threads_total"],
            },
            "stability": {
                "rss_baseline_mb": rss_baseline,
                "rss_final_mb": rss_vals[-1] if rss_vals else None,
                "rss_growth_mb": rss_growth,
                "handles_baseline": handle_baseline,
                "handles_final": handle_vals[-1] if handle_vals else None,
                "handles_growth": handle_growth,
                "shutdown_ms": shutdown_ms,
            },
            "samples": samples,
            "error_samples": stats["error_samples"],
        }

        failures: List[str] = []
        if stats["total_requests"] < 20:
            failures.append(f"too few requests completed ({stats['total_requests']})")
        if stats["http_errors"] > 0:
            failures.append(f"http_errors={stats['http_errors']} samples={stats['error_samples'][:3]}")
        if stats["assertion_errors"] > 0:
            failures.append(f"assertion_errors={stats['assertion_errors']} samples={stats['error_samples'][:3]}")
        if report["prom_traps"] > 0:
            failures.append(f"vm_traps={report['prom_traps']}")
        if report["prom_post_idle_conns"] > 2:
            failures.append(f"leaked active connections after client close: {report['prom_post_idle_conns']}")
        if rss_growth > args.max_rss_growth_mb:
            failures.append(f"RSS grew by {rss_growth}MB (> {args.max_rss_growth_mb}MB limit)")
        if handle_growth > args.max_handle_growth:
            failures.append(f"handles/FDs grew by {handle_growth} (> {args.max_handle_growth} limit)")

        if failures:
            report["ok"] = False
            report["failures"] = failures

        if args.report:
            Path(args.report).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        print("\n=== SOAK TEST SUMMARY ===")
        print(json.dumps({k: v for k, v in report.items() if k != "samples"}, indent=2, ensure_ascii=False))
        return 0 if report["ok"] else 1
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        shutil.rmtree(sandbox_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
