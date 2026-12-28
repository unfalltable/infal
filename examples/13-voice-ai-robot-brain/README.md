# Demo 13 — 100% Pure-Infal Voice AI Robot Brain & RoArm-M2-S Safety Console

> **Scope Notice (Reference Application Boundary)**: This directory is an **upper-layer reference application** demonstrating how to build a voice-controlled robot brain on top of the Infal runtime and a domain constitution (`roarm_constitution.infal`). When evaluating the **Infal language kernel / TCB**, **Infal Studio**, or **`infal-harness`**, do **not** attribute domain-specific robotics/sensor/intent logic in this example to the language kernel or harness layers. See the [Four-Layer Evaluation Boundary](../../README.md#four-layer-responsibility--contract-based-qa-boundary).

> **100% Pure-Infal Robot Brain (Zero Python Brain / Zero Node.js)**: The entire robot brain, intent disambiguation gate, multi-step atomic planner, constitutional safety envelope, in-VM millisecond E-stop, SHA-256 hash-chained SQLite audit ledger, and Web UI hosting run natively inside `infal serve brain.infal --web web --port 8088`.
>
> Only the **external mock hardware simulator** (`roarm_sim.py`, standing in for physical Waveshare RoArm-M2-S ESP32 hardware) and the optional external USB camera bridge (`usb_camera_bridge.py`) remain in Python — when physical RoArm-M2-S hardware arrives at `192.168.4.1`, **zero Python processes are needed at all**.

---

## Architecture / 纯 Infal 单一正门架构

```mermaid
flowchart LR
    UI["Web UI (web/index.html)<br/>Hosted natively by infal serve --web"] --> BRAIN["brain.infal (Pure Infal Microservice)<br/>JPMS-locked 10 public HTTP endpoints<br/>SQLite WAL + SHA-256 Hash-Chained Audit"]
    BRAIN --> GATE["intent_gate.infal (Pure Infal)<br/>Negation / Conditional / Self-Stack /<br/>Impossible Refusal + Atomic Multi-Step Split"]
    BRAIN --> CONST["roarm_constitution.infal (Pure Infal)<br/>3D Fence + µm Liang-Barsky Swept Path +<br/>µm Drop Clearance + T:105 Physical Read-Back"]
    CONST -- "HTTP /js?json=..." --> HW["RoArm-M2-S Hardware (192.168.4.1)<br/>or External Mock Simulator (roarm_sim.py)"]
```

### Key Guarantees
1. **Single Constitutional Front Door (`roarm_constitution.infal`)**: Every physical motion, gripper action, safe descent, home, Level-1 Hold-Brake E-stop, Level-2 Torque-Off E-stop, explicit human E-stop reset, and failsafe lock executes **100% inside `roarm_constitution.infal`** — zero raw `/js` actuator bypasses in host code.
2. **In-VM Millisecond E-Stop**: Because `brain.infal` runs directly inside the pure-Rust `infal serve` Tokio runtime and calls `roarm_constitution.infal` in-VM (eliminating subprocess cold starts), verified end-to-end E-stop latency (including SQLite SHA-256 audit write + local simulator HTTP round-trip) drops from **~241 ms** to **~15.6 ms**.
3. **Knows When NOT to Act (`intent_gate.infal`)**: Negations (`千万不要拿起蓝色杯子`), unmet conditionals (`如果桌上有紫色香蕉...`), impossible destinations (`放到月球背面`), fictional/unknown entities, pure chitchat, and self-stacking (`把杯子叠到它自己上面`) are rejected with **zero hardware motion** (never falling back to picking the first object).
4. **Fail-Closed Physical Verification**: Pre- and post-execution snapshots enforce offline blocking, 4-axis `torswitchB/S/E/H` conflict checks, duplicate object ID / NaN / invalid `held` type rejection, and post-step crash / torque-off drop / epoch-reset detection.
5. **Strict JPMS Encapsulation & Taint Firewall**: `brain.infal` explicitly exports only 10 public endpoints (`state`, `command`, `hold_brake`, `estop`, `estop_reset`, `open_claw`, `hardware_probe`, `config`, `reset_sim`, `audit_verify`), validates `robot_addr` against an SSRF allowlist (`127.0.0.1` / `192.168.4.1`), and passes `infal verify --tcb-audit` (**12/12 MIT TCB invariants**).

---

## Files in This Directory

| File | Language | Role |
|---|---|---|
| [`roarm_constitution.infal`](roarm_constitution.infal) | Pure Infal | Unbypassable 3D workspace fence, µm Liang-Barsky continuous path check, µm drop clearance, `T:105` physical read-back, latched E-stop & `TORQUE_OFF` preservation |
| [`intent_gate.infal`](intent_gate.infal) | Pure Infal | Natural-language intent disambiguation, zero-motion refusal gate, and atomic multi-step sequence planner (`先把...然后...再/最后...`) |
| [`brain.infal`](brain.infal) | Pure Infal | Native `infal serve` robot brain microservice (10 JPMS-locked APIs, SQLite WAL config/history, SHA-256 hash-chained audit, Fail-Closed telemetry guard) |
| [`tests/test_demo13.infal`](tests/test_demo13.infal) | Pure Infal | Declarative unit, property (3×64 cases), and formal contract test suite (`infal test tests/test_demo13.infal --no-ai`, **23/23 PASS**) |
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

### 2. Run with External Mock RoArm Simulator

Terminal 1 (External Mock ESP32 Hardware):
```bash
python roarm_sim.py
```

Terminal 2 (100% Pure-Infal Robot Brain + Web UI — Zero Python, Zero Node.js):
```bash
infal serve brain.infal --web web --port 8088 --workers 2
```

Open `http://127.0.0.1:8088/` in your browser.

### 3. Connect to Real Waveshare RoArm-M2-S Hardware (Zero Python Anywhere)

Start ONLY the pure-Infal brain (`infal serve brain.infal --web web --port 8088 --workers 2`), enter `192.168.4.1` in the top-right device box, click **切换设备**, and run **🔌 硬件自检** (`T:105` telemetry & 3D fence probe) before issuing motion commands.
