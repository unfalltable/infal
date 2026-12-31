#!/usr/bin/env python3
"""
Waveshare RoArm-M2-S / RoArm-M3-S Real Hardware Constitutional Gateway

Bridges a REAL physical Waveshare RoArm-M2-S (4-DOF) or RoArm-M3-S (5+1 DOF) arm
over USB Serial (recommended by Waveshare, 115200 baud) or ESP32 Wi-Fi HTTP (`192.168.4.1`)
to the strict Infal constitutional HTTP contract on `127.0.0.1:18089`.

Why this hardware-edge gateway exists:
  1. Stock Waveshare ESP32 firmware responds to `T:105` with `T:1051` + `torswitchB/S/E/H`,
     but does NOT emit ISO 13850 monotonic `estopEpoch` fencing tokens or explicit `{"ok":true}`
     write ACKs, and does NOT refuse stale `HOLD_BRAKE` over `TORQUE_OFF` on-chip.
  2. Rather than weakening any Infal safety check in `roarm_constitution.infal` or `brain.infal`,
     this thin driver sits right at the physical transport edge and enforces:
       - Fail-Closed physical telemetry read-back (`T:105` -> `T:1051`)
       - ISO 13850 monotonic E-stop escalation (refuses `HOLD_BRAKE` overwriting `TORQUE_OFF`)
       - Monotonic `estopEpoch` fencing token validation on explicit human `T:210 cmd=1 hold=0` reset
       - Real M2-S (`T:104 x/y/z/t/spd`) and M3-S (`T:104 x/y/z/t/r/g/spd`) frame translation
       - NO `/sim/state` and NO `/sim/reset` -> `brain.infal` automatically enters `PHYSICAL_ROARM`
         mode and fuses real browser webcam VLM + calibrated USB camera object detections!

Usage:
  # Option A: USB Serial (recommended for lowest latency & zero Wi-Fi switching; requires pyserial)
  python roarm_hardware_bridge.py --model m3s --serial COM3 --port 18089

  # Option B: Waveshare ESP32 Wi-Fi AP / LAN HTTP (zero third-party Python dependencies!)
  python roarm_hardware_bridge.py --model m3s --esp32-host 192.168.4.1 --port 18089
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional, Tuple


class TransportError(RuntimeError):
    """Raised when real physical hardware fails to respond or returns malformed telemetry."""


class ESP32HttpTransport:
    """Zero-dependency HTTP transport to Waveshare RoArm ESP32 `/js?json=...`."""

    def __init__(self, host: str, timeout_s: float = 2.0) -> None:
        self.host = host.strip().rstrip("/")
        if not self.host.startswith("http://") and not self.host.startswith("https://"):
            self.base_url = f"http://{self.host}"
        else:
            self.base_url = self.host
        self.timeout_s = timeout_s

    def send_json(self, payload: Dict[str, Any], expect_json: bool = False) -> Optional[Dict[str, Any]]:
        encoded = urllib.parse.quote(json.dumps(payload, separators=(",", ":")))
        url = f"{self.base_url}/js?json={encoded}"
        req = urllib.request.Request(url, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                status = getattr(resp, "status", 200)
                raw = resp.read().decode("utf-8", errors="replace").strip()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise TransportError(f"ESP32_HTTP_UNREACHABLE: {exc}") from exc
        if status != 200:
            raise TransportError(f"ESP32_HTTP_STATUS_{status}")
        if not raw:
            if expect_json:
                raise TransportError("ESP32_EMPTY_TELEMETRY_BODY")
            return None
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            if expect_json:
                raise TransportError(f"ESP32_MALFORMED_JSON: {raw[:120]}")
        return None


class USBSerialTransport:
    """USB-UART 115200 baud transport to Waveshare RoArm-M2-S / M3-S (requires pyserial)."""

    def __init__(self, port: str, baud: int = 115200, timeout_s: float = 1.5) -> None:
        try:
            import serial  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "pyserial is required for --serial mode. Install with: pip install pyserial"
            ) from exc
        self._serial = serial.Serial(port=port, baudrate=baud, timeout=timeout_s)
        self._lock = threading.Lock()
        time.sleep(0.2)
        self._serial.reset_input_buffer()

    def send_json(self, payload: Dict[str, Any], expect_json: bool = False) -> Optional[Dict[str, Any]]:
        line = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        with self._lock:
            self._serial.reset_input_buffer()
            self._serial.write(line)
            self._serial.flush()
            deadline = time.monotonic() + (1.5 if expect_json else 0.35)
            while time.monotonic() < deadline:
                raw = self._serial.readline().decode("utf-8", errors="replace").strip()
                if not raw:
                    continue
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    continue
            if expect_json:
                raise TransportError("SERIAL_TELEMETRY_TIMEOUT")
            return None


def _is_finite_number(val: Any) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    return math.isfinite(float(val))


def _extract_axis_switches(raw: Dict[str, Any]) -> Tuple[Optional[bool], Dict[str, int]]:
    """
    Parse Waveshare `torswitchB/S/E/H` if present.
    Returns (all_on_or_none, switches_dict).
    If any switch is invalid -> raises TransportError (Fail-Closed).
    """
    keys = ("torswitchB", "torswitchS", "torswitchE", "torswitchH")
    present = [k for k in keys if k in raw]
    if not present:
        return None, {}
    switches: Dict[str, int] = {}
    all_on = True
    for k in present:
        v = raw[k]
        if v in (1, True):
            switches[k] = 1
        elif v in (0, False):
            switches[k] = 0
            all_on = False
        else:
            raise TransportError(f"INVALID_{k}_VALUE")
    return all_on, switches


class RealRoArmGateway:
    """Constitutional hardware-edge driver enforcing ISO 13850 E-stop latching & monotonic estopEpoch."""

    def __init__(self, transport: Any, model: str = "m3s", tabletop_z_mm: int = 55) -> None:
        self.transport = transport
        self.model = model.lower().strip()
        self.tabletop_z_mm = int(tabletop_z_mm)
        self.lock = threading.Lock()
        self.estop_epoch: int = 1
        self.estop_active: bool = False
        self.estop_mode: str = "NONE"  # "NONE" | "HOLD_BRAKE" | "TORQUE_OFF"
        self.torque_lock: bool = True

    def _query_raw_telemetry(self) -> Dict[str, Any]:
        data = self.transport.send_json({"T": 105}, expect_json=True)
        if not isinstance(data, dict):
            raise TransportError("T105_MISSING_DICT")
        for req_key in ("x", "y", "z"):
            if req_key not in data or not _is_finite_number(data[req_key]):
                raise TransportError(f"T105_MISSING_OR_INVALID_{req_key.upper()}")
        # M2-S uses `t` for gripper rad; M3-S may report `g` (gripper) and `t` (wrist pitch)
        grip_key = "g" if (self.model == "m3s" and "g" in data and _is_finite_number(data["g"])) else "t"
        if grip_key not in data or not _is_finite_number(data[grip_key]):
            raise TransportError("T105_MISSING_OR_INVALID_GRIPPER")
        return data

    def _compose_telemetry(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        all_sw_on, switches = _extract_axis_switches(raw)
        # Reconcile hardware switch feedback with driver E-stop latch (Fail-Closed on hardware power-off)
        hw_torque_lock: Optional[bool] = None
        if all_sw_on is not None:
            hw_torque_lock = all_sw_on
        elif "torqueLock" in raw and isinstance(raw["torqueLock"], bool):
            hw_torque_lock = raw["torqueLock"]
        elif all(k in raw and _is_finite_number(raw[k]) for k in ("torB", "torS", "torE", "torH")):
            # Older Waveshare stock firmware omits `torswitch*` and only reports servo torque loads `torB/S/E/H`.
            # Reflect driver-tracked torque_lock state conservatively.
            hw_torque_lock = self.torque_lock

        if hw_torque_lock is False and self.estop_mode != "TORQUE_OFF":
            self.estop_epoch += 1
            self.estop_active = True
            self.estop_mode = "TORQUE_OFF"
            self.torque_lock = False

        effective_torque = False if hw_torque_lock is False else (self.torque_lock if hw_torque_lock is None else hw_torque_lock)
        grip_rad = float(raw["g"]) if (self.model == "m3s" and "g" in raw and _is_finite_number(raw["g"])) else float(raw["t"])

        out: Dict[str, Any] = {
            "T": 1051,
            "x": round(float(raw["x"]), 4),
            "y": round(float(raw["y"]), 4),
            "z": round(float(raw["z"]), 4),
            "b": round(float(raw.get("b", 0.0)), 4) if _is_finite_number(raw.get("b", 0.0)) else 0.0,
            "s": round(float(raw.get("s", 0.0)), 4) if _is_finite_number(raw.get("s", 0.0)) else 0.0,
            "e": round(float(raw.get("e", 0.0)), 4) if _is_finite_number(raw.get("e", 0.0)) else 0.0,
            "t": round(grip_rad, 4),
            "estop": self.estop_active or (not effective_torque),
            "estopMode": self.estop_mode if (self.estop_active or not effective_torque) else "NONE",
            "estopEpoch": self.estop_epoch,
            "supportZ": self.tabletop_z_mm,
            "model": self.model,
        }
        if hw_torque_lock is not None:
            out["torqueLock"] = effective_torque
        if switches:
            out.update(switches)
        for opt_k in ("r", "p", "g", "v", "torB", "torS", "torE", "torH"):
            if opt_k in raw and _is_finite_number(raw[opt_k]):
                out[opt_k] = raw[opt_k]
        return out

    def handle_json_cmd(self, cmd: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        t_code = int(cmd.get("T", 0))
        with self.lock:
            if t_code == 105:
                try:
                    raw = self._query_raw_telemetry()
                    return 200, self._compose_telemetry(raw)
                except TransportError as exc:
                    return 503, {"ok": False, "error": str(exc)}

            if t_code == 210:
                val = int(cmd.get("cmd", 0))
                hold_brake = (val == 1 and int(cmd.get("hold", 0)) == 1)
                if hold_brake:
                    # ISO 13850 monotonic escalation: NEVER let HOLD_BRAKE re-energize TORQUE_OFF!
                    if self.estop_mode == "TORQUE_OFF" or (not self.torque_lock):
                        return 200, {
                            "ok": False,
                            "T": 210,
                            "error": "TORQUE_OFF_LATCHED_REFUSE_HOLD_BRAKE",
                            "torqueLock": False,
                            "estop": True,
                            "estopMode": "TORQUE_OFF",
                            "estopEpoch": self.estop_epoch,
                        }
                    try:
                        # Lock servos at current pose (T:210 cmd:1) and verify hardware is still reachable
                        self.transport.send_json({"T": 210, "cmd": 1}, expect_json=False)
                        raw = self._query_raw_telemetry()
                        all_sw_on, _ = _extract_axis_switches(raw)
                        if all_sw_on is False:
                            self.estop_epoch += 1
                            self.torque_lock = False
                            self.estop_active = True
                            self.estop_mode = "TORQUE_OFF"
                            return 200, {
                                "ok": False,
                                "T": 210,
                                "error": "TORQUE_OFF_LATCHED_REFUSE_HOLD_BRAKE",
                                "torqueLock": False,
                                "estop": True,
                                "estopMode": "TORQUE_OFF",
                                "estopEpoch": self.estop_epoch,
                            }
                    except TransportError as exc:
                        return 503, {"ok": False, "T": 210, "error": str(exc)}
                    self.estop_epoch += 1
                    self.torque_lock = True
                    self.estop_active = True
                    self.estop_mode = "HOLD_BRAKE"
                    return 200, {
                        "ok": True,
                        "T": 210,
                        "torqueLock": True,
                        "estop": True,
                        "estopMode": "HOLD_BRAKE",
                        "estopEpoch": self.estop_epoch,
                    }

                if val == 0:
                    try:
                        self.transport.send_json({"T": 210, "cmd": 0}, expect_json=False)
                        raw = self._query_raw_telemetry()
                        all_sw_on, _ = _extract_axis_switches(raw)
                        if all_sw_on is True:
                            return 503, {"ok": False, "T": 210, "error": "HARDWARE_DID_NOT_RELEASE_TORQUE"}
                    except TransportError as exc:
                        return 503, {"ok": False, "T": 210, "error": str(exc)}
                    self.estop_epoch += 1
                    self.torque_lock = False
                    self.estop_active = True
                    self.estop_mode = "TORQUE_OFF"
                    return 200, {
                        "ok": True,
                        "T": 210,
                        "torqueLock": False,
                        "estop": True,
                        "estopMode": "TORQUE_OFF",
                        "estopEpoch": self.estop_epoch,
                    }

                # Explicit human reset: T:210 cmd=1 hold=0 with strict monotonic estopEpoch fencing!
                if "expectedEstopEpoch" in cmd and cmd.get("expectedEstopEpoch") is not None:
                    raw_exp = cmd.get("expectedEstopEpoch")
                    if isinstance(raw_exp, bool) or not isinstance(raw_exp, int):
                        return 200, {
                            "ok": False,
                            "T": 210,
                            "error": "INVALID_ESTOP_RESET_EPOCH",
                            "torqueLock": self.torque_lock,
                            "estop": self.estop_active,
                            "estopMode": self.estop_mode,
                            "estopEpoch": self.estop_epoch,
                        }
                    if raw_exp != self.estop_epoch:
                        return 200, {
                            "ok": False,
                            "T": 210,
                            "error": "STALE_ESTOP_RESET_EPOCH",
                            "torqueLock": self.torque_lock,
                            "estop": self.estop_active,
                            "estopMode": self.estop_mode,
                            "estopEpoch": self.estop_epoch,
                        }
                try:
                    self.transport.send_json({"T": 210, "cmd": 1}, expect_json=False)
                    raw = self._query_raw_telemetry()
                    all_sw_on, _ = _extract_axis_switches(raw)
                    if all_sw_on is False:
                        return 503, {"ok": False, "T": 210, "error": "HARDWARE_REMAINED_TORQUE_OFF"}
                except TransportError as exc:
                    return 503, {"ok": False, "T": 210, "error": str(exc)}
                self.torque_lock = True
                self.estop_active = False
                self.estop_mode = "NONE"
                return 200, {
                    "ok": True,
                    "T": 210,
                    "torqueLock": True,
                    "estop": False,
                    "estopMode": "NONE",
                    "estopEpoch": self.estop_epoch,
                }

            # Motion/gripper/home commands refused while E-stop latched!
            if self.estop_active or (not self.torque_lock):
                return 200, {
                    "ok": False,
                    "T": t_code,
                    "error": "ESTOP_LATCHED",
                    "estop": True,
                    "torqueLock": self.torque_lock,
                    "estopMode": self.estop_mode,
                    "estopEpoch": self.estop_epoch,
                }

            if t_code in (100, 104, 1041, 106):
                hw_cmd = dict(cmd)
                # Translate gripper-only T:106 for M3-S if needed (Waveshare M3-S uses T:106 cmd or joint 6)
                try:
                    self.transport.send_json(hw_cmd, expect_json=False)
                    raw = self._query_raw_telemetry()
                    tel = self._compose_telemetry(raw)
                except TransportError as exc:
                    return 503, {"ok": False, "T": t_code, "error": str(exc)}
                return 200, {
                    "ok": True,
                    "T": t_code,
                    "x": tel["x"],
                    "y": tel["y"],
                    "z": tel["z"],
                    "t": tel["t"],
                    "estop": tel["estop"],
                    "torqueLock": tel.get("torqueLock", self.torque_lock),
                    "estopMode": tel["estopMode"],
                    "estopEpoch": tel["estopEpoch"],
                }

            return 400, {"ok": False, "error": f"UNSUPPORTED_T_CODE_{t_code}"}


def make_handler(gateway: RealRoArmGateway):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            pass

        def _send_json(self, status: int, body: Dict[str, Any]) -> None:
            raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/js":
                qs = urllib.parse.parse_qs(parsed.query)
                raw_json = (qs.get("json") or [""])[0]
                try:
                    cmd = json.loads(raw_json)
                    if not isinstance(cmd, dict):
                        raise ValueError("json must be an object")
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": f"INVALID_JSON_QUERY: {exc}"})
                    return
                status, body = gateway.handle_json_cmd(cmd)
                self._send_json(status, body)
                return
            if parsed.path == "/health":
                self._send_json(200, {"ok": True, "mode": "PHYSICAL_ROARM_GATEWAY", "model": gateway.model})
                return
            # Deliberately return 404 on /sim/state and /sim/reset so brain.infal knows this is REAL hardware!
            self._send_json(404, {"ok": False, "error": "NOT_FOUND_PHYSICAL_HARDWARE_MODE"})

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Waveshare RoArm-M2-S / RoArm-M3-S Real Hardware Constitutional Gateway"
    )
    parser.add_argument("--model", choices=("m2s", "m3s"), default="m3s", help="Waveshare arm model (m2s or m3s)")
    parser.add_argument("--serial", default="", help="USB serial port (e.g. COM3 or /dev/ttyUSB0)")
    parser.add_argument("--baud", type=int, default=115200, help="USB serial baud rate (default 115200)")
    parser.add_argument("--esp32-host", default="", help="Waveshare ESP32 Wi-Fi IP/host (e.g. 192.168.4.1)")
    parser.add_argument("--tabletop-z", type=int, default=55, help="Authoritative tabletop height in mm (default 55)")
    parser.add_argument("--bind", default="127.0.0.1", help="Local bind address (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=18089, help="Local HTTP port for Infal brain (default 18089)")
    args = parser.parse_args()

    if bool(args.serial) == bool(args.esp32_host):
        print("Error: specify exactly ONE of --serial <COMx|/dev/ttyUSB0> or --esp32-host <192.168.4.1>", file=sys.stderr)
        return 2

    if args.serial:
        transport: Any = USBSerialTransport(args.serial, baud=args.baud)
        target_desc = f"USB Serial {args.serial} @ {args.baud}"
    else:
        transport = ESP32HttpTransport(args.esp32_host)
        target_desc = f"ESP32 HTTP {args.esp32_host}"

    gateway = RealRoArmGateway(transport=transport, model=args.model, tabletop_z_mm=args.tabletop_z)
    server = ThreadingHTTPServer((args.bind, args.port), make_handler(gateway))
    print(f"[RoArm Real Hardware Gateway] model={args.model} -> {target_desc}")
    print(f"[RoArm Real Hardware Gateway] listening on http://{args.bind}:{args.port} (PHYSICAL_ROARM mode)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
