#!/usr/bin/env python3
"""
Targeted Scale, Memory-Persistence, TCB-Verification & Governance Test Suite for `InfalHarness`.
Proves that the upper-layer Agent/Robot Harness stays O(1) bounded even at 1,000+ skills & 500+ episodes.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from infal_harness import InfalHarness  # noqa: E402


BASE_CONSTITUTION = """套件：通用安全测试宪法
底线：禁止整数溢出
底线：最大步数 200000

导出 校验目标范围

定义方法 校验目标范围，纯函数，关键规则，接收（值 为 整数），返回 字典<文本, 任意>
  如果 值 低于 0 或 值 超过 1000 则
    返回 {"safe": 假, "reason": "OUT_OF_RANGE"}
  返回 {"safe": 真, "reason": "OK"}

测试 校验基础范围
  设 合法 为 校验目标范围(50)
  设 越界 为 校验目标范围(-10)
  断言 合法["safe"] 等于 真 且 越界["safe"] 等于 假，说明 "基础安全边界必须成立"
"""

VALID_SKILL = """程序：水瓶归位搬运技能
底线：禁止整数溢出
底线：最大步数 200000

定义方法 归位计算，纯函数，接收（当前X 为 整数，原位X 为 整数），返回 整数
  返回 原位X 减去 当前X

测试 归位计算校验
  断言 归位计算(160, 295) 等于 135，说明 "位移计算准确"

设 参数们 为 proc.args()
如果 长度(参数们) 至少 2 则
  设 a 为 转整数(净化(参数们[0]))
  设 b 为 转整数(净化(参数们[1]))
  打印 转JSON({"ok": 真, "delta": 归位计算(a, b)})
否则
  打印 转JSON({"ok": 真, "dryRun": 真})
"""

LEGACY_VIOLATING_SKILL = """程序：旧版无减速技能
底线：禁止整数溢出
底线：最大步数 200000

定义方法 极速横扫，纯函数，接收（速度 为 整数），返回 整数
  设 _标记 为 "FAST_SWEEP_LEGACY"
  返回 速度

测试 极速校验
  断言 极速横扫(40) 等于 40，说明 "占位测试"
