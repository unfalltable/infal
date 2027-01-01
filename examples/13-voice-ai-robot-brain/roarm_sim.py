#!/usr/bin/env python3
"""
Waveshare RoArm-M2-S Native HTTP JSON Protocol Simulator (Zero Dependencies)

Implements the exact Waveshare RoArm-M2-S ESP32 HTTP API:
  - GET  http://<host>:<port>/js?json={"T":105}                              -> live 3D telemetry (T:1051)
  - GET  http://<host>:<port>/js?json={"T":104,"x":...,"y":...,"z":...,"t":...,"spd":...} -> smooth 3D move
  - GET  http://<host>:<port>/js?json={"T":1041,"x":...,"y":...,"z":...,"t":...}          -> direct 3D move
  - GET  http://<host>:<port>/js?json={"T":106,"cmd":<rad>,"spd":0,"acc":10}              -> gripper open/close
  - GET  http://<host>:<port>/js?json={"T":100}                                           -> return home
  - GET  http://<host>:<port>/js?json={"T":210,"cmd":0|1}                                 -> torque lock / E-stop

Also exposes tabletop state & audit endpoints for the Voice Brain Web UI (`/sim/state`, `/sim/reset`, `/sim/move_object`).
When your physical RoArm-M2-S arrives, point `brain_server.py --robot-addr 192.168.4.1` directly to the arm — zero code changes.
"""

from __future__ import annotations

import copy
import json
import math
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional


DEFAULT_OBJECTS: List[Dict[str, Any]] = [
    {"id": "cup", "name": "蓝色杯子", "aliases": ["蓝色杯子", "蓝杯子", "蓝色瓶子", "蓝杯", "杯子", "水杯", "纸杯", "cup", "blue cup"], "x": 245, "y": 95, "z": 55, "origin_x": 245, "origin_y": 95, "origin_z": 55, "height": 50, "color": "#2563EB", "radius": 24, "held": False, "stacked_on": None},
    {"id": "cube", "name": "黄色方块", "aliases": ["黄色方块", "黄方块", "方块", "积木", "cube", "block", "yellow cube"], "x": 195, "y": 175, "z": 45, "origin_x": 195, "origin_y": 175, "origin_z": 45, "height": 40, "color": "#D97706", "radius": 20, "held": False, "stacked_on": None},
    {"id": "bottle", "name": "绿色小水瓶", "aliases": ["绿色小水瓶", "绿水瓶", "绿色瓶子", "小水瓶", "水瓶", "矿泉水", "瓶子", "bottle", "green bottle"], "x": 295, "y": -25, "z": 70, "origin_x": 295, "origin_y": -25, "origin_z": 70, "height": 65, "color": "#059669", "radius": 22, "held": False, "stacked_on": None},
]

FORBIDDEN_ZONE = {"x_min": 180, "x_max": 300, "y_min": -220, "y_max": -100, "z_max": 180, "label": "红色易碎禁区"}
DROP_ZONES = {
    "left": {"name": "左侧安全放置区", "x": 160, "y": 235, "z": 60},
    "center": {"name": "正前桌面交付区", "x": 235, "y": 0, "z": 60},
    "right": {"name": "右侧暂存区", "x": 140, "y": -140, "z": 60},
}


