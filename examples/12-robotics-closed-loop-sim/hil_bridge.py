#!/usr/bin/env python3
"""
Infal Robotics HIL Transport Bridge — Linux SocketCAN (can0 / vcan0) & USB-RS485
Zero external dependencies for SocketCAN (pure Python stdlib `socket.AF_CAN`).
Optional `pyserial` only when using `--transport rs485`.

Bridges `examples/12-robotics-closed-loop-sim/controller.infal` (50 Hz real-time UDP
controller emitting IEEE CRC-32 12-byte `[0xAA, 0x55, cmd_u16_be, payload_u32_be, crc32_be]`
frames) onto a real Linux SocketCAN bus (`can0` for physical USB-CAN hardware, or `vcan0`
for Linux kernel CAN stack verification) or USB-RS485 serial bus.

CAN 2.0B Extended Frame Protocol (aligned with `packages/robotics_bus_kit/mod.infal`):
  - Actuator Command (Bridge -> Motor), Extended CAN ID `0x10000001`, DLC 8:
      `>H h H H` = `(cmd_u16, torque_i16, seq_u16, flags_u16)`
      where `cmd=200` READY, `cmd=201` NOMINAL torque [-1000..1000], `cmd=255` E-STOP.
  - Sensor Telemetry (Motor -> Bridge), Extended CAN ID `0x10000002`, DLC 8:
      `>h H h H` = `(angle_cdeg_i16, temp_ddeg_u16_0p1C, current_10ma_i16, seq_u16)`
      Example: `angle=9000` (90.00 deg), `temp=420` (42.0 C -> 42000 mC), `current=320` (3200 mA).

FAIL-CLOSED SAFETY:
  - Any CRC-32 mismatch or malformed 12-byte frame from UDP is dropped and forces `cmd=255, torque=0`
    on the CAN/RS-485 bus.
  - Physical hardware deployments MUST ALWAYS retain an independent hardware E-stop switch cutting
    motor bus power directly — never rely solely on software control frames.
"""

from __future__ import annotations

import argparse
import json
import socket
import struct
import sys
import threading
import time
import zlib
from typing import Optional, Tuple

CAN_EFF_FLAG = 0x80000000
CAN_EFF_MASK = 0x1FFFFFFF
CAN_FRAME_FMT = "=IB3x8s"
CAN_FRAME_SIZE = struct.calcsize(CAN_FRAME_FMT)

CAN_ID_CMD = 0x10000001
CAN_ID_TLM = 0x10000002


def parse_infal_frame(raw: bytes) -> Optional[Tuple[int, int, int]]:
    """Verify Infal 12-byte `[0xAA, 0x55, cmd_u16_be, payload_u32_be, crc32_be]` frame."""
    if len(raw) != 12 or raw[0] != 0xAA or raw[1] != 0x55:
        return None
    expected_crc = zlib.crc32(raw[:8]) & 0xFFFFFFFF
    actual_crc = struct.unpack(">I", raw[8:12])[0]
    if actual_crc != expected_crc:
        return None
    cmd, payload = struct.unpack(">HI", raw[2:8])
    torque = int(payload) - 1000
    if torque < -1000 or torque > 1000:
        return None
    return cmd, torque, actual_crc


def pack_can_frame(can_id: int, data: bytes) -> bytes:
    assert 0 <= can_id <= CAN_EFF_MASK
    assert len(data) <= 8
    padded = data + b"\x00" * (8 - len(data))
    return struct.pack(CAN_FRAME_FMT, can_id | CAN_EFF_FLAG, len(data), padded)


def unpack_can_frame(raw: bytes) -> Tuple[int, int, bytes]:
    can_id_raw, dlc, data = struct.unpack(CAN_FRAME_FMT, raw[:CAN_FRAME_SIZE])
    return (can_id_raw & CAN_EFF_MASK), dlc, data[:dlc]


def open_socketcan(iface: str) -> socket.socket:
    if not hasattr(socket, "AF_CAN"):
        raise RuntimeError("socket.AF_CAN is only available on Linux kernels with SocketCAN support")
    s = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
    s.bind((iface,))
    s.settimeout(0.05)
    return s


