#!/usr/bin/env python3
"""Pillar 2: 4-Workload × 5-Language Bit-Exact Compute Performance Benchmark.

Compares identical, checksum-verified workloads on the exact same machine across:
  - Infal 0.57.0 (Cranelift JIT + FastVM)
  - Python 3.14.7
  - Node.js 24.19.0 (V8)
  - Go 1.27.4 (compiled native binary)
  - Rust 1.100.1 (`rustc -O`)

Protocol:
  - Input data generation occurs strictly outside timed compute loops in EVERY language.
  - Each timed sample executes an identical inner batch of `REPS` calls (eliminating Windows
    sub-millisecond timer quantization for Go/Rust) and reports per-call latency (`elapsed_ms / REPS`).
  - Every language executes 2 warmup batches + 15 timed samples inside a single process.
  - Bit-exact output checksum equality is asserted across all 5 languages before saving metrics.
  - `infal jit --json` metadata (`eligible`, `jitTier`) is recorded transparently for every workload.
"""
import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path


WARMUP = 2
ITERS = 15


def run_capture(cmd, cwd, timeout=180):
    p = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {cmd}\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}")
    return p.stdout


def parse_bench_lines(stdout: str):
    checksum = None
    times = []
    for ln in stdout.splitlines():
        s = ln.strip()
        if s.startswith("OUT>"):
            s = s[4:].strip()
        if s.startswith("RESULT:"):
            checksum = s.split(":", 1)[1].strip()
        elif s.startswith("MS:"):
            times.append(float(s.split(":", 1)[1].strip()))
    assert checksum is not None and len(times) == ITERS, f"Bad output:\n{stdout}"
    times_sorted = sorted(times)
    med = statistics.median(times_sorted)
    p95 = times_sorted[int(round(0.95 * (len(times_sorted) - 1)))]
    return checksum, round(med, 4), round(p95, 4), round(min(times_sorted), 4)


# ==============================================================================
# W1: SENSOR_200K (REPS = 10)
# ==============================================================================
W1_INFAL = r"""#底线：最大步数 200000000
#方法 扫描传感器，公开，纯函数，参数（数据: 列表<整数>，高阈: 整数，低阈: 整数），返回 整数
  #可变 告警数: 整数 = 0
  #可变 累计和: 整数 = 0
  #可变 峰值: 整数 = -1000000
  #令 n: 整数 = len(数据)
  #遍历 i 在 范围(0, n)
    #令 v: 整数 = 数据[i]
    #修改 累计和 += v
    #如果 v 大于 峰值
      #修改 峰值 = v
    #如果 v 大于 高阈 或 v 小于 低阈
      #递增 告警数
  #返回 告警数 * 1000000 + 峰值 + (累计和 % 997)

#可变 采样: 列表<整数> = []
#可变 seed: 整数 = 1234567
#遍历 i 在 范围(0, 200000)
  #修改 seed = (seed * 1103515245 + 12345) % 2147483647
  #令 val: 整数 = (seed % 1400) - 200
  #追加 采样，val

#可变 ans: 整数 = 0
#遍历 w 在 范围(0, 2)
  #修改 ans = 扫描传感器(采样, 950, 50)
#遍历 r 在 范围(0, 15)
  #令 t0: 整数 = rt.now_us()
  #遍历 k 在 范围(0, 10)
    #修改 ans = 扫描传感器(采样, 950, 50)
  #令 dt: 整数 = rt.now_us() - t0
  #打印 "MS:" + to_string(dt / 10000.0)
#打印 "RESULT:" + to_string(ans)
"""

W1_PY = r"""import time
def scan_sensor(data, hi, lo):
    alerts = 0; total = 0; peak = -1000000
    for v in data:
        total += v
        if v > peak: peak = v
        if v > hi or v < lo: alerts += 1
    rem = total % 997 if total >= 0 else -((-total) % 997)
    return alerts * 1000000 + peak + rem
data = []
seed = 1234567
for _ in range(200000):
    seed = (seed * 1103515245 + 12345) % 2147483647
    data.append((seed % 1400) - 200)
ans = 0
for _ in range(2): ans = scan_sensor(data, 950, 50)
for _ in range(15):
    t0 = time.perf_counter_ns()
    for _ in range(10): ans = scan_sensor(data, 950, 50)
    print(f"MS:{(time.perf_counter_ns()-t0)/1e7:.6f}")
print(f"RESULT:{ans}")
"""

W1_JS = r"""function scanSensor(data, hi, lo) {
  let alerts = 0, total = 0, peak = -1000000;
  for (let i = 0; i < data.length; i++) {
    const v = data[i];
    total += v;
    if (v > peak) peak = v;
    if (v > hi || v < lo) alerts++;
  }
  return alerts * 1000000 + peak + (total % 997);
}
const data = new Array(200000);
let seed = 1234567n;
for (let i = 0; i < 200000; i++) {
  seed = (seed * 1103515245n + 12345n) % 2147483647n;
  data[i] = Number(seed % 1400n) - 200;
}
let ans = 0;
for (let w = 0; w < 2; w++) ans = scanSensor(data, 950, 50);
for (let r = 0; r < 15; r++) {
  const t0 = process.hrtime.bigint();
  for (let k = 0; k < 10; k++) ans = scanSensor(data, 950, 50);
  console.log("MS:" + (Number(process.hrtime.bigint() - t0) / 1e7));
}
console.log("RESULT:" + ans);
"""

