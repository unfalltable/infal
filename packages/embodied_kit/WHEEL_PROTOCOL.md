# Infal Embodied AI External Wheel Protocol (`packages/embodied_kit`)

> **Architecture Principle**: Infal's language runtime and `packages/embodied_kit` stay **100% Pure Infal / Pure Rust** with **zero custom Python bridges** in our core stack. Specialized third-party perception and audio wheels (Orbbec Dabai DCW / Gemini 335, Intel RealSense D435i, MediaPipe WASM, YOLO/ONNX, Silero-VAD, Whisper/Sherpa-ONNX, CosyVoice/Piper TTS, ROS2) plug into the exact same **zero-trust boundaries** below — every external payload is untrusted (`TAINT_UNTRUSTED`) until validated by `embodied_kit` and the domain constitution.

---

## 1. 3D Continuous Vision Wheel → `POST /api/vision_pulse` (10–30 Hz)

Any external 3D RGB-D tracker (OrbbecSDK C++/Rust, librealsense, YOLO/ONNX, ROS2 node) or browser MediaPipe WASM wheel pushes compact JSON frames:

```json
{
  "human_hand_in_workspace": false,
  "spill_or_hazard": false,
  "min_hand_distance_mm": 280,
  "wheel_source": "orbbec_dabai_dcw_yolo3d",
  "scene_change_score": 12,
  "armed": true,
  "scene_summary": "桌面安全，蓝杯与水瓶位于安全区域",
  "objects": [
    {"id": "cup", "name": "蓝色杯子", "x": 245, "y": 95, "z": 55},
    {"id": "bottle", "name": "绿色小水瓶", "x": 295, "y": -25, "z": 70}
  ]
}
```

### Hard Safety Guarantees Enforced by Infal
1. **3D Hand Proximity Reflex (`< 25 ms`)**: Even if `human_hand_in_workspace` is `false`, any `0 <= min_hand_distance_mm <= 150` automatically triggers `HAND_PROXIMITY_INTERLOCK` → immediate in-VM constitutional `HOLD_BRAKE` + `safety_interlock` & `robot_speech` SSE broadcast.
2. **Heartbeat Freshness Watchdog**: When `armed: true`, if the external vision wheel stalls for `> vision_ttl_ms` (default `1500 ms`), the 10 Hz `tick_control` loop automatically halts with `HOLD_VISION_STALE`.
3. **Zero-Cost Proactive Scene Diff**: `tick_think` compares consecutive 3D object frames using deterministic pure-Infal `计算视觉场景变化差分` (default `45 mm` threshold) + strict `proactive_cooldown_ms` (default `8000 ms`). Static scenes cost **0 LLM tokens**.

---

## 2. Full-Duplex Voice Wheel (VAD + STT + TTS) → `POST /api/voice_stream` & `GET /events`

External audio pipelines (WebRTC, Silero-VAD + Sherpa-ONNX/Whisper STT + Piper/CosyVoice TTS) or the built-in browser Web Audio VAD + Web Speech + SpeechSynthesis stack use two channels:

### Inbound User Speech (`POST /api/voice_stream`)
```json
{"text": "等一下", "trigger": "vad_whisper_wheel"}
```
- **Local `< 5 ms` Interruption**: `"急停"` (constitutional hold/torque-off), `"等一下"/"暂停"` (`PAUSE`), `"继续"` (`RESUME` only if workspace safe), `"取消"/"算了"` (`CANCEL` + `plan_epoch++`), `"好的"/"执行建议"` (explicitly accepts a `< 30 s` proactive suggestion), and any new goal (`plan_epoch++` + async `tick_think`).

### Outbound Robot Speech & Proactive Alerts (`GET /events`, `text/event-stream`)
Subscribe to Server-Sent Events:
- `event: robot_speech` → `{"text": "已暂停，需要继续时请告诉我", "priority": "normal"|"urgent", "ts_ms": ...}` (feed directly to your TTS wheel; cancel TTS immediately on local VAD speech onset for true barge-in!)
- `event: proactive_alert` → `{"action": "SPEAK_NOTICE"|"SUGGEST_TASK"|"SAFETY_ALERT", "diff": "...", "speak_text": "...", "suggested_command": "...", "memory_note": "..."}`
- `event: safety_interlock` / `event: telemetry` / `event: think_result` / `event: control_event` / `event: watchdog_trip`

---

## 3. Long-Term Spatial & Episodic Memory API

- `GET /api/memory_list?kind=preference&limit=20`: inspect persisted spatial object positions, user habits, and task lessons (`brain_memory` SQLite WAL, bounded to latest 80 records).
- `POST /api/memory_save`:
  ```json
  {"kind": "preference", "entity_key": "cup_home", "summary": "蓝色杯子平时习惯放到左侧安全区", "meta": {"zone": "left"}}
  ```
- `POST /api/config`: tune proactive observation on the fly:
  ```json
  {"proactive_enabled": true, "proactive_cooldown_ms": 8000}
  ```

---

## 4. In-Process WASM / Rust FFI Plugin Wheels (Zero Network Hop)

When you prefer ultra-low-latency in-process vision/audio inference without local HTTP:
- **WASM Component Wheel**: declare `底线：允许组件 "my_detector.wasm"` and invoke via `wasm.call(...)`.
- **Native Rust Plugin (`infal-plugin-sdk`)**: implement `InfalPlugin` in Rust, declare its manifest, and pass `--plugin <manifest.json>` to `infal serve`.