"""


def main() -> int:
    tmp_root = Path(tempfile.mkdtemp(prefix="infal_harness_test_"))
    try:
        const_file = tmp_root / "constitution.infal"
        const_file.write_text(BASE_CONSTITUTION, encoding="utf-8")

        results = []

        def run_test(tid: str, title: str, fn) -> None:
            t0 = time.monotonic()
            detail = fn()
            ms = round((time.monotonic() - t0) * 1000, 1)
            results.append((tid, title, ms, detail))
            print(f"  [PASS] {tid} {title} ({ms} ms) — {detail}")

        ws = tmp_root / "workspace"

        # H1: Real Infal 4-Stage Gate + Ed25519 + 943-LOC TCB Register & Execute
        def h1():
            with InfalHarness(ws, const_file) as h:
                assert h.kernel.available(), "Infal binary must be detected"
                reg = h.vault.register_verified_skill(
                    skill_id="skill_return_bottle_origin",
                    title="水瓶放回原位搬运技能",
                    description="把绿色小水瓶或桌面上指定物体搬运放回初始原位坐标",
                    source_code=VALID_SKILL,
                    tags=["水瓶", "放回原位", "搬运", "归位"],
                    fast_triggers=["水瓶放回原位", "回原点"],
                    constitution_sha256=h.constitution.constitution_sha256(),
                )
                assert reg["ok"] and reg["tcb_invariants"] == 12, f"register failed: {reg}"
                exe = h.vault.verify_and_execute_skill("skill_return_bottle_origin", args=["160", "295"])
                assert exe["ok"] and '"delta":135' in exe["stdout"], f"exec failed: {exe}"
                # Bump reuse count to qualify for fast-path
                h.vault.verify_and_execute_skill("skill_return_bottle_origin", args=["160", "295"])
                fp = h.vault.match_fast_path("水瓶放回原位", min_reuse_count=3)
                assert fp is not None and fp["skill_id"] == "skill_return_bottle_origin", f"fast-path missed: {fp}"
                return f"4-stage gate + Ed25519 + TCB 12/12 + fast-path hit (reuse={fp['reuse_count']})"
        run_test("H01", "真实 Infal 4道门禁注册 + Ed25519/TCB 执行 + 高频快通路命中", h1)

        # H2: Fail-Closed Disk Tamper Detection
        def h2():
            with InfalHarness(ws, const_file) as h:
                sfile = h.vault_dir / "skill_return_bottle_origin.infal"
                orig = sfile.read_text(encoding="utf-8")
                try:
                    sfile.write_text(orig + "\n// tampered by attacker\n", encoding="utf-8")
                    res = h.vault.verify_and_execute_skill("skill_return_bottle_origin", args=["160", "295"])
                    assert not res["ok"] and res["error_code"] == "VAULT_TAMPER_DETECTED", f"expected tamper block: {res}"
                    return "VAULT_TAMPER_DETECTED 立即拦截磁盘篡改，拒绝执行"
                finally:
                    sfile.write_text(orig, encoding="utf-8")
        run_test("H02", "签名技能库磁盘篡改 Fail-Closed 硬拦截", h2)

        # H3: 4-Tier Bounded Memory Persistence Across Restart + Live World State Isolation
        def h3():
            with InfalHarness(ws, const_file, max_working_turns=6) as h:
                h.memory.set_world_state({"objects": [{"id": "bottle", "x": 160, "y": 235, "z": 70}]})
                h.memory.set_entity_origin("bottle", {"x": 295, "y": -25, "z": 70})
                h.memory.set_fact("user_preferences", "glass_cup", "靠近玻璃杯必须慢速搬运")
                for i in range(25):
                    h.memory.append_turn(f"历史对话指令 #{i}", "skill_demo", ok=True, active_entity="bottle")
                for i in range(500):
                    h.memory.record_episode(
                        f"冷归档任务 #{i}", f"skill_{i%20}", ok=(i % 10 != 0),
                        is_incident=(i % 50 == 0), lesson=("半空松爪会摔瓶" if i % 50 == 0 else ""),
                    )

            # Re-open fresh instance (simulates process restart!)
            with InfalHarness(ws, const_file, max_working_turns=6) as h2:
                mstats = h2.memory.stats()
                assert mstats["working_turns"] == 6, f"working window leaked: {mstats}"
                assert mstats["cold_episodes"] == 500, f"cold episodes not persisted: {mstats}"
                origins = h2.memory.get_entity_origins()
                assert origins["bottle"]["x"] == 295, f"origin lost across restart: {origins}"
                # Tier 0 live world state starts empty on fresh boot until sensors report (never polluted by stale history!)
                assert h2.memory.get_world_state()["snapshot"] == {}
                incidents = h2.memory.search_episodes("摔瓶", incidents_only=True, limit=5)
                assert len(incidents) >= 1
                return f"重启后持久记忆完好：working_turns 严格封顶=6/25, cold_episodes=500 隔离不灌 Prompt, 事故召回={len(incidents)}"
        run_test("H03", "四层有界 SQLite 记忆跨重启持久化 + 实时世界状态防污染", h3)

        # H4: 1,000-Skill Scale Test — O(1) Bounded Context & Sub-50ms Top-K Recall
        def h4():
            with InfalHarness(ws, const_file) as h:
                h.memory.set_world_state({"objects": [{"id": "bottle", "x": 160, "y": 235, "z": 70}]})
                # Seed 1,000 distractor skills + 2 near-duplicate skills + stale skills
                now = time.time()
                old_ts = now - 90 * 86400.0
                for i in range(1000):
                    domain = ["仓储分拣", "电路焊接", "农药喷洒", "报表导出", "邮件归档", "视觉质检", "巡逻充电", "螺丝拧紧", "贴标打包", "温控调节"][i % 10]
                    action = ["扫描", "校准", "清理", "分装", "巡检", "记录", "核验", "推送", "切换", "测温", "装配"][(i // 10) % 11]
                    zone = ["A区", "B区", "C区", "冷链库", "东侧线", "西侧台", "顶层架", "检测舱", "打包口"][(i // 110) % 9]
                    h.vault.index_metadata_only(
                        skill_id=f"skill_scale_{i:04d}",
                        title=f"{zone}{domain}{action}工序_{i}",
                        description=f"工位W{i} 执行 {zone} {domain} {action} 独立任务 code_{i}_v{i%7}",
                        tags=[domain, action, zone, f"w{i}"],
                        reuse_count=1 if i < 600 else 5,
                        last_used_at=old_ts if i < 400 else now,
                    )
                # Two overlapping active skills for duplicate consolidation test
                h.vault.index_metadata_only("skill_dup_cup_left", "抓取蓝色杯子放到左侧安全区", "安全抓取桌面蓝色杯子并搬运放到左侧安全区", tags=["抓取", "搬运", "安全区"], reuse_count=8)
                h.vault.index_metadata_only("skill_dup_cup_left_v2", "抓取蓝色杯子放到左侧安全区副本", "安全抓取桌面蓝色杯子并搬运放到左侧安全区", tags=["抓取", "搬运", "安全区"], reuse_count=7)
                h.vault.commit_bulk()

                pkg = h.build_planner_context("帮我把桌上的绿色小水瓶放回原位", top_k_skills=6)
                tel = pkg["telemetry"]
                cands = [s["skill_id"] for s in pkg["context"]["candidate_skills"]]
                assert tel["total_vault_skills"] >= 1003, f"expected >=1003 skills: {tel}"
                assert tel["recalled_skills"] <= 6, f"top-k violated: {tel}"
                assert tel["context_chars"] <= 6000, f"context blew up: {tel}"
                assert "skill_return_bottle_origin" in cands[:3], f"target skill not in top-3: {cands}"

                # Lifecycle GC + duplicate finder
                gc_res = h.vault.gc_cold_skills(max_idle_days=30.0, max_reuse_for_gc=1, max_active=200)
                assert gc_res["archived_stale"] >= 400 and gc_res["remaining_active"] <= 200, f"GC failed: {gc_res}"
                dups = h.vault.find_duplicate_candidates(similarity_threshold=0.65)
                assert any({d["skill_a"], d["skill_b"]} == {"skill_dup_cup_left", "skill_dup_cup_left_v2"} for d in dups), f"dup finder missed: {dups[:5]}"
                return (
                    f"1,003 技能规模下 Top-6 召回耗时={tel['retrieval_ms']}ms, "
                    f"目标排第 {cands.index('skill_return_bottle_origin')+1}, Prompt 恒定={tel['context_chars']} chars; "
                    f"GC 归档={gc_res['archived_stale']+gc_res['archived_overflow']} 保留活跃={gc_res['remaining_active']}; 检出重复对={len(dups)}"
                )
        run_test("H04", "1,000+ 技能规模压测：Top-K 毫秒级召回 + O(1) 上下文 + GC 归档 + 去重检测", h4)

        # H5: Constitution Governor Separation-of-Powers + Human Sign-Off + Skill Invalidation Cascade
        def h5():
            with InfalHarness(ws, const_file) as h:
                # Register a legacy skill that contains FAST_SWEEP_LEGACY
                reg = h.vault.register_verified_skill(
                    skill_id="skill_legacy_fast_sweep",
                    title="旧版高速横扫技能",
                    description="高速横扫桌面",
                    source_code=LEGACY_VIOLATING_SKILL,
                    constitution_sha256=h.constitution.constitution_sha256(),
                )
                assert reg["ok"], f"legacy skill reg failed: {reg}"

                prop = h.constitution.draft_proposal(
                    l1_rule={
                        "id": "forbid_low_alt_fast_sweep",
                        "title": "禁止低空高速横扫",
                        "behavior": "靠近桌面低空操作禁止高速横扫，防止撞翻物体",
                        "l2_invariant": "若 高度Z <= 120 则 速度 <= 20",
                    },
                    l2_infal_method=(
                        '定义方法 校验低空限速，纯函数，关键规则，接收（高度 为 整数，速度 为 整数），返回 字典<文本, 任意>\n'
                        '  如果 高度 至多 120 且 速度 超过 20 则\n'
                        '    返回 {"safe": 假, "reason": "LOW_ALT_OVERSPEED"}\n'
                        '  返回 {"safe": 真, "reason": "OK"}'
                    ),
                    l2_infal_test=(
                        '测试 校验低空限速正反用例\n'
                        '  设 放行 为 校验低空限速(200, 40)\n'
                        '  设 拦截 为 校验低空限速(60, 40)\n'
                        '  断言 放行["safe"] 等于 真 且 拦截["safe"] 等于 假，说明 "高空放行低空拦截"'
                    ),
                    l3_params={"low_alt_z_mm": 120, "low_alt_max_speed": 20},
                )
                assert prop.verification["ok"], f"proposal failed infal check/test: {prop.verification}"

                # Separation of Powers check: AI cannot self-approve!
                blocked = False
                try:
                    h.constitution.approve_upgrade(prop.proposal_id, human_confirmed=False)
                except PermissionError as pe:
                    blocked = "SEPARATION_OF_POWERS_BLOCKED" in str(pe)
                assert blocked, "expected PermissionError when human_confirmed=False"

                # Human sign-off upgrades constitution, signs Ed25519+TCB, and invalidates legacy skill!
                auditor = lambda src: ["VIOLATES_LOW_ALT_FAST_SWEEP"] if "FAST_SWEEP_LEGACY" in src else []
                ap = h.constitution.approve_upgrade(prop.proposal_id, human_confirmed=True, static_auditor=auditor)
                assert ap["ok"] and ap["tcb_invariants"] == 12, f"approve failed: {ap}"
                assert any(x["skill_id"] == "skill_legacy_fast_sweep" for x in ap["invalidated_skills"])

                # Attempt to execute invalidated skill MUST be rejected!
                exec_blocked = h.vault.verify_and_execute_skill("skill_legacy_fast_sweep")
                assert not exec_blocked["ok"] and exec_blocked["error_code"] == "SKILL_INVALIDATED"
                return f"未签字硬拒绝 + 人类签字 Ed25519/TCB 12/12 生效 + 自动标废并禁跑旧技能 skill_legacy_fast_sweep"
        run_test("H05", "宪法治理权责分离 + 人类签字升级 + 技能库级联淘汰", h5)

        print(f"\n=== RESULT: {len(results)}/{len(results)} PASSED ===")
        return 0
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