W1_GO = r"""package main
import ("fmt"; "time")
func scanSensor(data []int64, hi, lo int64) int64 {
	var alerts, total int64
	peak := int64(-1000000)
	for _, v := range data {
		total += v
		if v > peak { peak = v }
		if v > hi || v < lo { alerts++ }
	}
	return alerts*1000000 + peak + (total % 997)
}
func main() {
	data := make([]int64, 200000)
	var seed int64 = 1234567
	for i := range data {
		seed = (seed*1103515245 + 12345) % 2147483647
		data[i] = (seed % 1400) - 200
	}
	var ans int64
	for w := 0; w < 2; w++ { ans = scanSensor(data, 950, 50) }
	for r := 0; r < 15; r++ {
		t0 := time.Now()
		for k := 0; k < 10; k++ { ans = scanSensor(data, 950, 50) }
		fmt.Printf("MS:%.6f\n", float64(time.Since(t0).Nanoseconds())/1e7)
	}
	fmt.Printf("RESULT:%d\n", ans)
}
"""

W1_RS = r"""use std::time::Instant;
#[inline(never)]
fn scan_sensor(data: &[i64], hi: i64, lo: i64) -> i64 {
    let mut alerts: i64 = 0; let mut total: i64 = 0; let mut peak: i64 = -1000000;
    for &v in data {
        total += v;
        if v > peak { peak = v; }
        if v > hi || v < lo { alerts += 1; }
    }
    alerts * 1000000 + peak + (total % 997)
}
fn main() {
    let mut data = Vec::with_capacity(200000);
    let mut seed: i64 = 1234567;
    for _ in 0..200000 {
        seed = (seed * 1103515245 + 12345) % 2147483647;
        data.push((seed % 1400) - 200);
    }
    let mut ans = 0;
    for _ in 0..2 { ans = scan_sensor(std::hint::black_box(&data), 950, 50); }
    for _ in 0..15 {
        let t0 = Instant::now();
        for _ in 0..10 { ans = scan_sensor(std::hint::black_box(&data), 950, 50); }
        println!("MS:{:.6}", t0.elapsed().as_nanos() as f64 / 1e7);
    }
    println!("RESULT:{}", ans);
}
"""

# ==============================================================================
# W2: JOBS_32K (REPS = 40)
# ==============================================================================
W2_INFAL = r"""#底线：最大步数 200000000
#方法 审计工单，公开，纯函数，参数（时长: 列表<整数>，重试: 列表<整数>，级别: 列表<整数>），返回 整数
  #可变 超时数: 整数 = 0
  #可变 高危数: 整数 = 0
  #可变 加权分: 整数 = 0
  #令 n: 整数 = len(时长)
  #遍历 i 在 范围(0, n)
    #令 d: 整数 = 时长[i]
    #令 r: 整数 = 重试[i]
    #令 p: 整数 = 级别[i]
    #如果 d 大于 800
      #递增 超时数
    #如果 p 大于等于 3 且 r 大于等于 2
      #递增 高危数
    #修改 加权分 += d + r * 120 + p * 50
  #返回 超时数 * 100000 + 高危数 * 1000 + (加权分 % 997)

#可变 durs: 列表<整数> = []
#可变 retries: 列表<整数> = []
#可变 prios: 列表<整数> = []
#可变 seed: 整数 = 9876543
#遍历 i 在 范围(0, 32768)
  #修改 seed = (seed * 1103515245 + 12345) % 2147483647
  #追加 durs，(seed % 1200)
  #修改 seed = (seed * 1103515245 + 12345) % 2147483647
  #追加 retries，(seed % 5)
  #修改 seed = (seed * 1103515245 + 12345) % 2147483647
  #追加 prios，(seed % 4) + 1

#可变 ans: 整数 = 0
#遍历 w 在 范围(0, 2)
  #修改 ans = 审计工单(durs, retries, prios)
#遍历 r 在 范围(0, 15)
  #令 t0: 整数 = rt.now_us()
  #遍历 k 在 范围(0, 40)
    #修改 ans = 审计工单(durs, retries, prios)
  #令 dt: 整数 = rt.now_us() - t0
  #打印 "MS:" + to_string(dt / 40000.0)
#打印 "RESULT:" + to_string(ans)
"""

W2_PY = r"""import time
def audit_jobs(durs, retries, prios):
    slow = 0; crit = 0; score = 0
    for i in range(len(durs)):
        d = durs[i]; r = retries[i]; p = prios[i]
        if d > 800: slow += 1
        if p >= 3 and r >= 2: crit += 1
        score += d + r * 120 + p * 50
    return slow * 100000 + crit * 1000 + (score % 997)
durs, retries, prios = [], [], []
seed = 9876543
for _ in range(32768):
    seed = (seed * 1103515245 + 12345) % 2147483647; durs.append(seed % 1200)
    seed = (seed * 1103515245 + 12345) % 2147483647; retries.append(seed % 5)
    seed = (seed * 1103515245 + 12345) % 2147483647; prios.append((seed % 4) + 1)
ans = 0
for _ in range(2): ans = audit_jobs(durs, retries, prios)
for _ in range(15):
    t0 = time.perf_counter_ns()
    for _ in range(40): ans = audit_jobs(durs, retries, prios)
    print(f"MS:{(time.perf_counter_ns()-t0)/4e7:.6f}")
print(f"RESULT:{ans}")
"""

