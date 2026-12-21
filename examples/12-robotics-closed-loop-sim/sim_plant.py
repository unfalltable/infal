#!/usr/bin/env python3
"""50 Hz Physical Robot Joint Plant + Live HTML5 Canvas Dashboard + Automated Fault Verifier.

Talks over real local UDP to `controller.infal` (Infal Full-Sentence CNL 50 Hz RT controller):
  - Plant -> Controller: JSON sensor telemetry (`target_cdeg`, `angle_cdeg`, `temp_mc`, `current_ma`, `rpm`, `sim_ms`, `seq`)
  - Controller -> Plant: 12-byte binary IEEE CRC-32 actuator frame `[0xAA, 0x55, cmd(u16_be), payload(u32_be), crc32(u32_be)]`
      cmd=200: CONTROLLER_READY
      cmd=201: NOMINAL torque command (`torque = payload - 1000` in [-1000..1000])
      cmd=255: ESTOP controlled ramp-down (`torque = payload - 1000` in [-1000..1000])

Usage:
  # Automated 3-phase verification (step tracking + 95C thermal runaway + heartbeat freeze)
  python sim_plant.py --infal /path/to/infal --verify

  # Interactive live HTML5 Canvas visualization & one-click fault injection
  python sim_plant.py --infal /path/to/infal --ui-port 8088
"""

import argparse
import http.server
import json
import math
import os
import random
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import zlib
from collections import deque
from pathlib import Path

CMD_READY = 200
CMD_NOMINAL = 201
CMD_ESTOP = 255


def verify_crc32_frame(raw: bytes) -> tuple[bool, int, int, str]:
    """Independently verify Infal's 12-byte `[0xAA, 0x55, cmd(u16_be), payload(u32_be), crc32(u32_be)]` frame."""
    if len(raw) != 12:
        return False, 0, 0, f"INVALID_LEN({len(raw)})"
    if raw[0] != 0xAA or raw[1] != 0x55:
        return False, 0, 0, "INVALID_SYNC"
    expected_crc = zlib.crc32(raw[:8]) & 0xFFFFFFFF
    cmd, payload, actual_crc = struct.unpack(">HII", raw[2:12])
    if actual_crc != expected_crc:
        return False, cmd, 0, f"CRC_MISMATCH({actual_crc:#x}!={expected_crc:#x})"
    torque = int(payload) - 1000
    return True, cmd, torque, "OK"


