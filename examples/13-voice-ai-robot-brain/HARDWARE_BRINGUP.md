# Waveshare RoArm-M2-S / RoArm-M3-S 真机接入与上电预检指南

> **诚实边界声明**：本目录中的 Infal 安全宪法、大模型规划器、动态技能工坊、视觉联锁融合逻辑以及 `roarm_hardware_bridge.py` 硬件网关，已在 Windows 软件仿真及 Waveshare `T:1051` 实机报文格式仿真下完成验证；**尚未在真实物理 Waveshare RoArm-M2-S / M3-S 实体舵机上完成实机通电试跑**。首次接入真实机械臂时，请务必固定底座、清空桌面 500 mm 范围，并将实体 12V 电源开关保持在伸手可及处。

---

## 1. 硬件清单与接线

| 组件 | 推荐配置 | 说明 |
|---|---|---|
| 机械臂 | Waveshare **RoArm-M3-S** (5+1 DOF) 或 **RoArm-M2-S** (4-DOF) | 配套官方 12V 5A 电源，稳固固定于平整桌面 |
| 通信链路 | **USB Type-C 串口（推荐）** 或 ESP32 Wi-Fi AP (`192.168.4.1`) | USB 串口延迟更低，且无需断开电脑外网即可调用云端大模型/视觉模型 |
| 摄像头 | 任意免驱 1080p USB 摄像头（或笔记本自带摄像头） | 直接在浏览器控制台开启，零 Python 即可给 VLM 抓拍画面做人手安全联锁与物体识别 |
| 麦克风 | 任意电脑/USB 麦克风 | 直接在 Chrome/Edge 控制台点击“语音”触发语音识别 |

---

## 2. 为什么需要 `roarm_hardware_bridge.py`（不妥协安全底线）

Waveshare 原厂 ESP32 固件存在三项协议差异：
1. 原厂 `T:104 / T:106 / T:210` 写指令不返回带显式 `"ok": true` 的结构化回执；
2. 原厂 `T:105` 遥测 (`T:1051`) 不带单调递增值 `estopEpoch`；
3. 原厂芯片侧不具备 ISO 13850 单调急停拒收逻辑（无法在硬件侧阻止在途 `HOLD_BRAKE` 覆盖 `TORQUE_OFF`）。

为了**绝不放宽 `roarm_constitution.infal` 与 `brain.infal` 中已通过严格验证的安全校验**，本目录提供零仿真暗门的边缘硬件网关 [`roarm_hardware_bridge.py`](roarm_hardware_bridge.py)：
- 直接与真实 Waveshare 串口或 ESP32 Wi-Fi 通信，每次执行前后真实回读物理 `T:105`；
- 在驱动边缘补齐 ISO 13850 单调急停锁存与 `estopEpoch` 复位围栏；
- 刻意不暴露 `/sim/state` 或 `/sim/reset`，因此 `brain.infal` 会自动进入 **`PHYSICAL_ROARM`** 模式，自动融合浏览器摄像头 VLM 与 USB 摄像头检测出的真实桌面物体。

> **若使用路由器局域网 IP（非 `192.168.4.1`）**：`roarm_hardware_bridge.py --esp32-host 192.168.x.x` 会将真实机械臂映射到本地 `127.0.0.1:18089`，**无需修改任何 `.infal` 允许域名策略**，即可保持严格的防 SSRF 边界。

---

## 3. 三步启动真实机械臂大脑

### 第一步：启动硬件边缘网关

```powershell
# 方式 A：USB 串口直连（推荐，先装 pyserial: pip install pyserial）
python roarm_hardware_bridge.py --model m3s --serial COM3 --port 18089

# 方式 B：ESP32 Wi-Fi AP / 局域网直连（零第三方依赖）
python roarm_hardware_bridge.py --model m3s --esp32-host 192.168.4.1 --port 18089
```
*(若为 RoArm-M2-S，将 `--model m3s` 改为 `--model m2s`。)*

### 第二步：启动纯 Infal 大脑服务

```powershell
# 云端大模型（示例：DeepSeek；密钥仅经环境变量读取，绝不写入数据库）
$env:DEEPSEEK_API_KEY = "sk-..."

# 可选：若用通义千问 Qwen-VL / GPT-4o 做多模态视觉识别，可在控制台配置中单独填视觉模型与地址
infal serve brain.infal --web web --port 8088 --workers 2
```

### 第三步：上电预检与视觉开启

1. 用 Chrome 或 Edge 打开 `http://127.0.0.1:8088`。
2. 点击右上角 **设备与模型配置**：
   - 选择机型（`RoArm-M3-S` 或 `RoArm-M2-S`），确认地址为 `127.0.0.1:18089`，点击 **保存设备设置**。
   - 若使用独立多模态视觉模型（如 `qwen-vl-max` / `gpt-4o`），在“视觉模型名 / 地址”中填写并点击 **应用模型配置**。
   - 点击 **真机上电预检**，确认以下全部项目通过：
     - `manifest_loaded`：已加载对应机型能力清单；
     - `device_online`：真实 `T:105` 遥测在线；
     - `pose_in_safe_envelope`：当前末端位姿在安全围栏内；
     - `torque_and_telemetry_consistent`：扭矩遥测一致且无冲突；
     - `estop_dry_run`：一级悬停锁止已确认生效（为防自动复电风险，预检**不会自动解除急停**）。
   - 确认桌面周围安全后，点击顶部绿色 **人工复位急停**（按钮会自动绑定当前观测到的 `estopEpoch`）。
3. 切换左侧视图至 **实时摄像头** → 点击 **开启摄像头** → 点击 **识别当前桌面**（或保持勾选“执行前自动抓拍摄像头画面做视觉安全联锁”）。
4. 现在可以直接在右侧统一对话框用语音或文字自然下令！

---

## 4. 可选：外置俯视 USB 摄像头毫米级标定

若希望获得比纯 VLM 估计更精确的桌面 XY 毫米坐标，可额外运行外置标定脚本将俯拍检测推给大脑融合：

```powershell
pip install opencv-python numpy
python usb_camera_bridge.py --server http://127.0.0.1:8088 --camera 0 --calibrate
```

存在固定毫米偏差时，在控制台“设备与模型配置”中调整手眼微调偏移 `ΔX / ΔY / ΔZ`（单轴硬限 `[-50, 50] mm`）。

---

## 5. 安全须知

- 软件视觉人手联锁与软件急停属于增强保护层，**不能替代物理断电急停开关**。
- 当大模型在对话中自主合成新的 `.infal` 动态技能时，虽然会先经过静态反旁路审计、`infal check`、`infal test` 与 SHA-256 封签，仍建议**首次尝试复杂新动作时手不离物理电源开关**。