W2_JS = r"""function auditJobs(durs, retries, prios) {
  let slow = 0, crit = 0, score = 0;
  for (let i = 0; i < durs.length; i++) {
    const d = durs[i], r = retries[i], p = prios[i];
    if (d > 800) slow++;
    if (p >= 3 && r >= 2) crit++;
    score += d + r * 120 + p * 50;
  }
  return slow * 100000 + crit * 1000 + (score % 997);
}
const durs = new Array(32768), retries = new Array(32768), prios = new Array(32768);
let seed = 9876543n;
for (let i = 0; i < 32768; i++) {
  seed = (seed * 1103515245n + 12345n) % 2147483647n; durs[i] = Number(seed % 1200n);
  seed = (seed * 1103515245n + 12345n) % 2147483647n; retries[i] = Number(seed % 5n);
  seed = (seed * 1103515245n + 12345n) % 2147483647n; prios[i] = Number(seed % 4n) + 1;
}
let ans = 0;
for (let w = 0; w < 2; w++) ans = auditJobs(durs, retries, prios);
for (let r = 0; r < 15; r++) {
  const t0 = process.hrtime.bigint();
  for (let k = 0; k < 40; k++) ans = auditJobs(durs, retries, prios);
  console.log("MS:" + (Number(process.hrtime.bigint() - t0) / 4e7));
}
console.log("RESULT:" + ans);
"""

W2_GO = r"""package main
import ("fmt"; "time")
func auditJobs(durs, retries, prios []int64) int64 {
	var slow, crit, score int64
	for i := range durs {
		d, r, p := durs[i], retries[i], prios[i]
		if d > 800 { slow++ }
		if p >= 3 && r >= 2 { crit++ }
		score += d + r*120 + p*50
	}
	return slow*100000 + crit*1000 + (score % 997)
}
func main() {
	durs := make([]int64, 32768); retries := make([]int64, 32768); prios := make([]int64, 32768)
	var seed int64 = 9876543
	for i := 0; i < 32768; i++ {
		seed = (seed*1103515245 + 12345) % 2147483647; durs[i] = seed % 1200
		seed = (seed*1103515245 + 12345) % 2147483647; retries[i] = seed % 5
		seed = (seed*1103515245 + 12345) % 2147483647; prios[i] = (seed % 4) + 1
	}
	var ans int64
	for w := 0; w < 2; w++ { ans = auditJobs(durs, retries, prios) }
	for r := 0; r < 15; r++ {
		t0 := time.Now()
		for k := 0; k < 40; k++ { ans = auditJobs(durs, retries, prios) }
		fmt.Printf("MS:%.6f\n", float64(time.Since(t0).Nanoseconds())/4e7)
	}
	fmt.Printf("RESULT:%d\n", ans)
}
"""

W2_RS = r"""use std::time::Instant;
#[inline(never)]
fn audit_jobs(durs: &[i64], retries: &[i64], prios: &[i64]) -> i64 {
    let mut slow: i64 = 0; let mut crit: i64 = 0; let mut score: i64 = 0;
    for i in 0..durs.len() {
        let (d, r, p) = (durs[i], retries[i], prios[i]);
        if d > 800 { slow += 1; }
        if p >= 3 && r >= 2 { crit += 1; }
        score += d + r * 120 + p * 50;
    }
    slow * 100000 + crit * 1000 + (score % 997)
}
fn main() {
    let (mut durs, mut retries, mut prios) = (Vec::with_capacity(32768), Vec::with_capacity(32768), Vec::with_capacity(32768));
    let mut seed: i64 = 9876543;
    for _ in 0..32768 {
        seed = (seed * 1103515245 + 12345) % 2147483647; durs.push(seed % 1200);
        seed = (seed * 1103515245 + 12345) % 2147483647; retries.push(seed % 5);
        seed = (seed * 1103515245 + 12345) % 2147483647; prios.push((seed % 4) + 1);
    }
    let mut ans = 0;
    for _ in 0..2 { ans = audit_jobs(std::hint::black_box(&durs), &retries, &prios); }
    for _ in 0..15 {
        let t0 = Instant::now();
        for _ in 0..40 { ans = audit_jobs(std::hint::black_box(&durs), &retries, &prios); }
        println!("MS:{:.6}", t0.elapsed().as_nanos() as f64 / 4e7);
    }
    println!("RESULT:{}", ans);
}
"""

