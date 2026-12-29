# Demo 13 — 100% Pure-Infal Voice AI Robot Brain & RoArm-M2-S Safety Console

> **Scope Notice (Reference Application Boundary)**: This directory is an **upper-layer reference application** demonstrating how to build a voice-controlled robot brain on top of the Infal runtime and a domain constitution (`roarm_constitution.infal`). When evaluating the **Infal language kernel / TCB**, **Infal Studio**, or **`infal-harness`**, do **not** attribute domain-specific robotics/sensor/intent logic in this example to the language kernel or harness layers. See the [Four-Layer Evaluation Boundary](../../README.md#four-layer-responsibility--contract-based-qa-boundary).

> **100% Pure-Infal Robot Brain (Zero Python Brain / Zero Node.js)**: The entire robot brain, intent disambiguation gate, multi-step atomic planner, constitutional safety envelope, in-VM millisecond E-stop, SHA-256 hash-chained SQLite audit ledger, and Web UI hosting run natively inside `infal serve brain.infal --web web --port 8088`.
>
> Only the **external mock hardware simulator** (`roarm_sim.py`, standing in for physical Waveshare RoArm-M2-S ESP32 hardware) and the optional external USB camera bridge (`usb_camera_bridge.py`) remain in Python — when physical RoArm-M2-S hardware arrives at `192.168.4.1`, **zero Python processes are needed at all**.

---

## Architecture / 纯 Infal 单一正门架构

```mermaid
flowchart LR
    UI["Web UI (web/index.html)<br/>Hosted natively by infal serve --web"] --> BRAIN["brain.infal (Pure Infal Microservice)<br/>JPMS-locked 21 public HTTP endpoints<br/>In-VM Millisecond E-Stop + SHA-256 Audit"]
    BRAIN --> MF["robot_manifest.json<br/>Capability Self-Discovery Protocol"]
    BRAIN --> VLM["vlm_perceiver.infal (Pure Infal)<br/>VLM Human-Hand & Hazard Interlock<br/>+ 4-Point Calibration & Spike Stabilizer"]
    BRAIN --> FORGE["skill_forge.infal (Pure Infal)<br/>Dynamic .infal Skill Synthesis + 4-Gate Verify<br/>+ 3-Round Compiler Self-Repair + SQLite Vault"]
    BRAIN --> LLM["llm_planner.infal (Pure Infal)<br/>Real OpenAI/DeepSeek/DashScope/Local LLM<br/>+ Zero-Trust Constitutional Plan Gate"]
    BRAIN -. "offline fallback" .-> GATE["intent_gate.infal (Pure Infal)<br/>Offline Deterministic Fallback Gate"]
    FORGE --> CONST["roarm_constitution.infal (Pure Infal)<br/>3D Fence + µm Liang-Barsky Swept Path +<br/>µm Drop Clearance + T:105 Physical Read-Back"]
    LLM --> CONST
    GATE --> CONST
    CONST -- "HTTP /js?json=..." --> HW["RoArm-M2-S Hardware (192.168.4.1)<br/>or External Mock Simulator (roarm_sim.py)"]
```

### Key Guarantees
1. **Jarvis Separation of Powers (`llm_planner.infal` + `roarm_constitution.infal`)**:
   - **LLM = Free Planning & Understanding**: Supports real cloud LLMs (`DeepSeek`, `OpenAI`, `DashScope/Qwen`) and local OpenAI-compatible servers (`127.0.0.1`, e.g. Ollama/vLLM) over native `net.post`, reading API keys **only from allowlisted environment variables** (`INFAL_LLM_API_KEY` / `DEEPSEEK_API_KEY` / `OPENAI_API_KEY` / `DASHSCOPE_API_KEY`, never persisted in SQLite).
   - **Infal = Unbypassable Hardware Constitution**: Treats LLM output as 100% untrusted. AI is **hard-forbidden from emitting `RESET_ESTOP`** (`AI_ESTOP_RESET_FORBIDDEN`), every target/destination must match the live observed entity whitelist, self-stacking is blocked, and any dangerous coordinate or trajectory proposed by the LLM is physically intercepted by `roarm_constitution.infal`.
   - **Offline Fallback (`intent_gate.infal`)**: When `provider=offline_infal` (no LLM configured), provides deterministic offline testing; explicit E-stop (`急停`) always short-circuits locally in-VM (< 15 ms) without waiting for cloud LLM latency.
2. **Single Constitutional Front Door (`roarm_constitution.infal`)**: Every physical motion, gripper action, safe descent, home, Level-1 Hold-Brake E-stop, Level-2 Torque-Off E-stop, explicit human E-stop reset, and failsafe lock executes **100% inside `roarm_constitution.infal`** — zero raw `/js` actuator bypasses in host code.
3. **Positive-Proof Telemetry & Fail-Closed Physical Verification**: `判定悬停通电安全` requires positive proof (`online=true`, zero telemetry field conflicts, `torque_lock=true`, allowlisted `estopMode`, not torque-off latched) before sending Level-1 `HOLD_BRAKE`, preventing re-energization after external `TORQUE_OFF` even under malformed telemetry.
4. **Dynamic `.infal` Skill Synthesis & Self-Evolution (`skill_forge.infal`)**: `/api/synthesize_skill` first recalls matching active skills from SQLite `skill_forge_vault` (0 LLM calls + SHA-256 tamper verification); when missing, an OpenAI-compatible LLM writes a brand-new parameterized `.infal` skill importing `../roarm_constitution.infal` and passes **4 zero-trust gates** (static anti-bypass/anti-hardcoding audit + sandboxed write + real `infal check --no-ai` + real `infal test --no-ai`, with up to 3 compiler-in-the-loop self-repair rounds) before SHA-256 vault registration and live execution (`/api/run_skill`).
5. **Capability Self-Discovery & Multimodal Vision Safety (`robot_manifest.json` + `vlm_perceiver.infal`)**: `/api/manifest` dynamically declares hardware bounds, forbidden zones, and capabilities to LLM/skill prompts; `/api/vision_command` enforces a Fail-Closed VLM interlock that hard-blocks with 0 hardware frames on `human_hand_in_workspace=true`, `spill_or_hazard=true`, or missing safety booleans; `/api/hardware_preflight` runs pre-flight checks + optional `HOLD_BRAKE` → human `estop_reset` dry-run (see [`HARDWARE_BRINGUP.md`](HARDWARE_BRINGUP.md)).
6. **Strict JPMS Encapsulation & Taint Firewall**: `brain.infal` explicitly exports 21 public endpoints (`state`, `command`, `hold_brake`, `estop`, `estop_reset`, `open_claw`, `hardware_probe`, `hardware_preflight`, `manifest`, `synthesize_skill`, `list_skills`, `run_skill`, `invalidate_skills`, `vision_calibrate`, `vision_update`, `vision_perceive`, `vision_command`, `config`, `reset_sim`, `audit_summary`, `audit_verify`), validates both `robot_addr` and LLM/VLM `base_url` against strict SSRF allowlists, and passes `infal check brain.infal --no-ai` (**14/14 static & symbolic proofs**).

---

## Files in This Directory

| File | Language | Role |
|---|---|---|
| [`roarm_constitution.infal`](roarm_constitution.infal) | Pure Infal | Unbypassable 3D workspace fence, µm Liang-Barsky continuous path check, µm drop clearance, `T:105` physical read-back, latched E-stop & `TORQUE_OFF` preservation |
| [`llm_planner.infal`](llm_planner.infal) | Pure Infal | Real OpenAI-compatible LLM & VLM gateway (`DeepSeek` / `OpenAI` / `DashScope` / local `127.0.0.1`) + Zero-Trust Constitutional Plan Gate (`AI_ESTOP_RESET_FORBIDDEN`, entity whitelist, anti-SSRF) |
| [`skill_forge.infal`](skill_forge.infal) | Pure Infal | Dynamic `.infal` skill synthesis, 4-gate zero-trust verification (anti-bypass audit + `infal check` + `infal test` + 3-round self-repair), SQLite `skill_forge_vault` SHA-256 tamper guard & CJK Top-K recall |
| [`vlm_perceiver.infal`](vlm_perceiver.infal) | Pure Infal | Multimodal VLM perception gate (`human_hand_in_workspace` / `spill_or_hazard` Fail-Closed interlock) + pure-Infal 4-point USB camera calibration & glare-spike stabilizer |
| [`intent_gate.infal`](intent_gate.infal) | Pure Infal | Offline fallback intent disambiguation, zero-motion refusal gate, negated-reset protection, and atomic multi-step planner |
| [`brain.infal`](brain.infal) | Pure Infal | Native `infal serve` robot brain microservice (21 JPMS-locked APIs, SQLite WAL config/history/vault, SHA-256 hash-chained audit, Fail-Closed telemetry guard) |
| [`tests/test_demo13.infal`](tests/test_demo13.infal) | Pure Infal | Declarative unit, property (3×64 cases), and formal contract test suite (`infal test tests/test_demo13.infal --no-ai`, **29/29 PASS**) |
| [`robot_manifest.json`](robot_manifest.json) | JSON | Robot capability self-discovery manifest injected into LLM planner & dynamic skill synthesis |
| [`HARDWARE_BRINGUP.md`](HARDWARE_BRINGUP.md) | Markdown | Physical RoArm-M2-S & USB camera bring-up and `/api/hardware_preflight` commissioning checklist |
| [`web/index.html`](web/index.html) | HTML/JS | Real-time 2D top-down + Z-axis side-view console hosted natively by `infal serve brain.infal --web web` |
| [`roarm_constitution_pack.json`](roarm_constitution_pack.json) | JSON | Studio-importable external constitution pack for `infal studio` |
| [`constitution_profile.json`](constitution_profile.json) | JSON | L1/L2/L3 hardware calibration profile |
| [`roarm_sim.py`](roarm_sim.py) | Python *(external mock hardware)* | Standalone mock ESP32 RoArm-M2-S HTTP simulator (not part of the Infal brain; unnecessary when using real RoArm-M2-S hardware) |
| [`usb_camera_bridge.py`](usb_camera_bridge.py) | Python *(optional sensor)* | Optional external USB camera bridge for physical setups |

---

## Quick Start / 快速启动

### 1. Run Pure-Infal Verification Suite (Zero Python Required)

```bash
infal check brain.infal --no-ai
infal test tests/test_demo13.infal --no-ai
```

### 2. Run with Real Cloud or Local LLM + Mock RoArm Simulator

Terminal 1 (External Mock ESP32 Hardware):
```bash
python roarm_sim.py
```

Terminal 2 (Pure-Infal Brain connected to a real LLM — e.g. DeepSeek / OpenAI / DashScope / local Ollama):
```bash
# Example: DeepSeek (API key read only from env var, never persisted to SQLite)
export DEEPSEEK_API_KEY="sk-..."
export INFAL_LLM_PROVIDER="deepseek"
export INFAL_LLM_MODEL="deepseek-chat"
export INFAL_LLM_BASE_URL="https://api.deepseek.com/chat/completions"

# Or local OpenAI-compatible server (Ollama / vLLM):
# export INFAL_LLM_PROVIDER="openai_compatible"
# export INFAL_LLM_MODEL="qwen2.5:7b"
# export INFAL_LLM_BASE_URL="http://127.0.0.1:11434/v1/chat/completions"

infal serve brain.infal --web web --port 8088 --workers 2
```

Open `http://127.0.0.1:8088/` in your browser (you can also switch between `offline_infal` and real LLM providers live in the top planning bar).

### 3. Connect to Real Waveshare RoArm-M2-S Hardware (Zero Python Anywhere)

Start ONLY the pure-Infal brain (`infal serve brain.infal --web web --port 8088 --workers 2`), enter `192.168.4.1` in the top-right device box, click **切换设备**, and run **🔌 硬件自检** (`T:105` telemetry & 3D fence probe) before issuing motion commands.