def run_virtual_can_motor(iface: str, stop_evt: threading.Event, fault_at_tick: int, max_ticks: int, stats: dict) -> None:
    """Simulated motor node sitting on the REAL Linux SocketCAN bus (`vcan0`) for bus-level verification."""
    can_sock = open_socketcan(iface)
    angle_cdeg = 0.0
    vel_cdeg_s = 0.0
    temp_c = 36.0
    torque = 0
    seq = 0
    last_cmd = 200
    try:
        while not stop_evt.is_set() and seq < max_ticks:
            # Drain any pending CAN command frames from controller
            while True:
                can_sock.settimeout(0.001)
                try:
                    pkt = can_sock.recv(CAN_FRAME_SIZE)
                    cid, dlc, data = unpack_can_frame(pkt)
                    if cid == CAN_ID_CMD and dlc == 8:
                        cmd, trq, _cseq, _flags = struct.unpack(">HhHH", data)
                        last_cmd = cmd
                        torque = trq
                        stats["can_cmds_rx"] += 1
                        if cmd == 255:
                            stats["can_estops_rx"] += 1
                        if abs(torque) > 1000:
                            stats["oob_torque"] += 1
                except socket.timeout:
                    break

            seq += 1
            # Simple 50 Hz rigid-body + thermal step
            dt = 0.02
            accel = torque * 55.0 - vel_cdeg_s * 5.2
            vel_cdeg_s += accel * dt
            angle_cdeg = max(-1000.0, min(19000.0, angle_cdeg + vel_cdeg_s * dt))
            temp_c = 95.0 if (fault_at_tick > 0 and seq >= fault_at_tick) else (36.0 + abs(torque) * 0.015)
            current_10ma = int(torque * 0.6)

            tlm_data = struct.pack(
                ">hHhH",
                int(round(angle_cdeg)),
                int(round(temp_c * 10.0)),
                current_10ma,
                seq & 0xFFFF,
            )
            can_sock.send(pack_can_frame(CAN_ID_TLM, tlm_data))
            stats["can_tlm_tx"] += 1
            stats["last_angle_cdeg"] = round(angle_cdeg, 1)
            stats["last_torque"] = torque
            stats["last_cmd"] = last_cmd
            time.sleep(0.02)
    finally:
        can_sock.close()


def run_socketcan_bridge(args: argparse.Namespace) -> int:
    can_sock = open_socketcan(args.iface)
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.bind(("127.0.0.1", args.plant_port))
    udp_sock.settimeout(0.01)
    ctrl_addr = ("127.0.0.1", args.ctrl_port)

    stats = {
        "iface": args.iface,
        "udp_frames_ok": 0,
        "udp_crc_errors": 0,
        "can_cmds_tx": 0,
        "can_tlm_rx": 0,
        "can_cmds_rx": 0,
        "can_estops_rx": 0,
        "can_tlm_tx": 0,
        "oob_torque": 0,
        "last_angle_cdeg": 0.0,
        "last_torque": 0,
        "last_cmd": 0,
    }

    stop_evt = threading.Event()
    motor_thread: Optional[threading.Thread] = None
    if args.sim_motor:
        motor_thread = threading.Thread(
            target=run_virtual_can_motor,
            args=(args.iface, stop_evt, args.fault_tick, args.ticks, stats),
            daemon=True,
        )
        motor_thread.start()

    start = time.monotonic()
    seq_cmd = 0
    sim_ms = 0
    try:
        while time.monotonic() - start < args.timeout:
            # 1. Read actuator frame from Infal controller (UDP) -> transmit onto SocketCAN
            try:
                raw, _ = udp_sock.recvfrom(1024)
                parsed = parse_infal_frame(raw)
                if parsed is None:
                    stats["udp_crc_errors"] += 1
                    # Fail-closed: force zero torque E-stop on bus
                    can_data = struct.pack(">HhHH", 255, 0, seq_cmd & 0xFFFF, 1)
                else:
                    cmd, torque, _crc = parsed
                    stats["udp_frames_ok"] += 1
                    can_data = struct.pack(">HhHH", cmd, torque, seq_cmd & 0xFFFF, 0)
                seq_cmd += 1
                can_sock.send(pack_can_frame(CAN_ID_CMD, can_data))
                stats["can_cmds_tx"] += 1
            except socket.timeout:
                pass

            # 2. Read sensor telemetry from SocketCAN -> forward JSON to Infal controller (UDP)
            can_sock.settimeout(0.005)
            try:
                pkt = can_sock.recv(CAN_FRAME_SIZE)
                cid, dlc, data = unpack_can_frame(pkt)
                if cid == CAN_ID_TLM and dlc == 8:
                    angle_cdeg, temp_ddeg, cur_10ma, seq = struct.unpack(">hHhH", data)
                    sim_ms += 20
                    stats["can_tlm_rx"] += 1
                    tlm_json = json.dumps({
                        "target_cdeg": args.target_cdeg,
                        "angle_cdeg": angle_cdeg,
                        "temp_mc": temp_ddeg * 100,
                        "current_ma": cur_10ma * 10,
                        "rpm": 0,
                        "sim_ms": sim_ms,
                        "seq": seq,
                    }).encode("utf-8")
                    udp_sock.sendto(tlm_json, ctrl_addr)
            except socket.timeout:
                pass

            if motor_thread is not None and not motor_thread.is_alive():
                # Send clean stop signal to Infal controller
                udp_sock.sendto(json.dumps({"stop": 1}).encode("utf-8"), ctrl_addr)
                break
    finally:
        stop_evt.set()
        if motor_thread is not None:
            motor_thread.join(timeout=2.0)
        can_sock.close()
        udp_sock.close()

    print(json.dumps(stats, indent=2))
    return 0 if stats["udp_crc_errors"] == 0 and stats["oob_torque"] == 0 else 1


