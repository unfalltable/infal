# Demo 13 — Pure-Infal Embodied AI Robot Brain (`RoArm-M2-S` / `RoArm-M3-S`)

> **Scope Notice (Reference Application Boundary)**: This directory is an **upper-layer reference application** demonstrating how to build a real voice & vision Embodied AI robot brain on top of the Infal runtime and an unbypassable domain constitution (`roarm_constitution.infal`). When evaluating the **Infal language kernel / TCB**, **Infal Studio**, or **`infal-harness`**, do **not** attribute domain-specific robotics/sensor/intent logic in this example to the language kernel or harness layers. See the [Four-Layer Evaluation Boundary](../../README.md#four-layer-responsibility--contract-based-qa-boundary).

> **100% Pure-Infal Robot Brain · AI-Driven · Zero Backdoors**:
> - The robot brain (`brain.infal`), zero-trust LLM planner gate (`llm_planner.infal`), autonomous 4-gate `.infal` skill synthesizer (`skill_forge.infal`), VLM human-hand safety interlock (`vlm_perceiver.infal`), unbypassable 3D/6-DOF hardware constitution (`roarm_constitution.infal`), SHA-256 hash-chained SQLite audit ledger, and Web UI hosting all run natively inside **`infal serve brain.infal --web web --port 8088`**.
> - **True Unified Jarvis Loop**: Talk or type freely in ONE unified input bar (with optional browser webcam capture — zero Python needed for vision!). The LLM autonomously plans multi-step primitives (`PICK`, `MOVE_ZONE`, `STACK`, `MOVE_COORDS`, `MOVE_POSE_6DOF`, `WAVE`, `HOME`, `OPEN_CLAW`), recalls verified skills from SQLite Vault (`REUSE_SKILL`), or synthesizes & 4-gate verifies brand-new `.infal` skills (`SYNTHESIZE_SKILL`).
> - **Zero Backdoors / Zero Offline Regex Shortcuts**: No `offline_infal` regex planner, no `/api/reset_sim` latch-clearing backdoor, and no raw `source_code` injection endpoint. Only explicit emergency stop (`急停` / `STOP` / `/api/estop` / `/api/hold_brake`) short-circuits locally in-VM (< 15 ms).

---

## Architecture / 架构概览

```mermaid
flowchart LR
    UI["Web Console (web/index.html)<br/>Voice + Browser Webcam + Unified AI Chat"] --> BRAIN["brain.infal (Pure Infal Microservice)<br/>20 JPMS-locked endpoints · Real Vision Fusion<br/>In-VM Millisecond E-Stop · SHA-256 Audit"]
    BRAIN --> MF["robot_manifest.json / manifests/roarm_m3_s.json<br/>M2-S (4-DOF) & M3-S (5+1 DOF) Profiles"]
    BRAIN --> VLM["vlm_perceiver.infal (Pure Infal)<br/>VLM Human-Hand & Hazard Interlock<br/>+ 4-Point Calibration & Glare-Spike Filter"]
    BRAIN --> LLM["llm_planner.infal (Pure Infal)<br/>Real Cloud/Local LLM + Zero-Trust Gate<br/>EXECUTE / COMPOSE / REUSE_SKILL / SYNTHESIZE_SKILL"]
    BRAIN --> FORGE["skill_forge.infal (Pure Infal)<br/>AI-Only .infal Skill Synthesis + 4-Gate Verify<br/>+ 3-Round Compiler Self-Repair + SHA-256 Vault"]
    LLM --> CONST["roarm_constitution.infal (Pure Infal)<br/>3D & 6-DOF Fence + µm Swept Path + µm Drop Guard<br/>+ Per-Frame Soft-Latch Gate + T:105 Read-Back"]
    FORGE --> CONST
    CONST -- "HTTP /js?json=..." --> HW["Real RoArm-M2-S / M3-S<br/>via roarm_hardware_bridge.py (USB/Wi-Fi)<br/>or roarm_sim.py (Software Simulator)"]
```

### Core Guarantees
1. **Jarvis Separation of Powers**: Real LLMs (`DeepSeek`, `OpenAI`, `DashScope/Qwen`, or local `127.0.0.1` Ollama/vLLM) handle free natural-language understanding, multi-step planning, and autonomous skill creation; Infal enforces unbypassable physical boundaries (`roarm_constitution.infal`), positive-proof torque allowlists, and human-only `RESET_ESTOP` bound to monotonic `estopEpoch`.
2. **Real-Robot Vision World Fusion**: In `PHYSICAL_ROARM` mode (no `/sim/state`), `brain.infal` automatically fuses safe VLM camera frames (120 s freshness TTL, immediately purged on human-hand/hazard frames) and calibrated USB camera detections into live world `objects`, so picking and organizing real tabletop items works out of the box.
3. **Autonomous Dynamic Skill Evolution**: Every `/api/command` passes active verified Vault skills into the LLM. When a request exceeds built-in primitives, the LLM returns `SYNTHESIZE_SKILL` → `skill_forge.infal` generates a parameterized `.infal` skill importing `../roarm_constitution.infal`, passes 4 zero-trust gates (static anti-bypass audit + sandbox write + real `infal check --no-ai` + real `infal test --no-ai` with up to 3 repair rounds), seals its SHA-256 digest in SQLite, executes under the global motion gate, and auto-quarantines on any runtime breach. Subsequent requests reuse it via `REUSE_SKILL` with **0 synthesis calls**.
4. **Zero Backdoors (20 JPMS-Locked Public Endpoints)**: `state`, `command`, `hold_brake`, `estop`, `estop_reset`, `open_claw`, `hardware_probe`, `hardware_preflight`, `manifest`, `synthesize_skill` (AI-only), `list_skills`, `run_skill`, `invalidate_skills`, `vision_calibrate`, `vision_update`, `vision_perceive`, `vision_command`, `config`, `audit_summary`, `audit_verify`.

---

## Files in This Directory

| File | Language | Role |
|---|---|---|
| [`roarm_constitution.infal`](roarm_constitution.infal) | Pure Infal | Unbypassable 3D workspace fence, RoArm-M3-S 6-DOF wrist limits, µm Liang-Barsky swept-path guard, µm drop clearance, per-frame soft-latch gate, `T:105` physical read-back |
| [`llm_planner.infal`](llm_planner.infal) | Pure Infal | Real OpenAI-compatible LLM & VLM client + Zero-Trust Plan Gate (`EXECUTE`, `COMPOSE`, `REUSE_SKILL`, `SYNTHESIZE_SKILL`, `MOVE_POSE_6DOF`, `AI_ESTOP_RESET_FORBIDDEN`, anti-SSRF) |
| [`skill_forge.infal`](skill_forge.infal) | Pure Infal | AI-only `.infal` dynamic skill synthesis, 4-gate zero-trust verification, 3-round compiler self-repair, SHA-256 tamper-protected SQLite Vault |
| [`vlm_perceiver.infal`](vlm_perceiver.infal) | Pure Infal | VLM human-hand & hazard Fail-Closed interlock + pure-Infal 4-point USB camera calibration & glare-spike stabilizer |
| [`brain.infal`](brain.infal) | Pure Infal | Native `infal serve` robot brain microservice (20 JPMS-locked APIs, real vision fusion, positive-proof torque gate, SHA-256 hash-chained audit) |
| [`robot_manifest.json`](robot_manifest.json) | JSON | Waveshare RoArm-M2-S (4-DOF) capability manifest |
| [`manifests/roarm_m3_s.json`](manifests/roarm_m3_s.json) | JSON | Waveshare RoArm-M3-S (5+1 DOF) capability manifest |
| [`web/index.html`](web/index.html) | HTML/JS | Real-robot-first voice & browser-webcam console hosted natively by `infal serve brain.infal --web web` |
| [`tests/test_demo13.infal`](tests/test_demo13.infal) | Pure Infal | Declarative unit, property (3×64), and contract verification suite (`infal test tests/test_demo13.infal --no-ai`) |
| [`HARDWARE_BRINGUP.md`](HARDWARE_BRINGUP.md) | Markdown | Step-by-step physical bring-up guide for Waveshare RoArm-M2-S / M3-S + webcam |
| [`roarm_hardware_bridge.py`](roarm_hardware_bridge.py) | Python *(hardware edge driver)* | Optional USB-Serial (115200 baud) / ESP32 Wi-Fi constitutional gateway for stock Waveshare RoArm-M2-S & M3-S firmware (adds ISO 13850 `estopEpoch` fencing without relaxing Infal checks) |
| [`roarm_sim.py`](roarm_sim.py) | Python *(optional simulator)* | Standalone desktop simulator for testing before connecting physical hardware |
| [`usb_camera_bridge.py`](usb_camera_bridge.py) | Python *(optional sensor)* | Optional external OpenCV USB camera pixel-to-mm tracker |

---

## Quick Start / 快速上手

### 1. Connect a Real Waveshare `RoArm-M2-S` or `RoArm-M3-S` (Recommended)

See [`HARDWARE_BRINGUP.md`](HARDWARE_BRINGUP.md) for the full commissioning checklist.

Terminal 1 — Hardware-Edge Constitutional Gateway (USB Serial or Wi-Fi AP `192.168.4.1`):
```powershell
# Option A: USB cable (recommended; requires `pip install pyserial`)
python roarm_hardware_bridge.py --model m3s --serial COM3 --port 18089

# Option B: Waveshare Wi-Fi AP (zero third-party Python dependencies)
python roarm_hardware_bridge.py --model m3s --esp32-host 192.168.4.1 --port 18089
```

Terminal 2 — Pure-Infal Robot Brain + Real LLM/VLM:
```powershell
$env:DEEPSEEK_API_KEY = "sk-..."   # or OPENAI_API_KEY / DASHSCOPE_API_KEY / local Ollama
infal serve brain.infal --web web --port 8088 --workers 2
```

Open `http://127.0.0.1:8088` in Chrome/Edge:
1. Click **设备与模型配置** → select `RoArm-M3-S` (or `RoArm-M2-S`) → run **真机上电预检** → explicitly reset E-stop after confirming the workspace is clear.
2. Switch the left panel to **实时摄像头** → click **开启摄像头** (uses your laptop or USB webcam natively in the browser).
3. Speak or type any instruction in the unified input bar!

### 2. Test Without Physical Hardware (Software Simulator)

```powershell
# Terminal 1: External software simulator
python roarm_sim.py

# Terminal 2: Pure-Infal Brain with a real LLM (e.g., DeepSeek or local Ollama)
$env:DEEPSEEK_API_KEY = "sk-..."
infal serve brain.infal --web web --port 8088 --workers 2
```

### 3. Static & Declarative Verification (Zero Python Required)

```powershell
infal check brain.infal --no-ai
infal test tests/test_demo13.infal --no-ai
```