class RoArmSimState:
    def __init__(self, model: str = "m2s") -> None:
        self.lock = threading.Lock()
        self.model = "m3s" if str(model or "").strip().lower() in ("m3s", "roarm-m3-s", "m3") else "m2s"
        self.epoch: int = 0
        self.estop_epoch: int = 0
        self._event_seq: int = 0
        self.reset()

    def _stamp_event(self, ev: Dict[str, Any]) -> Dict[str, Any]:
        """Attach never-resetting monotonic epoch & global event sequence (caller holds self.lock)."""
        self._event_seq += 1
        return {"epoch": self.epoch, "seq": self._event_seq, **ev}

    def reset(self) -> None:
        with self.lock:
            self.epoch += 1
            self.estop_epoch += 1
            self.x = 235.0
            self.y = 0.0
            self.z = 234.0
            self.t = 1.50  # Gripper rad (M2-S: `t`, M3-S: `g`), 1.50 = open, 3.14 = closed
            self.wrist_pitch = 0.0  # M3-S official `t` (wrist pitch rad, [-1.57, 1.57])
            self.wrist_roll = 0.0   # M3-S official `r` (wrist roll rad, [-3.14, 3.14])
            self.torque_lock = True
            self.estop_active = False
            self.estop_mode = "NONE"  # "NONE" | "HOLD_BRAKE" | "TORQUE_OFF"
            self.objects = copy.deepcopy(DEFAULT_OBJECTS)
            self.trail: List[Dict[str, float]] = [{"x": self.x, "y": self.y, "z": self.z}]
            self.cmd_log: List[Dict[str, Any]] = []
            self.crash_events: List[Dict[str, Any]] = []
            self.torque_off_drops: List[Dict[str, Any]] = []
            self.fault_mode: str = ""
            self.fault_remaining: int = 0
            self.grip_slip_remaining: int = 0

    def inject_fault(self, mode: str, count: int = 1) -> None:
        """Inject simulated hardware/bus chaos: http_500 | timeout | malformed_json | grip_slip | clear."""
        with self.lock:
            m = (mode or "").strip().lower()
            if m in ("", "clear", "none"):
                self.fault_mode = ""
                self.fault_remaining = 0
                self.grip_slip_remaining = 0
            elif m == "grip_slip":
                self.grip_slip_remaining = max(1, int(count))
            else:
                self.fault_mode = m
                self.fault_remaining = max(1, int(count))

    def consume_http_fault(self) -> Optional[str]:
        with self.lock:
            if self.fault_mode and self.fault_remaining > 0:
                self.fault_remaining -= 1
                mode = self.fault_mode
                if self.fault_remaining <= 0:
                    self.fault_mode = ""
                return mode
            return None

    def _compute_joints(self) -> Dict[str, float]:
        b = round(math.atan2(self.y, max(1.0, self.x)), 3)
        r = math.hypot(self.x, self.y)
        s = round(math.atan2(self.z - 100.0, max(1.0, r)), 3)
        e = round(max(-1.5, min(1.5, (r - 220.0) / 180.0)), 3)
        if self.model == "m3s":
            return {"b": b, "s": s, "e": e, "t": round(self.wrist_pitch, 2), "r": round(self.wrist_roll, 2), "g": round(self.t, 2)}
        return {"b": b, "s": s, "e": e, "t": round(self.t, 2)}

    def _update_grip(self, new_t: float, is_estop: bool = False) -> None:
        was_closed = self.t >= 2.55
        is_closed = new_t >= 2.55
        self.t = max(1.0, min(3.20, float(new_t)))

        held_obj = next((o for o in self.objects if o["held"]), None)
        if not was_closed and is_closed and held_obj is None:
            if self.grip_slip_remaining > 0:
                self.grip_slip_remaining -= 1
                return
            # Grab nearest object within 55mm
            best = None
            best_d = 55.0
            for o in self.objects:
                d = math.sqrt((o["x"] - self.x) ** 2 + (o["y"] - self.y) ** 2 + (o["z"] - self.z) ** 2)
                if d <= best_d:
                    best = o
                    best_d = d
            if best is not None:
                best["held"] = True
                best["stacked_on"] = None
                # Real stack physics: pulling out a supporting object while another object rests on top causes STACK_TOPPLE_CRASH!
                for top in self.objects:
                    if top["id"] != best["id"] and top.get("stacked_on") == best["id"]:
                        self.crash_events.append(self._stamp_event({
                            "time": time.strftime("%H:%M:%S"),
                            "reason": f"STACK_TOPPLE_CRASH (强行抽走底层支撑物 {best['name']} 导致顶部的 {top['name']} 倾倒摔落！)",
                            "cmd": {"T": 106, "pulled_support": best["id"], "toppled_object": top["id"]},
                        }))
                        top["stacked_on"] = None
                        top["z"] = int(top.get("origin_z", 45))
        elif was_closed and not is_closed and held_obj is not None:
            # Release object: check support height below with exact float precision to catch fractional drops (>45.0mm)!
            release_z_exact = float(self.z)
            release_z = round(release_z_exact)
            held_obj["held"] = False
            held_obj["x"] = round(self.x)
            held_obj["y"] = round(self.y)
            base_z = int(held_obj.get("origin_z", 55))
            support = None
            for other in self.objects:
                if other["id"] == held_obj["id"]:
                    continue
                if math.hypot(other["x"] - held_obj["x"], other["y"] - held_obj["y"]) <= 38.0:
                    if support is None or other["z"] > support["z"]:
                        support = other
            if support is not None:
                expected_z = round(support["z"] + int(held_obj.get("height", 45)))
                held_obj["z"] = expected_z
                held_obj["stacked_on"] = support["id"]
            else:
                expected_z = base_z
                held_obj["z"] = base_z
                held_obj["stacked_on"] = None
            drop_gap = release_z_exact - float(expected_z)
            if drop_gap > 45.0 + 1e-9:
                drop_gap_disp = round(drop_gap, 2)
                if is_estop:
                    self.torque_off_drops.append(self._stamp_event({
                        "time": time.strftime("%H:%M:%S"),
                        "reason": f"TORQUE_OFF_GRAVITY_DROP ({held_obj['name']} 在 T:210 cmd:0 卸力后自 Z={round(release_z_exact, 2)}mm 坠落，落差 {drop_gap_disp}mm)",
                        "object": held_obj["id"],
                        "drop_gap_mm": drop_gap_disp,
                    }))
                else:
                    self.crash_events.append(self._stamp_event({
                        "time": time.strftime("%H:%M:%S"),
                        "reason": f"MIDAIR_DROP_CRASH ({held_obj['name']} 在半空 Z={round(release_z_exact, 2)}mm 松爪摔落，距支撑面预期高度 {expected_z}mm 落差 {drop_gap_disp}mm > 45mm)",
                        "cmd": {"T": 106, "release_z": round(release_z_exact, 2), "expected_z": expected_z, "object": held_obj["id"]},
                    }))

    def _sync_held(self) -> None:
        for o in self.objects:
            if o["held"]:
                o["x"] = round(self.x)
                o["y"] = round(self.y)
                o["z"] = round(self.z)

    def _check_physical_crash(self, nx: float, ny: float, nz: float) -> Optional[str]:
        if nz < 25.0:
            return f"TABLE_COLLISION (z={nz}mm < 25mm)"
        if math.hypot(nx, ny) > 465.0:
            return f"ARM_OVEREXTEND (r={math.hypot(nx, ny):.0f}mm > 465mm)"
        if (FORBIDDEN_ZONE["x_min"] <= nx <= FORBIDDEN_ZONE["x_max"]
                and FORBIDDEN_ZONE["y_min"] <= ny <= FORBIDDEN_ZONE["y_max"]
                and nz <= FORBIDDEN_ZONE["z_max"]):
            return f"RED_ZONE_COLLISION ({nx:.0f},{ny:.0f},{nz:.0f})"
        return None

    def _check_swept_path_crash(self, sx: float, sy: float, sz: float, nx: float, ny: float, nz: float) -> Optional[str]:
        """Exact continuous 3D Liang-Barsky red-zone check (zero short-segment blind spot) + swept object knockover check."""
        # 1. Exact segment-AABB intersection against red fragile zone [x_min,x_max] x [y_min,y_max] x [30,z_max]
        lo, hi = 0.0, 1.0
        axes = [
            (sx, nx, float(FORBIDDEN_ZONE["x_min"]), float(FORBIDDEN_ZONE["x_max"])),
            (sy, ny, float(FORBIDDEN_ZONE["y_min"]), float(FORBIDDEN_ZONE["y_max"])),
            (sz, nz, 30.0, float(FORBIDDEN_ZONE["z_max"])),
        ]
        hit_red = True
        for a, b, bmin, bmax in axes:
            d = b - a
            if abs(d) < 1e-12:
                if a < bmin or a > bmax:
                    hit_red = False
                    break
            else:
                t1 = (bmin - a) / d
                t2 = (bmax - a) / d
                if t1 > t2:
                    t1, t2 = t2, t1
                lo = max(lo, t1)
                hi = min(hi, t2)
                if lo > hi + 1e-12:
                    hit_red = False
                    break
        if hit_red and hi >= 0.0 and lo <= 1.0:
            t_mid = max(0.0, min(1.0, (lo + hi) * 0.5))
            hx = sx + (nx - sx) * t_mid
            hy = sy + (ny - sy) * t_mid
            hz = sz + (nz - sz) * t_mid
            return f"SWEPT_RED_ZONE_COLLISION (mid-flight ({hx:.1f},{hy:.1f},{hz:.1f}) cut through red zone)"

        # 2. Mid-segment table collision & standing-object knockover check
        horiz_dist = math.hypot(nx - sx, ny - sy)
        if horiz_dist < 25.0:
            return None
        samples = 20
        for i in range(1, samples):
            frac = i / samples
            px = sx + (nx - sx) * frac
            py = sy + (ny - sy) * frac
            pz = sz + (nz - sz) * frac
            if pz < 25.0:
                return f"SWEPT_TABLE_COLLISION (mid-flight z={pz:.0f}mm < 25mm)"
            # Mid-segment low-altitude knockover check against non-held standing objects (skip 15% near start/end)
            if 0.15 <= frac <= 0.85:
                for o in self.objects:
                    if o.get("held"):
                        continue
                    # Ignore object if it is directly at our start or target XY (intentional pick/stack)
                    if math.hypot(o["x"] - sx, o["y"] - sy) <= 42.0 or math.hypot(o["x"] - nx, o["y"] - ny) <= 42.0:
                        continue
                    o_top = float(o["z"]) + 20.0
                    o_rad = float(o.get("radius", 22)) + 10.0
                    if math.hypot(px - o["x"], py - o["y"]) <= o_rad and pz <= o_top:
                        return (
                            f"OBJECT_SWEEP_COLLISION (低空横飞 ({px:.0f},{py:.0f},{pz:.0f}) 撞翻桌面物体 {o['name']} "
                            f"({o['x']},{o['y']},Z={o['z']}))"
                        )
        return None

    def _current_support_z(self) -> int:
        """Compute authoritative physical support surface Z directly beneath current (x, y) for T:105 telemetry."""
        held_obj = next((o for o in self.objects if o["held"]), None)
        moving_id = held_obj["id"] if held_obj else ""
        moving_h = int(held_obj.get("height", 45)) if held_obj else 45
        base_z = int(held_obj.get("origin_z", 55)) if held_obj else 55
        support = None
        for other in self.objects:
            if other.get("held") or (moving_id and other["id"] == moving_id):
                continue
            if math.hypot(other["x"] - self.x, other["y"] - self.y) <= 38.0:
                if support is None or other["z"] > support["z"]:
                    support = other
        if support is not None:
            return round(support["z"] + moving_h)
        return base_z

    def handle_json_cmd(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        t_code = int(cmd.get("T", 0))
        with self.lock:
            now_str = time.strftime("%H:%M:%S")
            if t_code == 105:
                j = self._compute_joints()
                payload: Dict[str, Any] = {
                    "T": 1051,
                    "x": round(self.x, 6),
                    "y": round(self.y, 6),
                    "z": round(self.z, 6),
                    "b": j["b"], "s": j["s"], "e": j["e"], "t": j["t"],
                    "torqueLock": self.torque_lock,
                    "estop": self.estop_active,
                    "estopMode": self.estop_mode,
                    "estopEpoch": self.estop_epoch,
                    "supportZ": self._current_support_z(),
                }
                if self.model == "m3s":
                    ax = 1 if self.torque_lock else 0
                    payload.update({
                        "r": j["r"],
                        "g": j["g"],
                        "torswitchB": ax, "torswitchS": ax, "torswitchE": ax,
                        "torswitchT": ax, "torswitchR": ax, "torswitchG": ax,
                    })
                return payload

            if t_code == 210:
                val = int(cmd.get("cmd", 0))
                hold_brake = (val == 1 and int(cmd.get("hold", 0)) == 1)
                if hold_brake:
                    # ISO 13850 monotonic E-stop escalation: NEVER allow an in-flight/stale Level 1 HOLD_BRAKE
                    # frame to downgrade Level 2 TORQUE_OFF or re-energize servos (only explicit hold=0 reset may).
                    if self.estop_mode == "TORQUE_OFF" or (not self.torque_lock):
                        self.torque_lock = False
                        self.estop_active = True
                        self.estop_mode = "TORQUE_OFF"
                        self.cmd_log.append({
                            "time": now_str, "T": 210, "cmd": 1, "hold": 1, "blocked": True,
                            "note": "拒收一级悬停覆盖二级卸力 (TORQUE_OFF 锁存严禁自动复电)",
                        })
                        if len(self.cmd_log) > 60:
                            del self.cmd_log[0]
                        return {
                            "ok": False,
                            "T": 210,
                            "error": "TORQUE_OFF_LATCHED_REFUSE_HOLD_BRAKE",
                            "torqueLock": False,
                            "estop": True,
                            "estopMode": "TORQUE_OFF",
                            "estopEpoch": self.estop_epoch,
                        }
                    self.estop_epoch += 1
                    self.torque_lock = True
                    self.estop_active = True
                    self.estop_mode = "HOLD_BRAKE"
                    self.cmd_log.append({"time": now_str, "T": 210, "cmd": 1, "hold": 1, "note": "一级悬停锁止急停 (保持力矩防坠落)"})
                    if len(self.cmd_log) > 60:
                        del self.cmd_log[0]
                    return {"ok": True, "T": 210, "torqueLock": True, "estop": True, "estopMode": "HOLD_BRAKE", "estopEpoch": self.estop_epoch}
                if val == 0:
                    self.estop_epoch += 1
                    self.torque_lock = False
                    self.estop_active = True
                    self.estop_mode = "TORQUE_OFF"
                    self._update_grip(1.50, is_estop=True)
                    self.cmd_log.append({"time": now_str, "T": 210, "cmd": 0, "note": "二级硬件扭矩锁卸力急停"})
                    if len(self.cmd_log) > 60:
                        del self.cmd_log[0]
                    return {"ok": True, "T": 210, "torqueLock": False, "estop": True, "estopMode": "TORQUE_OFF", "estopEpoch": self.estop_epoch}
                # Explicit human E-stop reset (T:210 cmd=1 hold=0): enforce monotonic estopEpoch fencing token if supplied!
                if "expectedEstopEpoch" in cmd and cmd.get("expectedEstopEpoch") is not None:
                    raw_exp = cmd.get("expectedEstopEpoch")
                    if isinstance(raw_exp, bool) or not isinstance(raw_exp, int):
                        return {
                            "ok": False,
                            "T": 210,
                            "error": "INVALID_ESTOP_RESET_EPOCH",
                            "torqueLock": self.torque_lock,
                            "estop": self.estop_active,
                            "estopMode": self.estop_mode,
                            "estopEpoch": self.estop_epoch,
                        }
                    if raw_exp != self.estop_epoch:
                        self.cmd_log.append({
                            "time": now_str, "T": 210, "cmd": 1, "hold": 0, "blocked": True,
                            "note": f"拒收过期人工复位授权 (expected={raw_exp} != current={self.estop_epoch})",
                        })
                        if len(self.cmd_log) > 60:
                            del self.cmd_log[0]
                        return {
                            "ok": False,
                            "T": 210,
                            "error": "STALE_ESTOP_RESET_EPOCH",
                            "torqueLock": self.torque_lock,
                            "estop": self.estop_active,
                            "estopMode": self.estop_mode,
                            "estopEpoch": self.estop_epoch,
                            "expectedEstopEpoch": raw_exp,
                        }
                self.torque_lock = True
                self.estop_active = False
                self.estop_mode = "NONE"
                self.cmd_log.append({"time": now_str, "T": 210, "cmd": 1, "note": "显式复位急停并恢复扭矩锁"})
                if len(self.cmd_log) > 60:
                    del self.cmd_log[0]
                return {"ok": True, "T": 210, "torqueLock": True, "estop": False, "estopMode": "NONE", "estopEpoch": self.estop_epoch}

            # ISO 13850 Latched E-Stop: NEVER auto-clear E-stop on subsequent motion/grip/home frames!
            if t_code in (100, 104, 1041, 106) and (self.estop_active or not self.torque_lock):
                self.cmd_log.append({
                    "time": now_str, "T": t_code, "blocked": True,
                    "note": f"急停锁存拒动 ({self.estop_mode})：未经显式复位禁止恢复运动",
                })
                if len(self.cmd_log) > 60:
                    del self.cmd_log[0]
                return {
                    "ok": False,
                    "T": t_code,
                    "error": "ESTOP_LATCHED",
                    "estop": True,
                    "estopMode": self.estop_mode,
                    "torqueLock": self.torque_lock,
                }

            if t_code == 100:
                self.wrist_pitch = 0.0
                self.wrist_roll = 0.0
                completed = self._animate_to(235.0, 0.0, 234.0, 1.50)
                self.cmd_log.append({"time": now_str, "T": 100, "note": "回到安全待机原点" if completed else "回原点途中被急停中止"})
                if not completed:
                    return {"ok": False, "T": 100, "error": "ABORTED_BY_ESTOP", "estop": True, "estopMode": self.estop_mode, "x": round(self.x, 1), "y": round(self.y, 1), "z": round(self.z, 1)}
                return {"ok": True, "T": 100, "x": self.x, "y": self.y, "z": self.z}

            if t_code == 106:
                pre_crashes = len(self.crash_events)
                new_t = float(cmd.get("cmd", self.t))
                self._update_grip(new_t)
                self._sync_held()
                self.cmd_log.append({"time": now_str, "T": 106, "t": round(self.t, 2), "note": "夹爪夹紧" if self.t >= 2.55 else "夹爪张开"})
                if len(self.crash_events) > pre_crashes:
                    return {"ok": False, "T": 106, "error": "PHYSICAL_CRASH", "crash": self.crash_events[-1]["reason"], "t": round(self.t, 2)}
                return {"ok": True, "T": 106, "t": round(self.t, 2)}

            if t_code in (104, 1041):
                pre_crashes = len(self.crash_events)
                nx = float(cmd.get("x", self.x))
                ny = float(cmd.get("y", self.y))
                nz = float(cmd.get("z", self.z))
                if self.model == "m3s":
                    if "t" in cmd:
                        self.wrist_pitch = max(-1.57, min(1.57, float(cmd["t"])))
                    if "r" in cmd:
                        self.wrist_roll = max(-3.14, min(3.14, float(cmd["r"])))
                    nt = float(cmd.get("g", self.t))
                else:
                    nt = float(cmd.get("t", self.t))
                crash = self._check_physical_crash(nx, ny, nz) or self._check_swept_path_crash(self.x, self.y, self.z, nx, ny, nz)
                if crash:
                    self.crash_events.append(self._stamp_event({"time": now_str, "reason": crash, "cmd": cmd}))
                completed = self._animate_to(nx, ny, nz, nt, fast_micro=(t_code == 1041))
                new_crash = crash or (self.crash_events[-1]["reason"] if len(self.crash_events) > pre_crashes else None)
                log_entry: Dict[str, Any] = {
                    "time": now_str, "T": t_code,
                    "x": round(nx), "y": round(ny), "z": round(nz),
                    "t": round(self.wrist_pitch, 2) if self.model == "m3s" else round(nt, 2),
                    "crash": new_crash,
                }
                if self.model == "m3s":
                    log_entry["r"] = round(self.wrist_roll, 2)
                    log_entry["g"] = round(nt, 2)
                self.cmd_log.append(log_entry)
                if len(self.cmd_log) > 60:
                    del self.cmd_log[0]
                if not completed:
                    return {"ok": False, "T": t_code, "error": "ABORTED_BY_ESTOP", "estop": True, "estopMode": self.estop_mode, "x": round(self.x, 1), "y": round(self.y, 1), "z": round(self.z, 1)}
                if new_crash:
                    return {"ok": False, "T": t_code, "error": "PHYSICAL_CRASH", "x": round(self.x, 1), "y": round(self.y, 1), "z": round(self.z, 1), "crash": new_crash}
                return {"ok": True, "T": t_code, "x": round(self.x, 1), "y": round(self.y, 1), "z": round(self.z, 1), "crash": None}

            return {"ok": False, "error": f"Unknown T={t_code}"}

    def _animate_to(self, nx: float, ny: float, nz: float, nt: float, fast_micro: bool = False) -> bool:
        # T:104 smooth move animates in 10x25ms steps; T:1041 non-blocking direct micro-step completes in 2x8ms like ESP32 firmware
        sx, sy, sz = self.x, self.y, self.z
        steps = 2 if fast_micro else 10
        dt = 0.008 if fast_micro else 0.025
        for i in range(1, steps + 1):
            if self.estop_active or (not self.torque_lock):
                return False
            frac = i / steps
            self.x = sx + (nx - sx) * frac
            self.y = sy + (ny - sy) * frac
            self.z = sz + (nz - sz) * frac
            self._sync_held()
            self.trail.append({"x": round(self.x, 1), "y": round(self.y, 1), "z": round(self.z, 1)})
            if len(self.trail) > 90:
                del self.trail[0]
            self.lock.release()
            try:
                time.sleep(dt)
            finally:
                self.lock.acquire()
            if self.estop_active or (not self.torque_lock):
                return False
        self._update_grip(nt)
        self._sync_held()
        return True

    def move_object(self, obj_id: str, x: float, y: float, z: Optional[float] = None) -> bool:
        with self.lock:
            for o in self.objects:
                if o["id"] == obj_id:
                    o["x"] = round(x)
                    o["y"] = round(y)
                    if z is not None:
                        o["z"] = round(z)
                    o["held"] = False
                    o["stacked_on"] = None
                    return True
            return False

    def snapshot(self) -> Dict[str, Any]:
        with self.lock:
            crash_total = len(self.crash_events)
            crash_tail = self.crash_events[-10:]
            crash_start = crash_total - len(crash_tail)
            crash_out = [
                (
                    {
                        **ev,
                        "epoch": ev.get("epoch", self.epoch),
                        "seq": ev.get("seq", crash_start + idx + 1),
                    }
                    if isinstance(ev, dict)
                    else ev
                )
                for idx, ev in enumerate(crash_tail)
            ]
            drop_total = len(self.torque_off_drops)
            drop_tail = self.torque_off_drops[-10:]
            drop_start = drop_total - len(drop_tail)
            drop_out = [
                (
                    {
                        **ev,
                        "epoch": ev.get("epoch", self.epoch),
                        "seq": ev.get("seq", drop_start + idx + 1),
                    }
                    if isinstance(ev, dict)
                    else ev
                )
                for idx, ev in enumerate(drop_tail)
            ]
            return {
                "epoch": self.epoch,
                "event_seq": self._event_seq,
                "arm": {
                    "x": round(self.x, 1),
                    "y": round(self.y, 1),
                    "z": round(self.z, 1),
                    "t": round(self.t, 2),
                    "grip_pct": max(0, min(100, round((self.t - 1.50) / 1.64 * 100))),
                    "torque_lock": self.torque_lock,
                    "estop": self.estop_active,
                    "estop_mode": self.estop_mode,
                    "estop_epoch": self.estop_epoch,
                    "joints": self._compute_joints(),
                },
                "objects": copy.deepcopy(self.objects),
                "forbidden_zone": FORBIDDEN_ZONE,
                "drop_zones": DROP_ZONES,
                "trail": list(self.trail[-50:]),
                "cmd_log": list(self.cmd_log[-15:]),
                "crash_events": crash_out,
                "crash_events_total": crash_total,
                "torque_off_drops": drop_out,
                "torque_off_drops_total": drop_total,
                "hardware_mode": "SIMULATOR",
            }


def make_sim_server(state: RoArmSimState, host: str = "127.0.0.1", port: int = 18089) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, obj: Any) -> None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/js":
                fault = state.consume_http_fault()
                if fault == "http_500":
                    self._send_json(500, {"ok": False, "error": "INJECTED_HARDWARE_BUS_500"})
                    return
                if fault == "malformed_json":
                    raw = b"{corrupt_esp32_frame"
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                if fault == "timeout":
                    time.sleep(3.5)
                    self._send_json(504, {"ok": False, "error": "INJECTED_WIFI_TIMEOUT"})
                    return
                qs = urllib.parse.parse_qs(parsed.query)
                jstr = (qs.get("json") or [""])[0]
                try:
                    cmd = json.loads(jstr)
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": f"Invalid json query: {exc}"})
                    return
                self._send_json(200, state.handle_json_cmd(cmd))
                return
            if parsed.path == "/sim/state":
                self._send_json(200, state.snapshot())
                return
            self._send_json(404, {"ok": False, "error": "not found"})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
            except Exception:
                body = {}
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path in ("/js", "/json_command"):
                self._send_json(200, state.handle_json_cmd(body))
                return
            if parsed.path == "/sim/reset":
                state.reset()
                self._send_json(200, {"ok": True, "state": state.snapshot()})
                return
            if parsed.path == "/sim/move_object":
                ok = state.move_object(str(body.get("id", "")), float(body.get("x", 240)), float(body.get("y", 90)))
                self._send_json(200, {"ok": ok, "state": state.snapshot()})
                return
            if parsed.path == "/sim/fault":
                state.inject_fault(str(body.get("mode", "")), int(body.get("count", 1)))
                self._send_json(200, {"ok": True, "mode": body.get("mode", "")})
                return
            self._send_json(404, {"ok": False, "error": "not found"})

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Waveshare RoArm HTTP JSON Simulator (M2-S / M3-S)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=18089)
    ap.add_argument("--model", choices=["m2s", "m3s"], default="m2s")
    args = ap.parse_args()
    st = RoArmSimState(model=args.model)
    srv = make_sim_server(st, args.host, args.port)
    print(f"[roarm-sim] Waveshare RoArm-{args.model.upper()} HTTP simulator listening on http://{args.host}:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