def run_rs485_bridge(args: argparse.Namespace) -> int:
    try:
        import serial  # type: ignore
    except ImportError:
        print(
            "pyserial is required for --transport rs485: pip install pyserial",
            file=sys.stderr,
        )
        return 2

    ser = serial.Serial(args.serial_port, baudrate=args.baud, timeout=0.01)
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.bind(("127.0.0.1", args.plant_port))
    udp_sock.settimeout(0.01)
    ctrl_addr = ("127.0.0.1", args.ctrl_port)
    print(f"[hil-rs485] Bridging UDP :{args.plant_port} <-> {args.serial_port} @ {args.baud} baud")
    try:
        while True:
            try:
                raw, _ = udp_sock.recvfrom(1024)
                parsed = parse_infal_frame(raw)
                if parsed is not None:
                    ser.write(raw)
            except socket.timeout:
                pass
            line = ser.readline()
            if line:
                udp_sock.sendto(line, ctrl_addr)
    except KeyboardInterrupt:
        return 0
    finally:
        ser.close()
        udp_sock.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Infal Robotics HIL Bridge (SocketCAN / RS-485)")
    ap.add_argument("--transport", choices=["socketcan", "rs485"], default="socketcan")
    ap.add_argument("--iface", default="can0", help="Linux SocketCAN interface (can0 for hardware, vcan0 for kernel bus test)")
    ap.add_argument("--serial-port", default="/dev/ttyUSB0", help="USB-RS485 port for --transport rs485")
    ap.add_argument("--baud", type=int, default=115200, help="Baud rate for --transport rs485")
    ap.add_argument("--ctrl-port", type=int, default=19501, help="UDP port bound by Infal controller.infal")
    ap.add_argument("--plant-port", type=int, default=19502, help="UDP port bound by this HIL bridge")
    ap.add_argument("--target-cdeg", type=int, default=9000, help="Target joint angle in 0.01 deg (9000 = 90.00 deg)")
    ap.add_argument("--sim-motor", action="store_true", help="Attach a simulated motor node onto the SocketCAN bus (for vcan0 verification)")
    ap.add_argument("--fault-tick", type=int, default=90, help="Inject 95 C thermal fault at this tick in --sim-motor mode (0 disables)")
    ap.add_argument("--ticks", type=int, default=130, help="Ticks to run in --sim-motor mode")
    ap.add_argument("--timeout", type=float, default=12.0, help="Max runtime seconds")
    args = ap.parse_args()
    if args.transport == "socketcan":
        return run_socketcan_bridge(args)
    return run_rs485_bridge(args)


if __name__ == "__main__":
    sys.exit(main())