# ==============================================================================
# W3: ORDERS_8K (REPS = 100) — Columnar Record-List JIT (`List<Map>`)
# ==============================================================================
W3_INFAL = r"""#底线：最大步数 200000000
#方法 核对订单，公开，纯函数，参数（订单列表: 列表<字典<文本, 任意>>，模式: 整数），返回 字典<文本, 任意>
  #可变 matchedCount = 0
  #可变 underpaidCount = 0
  #可变 overpaidCount = 0
  #可变 voidCount = 0
  #可变 invalidCount = 0
  #可变 shortfallCents = 0
  #可变 excessCents = 0
  #可变 totalPaidCents = 0
  #可变 totalFeeCents = 0
  #令 n = 长度(订单列表)
  #遍历 i 在 范围(0, n)
    #令 行 = 订单列表[i]
    #令 状态 = 行["status"]
    #如果 状态 == "void"
      #递增 voidCount
      #继续
    #令 应付 = 行["expected_cents"]
    #令 实付 = 行["paid_cents"]
    #令 手续费 = 行["fee_cents"]
    #如果 应付 <= 0 || 实付 < 0 || 手续费 < 0
      #递增 invalidCount
      #继续
    #修改 totalPaidCents += 实付
    #修改 totalFeeCents += 手续费
    #令 差额 = 实付 - 应付
    #如果 差额 == 0
      #递增 matchedCount
    #否则如果 差额 < 0
      #递增 underpaidCount
      #修改 shortfallCents += (0 - 差额)
    #否则
      #递增 overpaidCount
      #修改 excessCents += 差额
  #返回 {"matchedCount": matchedCount, "underpaidCount": underpaidCount, "overpaidCount": overpaidCount, "voidCount": voidCount, "invalidCount": invalidCount, "shortfallCents": shortfallCents, "excessCents": excessCents, "totalPaidCents": totalPaidCents, "totalFeeCents": totalFeeCents}

#可变 rows: 列表<字典<文本, 任意>> = []
#遍历 i 在 范围(0, 8000)
  #令 m: 整数 = i % 10
  #可变 exp: 整数 = 1000 + (i % 50) * 100
  #令 fee: 整数 = 30 + (i % 7) * 5
  #如果 m == 0
    #追加 rows，{"status": "void", "expected_cents": exp, "paid_cents": 0, "fee_cents": 0}
  #否则如果 m == 1
    #追加 rows，{"status": "paid", "expected_cents": exp, "paid_cents": exp - 250, "fee_cents": fee}
  #否则如果 m == 2
    #追加 rows，{"status": "paid", "expected_cents": exp, "paid_cents": exp + 150, "fee_cents": fee}
  #否则
    #追加 rows，{"status": "paid", "expected_cents": exp, "paid_cents": exp, "fee_cents": fee}

#可变 res: 字典<文本, 任意> = {}
#遍历 w 在 范围(0, 2)
  #修改 res = 核对订单(rows, 1)
#遍历 r 在 范围(0, 15)
  #令 t0: 整数 = rt.now_us()
  #遍历 k 在 范围(0, 100)
    #修改 res = 核对订单(rows, 1)
  #令 dt: 整数 = rt.now_us() - t0
  #打印 "MS:" + to_string(dt / 100000.0)
#打印 "RESULT:" + to_string(res["matchedCount"]) + ":" + to_string(res["underpaidCount"]) + ":" + to_string(res["overpaidCount"]) + ":" + to_string(res["voidCount"]) + ":" + to_string(res["shortfallCents"]) + ":" + to_string(res["totalPaidCents"])
"""

W3_PY = r"""import time
def reconcile(rows):
    matched = under = over = void = inv = shortfall = excess = total_paid = total_fee = 0
    for row in rows:
        if row["status"] == "void":
            void += 1; continue
        exp = row["expected_cents"]; paid = row["paid_cents"]; fee = row["fee_cents"]
        if exp <= 0 or paid < 0 or fee < 0:
            inv += 1; continue
        total_paid += paid; total_fee += fee
        diff = paid - exp
        if diff == 0: matched += 1
        elif diff < 0: under += 1; shortfall += -diff
        else: over += 1; excess += diff
    return (matched, under, over, void, shortfall, total_paid)
rows = []
for i in range(8000):
    m = i % 10; exp = 1000 + (i % 50) * 100; fee = 30 + (i % 7) * 5
    if m == 0: rows.append({"status": "void", "expected_cents": exp, "paid_cents": 0, "fee_cents": 0})
    elif m == 1: rows.append({"status": "paid", "expected_cents": exp, "paid_cents": exp - 250, "fee_cents": fee})
    elif m == 2: rows.append({"status": "paid", "expected_cents": exp, "paid_cents": exp + 150, "fee_cents": fee})
    else: rows.append({"status": "paid", "expected_cents": exp, "paid_cents": exp, "fee_cents": fee})
res = None
for _ in range(2): res = reconcile(rows)
for _ in range(15):
    t0 = time.perf_counter_ns()
    for _ in range(100): res = reconcile(rows)
    print(f"MS:{(time.perf_counter_ns()-t0)/1e8:.6f}")
print("RESULT:" + ":".join(str(x) for x in res))
"""

