# Waveshare RoArm-M3-S / RoArm-M2-S 真机接入与上电预检指南（100% 纯 Infal，零 Python 桥）

> **诚实边界声明**：本目录中的 Infal 内核串口能力（`serial.*`）、`packages/embodied_kit` 四环并发具身运行时、6 轴扭矩一致性校验（`B/S/E/H/T/R/G`）、安全宪法与全双工语音/视觉联锁，已在 Windows 软件仿真及纯 Rust 内置 `serial://loopback:*` 串口回环下完成实测验证；**尚未在真实物理 Waveshare RoArm-M3-S / M2-S 实体舵机上完成通电试跑**。首次接入真实机械臂时，请务必固定底座、清空桌面 500 mm 范围，并将实体 12V 电源开关保持在伸手可及处。

---

## 1. 硬件清单与接线

| 组件 | 推荐配置 | 说明 |
|---|---|---|
| 机械臂 | Waveshare **RoArm-M3-S** (5+1 DOF) 或 **RoArm-M2-S** (4-DOF) | 配套官方 12V 5A 电源，稳固固定于平整桌面 |
| 通信链路 | **USB Type-C 直连电脑（推荐，零 Python 桥）** 或 ESP32 Wi-Fi AP (`192.168.4.1`) | Infal 内核原生支持 `serial://COM3` / `serial:///dev/ttyUSB0` 115200 波特率直连，带独立写锁高优急停快车道（`serial.write_priority`），绝不被遥测阻塞，且不断电脑外网 |
| 摄像头 | 任意免驱 1080p USB 摄像头（或笔记本自带摄像头） | 直接在浏览器控制台开启，8Hz 持续视觉安全守护 + VLM 桌面识别，零 Python 依赖 |
| 麦克风 | 任意电脑/USB 麦克风 | 直接在 Chrome/Edge 控制台点击“持续语音”开启全双工语音打断 |

---

## 2. 纯 Infal 原生 USB 串口架构（为何不再需要 Python 硬件桥）

此前为了兼容 Waveshare 原厂固件协议，曾提供过临时 Python 网关；现已完全升级为 **100% 纯 Rust 内核能力 + 纯 Infal 宪法驱动**：
1. **能力受控串口插件（`serial.*` + `底线：允许串口`）**：零外部 Python / pyserial 依赖，Windows 原生调用 `kernel32` Win32 串口 API，Linux/macOS 原生操作 `/dev/ttyUSB*` / `/dev/ttyACM*`，并在编译期/校验期由策略白名单硬锁允许访问的端口模式；
2. **读写锁物理隔离与急停高优快车道**：`serial.read_line` 与 `serial.write_priority` 持有独立互斥锁，即便遥测读帧处于超时等待，二级卸力急停与一级悬停仍能在毫秒级抢占下发；
3. **宪法内 ISO 13850 单调急停代次围栏**：`roarm_constitution.infal` 在共享内存黑板（`bb.*`）内自动维护 `serial_estop_epoch` 与单调锁存语义，绝不允许在途 `HOLD_BRAKE` 覆盖已锁存的 `TORQUE_OFF`，同时对 RoArm-M3-S 全部 6 个关节扭矩开关（`torswitchB/S/E/H/T/R/G`）执行 Fail-Closed 校验。

---

## 3. 两步启动真实机械臂连续具身大脑

### 第一步：单命令启动纯 Infal 四环并发大脑服务

```powershell
# 设置大模型 API Key（仅经环境变量读取，绝不落库；也可在页面切本地 Ollama http://127.0.0.1:11434）
$env:DEEPSEEK_API_KEY = "sk-..."

# 启动：10Hz 反应式微步控制与安全看门狗 + 2Hz 异步持续思考 + SSE 实时推流 + Web 控制台
infal serve brain.infal --web web --port 8088 --workers 4 `
  --tick tick_control:10:on_watchdog_trip `
  --tick tick_think:2
```

### 第二步：在浏览器完成串口选择、上电预检与视觉守护

1. 用 Chrome 或 Edge 打开 `http://127.0.0.1:8088`，确认顶部状态徽章显示 **SSE 已连接**。
2. 点击右上角 **设备与模型配置**：
   - 点击 **扫描 USB 串口**，在下拉列表中选中机械臂所在端口（如 `serial://COM3` 或 `serial:///dev/ttyUSB0`；若暂未插实体机械臂，可选内置虚拟串口 `serial://loopback:roarm` 体验全链路）；
   - 选择对应机型（`RoArm-M3-S` 或 `RoArm-M2-S`），点击 **保存设备设置**；
   - 点击 **真机上电预检**，确认全部 6 项通过：
     - `manifest_loaded`：已加载对应机型能力清单；
     - `device_online`：原生串口/HTTP 真实 `T:105` 遥测在线；
     - `pose_in_safe_envelope`：当前末端位姿在 3D 安全围栏内；
     - `torque_and_telemetry_consistent`：6 轴扭矩遥测一致且无冲突；
     - `estop_dry_run`：一级悬停锁止已确认生效（为防自动复电风险，预检**不会自动解除急停**）。
   - 确认桌面周围安全后，点击顶部绿色 **人工复位急停**（自动绑定当前观测到的 `estopEpoch`）。
3. 切换左侧视图至 **实时摄像头** → 点击 **开启摄像头**（自动启动 8Hz 持续视觉守护与人手侵入联锁）→ 点击 **VLM 识别当前桌面**。
4. 点击右侧 **持续语音** 或直接打字下达任务；机械臂运行途中可随时说 **“等一下”**（暂停）、**“继续”**、**“取消”**、**“换成那个水瓶”**（打断并异步重规划）或 **“急停”**。

---

## 4. 接入外部专业视觉/音频生态轮子（零信任边界）

若希望接入更高精度的本地检测算法（如 MediaPipe Hands WASM、YOLO/ONNX 60fps 追踪器或 ROS2 感知节点），**无需修改任何 Infal 内核代码**，只需将识别结果按 10~30Hz 推送至标准零信任入口：

```http
POST http://127.0.0.1:8088/api/vision_pulse
Content-Type: application/json

{
  "human_hand_in_workspace": false,
  "spill_or_hazard": false,
  "objects": [{"id": "blue_cup", "name": "蓝色杯子", "x": 240, "y": 80, "z": 55}],
  "scene_summary": "桌面安全，蓝杯位于 (240, 80, 55)",
  "armed": true
}
```

- 任一帧报告 `human_hand_in_workspace: true` 或 `spill_or_hazard: true`，`brain.infal` 在 `< 20 ms` 内直接触发宪法 `HOLD_BRAKE`；
- 开启 `armed: true` 后若外部视觉轮子卡死超过 `vision_ttl_ms`（默认 1500 ms），10Hz `tick_control` 自动进入 `HOLD_VISION_STALE` 停机保护；
- 存在固定手眼安装偏差时，在控制台“设备与模型配置”中调整 `ΔX / ΔY / ΔZ`（单轴硬限 `[-50, 50] mm`）。

---

## 5. 安全须知

- 软件视觉人手联锁、看门狗停机与串口高优急停属于增强保护层，**不能替代物理断电急停开关**。
- 当大模型在对话中自主合成新的 `.infal` 动态技能时，虽然会先经过静态反旁路审计、`infal check`、`infal test` 与 SHA-256 封签，仍建议**首次尝试复杂新动作时手不离物理电源开关**。
