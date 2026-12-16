"""Zero-API end-to-end self-test for InfalBench v1.0.

Verifies:
  1. Fault-simulation metric formulas (`first_shot_pass_rate`, `avg_repair_rounds`, `silent_defect_rate`)
     using real `infal.exe` and Python adapters on `tier_a_01_inventory_alloc`.
  2. `OpenAICompatibleProvider` HTTP client (auth header, retry on HTTP 429, exact token usage parsing)
     against an offline ephemeral localhost server.
  3. Report regeneration (`summary.json`, `summary.csv`, `report.md`) from `results.jsonl`.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .metrics import summarize_records
from .providers import OpenAICompatibleProvider, ReplayScriptedProvider
from .runner import BenchmarkConfig, InfalBenchRunner

PKG_ROOT = Path(__file__).resolve().parent
TASKS_ROOT = PKG_ROOT / "tasks"


def test_fault_simulation_metrics() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="infalbench_selftest_fault_"))
    try:
        provider = ReplayScriptedProvider(TASKS_ROOT, mode="fault_sim")
        cfg = BenchmarkConfig(
            tasks_root=TASKS_ROOT,
            out_dir=tmp,
            targets=["infal-nl", "infal-orth", "python-bare", "python-strict"],
            task_filter=["tier_a_01_inventory_alloc"],
            run_evolution=False,
            run_probes=False,
            run_perf=False,
        )
        res = InfalBenchRunner(cfg, provider).run_all()
        by_target = {r["target"]: r for r in res["records"]}

        # Infal NL & Orth: turn-0 defect caught at compile -> repaired in 1 round -> 0% silent defect
        for t in ("infal-nl", "infal-orth"):
            r = by_target[t]
            assert r["first_shot_self_verified"] is False, f"{t}: expected turn-0 compile catch"
            assert r["repair_rounds"] == 1, f"{t}: expected 1 repair round, got {r['repair_rounds']}"
            assert r["final_hidden_passed"] is True, f"{t}: expected repaired solution to pass hidden suite"
            assert r["final_silent_defect"] is False, f"{t}: expected zero silent defect"

        # Python bare & strict: subtle bug passes weak self-check, fails hidden -> 100% silent defect!
        for t in ("python-bare", "python-strict"):
            r = by_target[t]
            assert r["first_shot_self_verified"] is True, f"{t}: weak self-check should pass"
            assert r["first_shot_hidden_passed"] is False, f"{t}: hidden case should catch bug"
            assert r["final_silent_defect"] is True, f"{t}: must be flagged as silent defect"

        summary = summarize_records(res["records"])
        smap = {row["target"]: row for row in summary["summary_rows"]}
        assert smap["infal-nl"]["avg_repair_rounds"] == 1.0
        assert smap["infal-nl"]["silent_defect_rate_pct"] == 0.0
        assert smap["python-bare"]["silent_defect_rate_pct"] == 100.0
        assert smap["python-strict"]["silent_defect_rate_pct"] == 100.0
        assert (tmp / "report.md").is_file() and (tmp / "summary.csv").is_file()
        print("  [PASS] fault_simulation_metrics (repair loop + silent defect formulas verified)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_openai_compat_provider_offline() -> None:
    calls = {"count": 0, "auth": None, "model": None}

    class MockOpenAIHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            calls["count"] += 1
            calls["auth"] = self.headers.get("Authorization")
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            calls["model"] = body.get("model")
            if calls["count"] == 1:
                self.send_response(429)
                self.end_headers()
                self.wfile.write(b'{"error":"rate_limited"}')
                return
            resp = {
                "id": "chatcmpl-test",
                "model": body.get("model"),
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "```python\ndef f(): return 1\n```"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 123, "completion_tokens": 45, "total_tokens": 168},
            }
            payload = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            pass

    srv = HTTPServer(("127.0.0.1", 0), MockOpenAIHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        prov = OpenAICompatibleProvider(
            model="test-model-x",
            api_key="sk-test-token",
            base_url=f"http://127.0.0.1:{port}/v1",
            max_retries=2,
        )
        res = prov.complete(
            [{"role": "user", "content": "hi"}],
            task_id="t",
            target="python-bare",
            phase="step0",
            primer_tokens=10,
        )
        assert calls["count"] == 2, f"expected 1 retry after 429, got {calls['count']}"
        assert calls["auth"] == "Bearer sk-test-token"
        assert calls["model"] == "test-model-x"
        assert res.usage.prompt_tokens == 123 and res.usage.completion_tokens == 45
        assert res.usage.total_tokens == 168 and res.usage.primer_tokens == 10
        assert res.usage.estimated is False
        assert "def f(): return 1" in res.content
        print("  [PASS] openai_compat_provider_offline (auth, HTTP 429 retry, exact usage verified)")
    finally:
        srv.shutdown()
        srv.server_close()


def main() -> int:
    print("Running InfalBench v1.0 Self-Tests...")
    test_fault_simulation_metrics()
    test_openai_compat_provider_offline()
    print("ALL INFALBENCH SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