W3_JS = r"""function reconcile(rows) {
  let matched=0, under=0, over=0, voidC=0, inv=0, shortfall=0, excess=0, totalPaid=0, totalFee=0;
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    if (row.status === "void") { voidC++; continue; }
    const exp = row.expected_cents, paid = row.paid_cents, fee = row.fee_cents;
    if (exp <= 0 || paid < 0 || fee < 0) { inv++; continue; }
    totalPaid += paid; totalFee += fee;
    const diff = paid - exp;
    if (diff === 0) matched++;
    else if (diff < 0) { under++; shortfall += -diff; }
    else { over++; excess += diff; }
  }
  return `${matched}:${under}:${over}:${voidC}:${shortfall}:${totalPaid}`;
}
const rows = new Array(8000);
for (let i = 0; i < 8000; i++) {
  const m = i % 10, exp = 1000 + (i % 50) * 100, fee = 30 + (i % 7) * 5;
  if (m === 0) rows[i] = { status: "void", expected_cents: exp, paid_cents: 0, fee_cents: 0 };
  else if (m === 1) rows[i] = { status: "paid", expected_cents: exp, paid_cents: exp - 250, fee_cents: fee };
  else if (m === 2) rows[i] = { status: "paid", expected_cents: exp, paid_cents: exp + 150, fee_cents: fee };
  else rows[i] = { status: "paid", expected_cents: exp, paid_cents: exp, fee_cents: fee };
}
let res = "";
for (let w = 0; w < 2; w++) res = reconcile(rows);
for (let r = 0; r < 15; r++) {
  const t0 = process.hrtime.bigint();
  for (let k = 0; k < 100; k++) res = reconcile(rows);
  console.log("MS:" + (Number(process.hrtime.bigint() - t0) / 1e8));
}
console.log("RESULT:" + res);
"""

W3_GO = r"""package main
import ("fmt"; "time")
type Order struct { Status string; Expected, Paid, Fee int64 }
func reconcile(rows []Order) (int64, int64, int64, int64, int64, int64) {
	var matched, under, over, voidC, inv, shortfall, excess, totalPaid, totalFee int64
	for i := range rows {
		r := &rows[i]
		if r.Status == "void" { voidC++; continue }
		if r.Expected <= 0 || r.Paid < 0 || r.Fee < 0 { inv++; continue }
		totalPaid += r.Paid; totalFee += r.Fee
		diff := r.Paid - r.Expected
		if diff == 0 { matched++ } else if diff < 0 { under++; shortfall += -diff } else { over++; excess += diff }
	}
	_ = inv; _ = excess; _ = totalFee
	return matched, under, over, voidC, shortfall, totalPaid
}
func main() {
	rows := make([]Order, 8000)
	for i := 0; i < 8000; i++ {
		m := i % 10; exp := int64(1000 + (i%50)*100); fee := int64(30 + (i%7)*5)
		switch m {
		case 0: rows[i] = Order{"void", exp, 0, 0}
		case 1: rows[i] = Order{"paid", exp, exp - 250, fee}
		case 2: rows[i] = Order{"paid", exp, exp + 150, fee}
		default: rows[i] = Order{"paid", exp, exp, fee}
		}
	}
	var a, b, c, d, e, f int64
	for w := 0; w < 2; w++ { a, b, c, d, e, f = reconcile(rows) }
	for r := 0; r < 15; r++ {
		t0 := time.Now()
		for k := 0; k < 100; k++ { a, b, c, d, e, f = reconcile(rows) }
		fmt.Printf("MS:%.6f\n", float64(time.Since(t0).Nanoseconds())/1e8)
	}
	fmt.Printf("RESULT:%d:%d:%d:%d:%d:%d\n", a, b, c, d, e, f)
}
"""

W3_RS = r"""use std::time::Instant;
struct Order { status: &'static str, expected: i64, paid: i64, fee: i64 }
#[inline(never)]
fn reconcile(rows: &[Order]) -> (i64, i64, i64, i64, i64, i64) {
    let (mut matched, mut under, mut over, mut void_c, mut inv, mut shortfall, mut excess, mut total_paid, mut total_fee) = (0i64,0,0,0,0,0,0,0,0);
    for r in rows {
        if r.status == "void" { void_c += 1; continue; }
        if r.expected <= 0 || r.paid < 0 || r.fee < 0 { inv += 1; continue; }
        total_paid += r.paid; total_fee += r.fee;
        let diff = r.paid - r.expected;
        if diff == 0 { matched += 1; } else if diff < 0 { under += 1; shortfall += -diff; } else { over += 1; excess += diff; }
    }
    let _ = (inv, excess, total_fee);
    (matched, under, over, void_c, shortfall, total_paid)
}
fn main() {
    let mut rows = Vec::with_capacity(8000);
    for i in 0..8000i64 {
        let m = i % 10; let exp = 1000 + (i % 50) * 100; let fee = 30 + (i % 7) * 5;
        rows.push(match m {
            0 => Order { status: "void", expected: exp, paid: 0, fee: 0 },
            1 => Order { status: "paid", expected: exp, paid: exp - 250, fee },
            2 => Order { status: "paid", expected: exp, paid: exp + 150, fee },
            _ => Order { status: "paid", expected: exp, paid: exp, fee },
        });
    }
    let mut res = (0,0,0,0,0,0);
    for _ in 0..2 { res = reconcile(std::hint::black_box(&rows)); }
    for _ in 0..15 {
        let t0 = Instant::now();
        for _ in 0..100 { res = reconcile(std::hint::black_box(&rows)); }
        println!("MS:{:.6}", t0.elapsed().as_nanos() as f64 / 1e8);
    }
    println!("RESULT:{}:{}:{}:{}:{}:{}", res.0, res.1, res.2, res.3, res.4, res.5);
}
"""