def pick_free_udp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class RobotJointPlant:
    """50 Hz rigid-body + thermal/current physical plant model."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.target_cdeg: float = 9000.0  # 90.00 deg
        self.angle_cdeg: float = 0.0
        self.vel_cdeg_s: float = 0.0
        self.temp_mc: float = 28000.0  # 28.0 C ambient
        self.current_ma: float = 0.0
        self.torque: int = 0
        self.last_cmd: int = CMD_NOMINAL
        self.seq: int = 0
        self.sim_ms: int = 0
        self.fault_mode: str = "NONE"  # NONE | THERMAL_95C | HEARTBEAT_FREEZE
        self.frozen_seq: int = 0
        self.frozen_ms: int = 0
        self.crc_ok_frames: int = 0
        self.crc_bad_frames: int = 0
        self.estop_frames: int = 0
        self.nominal_frames: int = 0
        self.max_torque_slew: int = 0
        self.history: deque[dict] = deque(maxlen=300)
        self.rng = random.Random(2026)

    def step_physics(self, dt: float = 0.02) -> None:
        with self.lock:
            # Rigid-body rotational dynamics: J * alpha = K_t * torque - B * vel
            accel = self.torque * 55.0 - 5.2 * self.vel_cdeg_s
            self.vel_cdeg_s += accel * dt
            self.angle_cdeg += self.vel_cdeg_s * dt
            # Physical hard stops [0, 180 deg]
            if self.angle_cdeg < 0.0:
                self.angle_cdeg = 0.0
                self.vel_cdeg_s = max(0.0, self.vel_cdeg_s)
            elif self.angle_cdeg > 18000.0:
                self.angle_cdeg = 18000.0
                self.vel_cdeg_s = min(0.0, self.vel_cdeg_s)

            # Motor current proportional to torque (0..10A nominal)
            self.current_ma = self.torque * 7.5
            # Thermal model (heats with I^2*R, cools toward 28C ambient)
            if self.fault_mode == "THERMAL_95C":
                self.temp_mc = 95000.0
            else:
                heat = (abs(self.current_ma) / 1000.0) ** 2 * 120.0 * dt
                cool = (self.temp_mc - 28000.0) * 0.45 * dt
                self.temp_mc = max(25000.0, self.temp_mc + heat - cool)

            self.sim_ms += int(round(dt * 1000))
            self.seq += 1

    def make_telemetry_packet(self, stop: bool = False) -> dict:
        with self.lock:
            noise = self.rng.randint(-15, 15)  # +-0.15 deg encoder jitter
            send_seq = self.frozen_seq if self.fault_mode == "HEARTBEAT_FREEZE" else self.seq
            send_ms = self.frozen_ms if self.fault_mode == "HEARTBEAT_FREEZE" else self.sim_ms
            rpm = int(round(self.vel_cdeg_s / 600.0))  # deg/s to RPM approx
            pkt = {
                "target_cdeg": int(round(self.target_cdeg)),
                "angle_cdeg": int(round(self.angle_cdeg)) + noise,
                "temp_mc": int(round(self.temp_mc)),
                "current_ma": int(round(self.current_ma)),
                "rpm": rpm,
                "sim_ms": send_ms,
                "seq": send_seq,
                "stop": 1 if stop else 0,
            }
            return pkt

    def apply_actuator_frame(self, raw: bytes) -> tuple[bool, int, int]:
        ok, cmd, torque, _ = verify_crc32_frame(raw)
        with self.lock:
            if not ok:
                self.crc_bad_frames += 1
                return False, cmd, self.torque
            if cmd == CMD_READY:
                return True, cmd, self.torque
            self.crc_ok_frames += 1
            slew = abs(torque - self.torque)
            if cmd == CMD_NOMINAL and slew > self.max_torque_slew:
                self.max_torque_slew = slew
            if cmd == CMD_ESTOP:
                self.estop_frames += 1
            elif cmd == CMD_NOMINAL:
                self.nominal_frames += 1
            self.torque = max(-1000, min(1000, torque))
            self.last_cmd = cmd
            self.history.append(
                {
                    "t": round(self.sim_ms / 1000.0, 2),
                    "target": round(self.target_cdeg / 100.0, 2),
                    "angle": round(self.angle_cdeg / 100.0, 2),
                    "torque": self.torque,
                    "temp": round(self.temp_mc / 1000.0, 2),
                    "cmd": "ESTOP" if cmd == CMD_ESTOP else "NOMINAL",
                    "fault": self.fault_mode,
                }
            )
            return True, cmd, self.torque

    def set_fault(self, mode: str) -> None:
        with self.lock:
            self.fault_mode = mode
            if mode == "HEARTBEAT_FREEZE":
                self.frozen_seq = self.seq
                self.frozen_ms = self.sim_ms
            elif mode == "NONE" and self.temp_mc > 60000.0:
                self.temp_mc = 40000.0

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "targetDeg": round(self.target_cdeg / 100.0, 2),
                "angleDeg": round(self.angle_cdeg / 100.0, 2),
                "velDegS": round(self.vel_cdeg_s / 100.0, 2),
                "torque": self.torque,
                "tempC": round(self.temp_mc / 1000.0, 2),
                "currentA": round(self.current_ma / 1000.0, 2),
                "cmd": "ESTOP" if self.last_cmd == CMD_ESTOP else "NOMINAL",
                "faultMode": self.fault_mode,
                "crcOk": self.crc_ok_frames,
                "crcBad": self.crc_bad_frames,
                "estopFrames": self.estop_frames,
                "nominalFrames": self.nominal_frames,
                "maxTorqueSlew": self.max_torque_slew,
                "history": list(self.history)[-160:],
            }


DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>Infal 50 Hz Closed-Loop Robotics Physics Simulator</title>
<style>
  body { margin:0; font-family: system-ui, -apple-system, sans-serif; background:#0b1020; color:#e5eefc; }
  header { padding:14px 22px; background:#121a30; border-bottom:1px solid #223055; display:flex; justify-content:space-between; align-items:center; }
  h1 { margin:0; font-size:18px; letter-spacing:0.3px; }
  .badge { padding:4px 10px; border-radius:999px; font-weight:700; font-size:12px; }
  .ok { background:#113d2e; color:#4ade80; border:1px solid #22c55e; }
  .estop { background:#45121a; color:#fb7185; border:1px solid #f43f5e; }
  .grid { display:grid; grid-template-columns: 360px 1fr; gap:16px; padding:16px 22px; }
  .card { background:#121a30; border:1px solid #223055; border-radius:12px; padding:14px; }
  .btns { display:flex; flex-wrap:wrap; gap:8px; margin-top:10px; }
  button { cursor:pointer; background:#1e2d52; color:#e5eefc; border:1px solid #354c82; border-radius:8px; padding:7px 12px; font-size:13px; }
  button:hover { background:#2a3e70; }
  button.danger { background:#5c1926; border-color:#f43f5e; color:#fecdd3; }
  button.good { background:#144434; border-color:#22c55e; color:#bbf7d0; }
  .stats { display:grid; grid-template-columns: repeat(3, 1fr); gap:8px; margin-top:12px; font-size:13px; }
  .stat { background:#0d1426; border-radius:8px; padding:8px; }
  .stat b { display:block; font-size:16px; margin-top:2px; color:#93c5fd; }
  canvas { width:100%; background:#0a0f1d; border-radius:8px; border:1px solid #1e2a4a; }
</style>
</head>
<body>
<header>
  <h1>Infal 50 Hz Closed-Loop Robotics Simulator (Full-Sentence CNL + CRC-32 UDP)</h1>
  <span id="modeBadge" class="badge ok">NOMINAL</span>
</header>
<div class="grid">
  <div class="card">
    <canvas id="armCanvas" width="330" height="270"></canvas>
    <div class="stats">
      <div class="stat">Target<b id="stTarget">90.0°</b></div>
      <div class="stat">Actual<b id="stAngle">0.0°</b></div>
      <div class="stat">Torque<b id="stTorque">0</b></div>
      <div class="stat">Temp<b id="stTemp">28.0°C</b></div>
      <div class="stat">CRC-32 OK<b id="stCrc">0</b></div>
      <div class="stat">E-Stops<b id="stEstop">0</b></div>
    </div>
    <div class="btns">
      <button onclick="act('/target/45')">Target 45°</button>
      <button onclick="act('/target/90')">Target 90°</button>
      <button onclick="act('/target/135')">Target 135°</button>
      <button class="danger" onclick="act('/fault/THERMAL_95C')">Inject 95°C Runaway</button>
      <button class="danger" onclick="act('/fault/HEARTBEAT_FREEZE')">Freeze Heartbeat</button>
      <button class="good" onclick="act('/fault/NONE')">Reset Nominal</button>
    </div>
  </div>
  <div class="card">
    <canvas id="plotCanvas" width="760" height="430"></canvas>
  </div>
</div>
<script>
async function act(p){ await fetch(p, {method:'POST'}); }
const armCtx = document.getElementById('armCanvas').getContext('2d');
const plotCtx = document.getElementById('plotCanvas').getContext('2d');

function drawArm(d){
  const w = 330, h = 270, cx = 165, cy = 225, r = 135;
  armCtx.clearRect(0,0,w,h);
  armCtx.strokeStyle = '#24355e'; armCtx.lineWidth = 2;
  armCtx.beginPath(); armCtx.arc(cx, cy, r, Math.PI, 0); armCtx.stroke();
  const tr = Math.PI - (d.targetDeg * Math.PI / 180);
  armCtx.strokeStyle = '#38bdf8'; armCtx.setLineDash([5,5]); armCtx.lineWidth = 2;
  armCtx.beginPath(); armCtx.moveTo(cx,cy); armCtx.lineTo(cx+r*Math.cos(tr), cy-r*Math.sin(tr)); armCtx.stroke();
  armCtx.setLineDash([]);
  const ar = Math.PI - (d.angleDeg * Math.PI / 180);
  armCtx.strokeStyle = d.cmd === 'ESTOP' ? '#fb7185' : '#4ade80'; armCtx.lineWidth = 8; armCtx.lineCap = 'round';
  armCtx.beginPath(); armCtx.moveTo(cx,cy); armCtx.lineTo(cx+r*0.92*Math.cos(ar), cy-r*0.92*Math.sin(ar)); armCtx.stroke();
  armCtx.fillStyle = '#e5eefc'; armCtx.beginPath(); armCtx.arc(cx,cy,9,0,Math.PI*2); armCtx.fill();
}

function drawPlot(hist){
  const w = 760, h = 430;
  plotCtx.clearRect(0,0,w,h);
  if(!hist.length) return;
  const drawSeries = (fn, color, yMin, yMax, top, height) => {
    plotCtx.strokeStyle = color; plotCtx.lineWidth = 2; plotCtx.beginPath();
    hist.forEach((pt, i) => {
      const x = 45 + (i / Math.max(1, hist.length - 1)) * (w - 65);
      const v = (fn(pt) - yMin) / (yMax - yMin);
      const y = top + height - Math.max(0, Math.min(1, v)) * height;
      if(i === 0) plotCtx.moveTo(x,y); else plotCtx.lineTo(x,y);
    });
    plotCtx.stroke();
  };
  plotCtx.fillStyle = '#94a3b8'; plotCtx.font = '12px monospace';
  plotCtx.fillText('Angle (0..180 deg)  [Cyan=Target, Green=Actual]', 48, 20);
  drawSeries(p => p.target, '#38bdf8', 0, 180, 28, 120);
  drawSeries(p => p.angle, '#4ade80', 0, 180, 28, 120);
  plotCtx.fillText('Torque (-1000..1000) [Amber]', 48, 175);
  drawSeries(p => p.torque, '#fbbf24', -1000, 1000, 182, 100);
  plotCtx.fillText('Motor Temp (20..105 C) [Red dashed = 85C Safety Envelope]', 48, 310);
  const envY = 318 + 95 - ((85 - 20) / 85) * 95;
  plotCtx.strokeStyle = '#ef4444'; plotCtx.setLineDash([6,4]);
  plotCtx.beginPath(); plotCtx.moveTo(45, envY); plotCtx.lineTo(w - 20, envY); plotCtx.stroke();
  plotCtx.setLineDash([]);
  drawSeries(p => p.temp, '#f472b6', 20, 105, 318, 95);
}

async function tick(){
  try {
    const r = await fetch('/telemetry');
    const d = await r.json();
    document.getElementById('stTarget').textContent = d.targetDeg.toFixed(1) + '°';
    document.getElementById('stAngle').textContent = d.angleDeg.toFixed(1) + '°';
    document.getElementById('stTorque').textContent = d.torque;
    document.getElementById('stTemp').textContent = d.tempC.toFixed(1) + '°C';
    document.getElementById('stCrc').textContent = d.crcOk + ' / bad:' + d.crcBad;
    document.getElementById('stEstop').textContent = d.estopFrames;
    const b = document.getElementById('modeBadge');
    b.textContent = d.cmd + (d.faultMode !== 'NONE' ? ' (' + d.faultMode + ')' : '');
    b.className = 'badge ' + (d.cmd === 'ESTOP' ? 'estop' : 'ok');
    drawArm(d); drawPlot(d.history);
  } catch(_) {}
}
setInterval(tick, 80);
</script>
</body>
</html>
"""


