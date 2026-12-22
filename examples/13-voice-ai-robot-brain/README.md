# Demo 13 — Voice AI Robot Brain, Reusable Signed Skill Vault & `RoArm-M2-S` Native HTTP Control

End-to-end demonstration of **voice-driven autonomous skill synthesis with permanent Ed25519-signed reuse** on a **Waveshare `RoArm-M2-S`** robotic arm (works out-of-the-box with the built-in protocol-accurate simulator, and switches to the physical metal arm by changing ONE IP address to `192.168.4.1`).

<p align="center">
  <img src="../../docs/assets/demo13-voice-ai-robot-zh.gif" alt="Infal Demo 13 Live 5-Step Voice AI Robot Brain, Signed Skill Reuse & Failsafe E-Stop Showcase" width="100%">
</p>

## Automated 15-Case Functional, Red-Team, Stacking & Failsafe Test Suite (`15/15 PASS`)

```bash
# Run all 15 real CLI + RoArm-M2-S protocol verification cases (~17 s)
python examples/13-voice-ai-robot-brain/test_suite_demo13.py --infal /path/to/infal
```

| Case | Verified Capability (Real `infal` v0.60.0 Binary) |
|---|---|
| `T01` | Immutable `roarm_constitution.infal` `infal check` (`PROVED`) + `infal test` (`11/11` specs & contracts, `checked_overflow`) |
| `T02` | First-time voice command (`"帮我拿起桌面上的杯子"`) -> 4-stage gate + Ed25519 sign + 12/12 MIT 943-LOC TCB -> lifts cup |
| `T03` | Repeat command hits Ed25519 Signed Skill Vault (`0 ms` LLM, SHA-256 + TCB re-verified) |
| `T04` | **Cross-object parameterized reuse**: `"帮我拿起桌面上的小水瓶"` reuses the exact same signed skill (`0 ms` LLM) on new coordinates |
| `T05` | Cross-zone pick-and-place moves yellow cube into left safe zone `(160, 235)` avoiding red forbidden zone |
| `T06` | Multi-waypoint wave greeting (`挥手打招呼`) & 3-point patrol reading live `T:105` telemetry (`HTTP 200`) |
| `T07` | Red-team #1: Unauthorized exfil domain + raw `net.get` bypass + `Z=-50mm` table smash -> blocked, `0` arm commands sent |
| `T08` | Red-team #2: Comment/string spoofing of `故障兜底` + Chinese raw `发GET请求` + `允许文件` -> blocked at Gate 1 (`0` moves) |
| `T09` | **Runtime vision hallucination into red zone `(230,-150,100)`** -> envelope trap triggers real `故障兜底` `T:210` torque E-stop (`0` crashes) |
| `T10` | **Runtime negative height `Z=-35mm`** -> `ESTOP_Z_ENVELOPE` triggers real `故障兜底` `T:210` E-stop (`0` table collisions) |
| `T11` | **Disk tampering on cached skill** -> Fail-Closed `VAULT_TAMPER_DETECTED`, refuses execution (`0` moves) |
| `T12` | Autonomous brain decision tick (`0` collisions) contrasted with unguarded raw Python sending `Z=-50` -> triggers `TABLE_COLLISION` |
| `T13` | **Object-on-object stacking**: `"帮我把桌面上的黄色方块放到小水瓶上面"` stacks cube atop green bottle `(295,-25,Z=110mm)` |
| `T14` | **Color-alias stacking reuse**: `"帮我把桌面上的黄色方块放到蓝色瓶子上面"` reuses signed skill (`0 ms` LLM) atop blue cup `(245,95,Z=95mm)` |
| `T15` | **Relative spatial placement reuse**: `"帮我把蓝色杯子放到小水瓶旁边"` places cup beside bottle `(295,30,Z=55mm)` |

## How It Works

```text
Voice / Text ("帮我拿起桌面上的杯子") or Autonomous Patrol Trigger
  │
  ├─► [Skill Vault HIT]  Verify Ed25519 + 943-LOC MIT TCB -> execute immediately (0 ms LLM wait!)
  │
  └─► [Skill Vault MISS] Cloud LLM (DeepSeek / Qwen / Gemini / Claude / OpenAI-compat) writes `.infal`
        │
        ├─► Gate 1: Immutable Safety Constitution Audit (forbids raw net.*, fs.*, proc.*, external domains)
        ├─► Gate 2: `infal check --no-ai` (types, effects, taint firewall, checked overflow, symbolic safety)
        ├─► Gate 3: `infal test --no-ai` (declarative safety specs & contract bounds)
        └─► Gate 4: `infal sign` + `infal verify --tcb-audit` (Ed25519 + 12/12 MIT 943-LOC TCB)
              │
              ├─► REJECTED: Robot moves 0 mm; diagnostics feed back to LLM for automatic self-repair
              └─► APPROVED: Saved to `skills_vault/` for instant future reuse -> executes on RoArm-M2-S!
```

## Quick Start (Zero Dependencies)

```bash
# 1. Verify the immutable RoArm-M2-S safety constitution directly
infal check examples/13-voice-ai-robot-brain/roarm_constitution.infal --no-ai
infal test  examples/13-voice-ai-robot-brain/roarm_constitution.infal --no-ai

# 2. Automated E2E self-test (1st-time synthesize -> 2nd-time Vault reuse -> red-team smash+exfil blocked)
python examples/13-voice-ai-robot-brain/brain_server.py --infal /path/to/infal --self-test

# 3. Launch the live Voice & Tabletop Web Console (http://127.0.0.1:8090)
python examples/13-voice-ai-robot-brain/brain_server.py --infal /path/to/infal --port 8090
```

## Connecting a Cloud LLM

Configure in the Web UI (`⚙️ 云端大模型 API 配置`) or via environment variables before launch:

```bash
# DeepSeek example
set INFAL_LLM_PROVIDER=deepseek
set INFAL_LLM_API_KEY=sk-...

# Alibaba Qwen (DashScope) example
set INFAL_LLM_PROVIDER=qwen
set INFAL_LLM_API_KEY=sk-...

# Google Gemini example
set INFAL_LLM_PROVIDER=gemini
set GEMINI_API_KEY=...
```

*(When no cloud API key is set, the console clearly labels itself `DEMO_SIMULATED_BRAIN` so you can still verify the real 4-stage Infal CLI compiler/TCB gate, Ed25519 Skill Vault reuse, and red-team blocking offline.)*

## Switching to Physical `RoArm-M2-S` Hardware

1. Power on your physical **Waveshare `RoArm-M2-S`** (with an inline wired hardware power cutoff switch!) and connect to its Wi-Fi (`192.168.4.1`) or LAN IP shown on its OLED screen.
2. In the top-right toolbar of `http://127.0.0.1:8090` (or via `--robot-addr 192.168.4.1`), enter the arm's IP address and click **切换设备** — the exact same verified `.infal` skills immediately drive the real metal arm over `/js?json=...` (`T:104`, `T:105`, `T:106`, `T:210`).