# ==============================================================================
# W4: PATROL_DP_9 (REPS = 20) — Non-JIT FastVM Honest Baseline (Subset DP)
# ==============================================================================
W4_INFAL = r"""#底线：最大步数 200000000
#方法 规划九目标，公开，纯函数，参数（距离矩阵: 列表<整数>，起始耗电: 列表<整数>，返航耗电: 列表<整数>，电池上限: 整数），返回 整数
  #令 k: 整数 = 9
  #令 states: 整数 = 512
  #令 inf: 整数 = 999999
  #可变 dp: 列表<整数> = []
  #遍历 idx 在 范围(0, 4608)
    #追加 dp，inf
  #可变 pow2: 列表<整数> = [1, 2, 4, 8, 16, 32, 64, 128, 256]
  #遍历 j 在 范围(0, k)
    #令 c: 整数 = 起始耗电[j]
    #如果 c 小于等于 电池上限
      #修改 dp[pow2[j] * 9 + j] = c
  #可变 best: 整数 = 0
  #遍历 mask 在 范围(1, states)
    #可变 bits: 整数 = 0
    #遍历 b 在 范围(0, k)
      #如果 idiv(mask, pow2[b]) % 2 等于 1
        #递增 bits
    #遍历 u 在 范围(0, k)
      #令 cur: 整数 = dp[mask * 9 + u]
      #如果 cur 大于等于 inf
        #继续
      #如果 cur + 返航耗电[u] 小于等于 电池上限
        #令 score: 整数 = bits * 10000 + (电池上限 - cur - 返航耗电[u])
        #如果 score 大于 best
          #修改 best = score
      #遍历 v 在 范围(0, k)
        #如果 idiv(mask, pow2[v]) % 2 等于 0
          #令 nxt: 整数 = cur + 距离矩阵[u * 9 + v]
          #如果 nxt 小于等于 电池上限
            #令 nmask: 整数 = mask + pow2[v]
            #令 pos: 整数 = nmask * 9 + v
            #如果 nxt 小于 dp[pos]
              #修改 dp[pos] = nxt
  #返回 best

#令 start_c: 列表<整数> = [12, 18, 9, 22, 15, 11, 25, 14, 19]
#令 ret_c: 列表<整数> = [13, 17, 10, 21, 16, 12, 24, 15, 18]
#可变 dist: 列表<整数> = []
#遍历 u 在 范围(0, 9)
  #遍历 v 在 范围(0, 9)
    #如果 u 等于 v
      #追加 dist，0
    #否则
      #追加 dist，7 + ((u * 5 + v * 3 + 2) % 14)

#可变 ans: 整数 = 0
#遍历 w 在 范围(0, 2)
  #修改 ans = 规划九目标(dist, start_c, ret_c, 110)
#遍历 r 在 范围(0, 15)
  #令 t0: 整数 = rt.now_us()
  #遍历 rep 在 范围(0, 20)
    #修改 ans = 规划九目标(dist, start_c, ret_c, 110)
  #令 dt: 整数 = rt.now_us() - t0
  #打印 "MS:" + to_string(dt / 20000.0)
#打印 "RESULT:" + to_string(ans)
"""

W4_PY = r"""import time
def plan9(dist, start_c, ret_c, cap):
    k = 9; states = 512; inf = 999999
    dp = [inf] * 4608
    pow2 = [1, 2, 4, 8, 16, 32, 64, 128, 256]
    for j in range(k):
        if start_c[j] <= cap: dp[pow2[j]*9 + j] = start_c[j]
    best = 0
    for mask in range(1, states):
        bits = 0
        for b in range(k):
            if (mask // pow2[b]) % 2 == 1: bits += 1
        for u in range(k):
            cur = dp[mask*9 + u]
            if cur >= inf: continue
            if cur + ret_c[u] <= cap:
                sc = bits * 10000 + (cap - cur - ret_c[u])
                if sc > best: best = sc
            for v in range(k):
                if (mask // pow2[v]) % 2 == 0:
                    nxt = cur + dist[u*9 + v]
                    if nxt <= cap:
                        pos = (mask + pow2[v])*9 + v
                        if nxt < dp[pos]: dp[pos] = nxt
    return best
start_c = [12, 18, 9, 22, 15, 11, 25, 14, 19]
ret_c = [13, 17, 10, 21, 16, 12, 24, 15, 18]
dist = [0 if u == v else 7 + ((u*5 + v*3 + 2) % 14) for u in range(9) for v in range(9)]
ans = 0
for _ in range(2): ans = plan9(dist, start_c, ret_c, 110)
for _ in range(15):
    t0 = time.perf_counter_ns()
    for _ in range(20): ans = plan9(dist, start_c, ret_c, 110)
    print(f"MS:{(time.perf_counter_ns()-t0)/2e7:.6f}")
print(f"RESULT:{ans}")
"""

