# Demo 12 — 50 Hz Closed-Loop Robotics Physics Simulator (`Flagship #2`)

End-to-end cyber-physical demonstration of an **Infal Full-Sentence Controlled Natural Language** (`controller.infal`) real-time 50 Hz robot joint controller talking over live UDP to a zero-dependency rigid-body & thermal physics simulator (`sim_plant.py`).

## What This Proves Live
1. **Verifiable Pure Control Kernel (`计算单步安全控制`)** built on `packages/control_kit`:
   - Heartbeat freshness & monotonic sequence verification (`校验心跳新鲜度`, 120 ms max age).
   - Symmetric physical safety envelope (`检查设备安全包络`: `[-20°C, 85°C]`, `±12 A`, `±3000 RPM`).
   - Fixed-point low-pass filter (`一阶低通滤波`) -> anti-windup PID (`按配置步进PID`) -> torque slew limiter (`斜率限幅步进`, `|Δu| <= 220/tick`).
   - 12-byte `[0xAA, 0x55, cmd(u16_be), payload(u32_be), crc32(u32_be)]` binary actuator frame (`封装协议帧`) independently verified by the plant via `zlib.crc32`.
   - Typed integer-keyed dictionary (`字典<整数, 文本>`) + property-based proof (`性质`) across random telemetry inputs.
2. **Real-Time 50 Hz Pacing & Failsafe (`运行实时闭环控制`)**:
   - Periodic 20,000 µs loop via `当前微秒()` + `等待周期(20000, 起点微秒)` (`rt.wait_period`).
   - Armed `实时最大超期次数(8)` (`rt.max_overruns`) + `实时统计()` (`rt.stats()`) jitter telemetry.
   - `故障兜底` (`failsafe`) unconditionally transmits a 0-torque IEEE CRC-32 `ESTOP (cmd=255)` frame on any trap, overrun, or cancellation.
3. **3-Phase Live Automated Verification (`--verify`)**:
   - **Phase 1 (Ticks 1–94)**: Tracks a 0° -> 90.0° step target smoothly with `|Δtorque| <= 220` and `0` CRC-32 errors.
   - **Phase 2 (Ticks 95–129)**: Injects **95°C thermal runaway** -> controller switches to `ESTOP (cmd=255)` and smoothly ramps torque to `0` (`安全急停衰减`).
   - **Phase 3 (Ticks 130–190)**: Recovers cleanly after cooling, then injects **sensor heartbeat freeze** -> controller catches `STALE_OR_REPLAY_SEQ` and ramps torque back to `0`.

## Quick Start

```bash
# 1. Static verification & unit/property tests
infal check controller.infal --no-ai
infal test controller.infal --no-ai

# 2. Automated 3-phase 50 Hz closed-loop UDP verification (~4 seconds)
python sim_plant.py --infal /path/to/infal --verify

# 3. Interactive live HTML5 Canvas visualization + one-click fault injection
python sim_plant.py --infal /path/to/infal --ui-port 8088
# Open http://127.0.0.1:8088 in your browser
```

## Hardware-in-the-Loop (HIL) Transport Bridge — Linux SocketCAN & USB-RS485

See **[`HIL_GUIDE.md`](HIL_GUIDE.md)** and **[`hil_bridge.py`](hil_bridge.py)** for wiring `controller.infal` onto real **Linux SocketCAN (`can0` / `vcan0`, zero external deps via `socket.AF_CAN`)** or **USB-RS485** hardware buses (with fail-closed CRC-32 verification and mandatory wired hardware E-stop guidance).

- **Verified on Ubuntu 24.04 Linux kernel `vcan0` (`AF_CAN / CAN_RAW`)**: `105/105` IEEE CRC-32 actuator frames (`0` CRC errors), `40` `cmd=255` E-stop frames upon injected 95°C thermal fault, final torque `0`, `0` out-of-bounds torque commands. *(Physical motor/servo HIL over `can0` / RS-485 remains pending physical hardware.)*
