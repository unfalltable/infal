# Demo 13 — Voice AI Robot Brain, Reusable Signed Skill Vault & `RoArm-M2-S` Native HTTP Control

End-to-end demonstration of **voice-driven autonomous skill synthesis with permanent Ed25519-signed reuse** on a **Waveshare `RoArm-M2-S`** robotic arm (works out-of-the-box with the built-in protocol-accurate simulator, and switches to the physical metal arm by changing ONE IP address to `192.168.4.1`).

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