W4_JS = r"""function plan9(dist, startC, retC, cap) {
  const k = 9, states = 512, inf = 999999;
  const dp = new Array(4608).fill(inf);
  const pow2 = [1, 2, 4, 8, 16, 32, 64, 128, 256];
  for (let j = 0; j < k; j++) if (startC[j] <= cap) dp[pow2[j]*9 + j] = startC[j];
  let best = 0;
  for (let mask = 1; mask < states; mask++) {
    let bits = 0;
    for (let b = 0; b < k; b++) if (Math.trunc(mask / pow2[b]) % 2 === 1) bits++;
    for (let u = 0; u < k; u++) {
      const cur = dp[mask*9 + u];
      if (cur >= inf) continue;
      if (cur + retC[u] <= cap) {
        const sc = bits * 10000 + (cap - cur - retC[u]);
        if (sc > best) best = sc;
      }
      for (let v = 0; v < k; v++) {
        if (Math.trunc(mask / pow2[v]) % 2 === 0) {
          const nxt = cur + dist[u*9 + v];
          if (nxt <= cap) {
            const pos = (mask + pow2[v])*9 + v;
            if (nxt < dp[pos]) dp[pos] = nxt;
          }
        }
      }
    }
  }
  return best;
}
const startC = [12, 18, 9, 22, 15, 11, 25, 14, 19];
const retC = [13, 17, 10, 21, 16, 12, 24, 15, 18];
const dist = [];
for (let u = 0; u < 9; u++) for (let v = 0; v < 9; v++) dist.push(u === v ? 0 : 7 + ((u*5 + v*3 + 2) % 14));
let ans = 0;
for (let w = 0; w < 2; w++) ans = plan9(dist, startC, retC, 110);
for (let r = 0; r < 15; r++) {
  const t0 = process.hrtime.bigint();
  for (let rep = 0; rep < 20; rep++) ans = plan9(dist, startC, retC, 110);
  console.log("MS:" + (Number(process.hrtime.bigint() - t0) / 2e7));
}
console.log("RESULT:" + ans);
"""

W4_GO = r"""package main
import ("fmt"; "time")
func plan9(dist, startC, retC []int64, cap int64) int64 {
	const k, states, inf = 9, 512, 999999
	dp := make([]int64, 4608)
	for i := range dp { dp[i] = inf }
	pow2 := [9]int{1, 2, 4, 8, 16, 32, 64, 128, 256}
	for j := 0; j < k; j++ { if startC[j] <= cap { dp[pow2[j]*9+j] = startC[j] } }
	var best int64
	for mask := 1; mask < states; mask++ {
		var bits int64
		for b := 0; b < k; b++ { if (mask/pow2[b])%2 == 1 { bits++ } }
		for u := 0; u < k; u++ {
			cur := dp[mask*9+u]
			if cur >= inf { continue }
			if cur+retC[u] <= cap {
				sc := bits*10000 + (cap - cur - retC[u])
				if sc > best { best = sc }
			}
			for v := 0; v < k; v++ {
				if (mask/pow2[v])%2 == 0 {
					nxt := cur + dist[u*9+v]
					if nxt <= cap {
						pos := (mask+pow2[v])*9 + v
						if nxt < dp[pos] { dp[pos] = nxt }
					}
				}
			}
		}
	}
	return best
}
func main() {
	startC := []int64{12, 18, 9, 22, 15, 11, 25, 14, 19}
	retC := []int64{13, 17, 10, 21, 16, 12, 24, 15, 18}
	dist := make([]int64, 81)
	for u := 0; u < 9; u++ { for v := 0; v < 9; v++ { if u != v { dist[u*9+v] = int64(7 + ((u*5+v*3+2)%14)) } } }
	var ans int64
	for w := 0; w < 2; w++ { ans = plan9(dist, startC, retC, 110) }
	for r := 0; r < 15; r++ {
		t0 := time.Now()
		for rep := 0; rep < 20; rep++ { ans = plan9(dist, startC, retC, 110) }
		fmt.Printf("MS:%.6f\n", float64(time.Since(t0).Nanoseconds())/2e7)
	}
	fmt.Printf("RESULT:%d\n", ans)
}
"""

W4_RS = r"""use std::time::Instant;
#[inline(never)]
fn plan9(dist: &[i64], start_c: &[i64], ret_c: &[i64], cap: i64) -> i64 {
    let (k, states, inf) = (9usize, 512usize, 999999i64);
    let mut dp = vec![inf; 4608];
    let pow2 = [1usize, 2, 4, 8, 16, 32, 64, 128, 256];
    for j in 0..k { if start_c[j] <= cap { dp[pow2[j]*9 + j] = start_c[j]; } }
    let mut best: i64 = 0;
    for mask in 1..states {
        let mut bits: i64 = 0;
        for b in 0..k { if (mask / pow2[b]) % 2 == 1 { bits += 1; } }
        for u in 0..k {
            let cur = dp[mask*9 + u];
            if cur >= inf { continue; }
            if cur + ret_c[u] <= cap {
                let sc = bits * 10000 + (cap - cur - ret_c[u]);
                if sc > best { best = sc; }
            }
            for v in 0..k {
                if (mask / pow2[v]) % 2 == 0 {
                    let nxt = cur + dist[u*9 + v];
                    if nxt <= cap {
                        let pos = (mask + pow2[v])*9 + v;
                        if nxt < dp[pos] { dp[pos] = nxt; }
                    }
                }
            }
        }
    }
    best
}
fn main() {
    let start_c = [12i64, 18, 9, 22, 15, 11, 25, 14, 19];
    let ret_c = [13i64, 17, 10, 21, 16, 12, 24, 15, 18];
    let mut dist = vec![0i64; 81];
    for u in 0..9 { for v in 0..9 { if u != v { dist[u*9 + v] = 7 + (((u*5 + v*3 + 2) % 14) as i64); } } }
    let mut ans = 0;
    for _ in 0..2 { ans = plan9(std::hint::black_box(&dist), &start_c, &ret_c, 110); }
    for _ in 0..15 {
        let t0 = Instant::now();
        for _ in 0..20 { ans = plan9(std::hint::black_box(&dist), &start_c, &ret_c, 110); }
        println!("MS:{:.6}", t0.elapsed().as_nanos() as f64 / 2e7);
    }
    println!("RESULT:{}", ans);
}
"""


