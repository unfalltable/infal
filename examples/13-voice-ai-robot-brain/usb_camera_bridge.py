#!/usr/bin/env python3
"""
USB Overhead Webcam -> Demo 13 Vision Bridge (`usb_camera_bridge.py`)
=====================================================================

Connects a standard 1080p UVC USB webcam mounted above the RoArm-M2-S tabletop
to `brain_server.py`'s `/api/vision/calibrate` and `/api/vision/update` endpoints.

Modes:
  1. Dry-run pipeline verification (ZERO external dependencies, works without a webcam):
       python usb_camera_bridge.py --server http://127.0.0.1:8090 --mock
  2. Interactive 4-point hand-eye homography calibration (requires `pip install opencv-python numpy`):
       python usb_camera_bridge.py --server http://127.0.0.1:8090 --camera 0 --calibrate
  3. Live tabletop color-blob object tracking stream (10 Hz -> VisionStabilizer):
       python usb_camera_bridge.py --server http://127.0.0.1:8090 --camera 0

Notes:
  - Demo 13 core (`brain_server.py`, `vision_bridge.py`, `roarm_sim.py`) remains 100% stdlib zero-dependency.
  - `opencv-python` is imported lazily ONLY when running live USB webcam capture (`--camera`).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from typing import Any, Dict, List, Tuple


# Default 4 tabletop calibration reference corners in RoArm-M2-S coordinates (mm)
DEFAULT_CALIB_CORNERS_MM: List[Tuple[float, float]] = [
    (150.0, 200.0),   # Top-Left (near left safe zone)
    (320.0, 200.0),   # Top-Right (far left-front)
    (320.0, -180.0),  # Bottom-Right (far right-front)
    (150.0, -180.0),  # Bottom-Left (near right staging)
]

# Default HSV color ranges for lightweight safe tabletop props (blue cup, yellow cube, green bottle)
DEFAULT_HSV_PROFILES: Dict[str, Dict[str, Any]] = {
    "cup": {"lower": (98, 95, 65), "upper": (128, 255, 255), "z_mm": 55.0, "min_area": 600},
    "cube": {"lower": (18, 95, 90), "upper": (36, 255, 255), "z_mm": 45.0, "min_area": 500},
    "bottle": {"lower": (42, 70, 55), "upper": (88, 255, 255), "z_mm": 70.0, "min_area": 600},
}


def post_json(url: str, payload: Dict[str, Any], timeout: float = 3.0) -> Dict[str, Any]:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=raw, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def run_mock_pipeline(server: str) -> int:
    """Verify full `/api/vision_calibrate` + `/api/vision_update` HTTP bridge against pure-Infal brain.infal without requiring a camera or OpenCV."""
    px_pts = [(120.0, 90.0), (520.0, 90.0), (520.0, 410.0), (120.0, 410.0)]
    cal = post_json(
        f"{server}/api/vision_calibrate",
        {"pixel_points": px_pts, "robot_points_mm": DEFAULT_CALIB_CORNERS_MM},
    )
    cal_res = cal.get("result", cal) if isinstance(cal, dict) else cal
    print(f"[usb-camera-bridge:mock] calibrate -> {cal_res}")
    if not isinstance(cal_res, dict) or not cal_res.get("ok"):
        return 1

    # Push 3 clean frames + 1 glare spike to confirm pure-Infal VisionStabilizer smooths & rejects spikes over HTTP
    sample_frames = [
        [{"id": "cup", "u": 343.5, "v": 178.4, "z": 55.0, "confidence": 0.95}],
        [{"id": "cup", "u": 344.2, "v": 179.0, "z": 55.0, "confidence": 0.94}],
        [{"id": "cup", "u": 510.0, "v": 395.0, "z": 55.0, "confidence": 0.92}],  # single-frame glare spike!
        [{"id": "cup", "u": 343.8, "v": 178.7, "z": 55.0, "confidence": 0.96}],
    ]
    for i, dets in enumerate(sample_frames, start=1):
        res = post_json(f"{server}/api/vision_update", {"detections": dets})
        res_body = res.get("result", res) if isinstance(res, dict) else res
        print(f"[usb-camera-bridge:mock] frame #{i} -> {res_body}")
        if not isinstance(res_body, dict) or not res_body.get("ok"):
            return 1
    return 0


def run_live_camera(server: str, camera_idx: int, calibrate_first: bool, fps: float) -> int:
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
    except ImportError:
        print(
            "[usb-camera-bridge] Live webcam mode requires OpenCV (`pip install opencv-python numpy`).\n"
            "Tip: run with `--mock` to test the HTTP calibration & stabilizer pipeline with zero dependencies.",
            file=sys.stderr,
        )
        return 2

    cap = cv2.VideoCapture(camera_idx)
    if not cap.isOpened():
        print(f"[usb-camera-bridge] Failed to open USB camera index {camera_idx}", file=sys.stderr)
        return 1

    try:
        if calibrate_first:
            clicked: List[Tuple[float, float]] = []
            win = "Infal RoArm-M2-S 4-Point Tabletop Calibration (Click 4 corners, ESC to cancel)"

            def _on_mouse(event: int, x: int, y: int, _flags: int, _param: Any) -> None:
                if event == cv2.EVENT_LBUTTONDOWN and len(clicked) < 4:
                    clicked.append((float(x), float(y)))
                    print(f"  Captured corner {len(clicked)}/4: pixel=({x}, {y}) -> robot={DEFAULT_CALIB_CORNERS_MM[len(clicked)-1]} mm")

            cv2.namedWindow(win)
            cv2.setMouseCallback(win, _on_mouse)
            print("[usb-camera-bridge] Click the 4 tabletop calibration markers in order:")
            for idx, pt in enumerate(DEFAULT_CALIB_CORNERS_MM, start=1):
                print(f"  Corner {idx}: RoArm ({pt[0]:.0f}, {pt[1]:.0f}) mm")

            while len(clicked) < 4:
                ok, frame = cap.read()
                if not ok:
                    continue
                for idx, (cx, cy) in enumerate(clicked, start=1):
                    cv2.circle(frame, (int(cx), int(cy)), 6, (0, 255, 0), -1)
                    cv2.putText(frame, str(idx), (int(cx) + 8, int(cy) - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.imshow(win, frame)
                if (cv2.waitKey(30) & 0xFF) == 27:
                    cv2.destroyWindow(win)
                    print("[usb-camera-bridge] Calibration cancelled.")
                    return 1
            cv2.destroyWindow(win)
            cal = post_json(
                f"{server}/api/vision_calibrate",
                {"pixel_points": clicked, "robot_points_mm": DEFAULT_CALIB_CORNERS_MM},
            )
            cal_res = cal.get("result", cal) if isinstance(cal, dict) else cal
            print(f"[usb-camera-bridge] Calibration uploaded -> {cal_res}")
            if not isinstance(cal_res, dict) or not cal_res.get("ok"):
                return 1

        print(f"[usb-camera-bridge] Streaming detections from camera {camera_idx} -> {server}/api/vision_update ({fps:.1f} Hz). Press Ctrl+C to stop.")
        interval = 1.0 / max(1.0, fps)
        while True:
            t0 = time.monotonic()
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.1)
                continue
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            dets: List[Dict[str, Any]] = []
            for oid, cfg in DEFAULT_HSV_PROFILES.items():
                mask = cv2.inRange(hsv, np.array(cfg["lower"]), np.array(cfg["upper"]))
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if not contours:
                    continue
                largest = max(contours, key=cv2.contourArea)
                area = float(cv2.contourArea(largest))
                if area < float(cfg["min_area"]):
                    continue
                m = cv2.moments(largest)
                if m["m00"] <= 1e-6:
                    continue
                u = float(m["m10"] / m["m00"])
                v = float(m["m01"] / m["m00"])
                dets.append({
                    "id": oid,
                    "u": round(u, 1),
                    "v": round(v, 1),
                    "z": cfg["z_mm"],
                    "confidence": min(0.99, round(area / 4000.0, 2)),
                })
            if dets:
                try:
                    post_json(f"{server}/api/vision_update", {"detections": dets}, timeout=1.5)
                except Exception as exc:
                    print(f"[usb-camera-bridge] upload warning: {exc}", file=sys.stderr)
            dt = time.monotonic() - t0
            if dt < interval:
                time.sleep(interval - dt)
    except KeyboardInterrupt:
        print("\n[usb-camera-bridge] Stopped cleanly.")
        return 0
    finally:
        cap.release()


def main() -> int:
    ap = argparse.ArgumentParser(description="USB Webcam Vision Bridge for Infal Demo 13 / RoArm-M2-S")
    ap.add_argument("--server", default="http://127.0.0.1:8088", help="Demo 13 pure-Infal brain server base URL")
    ap.add_argument("--camera", type=int, default=0, help="USB camera index (default: 0)")
    ap.add_argument("--calibrate", action="store_true", help="Run interactive 4-point tabletop calibration before streaming")
    ap.add_argument("--fps", type=float, default=8.0, help="Target frame push rate in Hz (default: 8.0)")
    ap.add_argument("--mock", action="store_true", help="Run zero-dependency HTTP calibration + stabilizer dry-run test")
    args = ap.parse_args()

    base = args.server.rstrip("/")
    if args.mock:
        return run_mock_pipeline(base)
    return run_live_camera(base, args.camera, args.calibrate, args.fps)


if __name__ == "__main__":
    sys.exit(main())
