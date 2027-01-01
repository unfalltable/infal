# Demo 13 — 100% Pure-Infal Continuous Embodied AI Robot Brain (`RoArm-M2-S` / `RoArm-M3-S`)

> **Scope Notice (Reference Application Boundary)**: This directory is an **upper-layer reference application** demonstrating how to build a real continuous embodied AI robot brain on top of the Infal runtime (`bb.*` shared blackboard, `--tick` managed per-tick control/thinking loops, `GET /events` SSE hub, `serial.*` capability-gated USB Serial) and an unbypassable domain constitution (`roarm_constitution.infal`). When evaluating the **Infal language kernel / TCB**, **Infal Studio**, or **`infal-harness`**, do **not** attribute domain-specific robotics/sensor/intent logic in this example to the language kernel or harness layers. See the [Four-Layer Evaluation Boundary](../../README.md#four-layer-responsibility--contract-based-qa-boundary).

> **100% Pure-Infal Embodied AI · Four Concurrent Loops · Zero Python Bridges**:
> - **Zero Python Hardware/Camera Bridges**: Native Rust capability-gated USB Serial (`serial.*` + `底线：允许串口`) talks directly to `serial://COM3` / `serial:///dev/ttyUSB0` (with an independent priority E-stop write lane that is never blocked by telemetry reads), and browser webcam / external WASM MediaPipe / YOLO / VLM wheels stream continuously into `/api/vision_pulse`.
> - **Four Concurrent Loops inside `infal serve`**:
>   1. **Continuous Perception (`/api/vision_pulse` + `/api/vision_perceive`)**: 8–30 Hz live vision heartbeats with strict freshness TTL and immediate `< 20 ms` human-hand/hazard `HOLD_BRAKE` reflex interlocks;
>   2. **Full-Duplex Interruptible Voice/Text (`/api/voice_stream`)**: zero `IS_BUSY` drop guard — mid-motion `"等一下"` (pause), `"继续"` (resume if safe), `"取消"` (cancel), `"换成那个水瓶"` (`plan_epoch` preemption + async replan), and `"急停"` (immediate in-VM stop) always fire in `< 5 ms`;
>   3. **Continuous Async Thinking (`--tick tick_think:2`)**: lock-free CAS-guarded LLM planner (`DeepSeek`, `OpenAI`, `DashScope/Qwen`, or local Ollama) that plans multi-step primitives, recalls verified skills (`REUSE_SKILL`), or 4-gate synthesizes new `.infal` skills (`SYNTHESIZE_SKILL`), automatically discarding stale LLM outputs if `plan_epoch` changed mid-thought;
>   4. **10 Hz Reactive Micro-Step Control (`--tick tick_control:10:on_watchdog_trip`)**: executes bounded-step `T:1041` micro-moves (`<= 18 mm/tick`), tracks small target drift (`<= 45 mm`) smoothly in real time, triggers async replanning if the target jumps/vanishes, pushes live `GET /events` SSE telemetry, and fails closed via `on_watchdog_trip` on consecutive overruns.
> - **Zero Backdoors / Zero Offline Regex Shortcuts**: No `offline_infal` regex planner, no `/api/reset_sim` latch-clearing backdoor, and no raw `source_code` injection endpoint.

---

## Architecture / 架构概览

```mermaid
flowchart LR
    UI["Web Console (web/index.html)<br/>Full-Duplex Voice + 8Hz Webcam Watchdog + SSE"] -- "/api/voice_stream & /api/vision_pulse" --> BB["Shared In-Process Blackboard (bb.*)<br/>plan_epoch · paused · hand_in_zone · active_plan"]
    BB -- "GET /events (SSE)" --> UI
    BB <--> THINK["tick_think (2 Hz Managed Loop)<br/>Async Cloud/Local LLM + 4-Gate Skill Forge<br/>Stale plan_epoch Discard"]
    BB <--> CTRL["tick_control (10 Hz Managed Loop)<br/>packages/embodied_kit Reactive Arbiter<br/>T:1041 Micro-Steps + Drift Tracking + Watchdog"]
    CTRL --> CONST["roarm_constitution.infal (Pure Infal)<br/>3D & 6-DOF Fence · 6-Axis B/S/E/H/T/R/G Torque Check<br/>µm Swept Path · µm Drop Guard · Priority E-Stop"]
    CONST -- "Native serial://COMx (Rust cap-serial)<br/>or HTTP /js?json=..." --> HW["Real RoArm-M3-S / M2-S<br/>(USB Serial / Wi-Fi) or optional roarm_sim.py"]
```

### Core Guarantees
1. **Jarvis Separation of Powers**: Real LLMs handle free natural-language understanding, multi-step planning, and autonomous skill creation; Infal enforces unbypassable physical boundaries (`roarm_constitution.infal`), 6-axis torque allowlists (`torswitchB/S/E/H/T/R/G`), vision freshness TTL, and human-only `RESET_ESTOP` bound to monotonic `estopEpoch`.
2. **External Ecosystem Plug-In Without Python Glue**: External C/C++/Rust/WASM/ONNX/MediaPipe/YOLO/Ollama/ROS2 wheels connect cleanly across zero-trust boundaries (`wasm.call`, `ffi.call`, `infal-plugin-sdk`, `POST /api/vision_pulse`, `POST /api/voice_stream`, `GET /events` SSE).
3. **26 JPMS-Locked Public Endpoints**:
   - Real-Time Continuous Core: `voice_stream`, `vision_pulse`, `tick_control`, `tick_think`, `on_watchdog_trip`, `serial_ports`
   - Control, Safety & Telemetry: `state`, `command`, `hold_brake`, `estop`, `estop_reset`, `open_claw`, `hardware_probe`, `hardware_preflight`, `manifest`, `config`, `audit_summary`, `audit_verify`
   - Autonomous Skill Forge & Vision: `synthesize_skill`, `list_skills`, `run_skill`, `invalidate_skills`, `vision_calibrate`, `vision_update`, `vision_perceive`, `vision_command`

---

## Files in This Directory

| File | Language | Role |
|---|---|---|
| [`../../packages/embodied_kit/mod.infal`](../../packages/embodied_kit/mod.infal) | Pure Infal | Reusable embodied runtime kit (reactive arbiter, micro-step interpolation, target-drift strategy, 3D proximity interlock, visual scene diff, 6-axis M3-S torque validation, full-duplex voice interrupt classifier, blackboard helpers) |
| [`../../packages/embodied_kit/WHEEL_PROTOCOL.md`](../../packages/embodied_kit/WHEEL_PROTOCOL.md) | Markdown | Zero-trust external wheel integration spec for RGB-D cameras (Orbbec Dabai DCW / Gemini 335 / RealSense D435i + YOLO), MediaPipe WASM, and real-time voice wheels (VAD + STT + TTS) |
| [`roarm_constitution.infal`](roarm_constitution.infal) | Pure Infal | Unbypassable 3D workspace fence, RoArm-M3-S 6-DOF wrist limits, 6-axis torque read-back, µm Liang-Barsky swept-path guard, µm drop guard, `T:1041` micro-step gate, native `serial://` transport with `serial.write_priority` E-stop fast-lane |
| [`llm_planner.infal`](llm_planner.infal) | Pure Infal | Real OpenAI-compatible LLM & VLM client + Zero-Trust Plan Gate (`EXECUTE`, `COMPOSE`, `REUSE_SKILL`, `SYNTHESIZE_SKILL`, `MOVE_POSE_6DOF`, `AI_ESTOP_RESET_FORBIDDEN`, anti-SSRF) |
| [`skill_forge.infal`](skill_forge.infal) | Pure Infal | AI-only `.infal` dynamic skill synthesis, 4-gate zero-trust verification, 3-round compiler self-repair, SHA-256 tamper-protected SQLite Vault |
| [`vlm_perceiver.infal`](vlm_perceiver.infal) | Pure Infal | VLM human-hand & hazard Fail-Closed interlock + pure-Infal 4-point camera calibration & glare-spike stabilizer |
| [`brain.infal`](brain.infal) | Pure Infal | Native `infal serve` continuous embodied brain microservice (26 JPMS-locked endpoints, 4 concurrent loops, native `serial://` & HTTP transport, SHA-256 hash-chained audit) |
| [`robot_manifest.json`](robot_manifest.json) | JSON | Waveshare RoArm-M2-S (4-DOF) capability manifest |
| [`manifests/roarm_m3_s.json`](manifests/roarm_m3_s.json) | JSON | Waveshare RoArm-M3-S (5+1 DOF) capability manifest |
| [`web/index.html`](web/index.html) | HTML/JS | Full-duplex voice, SSE live telemetry, 8 Hz browser webcam safety watchdog, and native USB serial selector hosted directly by `infal serve` |
| [`tests/test_demo13.infal`](tests/test_demo13.infal) | Pure Infal | Declarative unit, property, and contract verification suite (`infal test tests/test_demo13.infal --no-ai`) |
| [`HARDWARE_BRINGUP.md`](HARDWARE_BRINGUP.md) | Markdown | Step-by-step physical bring-up guide for Waveshare RoArm-M3-S / M2-S via native USB Serial (`serial://COM3`) |
| [`roarm_sim.py`](roarm_sim.py) | Python *(optional simulator)* | Standalone software desktop simulator for users testing without physical hardware |

---

## Quick Start / 快速上手

### 1. Connect a Real Waveshare `RoArm-M3-S` or `RoArm-M2-S` (100% Pure Infal, Zero Python!)

See [`HARDWARE_BRINGUP.md`](HARDWARE_BRINGUP.md) for the full commissioning checklist.

Plug your RoArm USB-C cable into your computer, then start the Pure-Infal continuous brain in a single terminal:

```powershell
$env:DEEPSEEK_API_KEY = "sk-..."   # or OPENAI_API_KEY / DASHSCOPE_API_KEY / local Ollama
infal serve brain.infal --web web --port 8088 --workers 4 `
  --tick tick_control:10:on_watchdog_trip `
  --tick tick_think:2
```

Open `http://127.0.0.1:8088` in Chrome/Edge:
1. Click **设备与模型配置** → click **扫描 USB 串口** → select your port (e.g. `serial://COM3`, `serial:///dev/ttyUSB0`, or `serial://loopback:roarm` for built-in virtual loopback) → select `RoArm-M3-S` → click **保存设备设置** → run **真机上电预检**.
2. Switch the left panel to **实时摄像头** → click **开启摄像头** to enable the continuous 8 Hz browser safety watchdog + VLM desktop recognition.
3. Speak or type freely — mid-motion `"等一下"`, `"继续"`, `"取消"`, `"换成那个瓶子"`, or `"急停"` interrupt immediately without waiting!

### 2. Test Without Physical Hardware (Optional Software Simulator)

```powershell
# Terminal 1: Optional software simulator
python roarm_sim.py

# Terminal 2: Pure-Infal Continuous Brain (4 concurrent loops)
$env:DEEPSEEK_API_KEY = "sk-..."
infal serve brain.infal --web web --port 8088 --workers 4 `
  --tick tick_control:10:on_watchdog_trip `
  --tick tick_think:2
```

### 3. Static & Declarative Verification (Zero Python Required)

```powershell
infal check brain.infal --no-ai
infal test tests/test_demo13.infal --no-ai
```