WORKLOADS = [
    ("W1_SENSOR_200K", "200,000-Point Sensor Anomaly Scan", 10, W1_INFAL, W1_PY, W1_JS, W1_GO, W1_RS),
    ("W2_JOBS_32K", "32,768 Multi-Slice Job Audit", 40, W2_INFAL, W2_PY, W2_JS, W2_GO, W2_RS),
    ("W3_ORDERS_8K", "8,000-Row Structured Order Reconciliation (List<Map>)", 100, W3_INFAL, W3_PY, W3_JS, W3_GO, W3_RS),
    ("W4_PATROL_DP_9", "9-Target Subset-DP Robot Patrol Planning (non-JIT FastVM baseline)", 20, W4_INFAL, W4_PY, W4_JS, W4_GO, W4_RS),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infal", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    infal_exe = Path(args.infal).resolve()

    rows = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for wid, title, reps, s_inf, s_py, s_js, s_go, s_rs in WORKLOADS:
            wd = root / wid; wd.mkdir()
            (wd / "w.infal").write_text(s_inf, encoding="utf-8")
            (wd / "w.py").write_text(s_py, encoding="utf-8")
            (wd / "w.js").write_text(s_js, encoding="utf-8")
            gd = wd / "go"; gd.mkdir()
            (gd / "go.mod").write_text("module wbench\n\ngo 1.24\n", encoding="utf-8")
            (gd / "main.go").write_text(s_go, encoding="utf-8")
            run_capture(["go", "build", "-o", str(gd / "w_go.exe"), "."], gd)
            (wd / "w.rs").write_text(s_rs, encoding="utf-8")
            run_capture(["rustc", "-O", "w.rs", "-o", str(wd / "w_rs.exe")], wd)

            jit_out = run_capture([str(infal_exe), "jit", "w.infal", "--json"], wd)
            jit_info = json.loads(jit_out.strip().splitlines()[-1])
            jit_tier = None
            for d in jit_info.get("jitDiagnostics", []):
                if d.get("eligible"):
                    jit_tier = d.get("jitTier")
                    break

            targets = [
                ("Infal 0.57", [str(infal_exe), "run", "w.infal", "--no-ai"], wd),
                ("Python 3.14", [sys.executable, "w.py"], wd),
                ("Node.js 24 (V8)", ["node", "w.js"], wd),
                ("Go 1.27", [str(gd / "w_go.exe")], gd),
                ("Rust 1.100 (-O)", [str(wd / "w_rs.exe")], wd),
            ]
            metrics = {}
            checksums = {}
            for name, cmd, cwd in targets:
                out = run_capture(cmd, cwd)
                chk, med, p95, mn = parse_bench_lines(out)
                checksums[name] = chk
                metrics[name] = {"medianMs": med, "p95Ms": p95, "minMs": mn, "checksum": chk}
            uniq = set(checksums.values())
            assert len(uniq) == 1, f"[{wid}] Checksum mismatch across languages: {checksums}"
            py_med = metrics["Python 3.14"]["medianMs"]
            js_med = metrics["Node.js 24 (V8)"]["medianMs"]
            inf_med = metrics["Infal 0.57"]["medianMs"]
            summary = {
                "id": wid,
                "title": title,
                "batchReps": reps,
                "jitTier": jit_tier or "FastVM (interpreted)",
                "checksum": next(iter(uniq)),
                "warmup": WARMUP,
                "iters": ITERS,
                "metrics": metrics,
                "speedupVsPython": round(py_med / inf_med, 2) if inf_med > 0 else 0,
                "speedupVsNode": round(js_med / inf_med, 2) if inf_med > 0 else 0,
            }
            rows.append(summary)
            print(
                f"[{wid}] ({summary['jitTier']}) checksum={summary['checksum']} | "
                f"Infal={inf_med:.4f}ms | Py={py_med:.4f}ms ({summary['speedupVsPython']}x) | "
                f"Node={js_med:.4f}ms ({summary['speedupVsNode']}x) | "
                f"Go={metrics['Go 1.27']['medianMs']:.4f}ms | Rust={metrics['Rust 1.100 (-O)']['medianMs']:.4f}ms",
                flush=True,
            )

    payload = {
        "pillar": "Pillar 2: 4-Workload x 5-Language Bit-Exact Compute Performance",
        "os": platform.platform(),
        "cpu": platform.processor(),
        "cores": os.cpu_count(),
        "binarySizeMB": round(infal_exe.stat().st_size / (1024 * 1024), 2),
        "workloads": rows,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