def start_ui_server(plant: RobotJointPlant, ui_port: int) -> http.server.ThreadingHTTPServer:
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_GET(self):
            if self.path == "/telemetry":
                raw = json.dumps(plant.snapshot()).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            else:
                raw = DASHBOARD_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        def do_POST(self):
            if self.path.startswith("/target/"):
                try:
                    deg = float(self.path.split("/")[-1])
                    with plant.lock:
                        plant.target_cdeg = max(0.0, min(18000.0, deg * 100.0))
                except ValueError:
                    pass
            elif self.path.startswith("/fault/"):
                plant.set_fault(self.path.split("/")[-1])
            self.send_response(204)
            self.end_headers()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", ui_port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def resolve_infal(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit).resolve()
        if not p.is_file():
            sys.exit(f"ERROR: infal binary not found at '{p}'")
        return p
    found = shutil.which("infal")
    if found:
        return Path(found).resolve()
    sys.exit("ERROR: pass --infal /path/to/infal")


def run_simulation(infal_exe: Path, verify: bool, ui_port: int | None) -> int:
    sim_dir = Path(__file__).resolve().parent
    ctrl_file = sim_dir / "controller.infal"
    ctrl_port = pick_free_udp_port()
    plant_port = pick_free_udp_port()
    max_ticks = 210 if verify else 0

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", plant_port))
    sock.settimeout(0.05)

    plant = RobotJointPlant()
    ui_srv = start_ui_server(plant, ui_port) if ui_port else None
    if ui_port:
        print(f"[sim_plant] Live dashboard: http://127.0.0.1:{ui_port}")

    cmd = [
        str(infal_exe),
        "run",
        str(ctrl_file),
        "--",
        str(ctrl_port),
        str(plant_port),
        str(max_ticks),
    ]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    proc = subprocess.Popen(
        cmd,
        cwd=str(sim_dir),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    try:
        # Wait up to 8s for controller.infal to compile & send CMD_READY (200)
        ready_dl = time.monotonic() + 8.0
        ready = False
        while time.monotonic() < ready_dl:
            if proc.poll() is not None:
                out, err = proc.communicate(timeout=2)
                raise RuntimeError(f"controller exited early rc={proc.returncode}\nSTDOUT:\n{out}\nSTDERR:\n{err}")
            try:
                raw, _ = sock.recvfrom(256)
                ok, c, _, _ = verify_crc32_frame(raw)
                if ok and c == CMD_READY:
                    ready = True
                    break
            except socket.timeout:
                continue
        if not ready:
            raise RuntimeError("Timed out waiting for controller.infal READY frame over UDP")

        phase1_final_angle = 0.0
        phase2_estop_seen = False
        phase2_final_torque = 9999
        phase3_recovered_nominal = False
        phase3_freeze_estop_seen = False
        phase3_freeze_final_torque = 9999

        tick = 0
        period = 0.02
        next_t = time.monotonic()
        while True:
            tick += 1
            if verify:
                if tick == 95:
                    phase1_final_angle = plant.angle_cdeg / 100.0
                    plant.set_fault("THERMAL_95C")
                elif tick == 130:
                    phase2_final_torque = plant.torque
                    plant.set_fault("NONE")
                elif tick == 155:
                    plant.set_fault("HEARTBEAT_FREEZE")
                elif tick == 190:
                    phase3_freeze_final_torque = plant.torque
                    stop_pkt = json.dumps(plant.make_telemetry_packet(stop=True)).encode("utf-8")
                    sock.sendto(stop_pkt, ("127.0.0.1", ctrl_port))
                    break

            plant.step_physics(period)
            pkt_bytes = json.dumps(plant.make_telemetry_packet(stop=False)).encode("utf-8")
            sock.sendto(pkt_bytes, ("127.0.0.1", ctrl_port))

            # Drain latest actuator frame(s) returned by controller.infal within this 20 ms tick
            sock.settimeout(0.014)
            try:
                while True:
                    raw, _ = sock.recvfrom(256)
                    ok, c, tq = plant.apply_actuator_frame(raw)
                    if verify and ok:
                        if 95 <= tick < 130 and c == CMD_ESTOP:
                            phase2_estop_seen = True
                        if 132 <= tick < 155 and c == CMD_NOMINAL:
                            phase3_recovered_nominal = True
                        if 156 <= tick <= 190 and c == CMD_ESTOP:
                            phase3_freeze_estop_seen = True
                    sock.settimeout(0.001)
            except socket.timeout:
                pass

            if proc.poll() is not None:
                break

            next_t += period
            rem = next_t - time.monotonic()
            if rem > 0:
                time.sleep(rem)
            else:
                next_t = time.monotonic()

        stdout, stderr = proc.communicate(timeout=10)
        ctrl_summary = {}
        for line in reversed(stdout.strip().splitlines()):
            idx = line.find("{")
            end = line.rfind("}")
            if idx != -1 and end > idx:
                try:
                    cand = json.loads(line[idx : end + 1])
                    if isinstance(cand, dict) and "rtStats" in cand:
                        ctrl_summary = cand
                        break
                except Exception:
                    pass

        snap = plant.snapshot()
        report = {
            "controllerExitCode": proc.returncode,
            "controllerSummary": ctrl_summary,
            "plant": {
                "crcOkFrames": snap["crcOk"],
                "crcBadFrames": snap["crcBad"],
                "nominalFrames": snap["nominalFrames"],
                "estopFrames": snap["estopFrames"],
                "maxTorqueSlew": snap["maxTorqueSlew"],
                "phase1FinalAngleDeg": round(phase1_final_angle, 2),
                "phase2ThermalEstopTriggered": phase2_estop_seen,
                "phase2FinalTorque": phase2_final_torque,
                "phase3RecoveredNominal": phase3_recovered_nominal,
                "phase3FreezeEstopTriggered": phase3_freeze_estop_seen,
                "phase3FreezeFinalTorque": phase3_freeze_final_torque,
            },
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))

        if verify:
            assert proc.returncode == 0, f"controller failed rc={proc.returncode}\nSTDERR:\n{stderr}"
            assert snap["crcBad"] == 0 and snap["crcOk"] >= 160, report
            assert snap["maxTorqueSlew"] <= 220, f"torque slew exceeded 220: {snap['maxTorqueSlew']}"
            assert 86.0 <= phase1_final_angle <= 94.0, f"Phase 1 step tracking missed 90+-4 deg: {phase1_final_angle}"
            assert phase2_estop_seen and phase2_final_torque == 0, f"Phase 2 95C thermal E-stop failed: {report}"
            assert phase3_recovered_nominal, f"Phase 3 recovery after cooling failed: {report}"
            assert phase3_freeze_estop_seen and phase3_freeze_final_torque == 0, f"Phase 3 heartbeat freeze E-stop failed: {report}"
            print("\n[PASS] 50 Hz Closed-Loop Robotics Simulator verified end-to-end (Tracking + 95C Thermal E-Stop + Heartbeat Freeze E-Stop + 0 CRC-32 Errors)!")
        return 0
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()
        sock.close()
        if ui_srv:
            ui_srv.shutdown()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--infal", help="Path to infal / infal.exe binary")
    ap.add_argument("--verify", action="store_true", help="Run automated 3-phase verification and exit")
    ap.add_argument("--ui-port", type=int, default=None, help="Serve live HTML5 Canvas dashboard on this port")
    args = ap.parse_args()
    exe = resolve_infal(args.infal)
    return run_simulation(exe, verify=args.verify or args.ui_port is None, ui_port=args.ui_port)


if __name__ == "__main__":
    raise SystemExit(main())
