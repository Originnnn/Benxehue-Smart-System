#!/usr/bin/env python3
"""
RTSP-to-MJPEG Live Stream Bridge Server for Browser Gate Monitor
================================================================
Chuyển tiếp luồng RTSP từ Camera IP Imou (Cổng Vào / Cổng Ra) sang HTTP MJPEG
để hiển thị trực tiếp trên trình duyệt tại /admin/gate-monitor.
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import argparse
from datetime import datetime
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
import os
from pathlib import Path
import sqlite3
import sys
import threading
import time
from typing import Dict, Optional
from urllib.parse import urlparse

import cv2
import numpy as np

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from stream_reader import RTSPStreamReader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("StreamServer")

DEFAULT_CAMERAS: Dict[str, Dict[str, str]] = {
    "CAM_IN_01": {
        "gate_type": "in",
        "ip_address": "192.168.1.12",
        "rtsp_url": "",
    },
    "CAM_OUT_01": {
        "gate_type": "out",
        "ip_address": "192.168.1.13",
        "rtsp_url": "",
    },
}

MAX_OVERLAY_BODY_BYTES = 65536


def _read_env_camera_overrides(env_path: Optional[Path] = None) -> Dict[str, str]:
    """Đọc các biến CAM_IN_01_RTSP / CAM_OUT_01_RTSP từ kiosk_rental/.env nếu có."""
    target = env_path or (Path(current_dir).parent / "kiosk_rental" / ".env")
    overrides: Dict[str, str] = {}
    if not target.exists():
        return overrides
    try:
        for raw_line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            if key in ("CAM_IN_01_RTSP", "CAM_OUT_01_RTSP"):
                val = val.strip().strip('"').strip("'")
                if val:
                    overrides[key] = val
    except Exception as exc:
        logger.warning(f"Khong the doc .env ({target}): {exc}")
    return overrides


def load_camera_configs(
    in_url: Optional[str] = None,
    out_url: Optional[str] = None,
    sqlite_path: Optional[Path] = None,
    env_path: Optional[Path] = None,
) -> Dict[str, Dict[str, str]]:
    """Tải cấu hình camera theo thứ tự ưu tiên: CLI > OS ENV > .env > SQLite > Mặc định."""
    configs = {code: dict(info) for code, info in DEFAULT_CAMERAS.items()}

    db_path = sqlite_path or (Path(current_dir).parent / "kiosk_rental" / "database" / "database.sqlite")
    if db_path.exists():
        try:
            conn = sqlite3.connect(str(db_path), timeout=2.0)
            rows = conn.execute(
                "SELECT camera_code, gate_type, ip_address, rtsp_url FROM gate_cameras "
                "WHERE camera_code IN ('CAM_IN_01', 'CAM_OUT_01')"
            ).fetchall()
            conn.close()
            for camera_code, gate_type, ip_address, rtsp_url in rows:
                if camera_code in configs and rtsp_url:
                    configs[camera_code]["gate_type"] = gate_type or configs[camera_code]["gate_type"]
                    configs[camera_code]["ip_address"] = ip_address or configs[camera_code]["ip_address"]
                    configs[camera_code]["rtsp_url"] = rtsp_url
        except Exception as exc:
            logger.warning(f"Khong the doc gate_cameras tu SQLite ({db_path}): {exc}")

    dotenv_overrides = _read_env_camera_overrides(env_path)
    if "CAM_IN_01_RTSP" in dotenv_overrides:
        configs["CAM_IN_01"]["rtsp_url"] = dotenv_overrides["CAM_IN_01_RTSP"]
    if "CAM_OUT_01_RTSP" in dotenv_overrides:
        configs["CAM_OUT_01"]["rtsp_url"] = dotenv_overrides["CAM_OUT_01_RTSP"]

    env_in = os.environ.get("CAM_IN_01_RTSP")
    env_out = os.environ.get("CAM_OUT_01_RTSP")
    if env_in:
        configs["CAM_IN_01"]["rtsp_url"] = env_in
    if env_out:
        configs["CAM_OUT_01"]["rtsp_url"] = env_out

    if in_url:
        configs["CAM_IN_01"]["rtsp_url"] = in_url
    if out_url:
        configs["CAM_OUT_01"]["rtsp_url"] = out_url

    for info in configs.values():
        info["rtsp_url"] = RTSPStreamReader.normalize_rtsp_url(info["rtsp_url"])
        parsed = urlparse(info["rtsp_url"])
        if parsed.scheme in ("rtsp", "rtsps", "http", "https") and parsed.hostname:
            info["ip_address"] = parsed.hostname

    return configs


def build_status_frame(camera_code: str, ip_address: str, gate_type: str, reconnect_count: int) -> np.ndarray:
    """Tạo khung hình chẩn đoán khi camera đang kết nối lại hoặc chưa thông mạng."""
    frame = np.zeros((540, 960, 3), dtype=np.uint8)
    frame[:, :] = (23, 19, 15)  # Dark slate BGR

    accent = (129, 185, 16) if gate_type == "in" else (246, 130, 59)
    cv2.rectangle(frame, (24, 24), (936, 516), (51, 41, 30), 2)
    cv2.putText(
        frame,
        f"{camera_code} | GATE {'IN' if gate_type == 'in' else 'OUT'}",
        (54, 92),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.05,
        accent,
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        f"IP: {ip_address}:554 | RTSP STREAM CONNECTING...",
        (54, 160),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.78,
        (235, 240, 245),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        f"Reconnect attempts: {reconnect_count} | Time: {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}",
        (54, 215),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (160, 174, 192),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        "Check LAN/Wi-Fi connectivity & RTSP enabled in Imou Life app.",
        (54, 468),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.60,
        (140, 160, 180),
        1,
        cv2.LINE_AA,
    )
    return frame


def encode_jpeg(frame: np.ndarray, max_width: int = 1280, quality: int = 80) -> Optional[bytes]:
    """Resize khung hình nếu quá lớn và mã hóa sang JPEG bytes."""
    h, w = frame.shape[:2]
    if w > max_width:
        scale = max_width / float(w)
        frame = cv2.resize(frame, (max_width, int(h * scale)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        return None
    return buf.tobytes()


def draw_live_ai_overlay(frame: np.ndarray, overlay: Dict, max_width: int = 960) -> np.ndarray:
    """Vẽ khung AI realtime dựa trên tọa độ vừa suy luận từ alpr_pipeline (không dùng dữ liệu dựng sẵn)."""
    h, w = frame.shape[:2]
    if w > max_width:
        scale = max_width / float(w)
        vis = cv2.resize(frame, (max_width, int(h * scale)), interpolation=cv2.INTER_LINEAR)
    else:
        vis = frame.copy()

    out_h, out_w = vis.shape[:2]
    src_w = float(overlay.get("src_w") or w or out_w)
    src_h = float(overlay.get("src_h") or h or out_h)
    sx = out_w / max(1.0, src_w)
    sy = out_h / max(1.0, src_h)

    zones = overlay.get("zones") or {}
    if isinstance(zones, dict):
        zone_specs = [
            ("detection_roi", (40, 200, 80), 0.10, "[1] PRE-READ"),
            ("trigger_zone", (0, 215, 255), 0.14, "[2] TRIGGER - MO BARIE"),
        ]
        all_pts = []
        zone_polys = []
        for z_key, z_color, z_alpha, z_title in zone_specs:
            norm_poly = zones.get(z_key) or []
            if len(norm_poly) >= 3:
                pts = np.array(
                    [[int(round(float(px) * out_w)), int(round(float(py) * out_h))] for px, py in norm_poly],
                    dtype=np.int32,
                ).reshape((-1, 1, 2))
                zone_polys.append((z_color, z_title, pts))
                all_pts.append(pts)

        if all_pts:
            merged = np.vstack(all_pts)
            rx1 = max(0, int(np.min(merged[:, 0, 0])))
            ry1 = max(0, int(np.min(merged[:, 0, 1])))
            rx2 = min(out_w, int(np.max(merged[:, 0, 0])) + 1)
            ry2 = min(out_h, int(np.max(merged[:, 0, 1])) + 1)
            if rx2 > rx1 and ry2 > ry1:
                roi_sub = vis[ry1:ry2, rx1:rx2]
                fill_sub = roi_sub.copy()
                for z_color, _z_title, pts in zone_polys:
                    shifted = pts.copy()
                    shifted[:, 0, 0] -= rx1
                    shifted[:, 0, 1] -= ry1
                    cv2.fillPoly(fill_sub, [shifted], z_color)
                cv2.addWeighted(fill_sub, 0.12, roi_sub, 0.88, 0, dst=roi_sub)

        for z_color, z_title, pts in zone_polys:
            cv2.polylines(vis, [pts], isClosed=True, color=z_color, thickness=2, lineType=cv2.LINE_AA)
            (ltw, lth), _ = cv2.getTextSize(z_title, cv2.FONT_HERSHEY_SIMPLEX, 0.46, 1)
            lx = max(4, min(out_w - ltw - 14, int(pts[0][0][0]) + 4))
            ly = max(lth + 10, min(out_h - 6, int(pts[0][0][1]) + lth + 10))
            cv2.rectangle(vis, (lx - 4, ly - lth - 6), (lx + ltw + 6, ly + 4), (15, 20, 28), -1)
            cv2.rectangle(vis, (lx - 4, ly - lth - 6), (lx + ltw + 6, ly + 4), z_color, 1)
            cv2.putText(vis, z_title, (lx, ly - 1), cv2.FONT_HERSHEY_SIMPLEX, 0.46, z_color, 1, cv2.LINE_AA)

    for v in overlay.get("vehicles", []):
        bbox = v.get("bbox", [])
        if len(bbox) != 4:
            continue
        x1, y1, x2, y2 = int(bbox[0] * sx), int(bbox[1] * sy), int(bbox[2] * sx), int(bbox[3] * sy)
        cv2.rectangle(vis, (x1, y1), (x2, y2), (40, 220, 80), 2)
        lbl = str(v.get("label") or v.get("class_name") or "vehicle")
        cv2.putText(vis, lbl, (x1, max(24, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 235, 90), 2, cv2.LINE_AA)

    for p in overlay.get("plates", []):
        bbox = p.get("bbox", [])
        if len(bbox) != 4:
            continue
        px1, py1, px2, py2 = int(bbox[0] * sx), int(bbox[1] * sy), int(bbox[2] * sx), int(bbox[3] * sy)
        locked = bool(p.get("locked", False))
        stage = p.get("stage") or ("locked" if locked else "voting")
        if stage == "locked" or locked:
            box_color = (60, 235, 80)
        elif stage == "pre_read":
            box_color = (255, 220, 0)
        elif stage == "retreating":
            box_color = (50, 60, 240)
        else:
            box_color = (0, 175, 255)
        cv2.rectangle(vis, (px1, py1), (px2, py2), box_color, 3)

        lbl = str(p.get("label") or "PLATE")
        (tw, th), _ = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, 0.62, 2)
        bg_y1 = max(4, py1 - th - 12)
        bg_y2 = bg_y1 + th + 10
        bg_x2 = min(out_w - 4, px1 + tw + 12)
        cv2.rectangle(vis, (px1, bg_y1), (bg_x2, bg_y2), (15, 20, 28), -1)
        cv2.rectangle(vis, (px1, bg_y1), (bg_x2, bg_y2), box_color, 1)
        cv2.putText(vis, lbl, (px1 + 6, bg_y2 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.62, box_color, 2, cv2.LINE_AA)

    banner = overlay.get("status_banner")
    if banner:
        b_stage = overlay.get("status_stage") or "voting"
        if b_stage == "locked":
            b_color = (60, 235, 80)
        elif b_stage == "pre_read":
            b_color = (255, 220, 0)
        elif b_stage == "retreating":
            b_color = (50, 60, 240)
        else:
            b_color = (0, 175, 255)
        (btw, bth), _ = cv2.getTextSize(str(banner), cv2.FONT_HERSHEY_SIMPLEX, 0.62, 2)
        bx1, by1 = 14, 12
        bx2 = min(out_w - 14, bx1 + btw + 20)
        by2 = by1 + bth + 16
        cv2.rectangle(vis, (bx1, by1), (bx2, by2), (15, 20, 28), -1)
        cv2.rectangle(vis, (bx1, by1), (bx2, by2), b_color, 2)
        cv2.putText(vis, str(banner), (bx1 + 10, by2 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.62, b_color, 2, cv2.LINE_AA)

    return vis


class CameraStreamRegistry:
    """Quản lý vòng đời các RTSPStreamReader cho toàn bộ camera cổng."""

    def __init__(self, configs: Dict[str, Dict[str, str]]):
        self.configs = configs
        self.readers: Dict[str, RTSPStreamReader] = {}
        self._jpeg_cache: Dict[str, tuple[float, bytes]] = {}
        self._overlay_jpeg_cache: Dict[str, tuple[float, float, bytes]] = {}
        self._overlays: Dict[str, Dict] = {}
        self._cache_lock = threading.Lock()

    def update_overlay(self, camera_code: str, overlay_payload: Dict) -> bool:
        """Cập nhật kết quả detect AI mới nhất để vẽ realtime lên /stream/<camera_code>."""
        if camera_code not in self.readers:
            return False
        now = time.time()
        entry = {
            "updated_at": now,
            "ttl": max(0.2, min(5.0, float(overlay_payload.get("ttl", 0.9)))),
            "src_w": int(overlay_payload.get("src_w", 0)),
            "src_h": int(overlay_payload.get("src_h", 0)),
            "vehicles": list(overlay_payload.get("vehicles", [])),
            "plates": list(overlay_payload.get("plates", [])),
            "zones": overlay_payload.get("zones"),
            "status_banner": overlay_payload.get("status_banner"),
            "status_stage": overlay_payload.get("status_stage"),
        }
        with self._cache_lock:
            self._overlays[camera_code] = entry
        return True

    def start_all(self):
        for code, info in self.configs.items():
            reader = RTSPStreamReader(
                rtsp_url=info["rtsp_url"],
                camera_name=code,
                reconnect_delay=3.0,
            )
            reader.start(async_connect=True)
            self.readers[code] = reader

    def stop_all(self):
        for reader in self.readers.values():
            reader.stop()

    def is_camera_online(self, camera_code: str) -> bool:
        """True khi reader đang chạy và frame gần nhất còn trong ngưỡng healthy."""
        reader = self.readers.get(camera_code)
        if reader is None or camera_code not in self.configs:
            return False
        stats = reader.get_fps_stats()
        return bool(stats.get("is_alive")) and bool(stats.get("is_healthy"))

    def get_frame_jpeg(
        self,
        camera_code: str,
        include_overlay: bool = False,
        frame_meta: Optional[Dict] = None,
    ) -> Optional[bytes]:
        reader = self.readers.get(camera_code)
        info = self.configs.get(camera_code)
        if not reader or not info:
            return None
        if not self.is_camera_online(camera_code):
            # Camera offline/không healthy: KHÔNG trả ảnh trạng thái JPEG 200 giả.
            return None

        ret, frame, frame_ts = reader.read()
        if frame_meta is not None:
            # Trả đúng timestamp của frame đã đọc (không đọc lại last_frame_time có thể lệch).
            frame_meta["frame_ts"] = float(frame_ts or 0.0)
        if ret and frame is not None:
            active_overlay = None
            if include_overlay:
                with self._cache_lock:
                    ov = self._overlays.get(camera_code)
                    if ov is not None and (time.time() - ov["updated_at"]) <= ov["ttl"]:
                        if ov["vehicles"] or ov["plates"] or ov.get("zones") or ov.get("status_banner"):
                            active_overlay = ov
                            cached_ov = self._overlay_jpeg_cache.get(camera_code)
                            if cached_ov is not None and cached_ov[0] == frame_ts and cached_ov[1] == ov["updated_at"]:
                                return cached_ov[2]

                if active_overlay is not None:
                    vis = draw_live_ai_overlay(frame, active_overlay, max_width=960)
                    ok, buf = cv2.imencode(".jpg", vis, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                    if ok:
                        encoded_ov = buf.tobytes()
                        with self._cache_lock:
                            self._overlay_jpeg_cache[camera_code] = (frame_ts, active_overlay["updated_at"], encoded_ov)
                        return encoded_ov

            if include_overlay:
                with self._cache_lock:
                    cached = self._overlay_jpeg_cache.get(camera_code)
                    if cached is not None and cached[0] == frame_ts and cached[1] == 0.0:
                        return cached[2]
                h_f, w_f = frame.shape[:2]
                vis_raw = cv2.resize(frame, (960, int(h_f * (960.0 / w_f))), interpolation=cv2.INTER_LINEAR) if w_f > 960 else frame
                ok, buf = cv2.imencode(".jpg", vis_raw, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                if ok:
                    encoded_raw = buf.tobytes()
                    with self._cache_lock:
                        self._overlay_jpeg_cache[camera_code] = (frame_ts, 0.0, encoded_raw)
                    return encoded_raw

            with self._cache_lock:
                cached = self._jpeg_cache.get(camera_code)
                if cached is not None and cached[0] == frame_ts:
                    return cached[1]
            encoded = encode_jpeg(frame)
            if encoded is not None:
                with self._cache_lock:
                    self._jpeg_cache[camera_code] = (frame_ts, encoded)
            return encoded

        # Không có frame hợp lệ dù health báo online (vd reader vừa mất frame) => None -> 503.
        return None

    def get_health_payload(self) -> Dict:
        cameras = {}
        now = time.time()
        for code, reader in self.readers.items():
            info = self.configs[code]
            stats = reader.get_fps_stats()
            last_frame_ts = float(getattr(reader, "last_frame_time", 0.0) or 0.0)
            cameras[code] = {
                "camera_code": code,
                "gate_type": info["gate_type"],
                "ip_address": info["ip_address"],
                "rtsp_sanitized": reader._sanitize_url(info["rtsp_url"]),
                "is_alive": stats["is_alive"],
                "is_healthy": stats["is_healthy"],
                "latency_seconds": stats["latency_seconds"],
                "reconnect_count": stats["reconnect_count"],
                # FR-P2-06.1: freshness để Gate Monitor/pipeline biết frame mới hay cũ.
                "last_frame_ts": round(last_frame_ts, 3) if last_frame_ts > 0 else None,
                "age_seconds": round(max(0.0, now - last_frame_ts), 3) if last_frame_ts > 0 else None,
            }
        return {"status": "ok", "cameras": cameras}


def make_handler(
    registry: CameraStreamRegistry,
    target_fps: float = 20.0,
    shutdown_event: Optional[threading.Event] = None,
    api_token: Optional[str] = None,
):
    """Tạo HTTP RequestHandler phục vụ MJPEG stream, snapshot và health check."""
    frame_interval = 1.0 / max(1.0, target_fps)
    stop_signal = shutdown_event or threading.Event()
    expected_token = (api_token if api_token is not None else os.getenv("STREAM_SERVER_TOKEN", "")).strip()

    class StreamHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _is_authorized(self) -> bool:
            if not expected_token:
                return True
            header_token = (
                self.headers.get("X-Stream-Token")
                or self.headers.get("X-Gate-Api-Key")
                or ""
            ).strip()
            auth_header = (self.headers.get("Authorization") or "").strip()
            if auth_header.startswith("Bearer "):
                header_token = auth_header[7:].strip()
            query = urlparse(self.path).query
            query_token = ""
            for part in query.split("&"):
                if part.startswith("token="):
                    query_token = part.split("=", 1)[1]
                    break
            return header_token == expected_token or query_token == expected_token

        def _send_cors_headers(self):
            allowed_origin = os.getenv("STREAM_CORS_ORIGIN", "*")
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")

        def _send_json_error(self, status: int, error: str, code: str, message: str = "", head_only: bool = False) -> None:
            body = json.dumps({"error": error, "camera_code": code, "message": message or error}).encode("utf-8")
            self.send_response(status)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            if not head_only:
                self.wfile.write(body)

        def do_OPTIONS(self):
            self.close_connection = True
            self.send_response(204)
            self._send_cors_headers()
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()

        def do_POST(self):
            self.close_connection = True
            if not self._is_authorized():
                self.send_error(401, "Unauthorized")
                return
            path = urlparse(self.path).path.rstrip("/")
            if not path.startswith("/overlay/"):
                self.send_error(404, "Not Found")
                return
            code = path.split("/overlay/", 1)[1]
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                if content_len < 0 or content_len > MAX_OVERLAY_BODY_BYTES:
                    self.send_error(413, "Payload Too Large")
                    return
                raw_body = self.rfile.read(content_len) if content_len > 0 else b"{}"
                payload = json.loads(raw_body.decode("utf-8"))
            except Exception as exc:
                self.send_error(400, f"Invalid JSON: {exc}")
                return
            if not registry.update_overlay(code, payload):
                self.send_error(404, f"Unknown camera: {code}")
                return
            body = b'{"status":"ok"}'
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            self._handle_request(head_only=True)

        def do_GET(self):
            self._handle_request(head_only=False)

        def _handle_request(self, head_only: bool = False):
            path = urlparse(self.path).path.rstrip("/")
            if path != "/health" and path != "" and not self._is_authorized():
                self.close_connection = True
                self.send_error(401, "Unauthorized")
                return

            if path == "/health" or path == "":
                self.close_connection = True
                payload = json.dumps(registry.get_health_payload()).encode("utf-8")
                self.send_response(200)
                self._send_cors_headers()
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Connection", "close")
                self.end_headers()
                if not head_only:
                    self.wfile.write(payload)
                return

            if path.startswith("/snapshot/"):
                self.close_connection = True
                code = path.split("/snapshot/", 1)[1]
                if code not in registry.readers or code not in registry.configs:
                    self.send_error(404, f"Unknown camera: {code}")
                    return
                frame_meta: Dict = {}
                jpeg = registry.get_frame_jpeg(code, frame_meta=frame_meta)
                if jpeg is None:
                    # FR-P2-06.2: camera offline/không healthy => 503, KHÔNG trả ảnh trạng thái 200.
                    self._send_json_error(
                        503, "camera_offline", code,
                        "Camera offline hoặc frame đã cũ — không trả ảnh trạng thái giả.",
                        head_only=head_only,
                    )
                    return
                frame_ts = float(frame_meta.get("frame_ts") or 0.0)
                etag = '"' + hashlib.sha256(jpeg).hexdigest()[:32] + '"'
                self.send_response(200)
                self._send_cors_headers()
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(jpeg)))
                self.send_header("X-Frame-Timestamp", f"{frame_ts:.3f}")
                self.send_header("ETag", etag)
                self.send_header("Connection", "close")
                self.end_headers()
                if not head_only:
                    self.wfile.write(jpeg)
                return

            if path.startswith("/stream/"):
                self.close_connection = True
                code = path.split("/stream/", 1)[1]
                if code not in registry.readers:
                    self.send_error(404, f"Unknown camera: {code}")
                    return
                if not registry.is_camera_online(code):
                    # FR-P2-06.2: không phát MJPEG trạng thái giả khi camera offline.
                    self._send_json_error(
                        503, "camera_offline", code,
                        "Camera offline — không phát MJPEG trạng thái giả.",
                    )
                    return

                self.send_response(200)
                self._send_cors_headers()
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Connection", "close")
                self.end_headers()
                if head_only:
                    return

                try:
                    while not stop_signal.is_set():
                        t_frame_start = time.perf_counter()
                        if not registry.is_camera_online(code):
                            break
                        jpeg = registry.get_frame_jpeg(code, include_overlay=True)
                        if jpeg is None:
                            break

                        header = (
                            b"--frame\r\n"
                            b"Content-Type: image/jpeg\r\n"
                            + f"Content-Length: {len(jpeg)}\r\n\r\n".encode("ascii")
                        )
                        self.wfile.write(header + jpeg + b"\r\n")
                        self.wfile.flush()
                        target_wait = frame_interval
                        remaining = target_wait - (time.perf_counter() - t_frame_start)
                        if remaining > 0.002 and stop_signal.wait(remaining):
                            break
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return
                except Exception:
                    return
                return

            self.close_connection = True
            self.send_error(404, "Not Found")

        def log_message(self, format, *args):
            return

    return StreamHandler


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    parser = argparse.ArgumentParser(description="Chạy HTTP MJPEG Bridge cho Camera RTSP Cổng Bến xe Huế")
    parser.add_argument("--host", default="127.0.0.1", help="Host lắng nghe (mặc định 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8554, help="Port HTTP MJPEG (mặc định 8554)")
    parser.add_argument("--fps", type=float, default=20.0, help="FPS tối đa đẩy lên trình duyệt")
    parser.add_argument("--in-url", default=None, help="Override RTSP URL cho CAM_IN_01")
    parser.add_argument("--out-url", default=None, help="Override RTSP URL cho CAM_OUT_01")
    args = parser.parse_args()

    configs = load_camera_configs(in_url=args.in_url, out_url=args.out_url)
    registry = CameraStreamRegistry(configs)
    registry.start_all()

    shutdown_event = threading.Event()
    server = ReusableThreadingHTTPServer(
        (args.host, args.port),
        make_handler(registry, target_fps=args.fps, shutdown_event=shutdown_event),
    )
    logger.info(f"Live Camera Stream Server san sang tai http://{args.host}:{args.port}")
    for code, info in configs.items():
        logger.info(f" -> {code} ({info['ip_address']}): http://{args.host}:{args.port}/stream/{code}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Dang dung Live Camera Stream Server...")
    finally:
        shutdown_event.set()
        server.server_close()
        registry.stop_all()


if __name__ == "__main__":
    main()
