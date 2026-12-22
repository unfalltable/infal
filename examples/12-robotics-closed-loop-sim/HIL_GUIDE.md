# Hardware-in-the-Loop (HIL) Wiring & SocketCAN / RS-485 Guide

This guide documents how to move Flagship #2 ([`controller.infal`](controller.infal)) from software simulation (`sim_plant.py`) onto a **real Linux SocketCAN (`can0`) or USB-RS485 hardware bus** using [`hil_bridge.py`](hil_bridge.py).

> **Honest Verification Boundary**:
> - **Verified today**: Linux kernel SocketCAN (`vcan0`, `socket.AF_CAN / CAN_RAW`) closed-loop execution with `controller.infal` (real kernel CAN 2.0B Extended ID frames `0x10000001` / `0x10000002`, IEEE CRC-32 validation, 50 Hz pacing, and 95°C thermal runaway E-stop).
> - **Pending physical hardware**: Actual bench testing against physical motor drivers & actuators over `can0` / RS-485.
> - **Hard Safety Mandate**: Infal runs on a general-purpose OS above hardware safety layers. Every physical motor/arm setup **MUST** include an independent wired mushroom E-stop switch cutting motor bus power directly — never rely on software frames alone.

---

## 1. Low-Cost Bench HIL Hardware BOM (~\$45–\$140)

| Component | Recommended Spec | Approx. Cost |
|---|---|---:|
| **Host Controller** | Linux x86_64 PC or Raspberry Pi / Jetson running `infal` (`v0.60.0+`) | Existing |
| **Bus Adapter (CAN)** | USB-to-CAN adapter with native Linux SocketCAN (`gs_usb` / CANable 2.0 / PCAN-USB) | \$15–\$35 |
| **Bus Adapter (Alt: RS-485)** | Isolated CH340/FT232 USB-to-RS485 adapter (`115200` baud) | \$8–\$15 |
| **Actuator** | Single CAN-capable brushless actuator / stepper-servo (e.g. ODrive / MIT-protocol / CANopen servo) | \$25–\$80 |
| **Mandatory Hardware Safety** | Inline 24V Mushroom E-Stop switch + 120 Ω CAN termination resistors | \$5–\$10 |

---

## 2. Step 1 — Verify on Linux Kernel Virtual CAN (`vcan0`, Zero Hardware Required)

```bash
# 1. Create a real Linux kernel virtual CAN interface
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set up vcan0

# 2. Terminal A: launch the SocketCAN bridge + virtual CAN motor node (with 95°C fault at tick 90)
python3 examples/12-robotics-closed-loop-sim/hil_bridge.py \
  --transport socketcan --iface vcan0 --sim-motor --fault-tick 90 --ticks 130 \
  --ctrl-port 19501 --plant-port 19502

# 3. Terminal B: launch the Infal 50 Hz real-time controller
./infal run examples/12-robotics-closed-loop-sim/controller.infal -- 19501 19502 180

# 4. Cleanup
sudo ip link del vcan0
```

---

## 3. Step 2 — Switch to Physical Hardware (`can0` or USB-RS485)

### Physical SocketCAN (`can0` @ 500 kbps)

```bash
# Bring up physical USB-CAN adapter
sudo ip link set can0 type can bitrate 500000
sudo ip link set up can0

# Terminal A: bridge Infal <-> real physical CAN bus (omit --sim-motor!)
python3 examples/12-robotics-closed-loop-sim/hil_bridge.py \
  --transport socketcan --iface can0 --ctrl-port 19501 --plant-port 19502 --timeout 3600

# Terminal B: launch Infal 50 Hz controller (0 = continuous until stop frame or fault)
./infal run examples/12-robotics-closed-loop-sim/controller.infal -- 19501 19502 0
```

### Physical USB-RS485 (`/dev/ttyUSB0` @ 115200 baud)

```bash
pip install pyserial
python3 examples/12-robotics-closed-loop-sim/hil_bridge.py \
  --transport rs485 --serial-port /dev/ttyUSB0 --baud 115200 \
  --ctrl-port 19501 --plant-port 19502
```

---

## 4. Wire Frame Contract

| Direction | CAN 2.0B Extended ID | DLC | Binary Struct (Big-Endian) | Notes |
|---|---:|---:|---|---|
| **Infal → Motor** | `0x10000001` | 8 | `>H h H H` (`cmd`, `torque`, `seq`, `flags`) | `cmd=201` nominal, `cmd=255` E-stop, `torque ∈ [-1000, 1000]`; CRC-32 error forces `(255, 0)` |
| **Motor → Infal** | `0x10000002` | 8 | `>h H h H` (`angle_cdeg`, `temp_0p1C`, `cur_10mA`, `seq`) | Forwarded at 50 Hz to `controller.infal` |
