# Waveshare RoArm-M2-S 真机上电与视觉联调指南

> **边界声明**：本仓库中的仿真、动态技能工坊、视觉安全联锁与预检接口均已在 Windows 软件仿真环境与离线/云端模型下实测通过；**尚未在真实 Waveshare RoArm-M2-S 物理硬件与真实 USB 摄像头上完成实机通电验证**。首次接入真机请严格遵循本清单逐步验收，并始终保持实体电源开关在伸手可及范围内。

## 1. 硬件准备与网络连通

1. 将 RoArm-M2-S 机械臂稳固固定在平整桌面，清空半径 **500mm** 范围内的易碎物与人员。
2. 确认供电使用官方 12V 5A 电源，开启底座开关，机械臂应进入默认待机姿态（约 `X=235, Y=0, Z=234`）。
3. 将控制电脑连接至 RoArm-M2-S 的 Wi-Fi AP（默认网关 `192.168.4.1`），或在路由器 STA 模式下将静态 IP 配置为 `192.168.4.1`（`brain.infal` 策略仅放行 `127.0.0.1` 与 `192.168.4.1` 防止 SSRF）。

## 2. 启动纯 Infal 大脑服务并切换真机地址

```powershell
# 设置云端大模型密钥（仅内存环境变量，绝不写入配置文件或数据库）
$env:DEEPSEEK_API_KEY = "sk-..."

# 启动 100% 纯 Infal 大脑服务
infal serve brain.infal --web web --port 8088 --workers 2
```

在浏览器打开 `http://127.0.0.1:8088`，将顶部设备地址改为 `192.168.4.1` 并点击 **切换设备**（或调用 `POST /api/config`）。

## 3. 上电前强制预检（`/api/hardware_preflight`）

在发出任何运动指令前，先调用真机预检接口：

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8088/api/hardware_preflight" `
  -ContentType "application/json" -Body '{"dry_run_estop": true}'
```

确认以下检查项全部为 `ok: true`：

- `manifest_loaded`：`robot_manifest.json` 加载成功且硬件参数与当前机型匹配。
- `device_online`：`T:105` 遥测在线，RTT 稳定（局域网建议 `< 50ms`）。
- `pose_in_safe_envelope`：当前机械臂末端位于 `Z ∈ [30, 420]mm`、`R <= 460mm` 且不在红色禁区。
- `torque_and_telemetry_consistent`：四轴扭矩状态一致且无硬件报错。
- `estop_dry_run`：一级悬停锁止（`HOLD_BRAKE`）已确认生效；为杜绝自动复电竞争风险，预检**不会自动解除急停**（返回 `requires_human_reset: true`），请在确认现场安全后从 `/api/state` 读取当前 `estop_epoch` 并显式调用 `POST /api/estop_reset {"human_confirmed": true, "expected_estop_epoch": <当前代次>}` 完成人工复位闭环。

## 4. 俯视 USB 摄像头标定与手眼微调

1. 安装依赖（仅外置摄像头采集脚本需要，Infal 大脑本身零 Python）：
   ```powershell
   pip install opencv-python numpy
   ```
2. 无摄像头干跑验证纯 Infal 标定与尖峰抑制管线：
   ```powershell
   python usb_camera_bridge.py --server http://127.0.0.1:8088 --mock
   ```
3. 接入真实 1080p USB 俯拍摄像头，在桌面放置 4 个标定角点后运行四点标定并推流：
   ```powershell
   python usb_camera_bridge.py --server http://127.0.0.1:8088 --camera 0 --calibrate
   ```
4. 若实机抓取存在固定毫米级系统偏差，可通过 `/api/config` 设置受限手眼补偿偏移（单轴硬限 `[-50, 50]mm`）：
   ```json
   { "calib_dx_mm": 4, "calib_dy_mm": -3, "calib_dz_mm": 2 }
   ```

## 5. 多模态视觉安全联锁（VLM）与物理急停注意事项

- 调用 `/api/vision_command` 时，大脑会先调用配置的多模态视觉模型检查画面：只要 `human_hand_in_workspace == true`、`spill_or_hazard == true` 或安全布尔字段缺失，一律 **0 帧硬阻断**。
- **重要提醒**：软件视觉联锁与软件急停属于辅助保护层，**不能替代物理硬件急停按钮**。测试动态合成技能（`/api/synthesize_skill`）时，请务必先在 `roarm_sim.py` 仿真器与 `SUPERVISED` 模式下完成多轮验证，再接入真实机械臂。
