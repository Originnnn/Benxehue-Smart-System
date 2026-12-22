"""
End-to-End ALPR Pipeline for Smart Bus Station Gate
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import argparse
import base64
from collections import deque
from contextlib import closing
from datetime import datetime
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import threading
import time
import uuid
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse
import numpy as np
import requests

# Đảm bảo import được module từ thư mục gốc dự án
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from ai_service.detector import VehicleAndPlateDetector
    from ai_service.ocr_engine import PlateOcrEngine
    from ai_service.color_classifier import VehicleColorClassifier
    from ai_service.plate_parser import PlateParser
    from ai_service.tracker import TrackedVehicle, VehicleTracker
    from ai_service.roi_zone import GateZoneConfig, load_camera_zone
except ImportError:
    from detector import VehicleAndPlateDetector
    from ocr_engine import PlateOcrEngine
    from color_classifier import VehicleColorClassifier
    from plate_parser import PlateParser
    from tracker import TrackedVehicle, VehicleTracker
    from roi_zone import GateZoneConfig, load_camera_zone

try:
    from ai_service.verify_weights import WeightVerificationError, skip_verification_requested, verify_weights
except ImportError:
    from verify_weights import WeightVerificationError, skip_verification_requested, verify_weights


def default_snapshots_dir() -> str:
    """Ưu tiên kiosk_rental/public/snapshots để Laravel Gate Monitor hiển thị ảnh trực tiếp."""
    public_dir = Path(__file__).resolve().parent.parent / "kiosk_rental" / "public"
    if public_dir.is_dir():
        return str(public_dir / "snapshots")
    return "snapshots"


# Thời gian chờ API Laravel cho endpoint nhận sự kiện camera.
#
# Endpoint `/api/v1/camera/event` KHÔNG phản hồi ngay: bên trong nó chạy
# CameraEventProcessor -> GateBarrierService::dispatchHardware() -> gọi HTTP sang
# HTTP Relay Bridge (`GATE_BARRIER_TIMEOUT_MS` = 1500ms) + xung serial 0.5s.
# Tổng thời gian xử lý thực tế đo được 2.0–2.5s, nên mức 2.0s cũ rơi đúng ngưỡng:
# client ReadTimeout dù server đã mở barie thành công, sự kiện bị đẩy sai vào hàng đợi
# SQLite offline và có thể sinh event trùng ở lần flush sau.
# Đo thực tế 12/12/2026: `75A38201` timeout ở 2.0s trong khi Laravel ghi
# `Auto open triggered ... hardware_ack:true` lúc 22:22:55.
# -> Giữ 5.0s để có biên an toàn gấp đôi thời gian xử lý chậm nhất.
LARAVEL_API_TIMEOUT_SEC = 5.0

# Fail-safe per-frame: bỏ qua tối đa 20 frame lỗi liên tiếp, lần thứ 21 phải fail-loud
# để NSSM/supervisor restart thay vì service "sống" mà không xử lý được gì.
MAX_CONSECUTIVE_FRAME_ERRORS = 20

# Biến môi trường (hoặc key trong kiosk_rental/.env) chỉ định thư mục hàng đợi offline.
ALPR_OFFLINE_DB_DIR_ENV = "ALPR_OFFLINE_DB_DIR"

# Chống replay sự kiện quá cũ: Laravel CameraEventProcessor vẫn có thể mở barie ngay khi
# nhận event cũ, nên event cũ hơn TTL phải đưa vào dead-letter thay vì POST lại.
ALPR_OFFLINE_MAX_EVENT_AGE_SEC_ENV = "ALPR_OFFLINE_MAX_EVENT_AGE_SEC"
DEFAULT_OFFLINE_MAX_EVENT_AGE_SEC = 300.0

# Ngưỡng xe đứng chờ trong trigger_zone (không lùi) trước khi phát UNVERIFIED cho trực ban.
ALPR_STATIONARY_FALLBACK_HITS_ENV = "ALPR_STATIONARY_FALLBACK_HITS"
DEFAULT_STATIONARY_FALLBACK_HITS = 6

# --- Chặn UNVERIFIED rác từ phần đuôi/hông xe vừa chốt biển đang thoát mép khung hình ---
# Cửa sổ (giây) kể từ lần chốt biển THẬT gần nhất mà một track mới (chưa từng thấy biển,
# bbox bị cắt sát mép khung hình) được coi là tàn dư của chính xe vừa mở barie.
DEPARTING_EXIT_WINDOW_SEC = 8.0
# Tỷ lệ mép khung hình để coi bbox xe đã bị cắt sát mép thoát (mũi xe đã ra khỏi tầm nhìn).
DEPARTING_EXIT_EDGE_RATIO = 0.96
# Mép trái: xe đi ngang/rẽ trái bị cắt sát mép trái khung hình.
DEPARTING_EXIT_NEAR_EDGE_RATIO = 0.02
# Ngưỡng IoU/tỷ lệ chồng lấn để coi track mới là "trùng/sát" một track đã chốt biển.
DEPARTING_EXIT_OVERLAP_IOU = 0.15
DEPARTING_EXIT_OVERLAP_RATIO = 0.60
# FR-P2-09 (C-13): tàn dư phải có quan hệ overlap/quỹ đạo THẬT với track đã chốt biển.
# Track mới chỉ được coi là phần đuôi/hông của chính xe vừa chốt khi bbox của nó kề sát
# bbox cuối của xe đó (gap <= 10% cạnh khung hình) VÀ lệch hẳn ra phía mép thoát đang chạm.
DEPARTING_EXIT_ADJACENCY_GAP_RATIO = 0.10
# Số bbox gần nhất trong bbox_history của track đã emitted dùng để dò overlap quỹ đạo.
DEPARTING_EXIT_TRACE_FRAMES = 8

logger = logging.getLogger("alpr.pipeline")


def load_dotenv_value(key: str, env_path: Optional[Path] = None) -> str:
    """Đọc fallback biến cấu hình từ kiosk_rental/.env khi OS env chưa truyền."""
    target = env_path or (Path(__file__).resolve().parent.parent / "kiosk_rental" / ".env")
    if not target.is_file():
        return ""
    try:
        for raw_line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() != key:
                continue
            val = v.strip()
            if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
                val = val[1:-1]
            return val.strip()
    except OSError:
        return ""
    return ""


def read_config_value(key: str) -> str:
    """Đọc cấu hình theo thứ tự: OS env -> kiosk_rental/.env -> chuỗi rỗng."""
    return os.getenv(key, "").strip() or load_dotenv_value(key).strip()


def default_offline_queue_dir() -> str:
    """Thư mục chứa hàng đợi SQLite offline — tách hoàn toàn khỏi web root snapshots/.

    Thứ tự ưu tiên: OS env ALPR_OFFLINE_DB_DIR -> kiosk_rental/.env -> ai_service/data/offline_queue.
    """
    configured = read_config_value(ALPR_OFFLINE_DB_DIR_ENV)
    if configured:
        return configured
    return str(Path(__file__).resolve().parent / "data" / "offline_queue")


def default_offline_max_event_age_sec() -> float:
    """TTL (giây) tối đa của event trong hàng đợi offline; mặc định 300 giây."""
    raw = read_config_value(ALPR_OFFLINE_MAX_EVENT_AGE_SEC_ENV)
    if not raw:
        return DEFAULT_OFFLINE_MAX_EVENT_AGE_SEC
    try:
        value = float(raw)
    except (TypeError, ValueError):
        logger.warning("[ALPR] %s='%s' không phải số — dùng mặc định %.0fs.",
                       ALPR_OFFLINE_MAX_EVENT_AGE_SEC_ENV, raw, DEFAULT_OFFLINE_MAX_EVENT_AGE_SEC)
        return DEFAULT_OFFLINE_MAX_EVENT_AGE_SEC
    return max(0.0, value)


def default_stationary_fallback_hits() -> int:
    """Số lần đứng chờ tối đa trong trigger_zone trước khi phát UNVERIFIED (mặc định 6)."""
    raw = read_config_value(ALPR_STATIONARY_FALLBACK_HITS_ENV)
    if not raw:
        return DEFAULT_STATIONARY_FALLBACK_HITS
    try:
        value = int(float(raw))
    except (TypeError, ValueError):
        logger.warning("[ALPR] %s='%s' không phải số nguyên — dùng mặc định %d.",
                       ALPR_STATIONARY_FALLBACK_HITS_ENV, raw, DEFAULT_STATIONARY_FALLBACK_HITS)
        return DEFAULT_STATIONARY_FALLBACK_HITS
    return max(1, value)


# --- FR-P2-06.3: frame freshness cho vòng lặp snapshot HTTP ---
# Bỏ frame snapshot nếu thiếu X-Frame-Timestamp, quá cũ (> ngưỡng này) hoặc ETag trùng.
ALPR_FRAME_MAX_AGE_SEC_ENV = "ALPR_FRAME_MAX_AGE_SEC"
DEFAULT_FRAME_MAX_AGE_SEC = 5.0


def default_frame_max_age_sec() -> float:
    """Ngưỡng tuổi tối đa (giây) của frame snapshot HTTP; mặc định 5s."""
    raw = read_config_value(ALPR_FRAME_MAX_AGE_SEC_ENV)
    if not raw:
        return DEFAULT_FRAME_MAX_AGE_SEC
    try:
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        logger.warning(
            "[ALPR] %s='%s' không phải số — dùng mặc định %.1fs.",
            ALPR_FRAME_MAX_AGE_SEC_ENV, raw, DEFAULT_FRAME_MAX_AGE_SEC,
        )
        return DEFAULT_FRAME_MAX_AGE_SEC


def _http_header_value(headers, name: str) -> Optional[str]:
    """Đọc header (không phân biệt hoa/thường); chịu được dict thường và MagicMock."""
    if headers is None:
        return None
    getter = getattr(headers, "get", None)
    if not callable(getter):
        return None
    value = getter(name)
    if value is None:
        value = getter(name.lower())
    if isinstance(value, (str, int, float)):
        text = str(value).strip()
        return text or None
    return None


def _consume_http_snapshot_response(
    resp,
    last_etag: Optional[str] = None,
    *,
    now: Optional[float] = None,
    max_age_sec: Optional[float] = None,
) -> Tuple[Optional[np.ndarray], Optional[float], Optional[str], str]:
    """Kiểm tra 1 response GET /snapshot trước khi đưa vào process_frame.

    Trả (frame, frame_ts, etag, state). frame=None khi bị từ chối:
    - http_<status>: không phải 200 (503 = camera offline).
    - empty_body / decode_error: body rỗng / không giải mã được JPEG.
    - missing_timestamp: thiếu/sai X-Frame-Timestamp => không xác minh được độ mới.
    - stale_frame: frame_ts cũ hơn max_age_sec.
    - duplicate_etag: ETag trùng frame đã xử lý (không đẩy vote trùng).
    """
    status = int(getattr(resp, "status_code", 0) or 0)
    if status != 200:
        return None, None, last_etag, f"http_{status}"
    content = getattr(resp, "content", None) or b""
    if not content:
        return None, None, last_etag, "empty_body"
    headers = getattr(resp, "headers", None)
    raw_ts = _http_header_value(headers, "X-Frame-Timestamp")
    try:
        frame_ts = float(raw_ts) if raw_ts is not None else None
    except (TypeError, ValueError):
        frame_ts = None
    if frame_ts is None or frame_ts <= 0:
        return None, None, last_etag, "missing_timestamp"
    if not isinstance(max_age_sec, (int, float)) or isinstance(max_age_sec, bool):
        max_age_sec = default_frame_max_age_sec()
    check_now = float(now) if now is not None else time.time()
    if (check_now - frame_ts) > float(max_age_sec):
        return None, None, last_etag, "stale_frame"
    etag = _http_header_value(headers, "ETag")
    if etag is None:
        # Không có ETag: vẫn chống trùng bằng hash nội dung frame.
        etag = "sha256=" + hashlib.sha256(content).hexdigest()
    if last_etag is not None and etag == last_etag:
        return None, None, last_etag, "duplicate_etag"
    try:
        import cv2

        frame = cv2.imdecode(np.frombuffer(content, dtype=np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        frame = None
    if frame is None or getattr(frame, "size", 0) <= 0:
        return None, None, last_etag, "decode_error"
    return frame, frame_ts, etag, "ok"


def sha256_file(path: str) -> Optional[str]:
    """SHA-256 của file (dùng cho báo cáo benchmark/eval); trả None nếu không đọc được."""
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


class AlprPipeline:
    """
    Pipeline ALPR hoàn chỉnh 3 tầng kết hợp nhận diện phương tiện và trích xuất dữ liệu:
    Tầng 1: Phát hiện xe và biển số (YOLOv8)
    Tầng 2: Nắn thẳng phối cảnh + Tăng tương phản CLAHE + Nhận diện OCR
    Tầng 3: Sửa lỗi quang học (Optical Correction) + Nhận diện màu sơn xe + Gửi API về Laravel
    """

    def __init__(
        self,
        camera_code: str = "CAM_IN_01",
        gate_type: str = "in",
        api_url: str = "http://127.0.0.1:8000/api/v1/camera/event",
        snapshots_dir: Optional[str] = None,
        dedup_seconds: float = 20.0,
        min_votes: int = 2,
        min_ocr_conf: float = 0.40,
        send_api: bool = True,
        overlay_url: Optional[str] = None,
        roi_config_path: Optional[str] = None,
        enable_roi: bool = True,
        zone_config: Optional[GateZoneConfig] = None,
        api_key: Optional[str] = None,
        device: str = "auto",
        offline_queue_db: Optional[str] = None,
        unverified_trigger_hits: int = 6,
        stationary_fallback_hits: Optional[int] = None,
        offline_max_event_age_sec: Optional[float] = None,
        relay_direct: bool = False,
        relay_url: Optional[str] = None,
        relay_token: Optional[str] = None,
        relay_min_conf: float = 0.0,
        relay_cooldown: float = 1.5,
        plate_model_path: Optional[str] = None,
        enable_sharp_filter: bool = False,
        sharp_filter_ratio: float = 0.55,
        sharp_filter_min_frames: int = 3,
        post_emit_max_refines: int = 3,
        lane_state_url: Optional[str] = None,
        min_avg_conf: float = 0.78,
        min_weighted_score: Optional[float] = None,
    ):
        self.camera_code = camera_code
        self.gate_type = gate_type
        self.api_url = api_url
        self.snapshots_dir = snapshots_dir or default_snapshots_dir()
        self.dedup_seconds = dedup_seconds
        self.min_votes = min_votes
        self.min_ocr_conf = min_ocr_conf
        # FR-P2-05 (C-09): sàn tin cậy consensus — trung bình conf tối thiểu + tổng trọng
        # số tối thiểu (mặc định min_votes * min_avg_conf). 2 phiếu 0.41/0.42 không đủ.
        self.min_avg_conf = max(0.0, min(1.0, float(min_avg_conf)))
        self.min_weighted_score = (
            None if min_weighted_score is None else float(min_weighted_score)
        )
        self.unverified_trigger_hits = max(0, int(unverified_trigger_hits))
        self.enable_sharp_filter = bool(enable_sharp_filter)
        self.sharp_filter_ratio = max(0.05, min(float(sharp_filter_ratio), 0.95))
        self.sharp_filter_min_frames = max(1, int(sharp_filter_min_frames))
        # Ngân sách OCR tinh chỉnh sau khi đã chốt biển (không tạo event thứ 2).
        # 3 lượt/track là đủ cho các frame gần & nét hơn mà không tụt FPS.
        self.post_emit_max_refines = max(0, int(post_emit_max_refines))
        self.post_emit_refine_total = 0
        # Dịch vụ chạy 24/7: giữ tối đa 500 dòng gần nhất, tránh phình RAM.
        self.post_emit_refine_log = deque(maxlen=500)
        self._frame_seq = 0
        self.stationary_fallback_hits = (
            max(1, int(stationary_fallback_hits))
            if stationary_fallback_hits is not None
            else default_stationary_fallback_hits()
        )
        self.offline_max_event_age_sec = (
            max(0.0, float(offline_max_event_age_sec))
            if offline_max_event_age_sec is not None
            else default_offline_max_event_age_sec()
        )
        # FR-P2-06.3: ngưỡng tuổi tối đa của frame snapshot HTTP (giây), env ALPR_FRAME_MAX_AGE_SEC.
        self.frame_max_age_sec = default_frame_max_age_sec()
        self.send_api = send_api
        self.overlay_url = overlay_url
        if api_key is not None:
            self.api_key = api_key.strip()
        else:
            self.api_key = (os.getenv("GATE_DEVICE_API_KEY", "").strip() or load_dotenv_value("GATE_DEVICE_API_KEY"))
        self.device = device

        # --- Kích relay trực tiếp khi nhận diện biển số (chế độ kiểm thử phần cứng) ---
        # Không tra CSDL, không chờ Laravel quyết định: mỗi sự kiện biển số -> 1 xung relay.
        self.relay_direct = bool(relay_direct)
        relay_env_key = "GATE_BARRIER_OUT_URL" if (gate_type or "").strip().lower() == "out" else "GATE_BARRIER_IN_URL"
        self.relay_url = (
            (relay_url or "").strip()
            or os.getenv(relay_env_key, "").strip()
            or load_dotenv_value(relay_env_key)
            or "http://127.0.0.1:8787/barrier"
        ).strip()
        if relay_token is not None:
            self.relay_token = relay_token.strip()
        else:
            self.relay_token = (
                os.getenv("GATE_BARRIER_RELAY_TOKEN", "").strip()
                or load_dotenv_value("GATE_BARRIER_RELAY_TOKEN")
            ).strip()
        self.relay_min_conf = float(relay_min_conf)
        self.relay_cooldown = max(0.0, float(relay_cooldown))
        self.relay_pulse_count = 0
        self._relay_last_pulse_at = 0.0
        if self.relay_direct:
            print(
                f"[RELAY-DIRECT] BAT: moi lan nhan dien bien so se kich relay -> {self.relay_url} "
                f"(gate={self.gate_type}, min_conf={self.relay_min_conf:.2f}, cooldown={self.relay_cooldown:.2f}s)"
            )
        self._had_last_overlay = False
        self._http = requests.Session()
        if enable_roi:
            resolved_zone = zone_config if zone_config is not None else load_camera_zone(camera_code, roi_config_path)
            self.zone_config = self._require_valid_zone_config(resolved_zone, camera_code)
        else:
            # --no-roi / enable_roi=False: tắt lọc ROI có chủ đích; giữ zone_config nếu caller truyền.
            self.zone_config = zone_config

        # --- Tin hieu hien dien lan trong tu camera (chi cho lan RA) ---
        # AI chi gui trang thai occupied / clear_confirmed khi GATE_AUTO_CLOSE_ENABLED=1.
        # clear_confirmed = da co xe trong vung clearance_zone, roi khoi vung do
        # lien tuc >= GATE_AUTO_CLOSE_CLEAR_SECONDS (khong gui lai vao SQLite offline:
        # tin hieu cu se rat nguy hiem neu phat lai tres).
        auto_close_env = (
            os.getenv("GATE_AUTO_CLOSE_ENABLED", "").strip()
            or load_dotenv_value("GATE_AUTO_CLOSE_ENABLED")
            or ""
        ).strip().lower()
        self.lane_state_enabled = (
            bool(send_api)
            and (gate_type or "").strip().lower() == "out"
            and auto_close_env in ("1", "true", "yes", "on")
        )
        try:
            self.lane_clear_seconds = max(
                0.5,
                float(
                    os.getenv("GATE_AUTO_CLOSE_CLEAR_SECONDS", "").strip()
                    or load_dotenv_value("GATE_AUTO_CLOSE_CLEAR_SECONDS")
                    or "3.0"
                ),
            )
        except (TypeError, ValueError):
            self.lane_clear_seconds = 3.0
        if lane_state_url is not None and str(lane_state_url).strip():
            self.lane_state_url = str(lane_state_url).strip()
        else:
            self.lane_state_url = re.sub(
                r"/camera/event/?$", "/camera/lane-state", str(api_url or "")
            )
        self._lane_state = "unknown"
        self._lane_empty_since = None
        self._lane_last_measure_ts: Optional[float] = None
        self._lane_state_post_count = 0
        self._lane_state_error_count = 0

        os.makedirs(self.snapshots_dir, exist_ok=True)
        safe_cam = re.sub(r"[^A-Za-z0-9_-]+", "_", (camera_code or "cam").strip().lower()) or "cam"
        if offline_queue_db:
            self.offline_queue_db = offline_queue_db
            queue_dir = os.path.dirname(os.path.abspath(offline_queue_db))
        else:
            # KHÔNG suy ra từ snapshots_dir: DB hàng đợi offline không bao giờ nằm trong web root.
            queue_dir = default_offline_queue_dir()
            self.offline_queue_db = os.path.join(queue_dir, f"edge_offline_alpr_{safe_cam}.db")
        if queue_dir:
            os.makedirs(queue_dir, exist_ok=True)

        self._consecutive_frame_errors = 0
        self._offline_lock = threading.Lock()
        self._flush_stop_event = None
        self._flush_thread = None
        self._flush_wake_event = threading.Event()
        self._mock_forced = False
        self._init_offline_queue()

        print("[ALPR] Khoi tao Detector...")
        self.detector = VehicleAndPlateDetector(plate_model_path=plate_model_path, device=self.device)
        print(
            f"[ALPR] Detector san sang (Backend={self.detector.backend}, "
            f"Device={self.detector.device_label} [{self.detector.execution_provider}], Mock={self.detector.is_mock})"
        )

        print("[ALPR] Khoi tao OCR Engine...")
        self.ocr_engine = PlateOcrEngine(device=self.device)
        print(
            f"[ALPR] OCR Engine san sang (Backend={self.ocr_engine.backend_name}, "
            f"Device={self.ocr_engine.device_label} [{self.ocr_engine.active_provider}])"
        )

        print("[ALPR] Khoi tao Vehicle Color Classifier...")
        self.color_classifier = VehicleColorClassifier()

        print("[ALPR] Khoi tao Vehicle Multi-Object Tracker & Tailgating Engine...")
        self.tracker = VehicleTracker(iou_threshold=0.35, max_age=15, min_hits=1)

        # Cache chống gửi trùng sự kiện gần nhau (plate -> last_sent_time, track_id -> last_sent_time)
        self.recent_events = {}
        self.recent_track_ids = {}
        # Mốc thời gian lần chốt biển số THẬT gần nhất (payload có biển, không phải
        # UNVERIFIED/UNKNOWN). Dùng để chặn UNVERIFIED rác phát ra từ phần đuôi/hông
        # xe vừa mở barie đang thoát mép khung hình (`_is_departing_exit_remnant`).
        self._last_named_emit_ts = 0.0
        # FR-P2-09 (C-13): bbox + trace gần nhất của xe vừa chốt biển thật — remnant chỉ
        # được xác định bằng overlap/quỹ đạo thật với các bbox này (không còn class+time).
        self._last_named_emit_bbox: Optional[List[int]] = None
        self._last_named_emit_trace: List[List[int]] = []
        # FR-P2-05: frame_key của frame đang xử lý (frame_ts + hash nội dung) — gắn vào
        # mọi phiếu OCR để cùng frame lặp lại không được tính 2 phiếu.
        self._current_frame_key: Optional[str] = None

        if self._is_mock_mode():
            logger.warning(
                "[ALPR] Pipeline [camera=%s] đang chạy MOCK (Detector/OCR mock) — relay, HTTP API và "
                "SQLite offline đều bị vô hiệu hóa. CHỈ dùng cho kiểm thử/--mock.",
                self.camera_code,
            )

    @staticmethod
    def _require_valid_zone_config(zone_config: Optional[GateZoneConfig], camera_code: str) -> GateZoneConfig:
        """Fail-fast (FR-P2-10.3): enable_roi=True mà thiếu/hỏng ROI thì raise, không fail-open."""
        if zone_config is None:
            raise ValueError(
                f"[ALPR] Thiếu cấu hình ROI/trigger cho camera '{camera_code}'. "
                "Không chạy fail-open — hãy khai báo trong roi_config.json hoặc dùng --no-roi có chủ đích."
            )
        if not bool(getattr(zone_config, "enabled", False)):
            raise ValueError(
                f"[ALPR] ROI/trigger cho camera '{camera_code}' đang tắt (enabled=False) khi enable_roi=True — "
                "không chạy fail-open; dùng --no-roi nếu thật sự tắt lọc ROI."
            )
        for field in ("detection_roi", "trigger_zone"):
            polygon = getattr(zone_config, field, None)
            if not isinstance(polygon, (list, tuple)) or len(polygon) < 3:
                raise ValueError(
                    f"[ALPR] Cấu hình ROI '{field}' cho camera '{camera_code}' không hợp lệ "
                    "(cần polygon >= 3 điểm, tọa độ chuẩn hóa 0..1)."
                )
            for point in polygon:
                if not isinstance(point, (list, tuple)) or len(point) < 2:
                    raise ValueError(
                        f"[ALPR] Cấu hình ROI '{field}' cho camera '{camera_code}' có điểm không hợp lệ: {point!r}"
                    )
                try:
                    x, y = float(point[0]), float(point[1])
                except (TypeError, ValueError):
                    raise ValueError(
                        f"[ALPR] Cấu hình ROI '{field}' cho camera '{camera_code}' có tọa độ không phải số: {point!r}"
                    ) from None
                if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
                    raise ValueError(
                        f"[ALPR] Cấu hình ROI '{field}' cho camera '{camera_code}' phải là tọa độ chuẩn hóa 0..1: {point!r}"
                    )
        return zone_config

    @staticmethod
    def _is_local_url(url: Optional[str]) -> bool:
        if not url:
            return False
        host = (urlparse(url).hostname or "").lower()
        return host in ("127.0.0.1", "localhost", "::1")

    def _request_proxies(self, url: Optional[str]) -> Optional[Dict[str, Optional[str]]]:
        return {"http": None, "https": None} if self._is_local_url(url) else None

    def _send_lane_state(
        self,
        state: str,
        observed_at_epoch: float,
        *,
        empty_since_epoch: Optional[float] = None,
        clear_seconds: Optional[float] = None,
    ) -> bool:
        """Gui trang thai hien dien lan trong len Laravel (khong dua vao offline queue).

        Tin hieu lan trong la tin hieu thoi gian thuc: neu mat ket noi thi bo qua,
        tuyet doi khong phat lai muon vi co the dong barie trong khi da co xe moi.
        """
        if not self.lane_state_enabled or self._is_mock_mode():
            return False
        payload: Dict = {
            "camera_code": self.camera_code,
            "gate_type": self.gate_type,
            "state": state,
            "observed_at": round(float(observed_at_epoch), 3),
        }
        if state == "clear_confirmed":
            payload["empty_since"] = round(float(empty_since_epoch if empty_since_epoch is not None else observed_at_epoch), 3)
            payload["clear_seconds"] = round(float(clear_seconds or 0.0), 3)
        raw_body = json.dumps(payload)
        try:
            resp = self._http.post(
                self.lane_state_url,
                data=raw_body,
                headers=self._build_auth_headers(raw_body),
                timeout=min(2.0, LARAVEL_API_TIMEOUT_SEC),
                proxies=self._request_proxies(self.lane_state_url),
            )
            status_code = int(getattr(resp, "status_code", 0) or 0)
            self._lane_state_post_count += 1
            if 200 <= status_code < 300:
                logger.info(
                    "[ALPR LANE] %s %s -> HTTP %s (clear=%.2fs)",
                    self.camera_code,
                    state,
                    status_code,
                    float(clear_seconds or 0.0),
                )
                return True
            self._lane_state_error_count += 1
            logger.warning(
                "[ALPR LANE] HTTP %s khi gui trang thai %s [camera=%s] - bo qua (khong offline queue).",
                status_code,
                state,
                self.camera_code,
            )
            return False
        except requests.exceptions.RequestException as exc:
            self._lane_state_error_count += 1
            logger.warning(
                "[ALPR LANE] Mat ket noi khi gui trang thai %s [camera=%s]: %s - bo qua (khong offline queue).",
                state,
                self.camera_code,
                exc,
            )
            return False

    def _update_lane_state(
        self,
        vehicles: List[Dict],
        frame_w: int,
        frame_h: int,
        frame_ts: Optional[float] = None,
    ) -> None:
        """Cap nhat may trang thai hien dien lan trong tu detection cua frame hien tai.

        - occupied: co it nhat mot xe trong clearance_zone.
        - clear_confirmed: da tung co xe, sau do vang mat lien tuc >= lane_clear_seconds.
        - unknown: chua co xe / mat tinh lien tuc (khoang trong frame qua lon) => khong ket luan.
        """
        if not self.lane_state_enabled or self._is_mock_mode():
            return
        measure_now = float(frame_ts) if frame_ts is not None else time.time()
        previous_measure = self._lane_last_measure_ts
        self._lane_last_measure_ts = measure_now
        gap_limit = max(1.0, self.lane_clear_seconds)
        if previous_measure is not None and (measure_now - previous_measure) > gap_limit:
            # Camera bo frame / treo: khoang trong khong duoc cong don thanh 3 giay.
            self._lane_state = "unknown"
            self._lane_empty_since = None

        occupied = False
        for vehicle in vehicles or []:
            bbox = vehicle.get("bbox") if isinstance(vehicle, dict) else None
            if not bbox or len(bbox) < 4:
                continue
            if self.zone_config is None or not self.zone_config.enabled:
                occupied = True
                break
            if self.zone_config.is_vehicle_in_clearance_zone(bbox, frame_w, frame_h):
                occupied = True
                break

        if occupied:
            self._lane_empty_since = None
            if self._lane_state != "occupied":
                self._lane_state = "occupied"
                self._send_lane_state("occupied", time.time())
            return

        if self._lane_state == "occupied":
            self._lane_empty_since = measure_now
            self._lane_state = "clearing"
            return
        if self._lane_state == "clearing" and self._lane_empty_since is not None:
            elapsed = measure_now - self._lane_empty_since
            if elapsed >= self.lane_clear_seconds - 1e-6:
                self._lane_state = "clear_confirmed"
                now_epoch = time.time()
                self._send_lane_state(
                    "clear_confirmed",
                    now_epoch,
                    empty_since_epoch=now_epoch - elapsed,
                    clear_seconds=elapsed,
                )

    def _note_camera_unavailable(self) -> None:
        """Snapshot HTTP lỗi/503: camera mất tín hiệu, KHÔNG coi khoảng trống là làn trống.

        Ngắt chuỗi quan sát lane-state: reset về unknown để lần có frame kế tiếp phải
        quan sát lại từ đầu (không cộng dồn thời gian offline vào clear_confirmed).
        """
        if not bool(getattr(self, "lane_state_enabled", False)):
            return
        previous = getattr(self, "_lane_state", "unknown")
        self._lane_state = "unknown"
        self._lane_empty_since = None
        self._lane_last_measure_ts = None
        if previous != "unknown":
            logger.warning(
                "[ALPR LANE] [camera=%s] Mất frame (snapshot lỗi/503) khi lane=%s — reset về unknown, KHÔNG coi là làn trống.",
                getattr(self, "camera_code", "?"), previous,
            )

    @staticmethod
    def _format_display_plate(norm_plate: str) -> str:
        if len(norm_plate) >= 8:
            return f"{norm_plate[:-5]}-{norm_plate[-5:-2]}.{norm_plate[-2:]}"
        if len(norm_plate) == 7:
            return f"{norm_plate[:-4]}-{norm_plate[-4:]}"
        return norm_plate

    def _gate_block_reason(self, track, in_trigger: bool, frame_h: int) -> Optional[str]:
        """Xác định lý do chưa cho phép mở barie: 'retreating', 'pre_read', 'stationary' hoặc None nếu đạt chuẩn."""
        if self.zone_config is None or not self.zone_config.enabled:
            return None
        if (
            self.zone_config.reject_retreating
            and track is not None
            and track.is_retreating(frame_h, self.zone_config.retreat_margin_ratio)
        ):
            return "retreating"
        if not in_trigger:
            return "pre_read"
        if (
            self.zone_config.require_forward_motion
            and track is not None
            and not track.is_advancing(frame_h, self.zone_config.min_forward_ratio)
        ):
            return "stationary"
        return None

    @staticmethod
    def _format_block_overlay(reason: str, disp: str) -> Tuple[str, str, int, str]:
        """Trả về (stage, plate_label, banner_priority, banner_text) tương ứng trạng thái chờ barie."""
        if reason == "retreating":
            return ("retreating", f"{disp} | DANG LUI / KHONG MO", 2, f"CANH BAO: {disp} DANG LUI / KHONG MO")
        if reason == "pre_read":
            return ("pre_read", f"{disp} | DOC SOM - SAN SANG MO", 3, f"PRE-READ SOM: {disp} -> CHO VAO VUNG MO")
        return ("voting", f"{disp} | CHO TIEN TOI BARIE", 2, f"CHO XE TIEN VAO LAN: {disp}")

    def push_live_overlay(
        self,
        frame_shape: tuple,
        detection: Dict,
        plate_overlay_map: Dict,
        extra_plates: Optional[List[Dict]] = None,
        status_banner: Optional[str] = None,
        status_stage: str = "voting",
    ) -> None:
        """Đẩy tọa độ detect AI thật của frame hiện tại lên Stream Server để vẽ live lên Web."""
        if not self.overlay_url:
            return
        vehicles_raw = detection.get("vehicles", [])
        plates_raw = detection.get("plates", [])
        has_zones = bool(self.zone_config and self.zone_config.enabled)
        if not vehicles_raw and not plates_raw and not extra_plates and not status_banner and not self._had_last_overlay and not has_zones:
            return

        ov_vehicles = []
        for v in vehicles_raw:
            matched_t = None
            for t in self.tracker.tracks:
                if t.time_since_update == 0 and self.tracker.compute_iou(t.bbox, v["bbox"]) >= 0.25:
                    matched_t = t
                    break
            lbl = f"{v['class_name']} ({float(v['confidence']):.2f})"
            if matched_t is not None:
                lbl = f"Track #{matched_t.track_id} | {lbl}"
                # Cảnh báo bám đuôi trên overlay (kể cả trường hợp xe trước bị xe sau che biển).
                if matched_t.is_tailgating or getattr(matched_t, "has_occluded_tailgater", False):
                    lbl += " | BAM DUOI"
            ov_vehicles.append({"bbox": [int(x) for x in v["bbox"]], "label": lbl})

        ov_plates = []
        for p in plates_raw:
            meta = plate_overlay_map.get(
                id(p),
                {"label": f"DANG QUET ({float(p['confidence']):.2f})", "locked": False, "stage": "voting"},
            )
            ov_plates.append({
                "bbox": [int(x) for x in p["bbox"]],
                "label": meta["label"],
                "locked": bool(meta["locked"]),
                "stage": meta.get("stage", "locked" if meta["locked"] else "voting"),
            })
        if extra_plates:
            ov_plates.extend(extra_plates)

        self._had_last_overlay = bool(ov_vehicles or ov_plates or has_zones)
        payload = {
            "src_h": int(frame_shape[0]),
            "src_w": int(frame_shape[1]),
            "ttl": 0.9,
            "vehicles": ov_vehicles,
            "plates": ov_plates,
        }
        if status_banner:
            payload["status_banner"] = status_banner
            payload["status_stage"] = status_stage
        if has_zones and self.zone_config is not None:
            payload["zones"] = self.zone_config.to_overlay_dict()
        try:
            self._http.post(
                self.overlay_url,
                json=payload,
                timeout=0.35,
                proxies=self._request_proxies(self.overlay_url),
            )
        except requests.exceptions.RequestException:
            pass

    @staticmethod
    def normalize_snapshot_path(raw_path: str) -> str:
        """Chuẩn hóa đường dẫn snapshot tương thích Laravel public_path() nếu lưu trong public/."""
        norm = str(raw_path).replace("\\", "/")
        if "/public/" in norm:
            return norm.split("/public/", 1)[1].lstrip("/")
        if norm.startswith("public/"):
            return norm.split("public/", 1)[1].lstrip("/")
        return norm

    OPTICAL_CONFUSION_GROUPS = (
        frozenset("0ODQCU"),
        frozenset("1ILJ"),
        frozenset("2Z"),
        frozenset("3E"),
        frozenset("4A"),
        frozenset("5SF"),
        frozenset("6G"),
        frozenset("7TY"),
        frozenset("8B"),
        frozenset("9P"),
    )

    @classmethod
    def _is_optical_confusion_match(cls, a: str, b: str) -> bool:
        """Kiểm tra 2 biển số cùng độ dài chỉ khác nhau tối đa 1 ký tự thuộc cặp nhầm lẫn quang học OCR."""
        if a == b:
            return True
        if not a or not b or len(a) != len(b):
            return False
        diffs = [(ca, cb) for ca, cb in zip(a, b) if ca != cb]
        if len(diffs) != 1:
            return False
        ca, cb = diffs[0]
        # Cấm khớp mềm chữ<->chữ (tránh 75C-12345 khớp nhầm 75D-12345 ở vị trí sê-ri)
        if ca.isalpha() and cb.isalpha():
            return False
        return any(ca in grp and cb in grp for grp in cls.OPTICAL_CONFUSION_GROUPS)

    def is_recently_sent(
        self,
        plate: str,
        now_ts: Optional[float] = None,
        track_id: Optional[int] = None,
    ) -> bool:
        """Kiểm tra trùng lặp kép theo track_id (cho phép nâng cấp UNVERIFIED -> biển thật) và ma trận nhầm lẫn OCR."""
        now = float(now_ts) if now_ts is not None else time.time()
        expired_plates = [k for k, ts in self.recent_events.items() if (now - ts) >= self.dedup_seconds]
        for k in expired_plates:
            del self.recent_events[k]
        expired_tracks = [
            tid for tid, entry in self.recent_track_ids.items()
            if (now - entry[0]) >= self.dedup_seconds
        ]
        for tid in expired_tracks:
            del self.recent_track_ids[tid]

        is_named_plate = bool(plate and plate not in ("UNKNOWN", "UNVERIFIED"))

        if track_id is not None and track_id in self.recent_track_ids:
            _prev_ts, prev_track_plate = self.recent_track_ids[track_id]
            # Cho phép nâng cấp nếu trước đó track mới chỉ phát fallback UNVERIFIED
            if not (prev_track_plate == "UNVERIFIED" and is_named_plate):
                return True

        if is_named_plate:
            if plate in self.recent_events:
                return True
            if len(plate) >= 7:
                for prev_plate in self.recent_events:
                    if (
                        prev_plate not in ("UNKNOWN", "UNVERIFIED")
                        and len(prev_plate) >= 7
                        and self._is_optical_confusion_match(prev_plate, plate)
                    ):
                        return True
            self.recent_events[plate] = now

        if track_id is not None:
            self.recent_track_ids[track_id] = (now, plate)
        return False

    def _consensus_for_track(self, track, allow_char_consensus: bool) -> Optional[Dict]:
        """Gọi consensus thống nhất với cấu hình lọc frame nhòe của pipeline."""
        if track is None:
            return None
        return track.get_consensus_plate(
            min_votes=self.min_votes,
            allow_char_consensus=allow_char_consensus,
            use_sharpness_filter=self.enable_sharp_filter,
            sharp_filter_ratio=self.sharp_filter_ratio,
            sharp_filter_min_frames=self.sharp_filter_min_frames,
            min_avg_conf=self.min_avg_conf,
            min_weighted_score=self.min_weighted_score,
        )

    def _best_candidate_for_track(self, track) -> Optional[Dict]:
        """Lấy biển ứng viên tốt nhất của track để đính kèm sự kiện UNVERIFIED."""
        if track is None:
            return None
        return track.get_best_candidate_plate(
            use_sharpness_filter=self.enable_sharp_filter,
            sharp_filter_ratio=self.sharp_filter_ratio,
            sharp_filter_min_frames=self.sharp_filter_min_frames,
        )

    @staticmethod
    def _is_real_plate_bbox(plate_bbox, vehicle_bbox=None, track=None) -> bool:
        """True nếu ``plate_bbox`` là bbox BIỂN SỐ thật, không phải bbox thân xe bị gán nhầm.

        Chặn tận gốc lỗi cắt ``vehicle["bbox"]`` thành ảnh crop biển số giả: bbox phải
        đủ 4 số, có diện tích dương, và KHÔNG được trùng khít bbox thân xe khi track
        chưa từng detect được biển (``has_plate=False``).
        """
        if plate_bbox is None:
            return False
        try:
            if len(plate_bbox) != 4:
                return False
            px1, py1, px2, py2 = [float(c) for c in plate_bbox]
        except (TypeError, ValueError):
            return False
        if px2 <= px1 or py2 <= py1:
            return False
        if vehicle_bbox is not None and not getattr(track, "has_plate", False):
            try:
                vx1, vy1, vx2, vy2 = [float(c) for c in vehicle_bbox]
            except (TypeError, ValueError):
                return True
            if (
                abs(px1 - vx1) <= 1.0
                and abs(py1 - vy1) <= 1.0
                and abs(px2 - vx2) <= 1.0
                and abs(py2 - vy2) <= 1.0
            ):
                # Bbox "biển" trùng khít bbox thân xe => đây chính là bbox thân xe.
                return False
        return True

    @staticmethod
    def _bbox_overlap_ratio(boxA, boxB) -> float:
        """Tỷ lệ giao / diện tích bbox nhỏ hơn — đo mức "trùng/sát" khi 1 bbox bị cắt mép."""
        try:
            xA = max(float(boxA[0]), float(boxB[0]))
            yA = max(float(boxA[1]), float(boxB[1]))
            xB = min(float(boxA[2]), float(boxB[2]))
            yB = min(float(boxA[3]), float(boxB[3]))
        except (TypeError, ValueError, IndexError):
            return 0.0
        inter = max(0.0, xB - xA) * max(0.0, yB - yA)
        area_a = max(0.0, float(boxA[2]) - float(boxA[0])) * max(0.0, float(boxA[3]) - float(boxA[1]))
        area_b = max(0.0, float(boxB[2]) - float(boxB[0])) * max(0.0, float(boxB[3]) - float(boxB[1]))
        min_area = max(1.0, min(area_a, area_b))
        return inter / min_area

    @staticmethod
    def _bbox_center(box) -> Tuple[float, float]:
        return ((float(box[0]) + float(box[2])) / 2.0, (float(box[1]) + float(box[3])) / 2.0)

    @staticmethod
    def _bboxes_touch_or_adjacent(boxA, boxB, frame_w: int, frame_h: int) -> bool:
        """True nếu 2 bbox chồng nhau hoặc kề sát nhau (gap <= 10% cạnh khung hình)."""
        try:
            ax1, ay1, ax2, ay2 = [float(c) for c in boxA]
            bx1, by1, bx2, by2 = [float(c) for c in boxB]
        except (TypeError, ValueError, IndexError):
            return False
        overlap_x = min(ax2, bx2) - max(ax1, bx1)
        overlap_y = min(ay2, by2) - max(ay1, by1)
        if overlap_x > 0 and overlap_y > 0:
            return True
        gap_x = max(0.0, -overlap_x)
        gap_y = max(0.0, -overlap_y)
        max_gap_x = float(frame_w) * DEPARTING_EXIT_ADJACENCY_GAP_RATIO
        max_gap_y = float(frame_h) * DEPARTING_EXIT_ADJACENCY_GAP_RATIO
        if overlap_y > 0 and gap_x <= max_gap_x:
            return True
        if overlap_x > 0 and gap_y <= max_gap_y:
            return True
        return False

    @classmethod
    def _moves_outward_toward_exit_edge(cls, ref_box, new_box, frame_w: int, frame_h: int) -> bool:
        """True nếu new_box nằm lệch ra phía mép thoát (mà nó đang chạm) so với ref_box."""
        try:
            x1, _y1, x2, y2 = [float(c) for c in new_box]
        except (TypeError, ValueError, IndexError):
            return False
        ref_cx, ref_cy = cls._bbox_center(ref_box)
        new_cx, new_cy = cls._bbox_center(new_box)
        if x2 >= float(frame_w) * DEPARTING_EXIT_EDGE_RATIO and new_cx > ref_cx:
            return True
        if y2 >= float(frame_h) * DEPARTING_EXIT_EDGE_RATIO and new_cy > ref_cy:
            return True
        if x1 <= float(frame_w) * DEPARTING_EXIT_NEAR_EDGE_RATIO and new_cx < ref_cx:
            return True
        return False

    @staticmethod
    def _compute_frame_key(frame: np.ndarray, frame_ts: Optional[float] = None) -> Optional[str]:
        """FR-P2-05: định danh frame = frame_ts + hash nội dung (hoặc hash nếu thiếu ts)."""
        if frame is None or getattr(frame, "size", 0) == 0:
            return None
        try:
            digest = hashlib.sha1(np.ascontiguousarray(frame).tobytes()).hexdigest()[:16]
        except Exception:
            return None
        if frame_ts is not None:
            return f"ts:{float(frame_ts):.3f}:{digest}"
        return f"hash:{digest}"

    def _is_departing_exit_remnant(
        self,
        track,
        vehicle_bbox,
        frame_w: int,
        frame_h: int,
        now_ts: Optional[float] = None,
    ) -> bool:
        """True nếu track chỉ là phần đuôi/hông xe vừa chốt biển đang thoát mép khung hình.

        FR-P2-09 (C-13): BỎ tiêu chí thô "cùng class trong 8s". Track chỉ bị coi là remnant
        khi có quan hệ thật với track đã emitted_plate:
        - overlap hiện tại hoặc với trace gần nhất (IoU / overlap ratio), HOẶC
        - quỹ đạo nối tiếp: bbox kề sát bbox cuối của xe đã chốt (gap <= 10% cạnh khung
          hình) VÀ nằm lệch ra phía mép thoát mà nó đang chạm, trong cửa sổ
          DEPARTING_EXIT_WINDOW_SEC.
        Track cùng class nhưng đi vào từ mép (không overlap, không kề sát) KHÔNG bị chặn
        oan — vẫn phát UNVERIFIED bình thường.
        """
        if track is None or vehicle_bbox is None:
            return False
        try:
            frame_w = int(frame_w)
            frame_h = int(frame_h)
        except (TypeError, ValueError):
            return False
        if frame_w <= 0 or frame_h <= 0:
            return False

        # Điều kiện 1: chưa từng detect/ghi nhận biển số nào trên track này.
        if getattr(track, "has_plate", False):
            return False
        if len(getattr(track, "plate_votes", None) or []) > 0:
            return False

        # Điều kiện 2: bbox xe bị cắt sát mép thoát (phải/đáy/trái) của khung hình.
        try:
            x1, _y1, x2, y2 = [float(c) for c in vehicle_bbox]
        except (TypeError, ValueError):
            return False
        touches_exit_edge = (
            x2 >= float(frame_w) * DEPARTING_EXIT_EDGE_RATIO
            or y2 >= float(frame_h) * DEPARTING_EXIT_EDGE_RATIO
            or x1 <= float(frame_w) * DEPARTING_EXIT_NEAR_EDGE_RATIO
        )
        if not touches_exit_edge:
            return False

        # Chỉ xét trong cửa sổ thoát làn ngay sau khi có xe chốt biển thật.
        now = float(now_ts) if now_ts is not None else time.time()
        if self._last_named_emit_ts <= 0.0:
            return False
        if (now - self._last_named_emit_ts) > DEPARTING_EXIT_WINDOW_SEC:
            return False

        # Gom bbox + trace gần nhất của mọi track đã chốt biển thật (kể cả track vừa hết hạn).
        emitted_boxes: List[List[int]] = []
        for other in list(getattr(self.tracker, "tracks", [])) + list(
            getattr(self.tracker, "last_expired_tracks", [])
        ):
            if other is track or other.emitted_plate in (None, "", "UNKNOWN", "UNVERIFIED"):
                continue
            if getattr(other, "bbox", None) is not None:
                emitted_boxes.append(other.bbox)
            emitted_boxes.extend(
                list(getattr(other, "bbox_history", []) or [])[-DEPARTING_EXIT_TRACE_FRAMES:]
            )
        if self._last_named_emit_bbox is not None:
            emitted_boxes.append(self._last_named_emit_bbox)
        emitted_boxes.extend(self._last_named_emit_trace[-DEPARTING_EXIT_TRACE_FRAMES:])

        for ref_box in emitted_boxes:
            if ref_box is None:
                continue
            if self.tracker.compute_iou(ref_box, vehicle_bbox) >= DEPARTING_EXIT_OVERLAP_IOU:
                return True
            if self._bbox_overlap_ratio(ref_box, vehicle_bbox) >= DEPARTING_EXIT_OVERLAP_RATIO:
                return True
            if self._bboxes_touch_or_adjacent(ref_box, vehicle_bbox, frame_w, frame_h) and (
                self._moves_outward_toward_exit_edge(ref_box, vehicle_bbox, frame_w, frame_h)
            ):
                return True
        return False

    def _record_trigger_presence(
        self,
        track,
        frame: np.ndarray,
        vehicle: Dict,
        plate_bbox: Optional[List[int]],
        frame_ts: Optional[float],
    ) -> None:
        """Ghi nhận track hiện diện trong trigger_zone (chỉ tăng tối đa 1 lần/frame)."""
        if track is None or track.emitted_plate is not None:
            return
        track.has_entered_trigger = True
        if track.last_trigger_frame_seq != self._frame_seq:
            track.trigger_zone_hits += 1
            track.last_trigger_frame_seq = self._frame_seq
            if self._is_trigger_ocr_eligible(track, plate_bbox, frame):
                track.trigger_zone_ocr_hits += 1
        track.last_trigger_snapshot = {
            "frame": frame,
            "vehicle": dict(vehicle),
            # Giữ None khi track chưa từng có biển: KHÔNG được lưu bbox thân xe làm
            # bbox biển (nguồn gốc sinh file *_UNVERIFIED_crop.jpg giả 744x602 px).
            "plate_bbox": [int(x) for x in plate_bbox] if plate_bbox is not None else None,
            "frame_ts": frame_ts,
        }

    def _is_trigger_ocr_eligible(
        self,
        track,
        plate_bbox: Optional[List[int]],
        frame: np.ndarray,
    ) -> bool:
        """True nếu frame trigger hiện tại đủ điều kiện để OCR/fallback đáng tin cậy.

        Xe không có biển (hoặc chưa từng có phiếu) vẫn được đếm để fallback UNVERIFIED
        hoạt động. Xe có biển nhưng bbox còn quá nhỏ ở mép xa của trigger_zone mở rộng
        thì KHÔNG được đếm, tránh bắn UNVERIFIED trước khi xe kịp tiến gần.
        """
        if self.zone_config is None or not self.zone_config.enabled:
            return True
        if not getattr(track, "has_plate", False) and not getattr(track, "plate_votes", None):
            return True
        if plate_bbox is None or len(plate_bbox) != 4:
            # Không có bbox biển thật (track chỉ được ghép xe từ all_vehicles): không thể
            # kết luận "biển còn quá nhỏ". Xe thật vẫn phải được đếm để fallback hoạt động.
            return True
        frame_h, frame_w = frame.shape[:2]
        if not self.zone_config.is_plate_large_enough(plate_bbox, frame_w, frame_h):
            return False
        pw = float(plate_bbox[2]) - float(plate_bbox[0])
        ph = float(plate_bbox[3]) - float(plate_bbox[1])
        return pw >= 42.0 and ph >= 14.0

    def _emit_unverified_for_finished_track(
        self,
        track,
        now_ts: Optional[float] = None,
    ) -> Optional[Dict]:
        """Phát UNVERIFIED kèm ứng viên tốt nhất nếu track đủ ổn định đã đi qua trigger_zone rồi mất dấu."""
        if self.unverified_trigger_hits <= 0 or track is None or track.emitted_plate is not None:
            return None
        if not getattr(track, "has_entered_trigger", False):
            return None
        snap = getattr(track, "last_trigger_snapshot", None)
        if not snap:
            return None
        snap_frame = snap.get("frame")
        if snap_frame is None or getattr(snap_frame, "size", 0) == 0:
            track.last_trigger_snapshot = None
            return None

        frame_h = int(snap_frame.shape[0])
        frame_w = int(snap_frame.shape[1])
        # Bất biến Lỗi B: track hết hạn chỉ còn phần đuôi/hông xe vừa chốt biển thoát
        # mép khung hình KHÔNG được phát UNVERIFIED rác.
        if self._is_departing_exit_remnant(
            track,
            (snap.get("vehicle") or {}).get("bbox"),
            frame_w,
            frame_h,
            now_ts if now_ts is not None else snap.get("frame_ts"),
        ):
            # Giữ snapshot: nếu cửa sổ thoát làn hết hạn mà track vẫn còn thì vòng đời
            # sau vẫn có thể quyết định phát UNVERIFIED trên dữ liệu mới nhất.
            return None
        if self.zone_config is not None and self.zone_config.enabled:
            if self.zone_config.reject_retreating and track.is_retreating(frame_h, self.zone_config.retreat_margin_ratio):
                track.last_trigger_snapshot = None
                return None
            if self.zone_config.require_forward_motion and not track.is_advancing(frame_h, self.zone_config.min_forward_ratio):
                track.last_trigger_snapshot = None
                return None

        min_trig_frames = min(2, self.unverified_trigger_hits)
        if track.trigger_zone_hits < min_trig_frames:
            return None
        if not track.is_bbox_stable(min_hits=min(3, max(2, track.trigger_zone_hits))):
            return None
        if not (track.has_plate or len(track.plate_votes) >= 1 or track.trigger_zone_hits >= self.unverified_trigger_hits):
            return None

        emit_ts = now_ts if now_ts is not None else snap.get("frame_ts")
        if self.is_recently_sent("UNVERIFIED", now_ts=emit_ts, track_id=track.track_id):
            track.last_trigger_snapshot = None
            return None

        cand = self._best_candidate_for_track(track)
        plate_color = (cand.get("plate_color") if cand else None) or "yellow"
        track.emitted_plate = "UNVERIFIED"
        ev = self._emit_vehicle_event(
            snap_frame,
            snap["vehicle"],
            snap.get("plate_bbox"),
            "UNVERIFIED",
            plate_color,
            0.0,
            len(track.plate_votes),
            track,
            frame_ts=emit_ts,
        )
        track.last_trigger_snapshot = None
        return ev

    def finalize_pending_tracks(self, now_ts: Optional[float] = None) -> List[Dict]:
        """Xử lý nốt các track đủ điều kiện đang trong trigger_zone khi kết thúc video."""
        if self._is_mock_mode():
            return []
        events: List[Dict] = []
        for track in list(self.tracker.tracks):
            ev = self._emit_unverified_for_finished_track(track, now_ts=now_ts)
            if ev is not None:
                events.append(ev)
        return events

    def _emit_unverified_if_stuck(
        self,
        frame: np.ndarray,
        vehicle: Dict,
        plate_bbox: Optional[List[int]],
        track,
        frame_ts: Optional[float],
        plate_overlay_map: Optional[Dict[int, Dict]] = None,
        plate_obj_id: Optional[int] = None,
        consider_banner=None,
        force: bool = False,
    ) -> Optional[Dict]:
        """Fallback: gửi UNVERIFIED kèm ảnh cắt và biển ứng viên tốt nhất khi xe chờ barie quá lâu mà chưa chốt được biển chuẩn.

        force=True dùng cho nhánh xe đứng chờ (stationary) đã chạm stationary_fallback_hits,
         kể cả khi chưa đủ unverified_trigger_hits thông thường.
        """
        if track is None or track.emitted_plate is not None:
            return None
        # Bất biến Lỗi B: tàn dư đuôi/hông xe vừa chốt biển đang thoát mép khung hình
        # KHÔNG được phát UNVERIFIED (đặt trước mọi bước ghi dedup/mark emitted).
        if self._is_departing_exit_remnant(
            track,
            (vehicle or {}).get("bbox") if isinstance(vehicle, dict) else None,
            frame.shape[1] if frame is not None else 0,
            frame.shape[0] if frame is not None else 0,
            frame_ts,
        ):
            return None
        if not force and (
            self.unverified_trigger_hits <= 0
            or getattr(track, "trigger_zone_ocr_hits", 0) < self.unverified_trigger_hits
        ):
            return None
        if self.is_recently_sent("UNVERIFIED", now_ts=frame_ts, track_id=track.track_id):
            return None

        cand = self._best_candidate_for_track(track)
        cand_plate = cand.get("plate_number") if cand else None
        plate_color = (cand.get("plate_color") if cand else None) or "yellow"
        track.emitted_plate = "UNVERIFIED"
        if plate_overlay_map is not None and plate_obj_id is not None:
            plate_overlay_map[plate_obj_id] = {
                "label": f"{cand_plate + ' (?) | ' if cand_plate else ''}BIEN MO / CHUA CHUAN | CAN XEM XET",
                "locked": True,
                "stage": "warning",
            }
        if consider_banner is not None:
            consider_banner(3, "warning", "CAN XEM XET THU CONG (BIEN MO / KHONG CHUAN)")

        ev = self._emit_vehicle_event(
            frame,
            vehicle,
            plate_bbox,
            "UNVERIFIED",
            plate_color,
            0.0,
            len(track.plate_votes),
            track,
            frame_ts=frame_ts,
        )
        track.last_trigger_snapshot = None
        return ev

    def _note_stationary_wait(
        self,
        frame: np.ndarray,
        vehicle: Dict,
        plate_bbox: Optional[List[int]],
        track,
        frame_ts: Optional[float],
        block_reason: Optional[str],
        in_trigger: bool,
        frame_h: int,
        plate_overlay_map: Optional[Dict[int, Dict]] = None,
        plate_obj_id: Optional[int] = None,
        consider_banner=None,
    ) -> Optional[Dict]:
        """Đếm số lần xe đứng chờ trong trigger_zone; chạm ngưỡng thì phát UNVERIFIED.

        Chỉ áp dụng khi: đang trong trigger_zone, KHÔNG lùi, và bị chặn bởi
        block_reason == "stationary". Xe ngoài vùng hoặc đang lùi vẫn bị chặn như cũ.
        """
        if block_reason != "stationary" or not in_trigger or track is None:
            return None
        if (
            self.zone_config is not None
            and self.zone_config.enabled
            and track.is_retreating(frame_h, self.zone_config.retreat_margin_ratio)
        ):
            return None
        # Bất biến Lỗi B: KHÔNG cộng stationary_wait_hits và KHÔNG phát UNVERIFIED cho
        # phần đuôi/hông xe vừa chốt biển đang thoát mép khung hình.
        if self._is_departing_exit_remnant(
            track,
            (vehicle or {}).get("bbox") if isinstance(vehicle, dict) else None,
            frame.shape[1] if frame is not None else 0,
            frame_h,
            frame_ts,
        ):
            return None
        # Xe đứng chờ ở mép xa với biển còn quá nhỏ: chưa đủ căn cứ để kết luận
        # "biển mờ/không đọc được". Chờ tới khi biển đủ kích thước OCR hoặc track
        # hết hạn (fallback expiry) mới phát UNVERIFIED.
        if not self._is_trigger_ocr_eligible(track, plate_bbox, frame):
            return None
        if track.last_stationary_frame_seq != self._frame_seq:
            track.stationary_wait_hits += 1
            track.last_stationary_frame_seq = self._frame_seq
        if track.stationary_wait_hits < self.stationary_fallback_hits:
            return None
        ev = self._emit_unverified_if_stuck(
            frame,
            vehicle,
            plate_bbox,
            track,
            frame_ts,
            plate_overlay_map=plate_overlay_map,
            plate_obj_id=plate_obj_id,
            consider_banner=consider_banner,
            force=True,
        )
        # Chỉ log khi THỰC SỰ phát sự kiện: trước đây log mỗi frame sau khi chạm ngưỡng
        # (~10 dòng/giây) dù dedup chỉ cho phát 1 event/track — log 24/7 sẽ phình rất nhanh.
        if ev is not None:
            logger.warning(
                "[ALPR] Xe đứng chờ barie %d lần liên tiếp [camera=%s, track=%s] — phát UNVERIFIED cho trực ban.",
                track.stationary_wait_hits, self.camera_code, getattr(track, "track_id", "?"),
            )
        return ev

    def _should_refine_emitted(
        self,
        track,
        plate_area: float,
        sharpness: float,
        frame_seq: int,
    ) -> bool:
        """Quyết định có chạy OCR tinh chỉnh sau emit hay không.

        Ưu tiên frame gần hơn (diện tích biển tăng) hoặc nét hơn; nếu không có cải
        thiện rõ thì giãn cách tối thiểu 4 frame đã xử lý để bảo vệ FPS. Tổng số
        lượt bị chặn cứng bởi ``post_emit_max_refines``.
        """
        if self.post_emit_max_refines <= 0:
            return False
        if int(getattr(track, "post_emit_refine_count", 0)) >= self.post_emit_max_refines:
            return False
        gap = int(frame_seq) - int(getattr(track, "post_emit_last_frame_seq", -1))
        if gap < 2:
            return False
        last_area = float(getattr(track, "post_emit_last_area", 0.0) or 0.0)
        last_sharp = float(getattr(track, "post_emit_last_sharpness", 0.0) or 0.0)
        if last_area <= 0.0:
            return True
        area_gain = float(plate_area) >= last_area * 1.15
        sharp_gain = last_sharp > 0.0 and float(sharpness) >= last_sharp * 1.10
        return area_gain or sharp_gain or gap >= 4

    def _recognize_plate_with_padded_fallback(self, plate_crop: np.ndarray, plate: Dict) -> Dict:
        """OCR 1 crop biển + thử padded_crop 6% khi kết quả yếu (dùng cho post-emit)."""
        result = self.ocr_engine.recognize(plate_crop)
        orig_conf = float(result.get("confidence", 0.0))
        orig_valid = bool(result.get("is_valid", False) and result.get("plate_number") != "UNKNOWN")
        if orig_valid and orig_conf >= 0.85:
            return result
        padded_crop = plate.get("padded_crop")
        if (
            padded_crop is not None
            and getattr(padded_crop, "size", 0) > 0
            and plate_crop is not None
            and padded_crop.shape != plate_crop.shape
        ):
            padded_res = self.ocr_engine.recognize(padded_crop)
            pad_conf = float(padded_res.get("confidence", 0.0))
            pad_valid = bool(
                padded_res.get("is_valid", False) and padded_res.get("plate_number") != "UNKNOWN"
            )
            if pad_valid and pad_conf >= self.min_ocr_conf and (not orig_valid or pad_conf > orig_conf):
                return padded_res
        return result

    def _emit_refine_log(
        self,
        track,
        emitted_plate: str,
        refined_plate: Optional[str],
        confidence: float,
        votes: int,
        sharpness: float,
        plate_area: float,
        status: str,
    ) -> None:
        """Ghi log/counter post-emit refinement (không bao giờ phát event)."""
        changed = bool(refined_plate and refined_plate != emitted_plate)
        row = {
            "track_id": int(getattr(track, "track_id", -1)),
            "emitted_plate": emitted_plate,
            "refined_plate": refined_plate,
            "confidence": round(float(confidence), 3),
            "votes": int(votes),
            "sharpness": round(float(sharpness), 3),
            "plate_area": round(float(plate_area), 3),
            "changed": changed,
            "status": status,
        }
        self.post_emit_refine_total += 1
        self.post_emit_refine_log.append(row)
        if changed:
            print(
                "[ALPR REFINE] track=%s emitted=%s -> refined=%s conf=%.3f votes=%d "
                "sharp=%.1f area=%.0f [camera=%s]" % (
                    row["track_id"], emitted_plate, refined_plate, float(confidence),
                    int(votes), float(sharpness), float(plate_area), self.camera_code,
                ),
                flush=True,
            )
        else:
            print(
                "[ALPR REFINE] track=%s plate=%s conf=%.3f votes=%d sharp=%.1f "
                "area=%.0f status=%s [camera=%s]" % (
                    row["track_id"], emitted_plate, float(confidence), int(votes),
                    float(sharpness), float(plate_area), status, self.camera_code,
                ),
                flush=True,
            )

    def _handle_emitted_track_refinement(
        self,
        frame: np.ndarray,
        vehicle: Dict,
        plate: Dict,
        track,
        frame_w: int,
        frame_h: int,
        plate_overlay_map: Dict[int, Dict],
        consider_banner,
    ) -> None:
        """Tiếp tục OCR tinh chỉnh cho track đã chốt biển thật trong trigger_zone.

        BẤT BIẾN: hàm này TUYỆT ĐỐI không gọi ``_emit_vehicle_event``,
        ``send_to_laravel`` hay ``trigger_relay_direct`` — chỉ cập nhật phiếu,
        consensus, best crop và overlay. Nhờ vậy không double-billing/double-session.
        """
        emitted = str(track.emitted_plate)
        disp_emit = self._format_display_plate(emitted)
        in_trigger = (
            self.zone_config is None
            or not self.zone_config.enabled
            or self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
        )

        def _locked_label() -> str:
            current_refined = getattr(track, "refined_plate", None)
            refined_disp = (
                self._format_display_plate(current_refined) if current_refined else None
            )
            if current_refined and current_refined != emitted:
                return (
                    f"{disp_emit} | TINH CHINH: {refined_disp} "
                    f"({float(track.refined_confidence):.2f})"
                )
            if current_refined:
                return (
                    f"{disp_emit} | TINH CHINH OK "
                    f"({float(track.refined_confidence):.2f}, {int(track.refined_votes)} phieu)"
                )
            return f"{disp_emit} | CHOT BIEN"

        plate_overlay_map[id(plate)] = {
            "label": _locked_label(),
            "locked": True,
            "stage": "locked",
        }
        current_refined = getattr(track, "refined_plate", None)
        if current_refined and current_refined != emitted:
            consider_banner(
                5, "locked",
                f"DA MO BARIE: {disp_emit} | TINH CHINH -> {self._format_display_plate(current_refined)}",
            )
        else:
            consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp_emit}")

        if not in_trigger:
            return

        plate_crop = plate.get("crop")
        if (plate_crop is None or getattr(plate_crop, "size", 0) == 0) and getattr(track, "best_plate_crop", None) is not None:
            plate_crop = track.best_plate_crop
        if plate_crop is None or getattr(plate_crop, "size", 0) == 0:
            return
        crop_h, crop_w = plate_crop.shape[:2]
        if crop_w < 42 or crop_h < 14:
            return
        if self.zone_config is not None and self.zone_config.enabled:
            if not self.zone_config.is_plate_large_enough(plate["bbox"], frame_w, frame_h):
                return

        crop_sharpness = TrackedVehicle.calculate_sharpness(plate_crop)
        if 0.0 < crop_sharpness < 18.0:
            return
        cur_plate_area = float(
            max(0, plate["bbox"][2] - plate["bbox"][0])
            * max(0, plate["bbox"][3] - plate["bbox"][1])
        )
        if not self._should_refine_emitted(
            track, cur_plate_area, crop_sharpness, self._frame_seq
        ):
            return

        track.post_emit_refine_count += 1
        track.post_emit_last_frame_seq = self._frame_seq
        track.post_emit_last_area = cur_plate_area
        track.post_emit_last_sharpness = crop_sharpness

        ocr_result = self._recognize_plate_with_padded_fallback(plate_crop, plate)
        plate_number = str(ocr_result.get("plate_number") or "UNKNOWN").strip().upper()
        plate_color = ocr_result.get("plate_color") or "yellow"
        confidence = float(ocr_result.get("confidence", 0.0) or 0.0)
        is_valid = bool(ocr_result.get("is_valid", False))

        if not is_valid or plate_number in ("", "UNKNOWN") or confidence < self.min_ocr_conf:
            self._emit_refine_log(
                track, emitted, None, confidence, 0, crop_sharpness,
                cur_plate_area, "ocr_invalid",
            )
            label = (
                _locked_label()
                if getattr(track, "refined_plate", None)
                else f"{disp_emit} | CHOT BIEN (TINH CHINH CHUA DOC DUOC)"
            )
            plate_overlay_map[id(plate)] = {
                "label": label,
                "locked": True,
                "stage": "locked",
            }
            return

        track.record_raw_ocr_candidate(plate_number, confidence)
        track.record_plate_vote(
            plate_number,
            confidence,
            plate_color,
            sharpness=crop_sharpness,
            frame_key=self._current_frame_key,
        )
        track.evaluate_and_update_plate(plate_crop, plate["bbox"], float(plate.get("confidence", 0.0)))
        consensus = self._consensus_for_track(track, allow_char_consensus=True)
        if (
            consensus is not None
            and int(consensus.get("votes", 0)) >= max(2, self.min_votes)
            and float(consensus.get("confidence", 0.0)) >= max(0.65, self.min_ocr_conf)
        ):
            track.refined_plate = str(consensus["plate_number"])
            track.refined_confidence = float(consensus["confidence"])
            track.refined_votes = int(consensus["votes"])
            track.refined_sharpness = crop_sharpness
            self._emit_refine_log(
                track,
                emitted,
                track.refined_plate,
                track.refined_confidence,
                track.refined_votes,
                crop_sharpness,
                cur_plate_area,
                "refined",
            )
        else:
            # Không xóa kết quả tinh chỉnh tốt nhất đã có chỉ vì một frame
            # chưa đủ consensus. Chỉ cập nhật metadata khi track chưa từng refine.
            if not getattr(track, "refined_plate", None):
                track.refined_confidence = confidence
                track.refined_votes = 1
                track.refined_sharpness = crop_sharpness
            self._emit_refine_log(
                track, emitted, None, confidence, 1, crop_sharpness,
                cur_plate_area, "refine_pending_consensus",
            )

        plate_overlay_map[id(plate)] = {
            "label": _locked_label(),
            "locked": True,
            "stage": "locked",
        }
        current_refined = getattr(track, "refined_plate", None)
        if current_refined and current_refined != emitted:
            consider_banner(
                5, "locked",
                f"DA MO BARIE: {disp_emit} | TINH CHINH -> {self._format_display_plate(current_refined)}",
            )

    def _emit_vehicle_event(
        self,
        frame: np.ndarray,
        vehicle: Dict,
        plate_bbox: Optional[List[int]],
        plate_number: str,
        plate_color: str,
        confidence: float,
        vote_count: int,
        matching_track,
        frame_ts: Optional[float] = None,
    ) -> Dict:
        """Lưu snapshot, đóng gói JSON sự kiện và đẩy sang Laravel API."""
        vehicle_crop = vehicle["crop"]
        color_res = self.color_classifier.classify(vehicle_crop)
        vehicle_color = color_res["dominant_color"]
        vehicle_type = vehicle["class_name"]

        # Mốc chốt biển THẬT gần nhất (không tính UNVERIFIED/UNKNOWN) để chặn tàn dư
        # đuôi xe đang thoát mép khung hình bắn UNVERIFIED rác.
        if plate_number not in (None, "", "UNKNOWN", "UNVERIFIED"):
            self._last_named_emit_ts = float(frame_ts) if frame_ts is not None else time.time()
            vehicle_bbox_snapshot = (vehicle or {}).get("bbox")
            self._last_named_emit_bbox = (
                [int(x) for x in vehicle_bbox_snapshot] if vehicle_bbox_snapshot is not None else None
            )
            trace = (
                list(getattr(matching_track, "bbox_history", []) or [])
                if matching_track is not None
                else []
            )
            self._last_named_emit_trace = [
                [int(x) for x in box] for box in trace[-DEPARTING_EXIT_TRACE_FRAMES:]
            ]

        # Bbox biển chỉ hợp lệ khi thật sự có biển; TUYỆT ĐỐI không dùng bbox thân xe.
        plate_bbox_valid = self._is_real_plate_bbox(plate_bbox, vehicle.get("bbox"), matching_track)

        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
        snapshot_filename = f"{timestamp_str}_{plate_number}.jpg"
        snapshot_path = os.path.join(self.snapshots_dir, snapshot_filename)
        plate_crop_filename = f"{timestamp_str}_{plate_number}_crop.jpg"
        plate_crop_path = os.path.join(self.snapshots_dir, plate_crop_filename)
        saved_plate_crop: Optional[str] = None

        # MOCK: KHÔNG ghi file .jpg giả vào snapshots_dir (giữ nguyên snapshot_path trong payload).
        if not self._is_mock_mode():
            try:
                import cv2
                ok_enc, buf = cv2.imencode(".jpg", frame)
                if ok_enc:
                    buf.tofile(snapshot_path)
                crop_img = getattr(matching_track, "best_plate_crop", None) if matching_track is not None else None
                # Chỉ cắt từ frame khi có bbox BIỂN SỐ thật. Khi `plate_bbox` là None
                # (track chưa từng thấy biển): KHÔNG cắt bbox thân xe thành *_crop.jpg.
                if (crop_img is None or getattr(crop_img, "size", 0) == 0) and plate_bbox_valid:
                    fh, fw = frame.shape[:2]
                    px1, py1, px2, py2 = [int(c) for c in plate_bbox]
                    px1, py1 = max(0, px1), max(0, py1)
                    px2, py2 = min(fw, px2), min(fh, py2)
                    if px2 > px1 and py2 > py1:
                        crop_img = frame[py1:py2, px1:px2]
                if crop_img is not None and getattr(crop_img, "size", 0) > 0:
                    ok_crop, crop_buf = cv2.imencode(".jpg", crop_img)
                    if ok_crop:
                        crop_buf.tofile(plate_crop_path)
                        saved_plate_crop = self.normalize_snapshot_path(plate_crop_path)
            except Exception as exc:
                logger.warning("[ALPR] Không lưu được snapshot sự kiện [camera=%s]: %s", self.camera_code, exc)

        payload = {
            "camera_code": self.camera_code,
            "gate_type": self.gate_type,
            "detected_plate": plate_number,
            "plate_color": plate_color,
            "vehicle_type": vehicle_type,
            "detected_color": vehicle_color,
            "confidence": round(float(confidence), 3),
            "votes": int(vote_count),
            "snapshot_path": self.normalize_snapshot_path(snapshot_path),
            "plate_crop_path": saved_plate_crop,
            "event_time": datetime.now().isoformat(),
            "event_id": str(uuid.uuid4()),
            # raw_bbox nullable (CameraEventRequest 'raw_bbox' => nullable|array):
            # None khi chưa có biển thật, KHÔNG gửi bbox thân xe giả.
            "raw_bbox": [int(x) for x in plate_bbox] if plate_bbox_valid else None,
            "track_id": int(matching_track.track_id) if matching_track else None,
            "tailgating": bool(matching_track.is_tailgating) if matching_track else False,
            "tailgating_target_id": int(matching_track.tailgating_target_id) if (matching_track and matching_track.tailgating_target_id is not None) else None,
        }
        if plate_number == "UNVERIFIED" and matching_track is not None:
            cand = self._best_candidate_for_track(matching_track)
            payload["candidate_plate"] = cand.get("plate_number") if cand else None
            payload["candidate_confidence"] = cand.get("confidence", 0.0) if cand else 0.0
            payload["candidate_votes"] = int(cand.get("votes", 0)) if cand else 0
        if matching_track is not None:
            matching_track.last_trigger_snapshot = None

        # MOCK ISOLATION: Detector/OCR mock thì tuyệt đối không relay / HTTP POST / SQLite.
        # Vẫn trả payload để kiểm thử cấu trúc event và luồng --mock.
        if self._is_mock_mode():
            return payload

        # Kích relay TRƯỚC (chế độ --relay-direct): không phụ thuộc CSDL hay Laravel sống/chết
        self.trigger_relay_direct(payload)

        if self.send_api:
            self.send_to_laravel(payload)
        return payload

    def enable_mock_mode(self, reason: str = "explicit") -> None:
        """Bật mock mode TƯỜNG MINH cho pipeline (vd cờ CLI --mock) + log WARNING.

        Không chạy model thật trên ảnh giả (trước đây --mock vẫn nạp YOLO/OCR thật rồi
        ra 0 event). Mock mode cũng chặn relay/HTTP/SQLite và không ghi snapshot .jpg.
        """
        self._mock_forced = True
        detector = getattr(self, "detector", None)
        ocr_engine = getattr(self, "ocr_engine", None)
        if detector is not None:
            detector.is_mock = True
        if ocr_engine is not None:
            ocr_engine.is_mock = True
        logger.warning(
            "[ALPR] BẬT MOCK MODE TƯỜNG MINH [camera=%s] (lý do: %s) — không relay/HTTP/SQLite, "
            "không ghi snapshot. CHỈ DÙNG KIỂM THỬ.",
            self.camera_code, reason,
        )

    def _is_mock_mode(self) -> bool:
        """True nếu Detector HOẶC OcrEngine đang ở chế độ mock (hoặc OCR backend heuristic_mock)."""
        if bool(getattr(self, "_mock_forced", False)):
            return True
        if bool(getattr(self.detector, "is_mock", False)):
            return True
        if bool(getattr(self.ocr_engine, "is_mock", False)):
            return True
        return getattr(self.ocr_engine, "backend_name", "") == "heuristic_mock"

    def process_frame(self, frame: np.ndarray, frame_ts: Optional[float] = None) -> List[Dict]:
        """Xử lý 1 khung hình với fail-safe chống chết service.

        - Lỗi đơn lẻ ở Detector/OCR/xử lý frame: log ERROR kèm camera_code, trả []
          và tiếp tục frame sau (tối đa MAX_CONSECUTIVE_FRAME_ERRORS lỗi liên tiếp).
        - Lỗi liên tiếp thứ 21: log CRITICAL + raise RuntimeError để cả vòng lặp live
          HTTP/RTSP trong main() thoát hẳn sau khi finally dọn worker/stream, cho
          NSSM/supervisor tự restart.
        - KeyboardInterrupt/SystemExit luôn nổi lên, không bị nuốt.
        """
        try:
            events = self._process_frame_impl(frame, frame_ts)
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception as exc:
            self._consecutive_frame_errors += 1
            consecutive = self._consecutive_frame_errors
            logger.error(
                "[ALPR] Lỗi xử lý khung hình [camera=%s] (lỗi liên tiếp %d/%d): %s",
                self.camera_code,
                consecutive,
                MAX_CONSECUTIVE_FRAME_ERRORS,
                exc,
                exc_info=True,
            )
            if consecutive > MAX_CONSECUTIVE_FRAME_ERRORS:
                logger.critical(
                    "[ALPR] [camera=%s] Vượt ngưỡng %d lỗi liên tiếp (%d) — dừng service để NSSM/supervisor restart.",
                    self.camera_code,
                    MAX_CONSECUTIVE_FRAME_ERRORS,
                    consecutive,
                )
                raise RuntimeError(
                    f"[ALPR] Camera {self.camera_code}: {consecutive} lỗi liên tiếp "
                    f"(ngưỡng {MAX_CONSECUTIVE_FRAME_ERRORS}). Dừng tiến trình để supervisor restart."
                ) from exc
            return []

        self._consecutive_frame_errors = 0
        return events

    def _process_frame_impl(self, frame: np.ndarray, frame_ts: Optional[float] = None) -> List[Dict]:
        """
        Xử lý 1 khung hình camera:
        1. Phát hiện xe & biển số
        2. Nhận diện ký tự OCR & Sửa lỗi (hoặc lấy kết quả Pre-Read đã chốt sớm)
        3. Phân loại màu sắc xe
        4. Gửi kết quả về Laravel khi xe vào Trigger Zone
        """
        if frame is None or frame.size == 0:
            return []

        self._frame_seq += 1
        self._current_frame_key = self._compute_frame_key(frame, frame_ts)
        frame_h, frame_w = frame.shape[:2]
        roi_poly = self.zone_config.detection_roi if (self.zone_config and self.zone_config.enabled) else None
        det_conf = 0.35 if roi_poly else 0.45
        detection = self.detector.detect(frame, conf_threshold=det_conf, roi_polygon=roi_poly)
        matches = detection.get("matches", [])
        events = []

        # Tích hợp Tracker: Cập nhật cả xe có biển và xe bị che biển để chống bám đuôi
        self.tracker.update(matches, all_vehicles=detection.get("vehicles", []))

        # Tín hiệu hiện diện làn trống (chỉ làn RA, khi bật GATE_AUTO_CLOSE_ENABLED):
        # chạy trên MỌI khung hình, kể cả khung không có biển số, trước khi xử lý event.
        try:
            self._update_lane_state(
                detection.get("vehicles", []),
                frame_w,
                frame_h,
                frame_ts=frame_ts,
            )
        except Exception as lane_exc:  # lỗi tín hiệu phụ không được làm chết luồng ALPR
            logger.warning(
                "[ALPR LANE] Lỗi cập nhật trạng thái làn [camera=%s]: %s",
                self.camera_code,
                lane_exc,
            )

        is_mock = self._is_mock_mode()
        plate_overlay_map: Dict[int, Dict] = {}
        extra_overlay_plates: List[Dict] = []
        banner_candidate: Optional[tuple] = None  # (priority, stage, text)

        def _consider_banner(priority: int, stage: str, text: str) -> None:
            nonlocal banner_candidate
            if banner_candidate is None or priority > banner_candidate[0]:
                banner_candidate = (priority, stage, text)

        for match in matches:
            vehicle = match["vehicle"]
            plate = match["plate"]

            # Tìm track tương ứng trong tracker
            matching_track = None
            for t in self.tracker.tracks:
                if t.time_since_update == 0 and self.tracker.compute_iou(t.bbox, vehicle["bbox"]) >= 0.25:
                    matching_track = t
                    break

            if not is_mock and matching_track is not None and matching_track.emitted_plate not in (None, "UNVERIFIED"):
                # Đã chốt biển thật & mở barie sớm: KHÔNG emit lại. Nếu xe còn tiến
                # trong trigger_zone, tiếp tục OCR tinh chỉnh (có ngân sách + throttle)
                # để cập nhật phiếu/consensus/overlay, tuyệt đối không double-billing.
                self._handle_emitted_track_refinement(
                    frame,
                    vehicle,
                    plate,
                    matching_track,
                    frame_w,
                    frame_h,
                    plate_overlay_map,
                    _consider_banner,
                )
                continue

            cur_plate_area = float(
                max(0, plate["bbox"][2] - plate["bbox"][0]) * max(0, plate["bbox"][3] - plate["bbox"][1])
            )

            # Nếu track đã hoàn thành Pre-Read từ xa, chỉ dùng ngay khi vào Trigger Zone (hoặc biển chưa lớn thêm & conf >= 0.96)
            if (
                not is_mock
                and matching_track is not None
                and matching_track.pre_read_plate is not None
            ):
                in_trigger_pre = (
                    self.zone_config is None
                    or not self.zone_config.enabled
                    or self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
                )
                cached = self._consensus_for_track(matching_track, allow_char_consensus=in_trigger_pre)
                if cached is not None:
                    plate_number = cached["plate_number"]
                    plate_color = cached["plate_color"]
                    confidence = float(cached["confidence"])
                    vote_count = int(cached["votes"])
                    disp = self._format_display_plate(plate_number)

                    block_reason = self._gate_block_reason(matching_track, in_trigger_pre, frame_h)
                    if block_reason is not None:
                        should_refine_closer = (
                            block_reason == "pre_read"
                            and (
                                (
                                    matching_track.pre_read_plate_area > 0
                                    and cur_plate_area >= (matching_track.pre_read_plate_area * 1.35)
                                )
                                or confidence < 0.96
                            )
                        )
                        if not should_refine_closer:
                            stage, lbl, b_prio, b_text = self._format_block_overlay(block_reason, disp)
                            plate_overlay_map[id(plate)] = {"label": lbl, "locked": False, "stage": stage}
                            _consider_banner(b_prio, stage, b_text)
                            if in_trigger_pre and matching_track.emitted_plate is None:
                                self._record_trigger_presence(matching_track, frame, vehicle, plate["bbox"], frame_ts)
                            stationary_ev = self._note_stationary_wait(
                                frame, vehicle, plate["bbox"], matching_track, frame_ts,
                                block_reason, in_trigger_pre, frame_h,
                                plate_overlay_map=plate_overlay_map,
                                plate_obj_id=id(plate),
                                consider_banner=_consider_banner,
                            )
                            if stationary_ev is not None:
                                events.append(stationary_ev)
                            continue
                    else:
                        if self.is_recently_sent(
                            plate_number,
                            now_ts=frame_ts,
                            track_id=matching_track.track_id,
                        ):
                            continue
                        matching_track.emitted_plate = plate_number
                        matching_track.post_emit_last_frame_seq = self._frame_seq
                        matching_track.post_emit_last_area = cur_plate_area
                        matching_track.post_emit_last_sharpness = 0.0
                        plate_overlay_map[id(plate)] = {
                            "label": f"{disp} | MO BARIE (PRE-READ)",
                            "locked": True,
                            "stage": "locked",
                        }
                        _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp}")
                        events.append(
                            self._emit_vehicle_event(
                                frame, vehicle, plate["bbox"], plate_number, plate_color, confidence, vote_count,
                                matching_track, frame_ts=frame_ts,
                            )
                        )
                        continue

            if (
                not is_mock
                and self.zone_config is not None
                and self.zone_config.enabled
                and not self.zone_config.is_plate_large_enough(plate["bbox"], frame_w, frame_h)
            ):
                if (
                    matching_track is not None
                    and matching_track.emitted_plate is None
                    and self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
                ):
                    self._record_trigger_presence(matching_track, frame, vehicle, plate["bbox"], frame_ts)
                plate_overlay_map[id(plate)] = {
                    "label": "XE TU XA (CHO LAI GAN)",
                    "locked": False,
                    "stage": "voting",
                }
                continue

            # Dùng crop của frame hiện tại để OCR độc lập cho Temporal Majority Voting
            plate_crop = plate.get("crop")
            if (plate_crop is None or plate_crop.size == 0) and matching_track is not None:
                plate_crop = matching_track.best_plate_crop

            in_trigger_now = (
                self.zone_config is None
                or not self.zone_config.enabled
                or self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
            )
            if not is_mock and matching_track is not None and matching_track.emitted_plate is None and in_trigger_now:
                self._record_trigger_presence(matching_track, frame, vehicle, plate["bbox"], frame_ts)
            crop_sharpness = 0.0
            skip_live_ocr = False
            if not is_mock and plate_crop is not None and plate_crop.size > 0:
                crop_h, crop_w = plate_crop.shape[:2]
                if crop_w < 42 or crop_h < 14:
                    plate_overlay_map[id(plate)] = {
                        "label": "BIEN NHO (CHO LAI GAN)",
                        "locked": False,
                        "stage": "voting",
                    }
                    skip_live_ocr = True
                else:
                    crop_sharpness = TrackedVehicle.calculate_sharpness(plate_crop)
                    if (
                        0.0 < crop_sharpness < 18.0
                        and matching_track is not None
                        and len(matching_track.plate_votes) >= 1
                    ):
                        plate_overlay_map[id(plate)] = {
                            "label": "ANH MO (BO QUA OCR)",
                            "locked": False,
                            "stage": "voting",
                        }
                        skip_live_ocr = True

            if skip_live_ocr:
                ocr_result = {
                    "plate_number": "UNKNOWN",
                    "plate_color": "white",
                    "is_valid": False,
                    "confidence": 0.0,
                }
            else:
                # Tầng 2: OCR trên ảnh crop biển số (khử lóa đèn pha & tăng tương phản CLAHE tự động)
                if is_mock:
                    self.ocr_engine.is_mock = True
                ocr_result = self.ocr_engine.recognize(plate_crop)

                orig_conf = float(ocr_result.get("confidence", 0.0))
                orig_valid = bool(
                    ocr_result.get("is_valid", False) and ocr_result.get("plate_number") != "UNKNOWN"
                )
                if not is_mock and (not orig_valid or orig_conf < 0.85):
                    padded_crop = plate.get("padded_crop")
                    if (
                        padded_crop is not None
                        and padded_crop.size > 0
                        and plate_crop is not None
                        and padded_crop.shape != plate_crop.shape
                    ):
                        padded_res = self.ocr_engine.recognize(padded_crop)
                        pad_conf = float(padded_res.get("confidence", 0.0))
                        pad_valid = bool(
                            padded_res.get("is_valid", False) and padded_res.get("plate_number") != "UNKNOWN"
                        )
                        if pad_valid and pad_conf >= self.min_ocr_conf and (not orig_valid or pad_conf > orig_conf):
                            ocr_result = padded_res

            plate_number = ocr_result["plate_number"]
            plate_color = ocr_result["plate_color"]
            is_valid = ocr_result["is_valid"]
            confidence = float(ocr_result["confidence"])

            vote_count = 1
            if is_mock:
                if not is_valid or plate_number == "UNKNOWN":
                    continue
                if self.is_recently_sent(plate_number, now_ts=frame_ts):
                    continue
            else:
                if matching_track is not None and plate_number and plate_number != "UNKNOWN":
                    matching_track.record_raw_ocr_candidate(plate_number, confidence)
                has_valid_live_read = is_valid and plate_number != "UNKNOWN" and confidence >= self.min_ocr_conf
                if has_valid_live_read:
                    disp_vote = self._format_display_plate(plate_number)
                    plate_overlay_map[id(plate)] = {
                        "label": f"{disp_vote} {confidence:.2f} (DANG VOTE)",
                        "locked": False,
                        "stage": "voting",
                    }
                    _consider_banner(1, "voting", f"DANG QUET BIEN SO: {disp_vote}")
                    if matching_track is not None:
                        matching_track.record_plate_vote(
                            plate_number,
                            confidence,
                            plate_color,
                            sharpness=crop_sharpness,
                            frame_key=self._current_frame_key,
                        )
                elif not (in_trigger_now and matching_track is not None and len(matching_track.plate_votes) >= self.min_votes):
                    if in_trigger_now and matching_track is not None:
                        block_live = self._gate_block_reason(matching_track, in_trigger_now, frame_h)
                        if block_live is None:
                            unv_ev = self._emit_unverified_if_stuck(
                                frame,
                                vehicle,
                                plate["bbox"],
                                matching_track,
                                frame_ts,
                                plate_overlay_map=plate_overlay_map,
                                plate_obj_id=id(plate),
                                consider_banner=_consider_banner,
                            )
                            if unv_ev is not None:
                                events.append(unv_ev)
                        elif block_live == "stationary":
                            st_ev = self._note_stationary_wait(
                                frame, vehicle, plate["bbox"], matching_track, frame_ts,
                                block_live, in_trigger_now, frame_h,
                                plate_overlay_map=plate_overlay_map,
                                plate_obj_id=id(plate),
                                consider_banner=_consider_banner,
                            )
                            if st_ev is not None:
                                events.append(st_ev)
                    continue

                if matching_track is not None:
                    consensus = self._consensus_for_track(
                        matching_track,
                        allow_char_consensus=in_trigger_now,
                    )
                    if consensus is None:
                        if in_trigger_now:
                            block_live = self._gate_block_reason(matching_track, in_trigger_now, frame_h)
                            if block_live is None:
                                unv_ev = self._emit_unverified_if_stuck(
                                    frame,
                                    vehicle,
                                    plate["bbox"],
                                    matching_track,
                                    frame_ts,
                                    plate_overlay_map=plate_overlay_map,
                                    plate_obj_id=id(plate),
                                    consider_banner=_consider_banner,
                                )
                                if unv_ev is not None:
                                    events.append(unv_ev)
                            elif block_live == "stationary":
                                st_ev = self._note_stationary_wait(
                                    frame, vehicle, plate["bbox"], matching_track, frame_ts,
                                    block_live, in_trigger_now, frame_h,
                                    plate_overlay_map=plate_overlay_map,
                                    plate_obj_id=id(plate),
                                    consider_banner=_consider_banner,
                                )
                                if st_ev is not None:
                                    events.append(st_ev)
                        continue
                    plate_number = consensus["plate_number"]
                    plate_color = consensus["plate_color"]
                    confidence = float(consensus["confidence"])
                    vote_count = int(consensus["votes"])
                    matching_track.pre_read_plate = plate_number
                    matching_track.pre_read_plate_area = max(matching_track.pre_read_plate_area, cur_plate_area)
                    if matching_track.emitted_plate not in (None, "UNVERIFIED"):
                        continue

                in_trigger = (
                    self.zone_config is None
                    or not self.zone_config.enabled
                    or self.zone_config.is_vehicle_in_trigger_zone(vehicle["bbox"], frame_w, frame_h)
                )
                block_reason = self._gate_block_reason(matching_track, in_trigger, frame_h)
                if block_reason is not None:
                    disp_pre = self._format_display_plate(plate_number)
                    stage, lbl, b_prio, b_text = self._format_block_overlay(block_reason, disp_pre)
                    plate_overlay_map[id(plate)] = {"label": lbl, "locked": False, "stage": stage}
                    _consider_banner(b_prio, stage, b_text)
                    stationary_ev = self._note_stationary_wait(
                        frame, vehicle, plate["bbox"], matching_track, frame_ts,
                        block_reason, in_trigger, frame_h,
                        plate_overlay_map=plate_overlay_map,
                        plate_obj_id=id(plate),
                        consider_banner=_consider_banner,
                    )
                    if stationary_ev is not None:
                        events.append(stationary_ev)
                    continue

                if self.is_recently_sent(
                    plate_number,
                    now_ts=frame_ts,
                    track_id=matching_track.track_id if matching_track is not None else None,
                ):
                    continue
                if matching_track is not None:
                    matching_track.emitted_plate = plate_number
                    matching_track.post_emit_last_frame_seq = self._frame_seq
                    matching_track.post_emit_last_area = cur_plate_area
                    matching_track.post_emit_last_sharpness = crop_sharpness
                    disp_lock = self._format_display_plate(plate_number)
                    plate_overlay_map[id(plate)] = {
                        "label": f"{disp_lock} | CHOT BIEN",
                        "locked": True,
                        "stage": "locked",
                    }
                    _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp_lock}")

            events.append(
                self._emit_vehicle_event(
                    frame, vehicle, plate["bbox"], plate_number, plate_color, confidence, vote_count,
                    matching_track, frame_ts=frame_ts,
                )
            )

        # Giữ sống track đã chốt biển & kích hoạt cho xe Pre-Read vào Trigger Zone dù tạm rớt detect biển
        if not is_mock:
            zone_enabled = bool(self.zone_config is not None and self.zone_config.enabled)
            matched_vehicle_bboxes = [m["vehicle"]["bbox"] for m in matches if "vehicle" in m]
            for v in detection.get("vehicles", []):
                already_matched = any(
                    self.tracker.compute_iou(mb, v["bbox"]) >= 0.90
                    for mb in matched_vehicle_bboxes
                )
                if already_matched:
                    continue

                emitted_t = None
                emitted_iou = 0.0
                for t in self.tracker.tracks:
                    if t.time_since_update <= 10 and t.emitted_plate is not None:
                        iou = self.tracker.compute_iou(t.bbox, v["bbox"])
                        if iou >= 0.25 and iou > emitted_iou:
                            emitted_iou = iou
                            emitted_t = t

                if emitted_t is not None:
                    if emitted_t.time_since_update > 0:
                        emitted_t.update(v["bbox"], v["class_name"], float(v["confidence"]))
                    # CHỈ phục vụ vẽ khung overlay live (không đụng plate_crop_path/raw_bbox).
                    plate_bbox = emitted_t.best_plate_bbox or v["bbox"]
                    if emitted_t.emitted_plate == "UNVERIFIED":
                        extra_overlay_plates.append({
                            "bbox": [int(x) for x in plate_bbox],
                            "label": "BIEN MO / CHUA CHUAN | CAN XEM XET",
                            "locked": True,
                            "stage": "warning",
                        })
                        _consider_banner(3, "warning", "CAN XEM XET THU CONG (BIEN MO / KHONG CHUAN)")
                    else:
                        disp = self._format_display_plate(emitted_t.emitted_plate)
                        extra_overlay_plates.append({
                            "bbox": [int(x) for x in plate_bbox],
                            "label": f"{disp} | CHOT BIEN",
                            "locked": True,
                            "stage": "locked",
                        })
                        _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp}")
                    continue

                if not zone_enabled:
                    continue

                in_trigger_v = self.zone_config.is_vehicle_in_trigger_zone(v["bbox"], frame_w, frame_h)
                best_t = None
                best_iou = 0.0
                for t in self.tracker.tracks:
                    if t.time_since_update <= 6 and t.emitted_plate is None:
                        iou = self.tracker.compute_iou(t.bbox, v["bbox"])
                        if iou >= 0.25 and iou > best_iou:
                            best_iou = iou
                            best_t = t

                if best_t is None:
                    continue

                if best_t.time_since_update > 0:
                    best_t.update(v["bbox"], v["class_name"], float(v["confidence"]))
                # Tách bạch tuyệt đối: `plate_bbox` là bbox BIỂN SỐ thật, None nếu track
                # chưa từng detect được biển — KHÔNG gán bbox thân xe vào đây (nguồn gốc
                # sinh file *_UNVERIFIED_crop.jpg giả 744x602 px thân/cửa xe).
                # Overlay live MJPEG vẫn fallback bbox thân xe qua `overlay_plate_bbox`.
                plate_bbox = best_t.best_plate_bbox
                overlay_plate_bbox = plate_bbox if plate_bbox is not None else v["bbox"]
                if in_trigger_v:
                    self._record_trigger_presence(best_t, frame, v, plate_bbox, frame_ts)

                consensus = self._consensus_for_track(
                    best_t,
                    allow_char_consensus=in_trigger_v,
                )
                in_trigger = self.zone_config.is_vehicle_in_trigger_zone(v["bbox"], frame_w, frame_h)
                block_reason = self._gate_block_reason(best_t, in_trigger, frame_h)
                if consensus is None:
                    if in_trigger_v:
                        if block_reason is None:
                            unv_v = self._emit_unverified_if_stuck(
                                frame,
                                v,
                                plate_bbox,
                                best_t,
                                frame_ts,
                                consider_banner=_consider_banner,
                            )
                            if unv_v is not None:
                                events.append(unv_v)
                        elif block_reason == "stationary":
                            st_v = self._note_stationary_wait(
                                frame, v, plate_bbox, best_t, frame_ts,
                                block_reason, in_trigger, frame_h,
                                consider_banner=_consider_banner,
                            )
                            if st_v is not None:
                                events.append(st_v)
                    continue

                plate_number = consensus["plate_number"]
                plate_color = consensus["plate_color"]
                confidence = float(consensus["confidence"])
                vote_count = int(consensus["votes"])
                disp = self._format_display_plate(plate_number)

                if block_reason is not None:
                    stage, lbl, b_prio, b_text = self._format_block_overlay(block_reason, disp)
                    extra_overlay_plates.append({
                        "bbox": [int(x) for x in overlay_plate_bbox],
                        "label": lbl,
                        "locked": False,
                        "stage": stage,
                    })
                    _consider_banner(b_prio, stage, b_text)
                    stationary_ev = self._note_stationary_wait(
                        frame, v, plate_bbox, best_t, frame_ts, block_reason, in_trigger, frame_h,
                    )
                    if stationary_ev is not None:
                        events.append(stationary_ev)
                    continue

                if self.is_recently_sent(plate_number, now_ts=frame_ts, track_id=best_t.track_id):
                    continue
                best_t.emitted_plate = plate_number
                best_t.post_emit_last_frame_seq = self._frame_seq
                best_t.post_emit_last_area = (
                    float(max(0, plate_bbox[2] - plate_bbox[0]) * max(0, plate_bbox[3] - plate_bbox[1]))
                    if plate_bbox is not None
                    else 0.0
                )
                best_t.post_emit_last_sharpness = 0.0
                extra_overlay_plates.append({
                    "bbox": [int(x) for x in overlay_plate_bbox],
                    "label": f"{disp} | MO BARIE (PRE-READ)",
                    "locked": True,
                    "stage": "locked",
                })
                _consider_banner(4, "locked", f"TRIGGERED - MO BARIE: {disp}")
                events.append(
                    self._emit_vehicle_event(
                        frame, v, plate_bbox, plate_number, plate_color, confidence, vote_count,
                        best_t, frame_ts=frame_ts,
                    )
                )

        # Bảo vệ chống bỏ lọt im lặng các track ổn định đã qua trigger_zone nhưng vừa hết hạn max_age
        if not is_mock:
            for exp_t in getattr(self.tracker, "last_expired_tracks", []):
                exp_ev = self._emit_unverified_for_finished_track(exp_t, now_ts=frame_ts)
                if exp_ev is not None:
                    events.append(exp_ev)

        if self.overlay_url and not is_mock:
            banner_text = banner_candidate[2] if banner_candidate else None
            banner_stage = banner_candidate[1] if banner_candidate else "voting"
            self.push_live_overlay(
                frame.shape[:2],
                detection,
                plate_overlay_map,
                extra_plates=extra_overlay_plates,
                status_banner=banner_text,
                status_stage=banner_stage,
            )

        return events

    def _connect_offline_db(self) -> sqlite3.Connection:
        """Mở kết nối SQLite bền vững: WAL (đọc/ghi song song) + busy_timeout 5s."""
        conn = sqlite3.connect(self.offline_queue_db, timeout=5.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_offline_queue(self):
        """Khởi tạo SQLite queue + dead-letter. FAIL-FAST: không nuốt lỗi tạo DB."""
        try:
            with closing(self._connect_offline_db()) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS offline_camera_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        payload_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS offline_camera_events_dead_letter (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        payload_json TEXT NOT NULL,
                        created_at TEXT,
                        http_status INTEGER,
                        error_preview TEXT,
                        reason TEXT NOT NULL,
                        failed_at TEXT NOT NULL,
                        event_id TEXT
                    )
                    """
                )
                dead_letter_cols = {
                    row[1] for row in conn.execute("PRAGMA table_info(offline_camera_events_dead_letter)")
                }
                if "event_id" not in dead_letter_cols:
                    # DB cũ (trước P2-F): bổ sung cột event_id để đối soát dead-letter 4xx.
                    conn.execute("ALTER TABLE offline_camera_events_dead_letter ADD COLUMN event_id TEXT")
                conn.commit()
        except Exception as exc:
            logger.error(
                "[ALPR] KHÔNG khởi tạo được SQLite offline queue tại %s [camera=%s]: %s",
                self.offline_queue_db, self.camera_code, exc,
            )
            raise

    def _resolve_hmac_key(self) -> str:
        """Key ký HMAC: GATE_DEVICE_KEYS_JSON[camera_code] nếu có, ngược lại shared key."""
        raw_map = read_config_value("GATE_DEVICE_KEYS_JSON")
        if raw_map:
            try:
                device_keys = json.loads(raw_map)
            except (TypeError, ValueError):
                logger.warning("[ALPR] GATE_DEVICE_KEYS_JSON không phải JSON hợp lệ — bỏ qua, dùng shared key.")
                device_keys = None
            if isinstance(device_keys, dict):
                device_key = device_keys.get(self.camera_code)
                if isinstance(device_key, str) and device_key.strip():
                    return device_key.strip()
        shared = (getattr(self, "api_key", "") or "").strip()
        if shared:
            return shared
        return read_config_value("GATE_DEVICE_API_KEY").strip()

    def _build_auth_headers(self, raw_body: str = "") -> Dict[str, str]:
        """Header HMAC (FR-P2-08.1/.4): sig = sha256=HMAC(key, "{ts}.{nonce}.{raw_body}").

        KHÔNG gửi X-Gate-Api-Key khi đã ký HMAC (tránh fallback static làm vô hiệu HMAC).
        Nonce sinh mới mỗi request để backend chống replay bằng Cache::add.
        """
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Gate-Device-Code": self.camera_code,
        }
        signing_key = self._resolve_hmac_key()
        if signing_key:
            ts = str(int(time.time()))
            nonce = secrets.token_hex(16)
            sig = hmac.new(
                signing_key.encode("utf-8"),
                f"{ts}.{nonce}.{raw_body}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            headers["X-Gate-Timestamp"] = ts
            headers["X-Gate-Nonce"] = nonce
            headers["X-Gate-Signature"] = f"sha256={sig}"
        return headers

    def _enqueue_offline_event(self, payload: Dict):
        if self._is_mock_mode():
            logger.warning(
                "[ALPR] Bỏ qua INSERT SQLite offline [camera=%s]: pipeline đang MOCK.",
                self.camera_code,
            )
            return
        try:
            with self._offline_lock:
                with closing(self._connect_offline_db()) as conn:
                    conn.execute(
                        "INSERT INTO offline_camera_events (payload_json, created_at) VALUES (?, ?)",
                        (json.dumps(payload), datetime.now().isoformat()),
                    )
                    conn.commit()
        except Exception as exc:
            logger.error(
                "[ALPR] KHÔNG ghi được sự kiện vào SQLite offline [camera=%s]: %s",
                self.camera_code, exc,
            )

    @staticmethod
    def _event_age_seconds(raw_json: str, created_at: Optional[str]) -> Optional[float]:
        """Tính tuổi sự kiện theo event_time (fallback created_at). None = không xác định được."""
        payload: Dict = {}
        try:
            loaded = json.loads(raw_json)
            payload = loaded if isinstance(loaded, dict) else {}
        except (TypeError, ValueError):
            payload = {}

        for candidate in (payload.get("event_time"), created_at):
            if not candidate:
                continue
            try:
                event_dt = datetime.fromisoformat(str(candidate))
            except (TypeError, ValueError):
                continue
            return max(0.0, (datetime.now() - event_dt).total_seconds())
        return None

    @staticmethod
    def _dead_letter_preview(raw_json: str, limit: int = 300) -> str:
        return str(raw_json or "")[:limit]

    def _move_to_dead_letter(
        self,
        row_id: int,
        raw_json: str,
        created_at: Optional[str],
        http_status: Optional[int],
        reason: str,
        error_preview: str = "",
    ) -> None:
        """Chuyển 1 row sang dead-letter + xóa khỏi queue chính trong CÙNG transaction."""
        event_id = None
        try:
            parsed_payload = json.loads(raw_json)
            if isinstance(parsed_payload, dict):
                event_id = parsed_payload.get("event_id") or parsed_payload.get("event_uuid")
        except (TypeError, ValueError):
            pass
        try:
            with self._offline_lock:
                with closing(self._connect_offline_db()) as conn:
                    conn.execute(
                        """
                        INSERT INTO offline_camera_events_dead_letter
                            (payload_json, created_at, http_status, error_preview, reason, failed_at, event_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            raw_json,
                            created_at,
                            int(http_status) if http_status is not None else None,
                            (error_preview or "")[:300],
                            reason,
                            datetime.now().isoformat(),
                            str(event_id) if event_id else None,
                        ),
                    )
                    conn.execute("DELETE FROM offline_camera_events WHERE id = ?", (row_id,))
                    conn.commit()
        except Exception as exc:
            logger.error(
                "[ALPR OFFLINE DEAD-LETTER] Không chuyển được row id=%s [camera=%s] lý do=%s: %s",
                row_id, self.camera_code, reason, exc,
            )

    def _record_direct_dead_letter(self, payload: Dict, http_status: int, error_preview: str = "") -> None:
        """Ghi dead-letter cho event gửi trực tiếp bị 4xx (FR-P2-10.4) — KHÔNG đưa lại queue retry."""
        raw_json = json.dumps(payload)
        event_id = payload.get("event_id")
        try:
            failed_at = datetime.now().isoformat()
            with self._offline_lock:
                with closing(self._connect_offline_db()) as conn:
                    conn.execute(
                        """
                        INSERT INTO offline_camera_events_dead_letter
                            (payload_json, created_at, http_status, error_preview, reason, failed_at, event_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            raw_json,
                            failed_at,
                            int(http_status),
                            (error_preview or "")[:300],
                            "http_4xx",
                            failed_at,
                            str(event_id) if event_id else None,
                        ),
                    )
                    conn.commit()
        except Exception as exc:
            logger.error(
                "[ALPR DEAD-LETTER] Không ghi được dead-letter 4xx event_id=%s [camera=%s] HTTP %s: %s",
                event_id, self.camera_code, http_status, exc,
            )

    def flush_offline_queue(self, limit: int = 10) -> int:
        """Đồng bộ hàng đợi offline theo chính sách an toàn dữ liệu.

        - 2xx: xóa row (đã gửi thành công).
        - 408/429/5xx/RequestException: DỪNG batch, giữ nguyên row để thử lại sau.
        - 4xx khác: chuyển dead-letter (không xóa mất, không chặn row hợp lệ phía sau).
        - Quá TTL: chuyển dead-letter reason="expired_ttl", KHÔNG POST để tránh mở barie muộn.
        - Không giữ self._offline_lock trong lúc gọi HTTP.
        """
        if self._is_mock_mode():
            logger.warning(
                "[ALPR] Bỏ qua flush SQLite offline [camera=%s]: pipeline đang MOCK, không gửi HTTP.",
                self.camera_code,
            )
            return 0

        try:
            with self._offline_lock:
                with closing(self._connect_offline_db()) as conn:
                    rows = conn.execute(
                        "SELECT id, payload_json, created_at FROM offline_camera_events ORDER BY id ASC LIMIT ?",
                        (limit,),
                    ).fetchall()
        except Exception as exc:
            logger.error("[ALPR OFFLINE] Không đọc được hàng đợi offline [camera=%s]: %s", self.camera_code, exc)
            return 0

        flushed = 0
        for row_id, raw_json, created_at in rows:
            age = self._event_age_seconds(raw_json, created_at)
            if age is None or age > self.offline_max_event_age_sec:
                self._move_to_dead_letter(
                    row_id,
                    raw_json,
                    created_at,
                    None,
                    "expired_ttl",
                    f"age={age if age is not None else 'unknown'}s ttl={self.offline_max_event_age_sec:.0f}s",
                )
                logger.warning(
                    "[ALPR OFFLINE TTL] Event id=%s [camera=%s] tuổi=%s > %.0fs — KHÔNG gửi, đã chuyển dead-letter.",
                    row_id, self.camera_code, f"{age:.1f}s" if age is not None else "không xác định",
                    self.offline_max_event_age_sec,
                )
                continue

            headers = self._build_auth_headers(raw_json)
            try:
                resp = self._http.post(
                    self.api_url,
                    data=raw_json,
                    headers=headers,
                    timeout=LARAVEL_API_TIMEOUT_SEC,
                    proxies=self._request_proxies(self.api_url),
                )
            except requests.exceptions.RequestException as exc:
                logger.warning(
                    "[ALPR OFFLINE] Mất kết nối API [camera=%s] — giữ nguyên hàng đợi, thử lại sau: %s",
                    self.camera_code, exc,
                )
                break

            status = int(getattr(resp, "status_code", 0) or 0)
            if 200 <= status < 300:
                try:
                    with self._offline_lock:
                        with closing(self._connect_offline_db()) as conn:
                            conn.execute("DELETE FROM offline_camera_events WHERE id = ?", (row_id,))
                            conn.commit()
                    flushed += 1
                except Exception as exc:
                    logger.error(
                        "[ALPR OFFLINE] Gửi thành công nhưng không xóa được row id=%s [camera=%s]: %s",
                        row_id, self.camera_code, exc,
                    )
                    break
            elif status in (408, 429) or status >= 500:
                logger.warning(
                    "[ALPR OFFLINE] API trả HTTP %s [camera=%s] — dừng batch, giữ nguyên row id=%s để thử lại.",
                    status, self.camera_code, row_id,
                )
                break
            elif 400 <= status < 500:
                err_preview = (getattr(resp, "text", "") or "")[:300]
                self._move_to_dead_letter(
                    row_id, raw_json, created_at, status, "http_4xx", err_preview,
                )
                logger.error(
                    "[ALPR OFFLINE DEAD-LETTER] [camera=%s] HTTP %s row id=%s — chuyển dead-letter, bỏ qua để không chặn row sau. preview=%s",
                    self.camera_code, status, row_id, err_preview,
                )
            else:
                logger.warning(
                    "[ALPR OFFLINE] HTTP %s không xác định [camera=%s] — dừng batch, giữ nguyên row id=%s.",
                    status, self.camera_code, row_id,
                )
                break
        return flushed

    def start_offline_flush_worker(self, interval: float = 15.0, batch_limit: int = 10):
        """Worker nền flush hàng đợi: đánh thức ngay khi API 2xx, ngoài ra chạy theo chu kỳ."""
        if self._is_mock_mode():
            logger.warning("[ALPR] Không chạy offline flush worker [camera=%s]: pipeline đang MOCK.", self.camera_code)
            return None
        if self._flush_thread and self._flush_thread.is_alive():
            return self._flush_thread

        stop_event = threading.Event()
        self._flush_stop_event = stop_event
        wake_event = self._flush_wake_event

        def _worker():
            while not stop_event.is_set():
                wake_event.wait(timeout=interval)
                wake_event.clear()
                if stop_event.is_set():
                    break
                if not self.send_api:
                    continue
                flushed = self.flush_offline_queue(limit=batch_limit)
                if flushed > 0:
                    print(f"[ALPR OFFLINE FLUSH] Da dong bo {flushed} su kien tu hang doi SQLite.", flush=True)

        self._flush_thread = threading.Thread(
            target=_worker,
            name=f"alpr-offline-flush-{self.camera_code}",
            daemon=True,
        )
        self._flush_thread.start()
        return self._flush_thread

    def stop_offline_flush_worker(self):
        if self._flush_stop_event:
            self._flush_stop_event.set()
        if self._flush_thread and self._flush_thread.is_alive():
            self._flush_thread.join(timeout=2.0)

    def trigger_relay_direct(self, payload: Dict) -> bool:
        """Kích relay NGAY khi nhận diện được biển số — không tra CSDL, không chờ Laravel.

        Chế độ kiểm thử phần cứng (`--relay-direct`): mỗi sự kiện biển số hợp lệ phát đúng
        1 xung tới HTTP Relay Bridge (`scripts/http_relay_server.py`). Không ghi
        `vehicle_events`, không tạo phiên, không tính cước — chỉ để xác minh phần cứng
        có bắt được sự kiện nhận diện hay không.
        """
        if self._is_mock_mode():
            logger.warning(
                "[RELAY-DIRECT] Bỏ qua [camera=%s]: pipeline đang MOCK, không kích relay.",
                self.camera_code,
            )
            return False

        if not self.relay_direct:
            return False

        plate = str(payload.get("detected_plate") or "").strip().upper()
        if plate in ("", "UNKNOWN", "UNVERIFIED"):
            print("[RELAY-DIRECT] Bo qua: chua doc duoc bien so hop chuan")
            return False

        try:
            confidence = float(payload.get("confidence") or 0.0)
        except (TypeError, ValueError):
            confidence = 0.0
        if confidence < self.relay_min_conf:
            print(f"[RELAY-DIRECT] Bo qua [{plate}]: conf={confidence:.3f} < {self.relay_min_conf:.2f}")
            return False

        now = time.monotonic()
        waited = now - self._relay_last_pulse_at
        if self.relay_cooldown > 0 and waited < self.relay_cooldown:
            print(f"[RELAY-DIRECT] Bo qua [{plate}]: cooldown {waited:.2f}s < {self.relay_cooldown:.2f}s")
            return False

        body = {
            "gate_type": self.gate_type,
            "action": "open",
            "reason": f"ALPR direct test [{self.camera_code}] {plate} conf={confidence:.3f}",
            "plate_number": plate,
            "camera_code": self.camera_code,
            "confidence": round(confidence, 3),
        }
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.relay_token:
            headers["Authorization"] = f"Bearer {self.relay_token}"

        self._relay_last_pulse_at = now
        try:
            resp = self._http.post(
                self.relay_url,
                json=body,
                headers=headers,
                timeout=3.0,
                proxies=self._request_proxies(self.relay_url),
            )
            try:
                resp_payload = resp.json() if resp.content else {}
            except ValueError:
                resp_payload = {}
            ack = bool(resp_payload.get("ack")) if isinstance(resp_payload, dict) else False
            if resp.status_code == 200 and ack:
                self.relay_pulse_count += 1
                port = resp_payload.get("port") if isinstance(resp_payload, dict) else None
                print(
                    f"[RELAY-DIRECT] OK #{self.relay_pulse_count} [{plate}] conf={confidence:.3f} "
                    f"-> {self.gate_type.upper()}@{port or self.relay_url} (da phat xung relay)"
                )
                return True
            print(f"[RELAY-DIRECT] THAT BAI [{plate}] HTTP {resp.status_code}: {str(resp_payload)[:200]}")
        except requests.exceptions.RequestException as exc:
            print(f"[RELAY-DIRECT] LOI KET NOI {self.relay_url}: {exc}")

        # Thất bại thì mở khóa ngay để lần nhận diện kế tiếp được thử lại
        self._relay_last_pulse_at = 0.0
        return False

    def send_to_laravel(self, payload: Dict):
        """Gửi dữ liệu nhận diện sang API Laravel (tự động buffer SQLite nếu rớt mạng)."""
        if self._is_mock_mode():
            logger.warning(
                "[ALPR -> API] Bỏ qua HTTP POST [camera=%s]: pipeline đang MOCK, không gửi sự kiện.",
                self.camera_code,
            )
            return
        if not payload.get("event_id"):
            # event_id uuid4: backend dùng làm event_uuid để dedupe khi retry/timeout.
            payload["event_id"] = str(uuid.uuid4())
        raw_body = json.dumps(payload)
        headers = self._build_auth_headers(raw_body)

        try:
            resp = self._http.post(
                self.api_url,
                data=raw_body,
                headers=headers,
                timeout=LARAVEL_API_TIMEOUT_SEC,
                proxies=self._request_proxies(self.api_url),
            )
            status_code = int(getattr(resp, "status_code", 0) or 0)
            print(f"[ALPR -> API] Plate: {payload['detected_plate']} | Code: {status_code} | Gate: {payload['gate_type']}")
            if 200 <= status_code < 300:
                # KHÔNG flush đồng bộ trong luồng frame: chỉ đánh thức worker nền.
                self._flush_wake_event.set()
            elif status_code in (408, 429) or status_code >= 500:
                self._enqueue_offline_event(payload)
                logger.warning(
                    "[ALPR -> API] HTTP %s [camera=%s] — đã buffer SQLite offline để thử lại sau.",
                    status_code, self.camera_code,
                )
            elif 400 <= status_code < 500:
                err_preview = (getattr(resp, "text", "") or "")[:200]
                self._record_direct_dead_letter(payload, status_code, err_preview)
                logger.error(
                    "[ALPR -> API DEAD-LETTER HTTP %s] [camera=%s] event_id=%s: %s",
                    status_code, self.camera_code, payload.get("event_id"), err_preview,
                )
            else:
                logger.warning(
                    "[ALPR -> API] HTTP %s không xác định [camera=%s] — bỏ qua event.",
                    status_code, self.camera_code,
                )
        except requests.exceptions.RequestException as e:
            self._enqueue_offline_event(payload)
            logger.warning(
                "[ALPR -> API] Mất kết nối API (%s) [camera=%s] — đã lưu đệm SQLite offline: %s",
                self.api_url, self.camera_code, e,
            )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chay ALPR Pipeline nhan dien xe tai cong Ben xe Hue")
    parser.add_argument("--camera", default="CAM_IN_01", help="Ma camera (CAM_IN_01 / CAM_OUT_01)")
    parser.add_argument("--gate", default="in", choices=["in", "out"], help="Loai cong (in / out)")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/camera/event", help="URL API Laravel")
    parser.add_argument(
        "--lane-state-url",
        default=None,
        help="URL API Laravel cho tín hiệu làn trống (mặc định suy ra từ --url: /camera/lane-state)",
    )
    parser.add_argument("--snapshots-dir", default=default_snapshots_dir(), help="Thu muc luu anh chup su kien (mac dinh kiosk_rental/public/snapshots)")
    parser.add_argument("--mock", action="store_true", help="Chay thu nghiem 1 frame gia lap")
    parser.add_argument("--video", default=None, help="Duong dan file video .mp4 de chay thu nghiem offline")
    parser.add_argument("--stream-url", default=None, help="URL snapshot HTTP (VD http://127.0.0.1:8554/snapshot/CAM_IN_01) hoac RTSP")
    parser.add_argument("--overlay-url", default=None, help="URL POST JSON overlay ve Stream Server")
    parser.add_argument("--no-overlay", action="store_true", help="Tat gui khung AI overlay ve Stream Server")
    parser.add_argument("--interval", type=float, default=0.10, help="Chu ky doc frame (giay) cho --stream-url")
    parser.add_argument("--stride", type=int, default=4, help="Doc moi N frame khi xu ly --video")
    parser.add_argument("--no-api", action="store_true", help="Khong gui HTTP request ve Laravel API")
    parser.add_argument("--roi-config", default=None, help="Duong dan file roi_config.json tuy chinh")
    parser.add_argument("--no-roi", action="store_true", help="Tat loc Polygon ROI & Trigger Zone")
    parser.add_argument("--api-key", default=None, help="API Key xac thuc thiet bi cong (mac dinh doc tu GATE_DEVICE_API_KEY)")
    parser.add_argument("--device", default="auto", choices=["auto", "gpu", "cpu"], help="Chon thiet bi suy luan (mac dinh: auto - uu tien GPU)")
    parser.add_argument("--relay-direct", action="store_true", help="Kich relay NGAY khi nhan dien duoc bien so (khong tra CSDL, khong qua Laravel)")
    parser.add_argument("--relay-url", default=None, help="URL HTTP Relay Bridge (mac dinh doc GATE_BARRIER_IN_URL / GATE_BARRIER_OUT_URL)")
    parser.add_argument("--relay-min-conf", type=float, default=0.0, help="Nguong confidence toi thieu de kich relay (mac dinh 0.0 = moi lan nhan dien)")
    parser.add_argument("--relay-cooldown", type=float, default=1.5, help="Khoang cach toi thieu giua 2 xung relay (giay)")
    parser.add_argument(
        "--stationary-fallback-hits", type=int, default=None,
        help="So lan xe dung cho trong trigger_zone truoc khi phat UNVERIFIED (mac dinh 6 / ALPR_STATIONARY_FALLBACK_HITS)",
    )
    parser.add_argument(
        "--offline-max-event-age-sec", type=float, default=None,
        help="TTL toi da (giay) cua event trong hang doi offline truoc khi vao dead-letter (mac dinh 300)",
    )
    parser.add_argument(
        "--benchmark-json", default=None,
        help="Ghi so lieu do that (FPS, so event, bien so, SHA-256 weights) khi chay --video ra file JSON",
    )
    parser.add_argument(
        "--plate-model", default=None,
        help="Duong dan weights phat hien bien so tuy chon (.onnx/.pt) phuc vu A/B test",
    )
    parser.add_argument(
        "--sharp-filter", action="store_true", default=False,
        help="Bat loc adaptive frame nhoe theo Laplacian variance truoc khi bo phieu (mac dinh TAT)",
    )
    parser.add_argument(
        "--sharp-filter-ratio", type=float, default=0.55,
        help="Ty le Laplacian toi thieu so voi frame net nhat trong track khi bat --sharp-filter (mac dinh 0.55)",
    )
    parser.add_argument(
        "--sharp-filter-min-frames", type=int, default=3,
        help="So frame net toi thieu de kich hoat loai frame nhoe (mac dinh 3)",
    )
    parser.add_argument(
        "--no-verify-weights", action="store_true", default=False,
        help="Bo qua xac minh SHA-256 weights theo MANIFEST.json khi khoi dong (CHI dung dev)",
    )
    parser.add_argument(
        "--allow-weights-mismatch", action="store_true", default=False,
        help="Chi canh bao khi weights lech/khong khop manifest thay vi dung service (CHI dung dev)",
    )
    return parser


def main():
    args = build_arg_parser().parse_args()

    # FAIL-FAST: xác minh SHA-256 weights trước khi nạp model (bỏ qua được khi dev).
    if not args.no_verify_weights and not skip_verification_requested():
        try:
            verify_weights(allow_mismatch=bool(args.allow_weights_mismatch))
            logger.info("[ALPR] Weights SHA-256 khớp MANIFEST.json (production v3 seed_42).")
        except WeightVerificationError as exc:
            logger.critical(
                "[ALPR] Xác minh weights THẤT BẠI — dừng khởi động để tránh chạy sai model: %s",
                exc,
            )
            sys.exit(3)

    resolved_overlay_url = None
    if not args.no_overlay:
        if args.overlay_url:
            resolved_overlay_url = args.overlay_url
        elif args.stream_url and "/snapshot/" in args.stream_url:
            resolved_overlay_url = args.stream_url.replace("/snapshot/", "/overlay/")

    pipeline = AlprPipeline(
        camera_code=args.camera,
        gate_type=args.gate,
        api_url=args.url,
        snapshots_dir=args.snapshots_dir,
        send_api=not args.no_api,
        overlay_url=resolved_overlay_url,
        roi_config_path=args.roi_config,
        enable_roi=not args.no_roi,
        api_key=args.api_key,
        device=args.device,
        relay_direct=args.relay_direct,
        relay_url=args.relay_url,
        relay_min_conf=args.relay_min_conf,
        relay_cooldown=args.relay_cooldown,
        stationary_fallback_hits=args.stationary_fallback_hits,
        offline_max_event_age_sec=args.offline_max_event_age_sec,
        plate_model_path=args.plate_model,
        enable_sharp_filter=args.sharp_filter,
        sharp_filter_ratio=args.sharp_filter_ratio,
        sharp_filter_min_frames=args.sharp_filter_min_frames,
        lane_state_url=args.lane_state_url,
    )

    if args.mock:
        # Kích hoạt mock TƯỜNG MINH: không nạp/chạy model thật trên ảnh giả, 0 event giả.
        pipeline.enable_mock_mode("CLI --mock")
        print("[ALPR] Bat dau chay thu nghiem khung hinh mo phong...")
        dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        # Giả lập màu xe khách đỏ
        dummy_frame[144:648, 192:1088] = (0, 0, 220)
        events = pipeline.process_frame(dummy_frame)
        print(f"[ALPR] Hoan thanh thu nghiem. So su kien sinh ra: {len(events)}")
        if events:
            print(json.dumps(events[0], indent=2))
    elif args.stream_url:
        import cv2
        interval = max(0.05, float(args.interval))
        print(f"[ALPR] Bat dau doc luong live ({args.camera}/{args.gate}): {args.stream_url} (interval={interval}s, send_api={pipeline.send_api})", flush=True)
        if pipeline.send_api:
            pipeline.start_offline_flush_worker(interval=15.0)
        if args.stream_url.startswith(("http://", "https://")):
            try:
                last_snapshot_etag = None
                last_snapshot_state = None
                while True:
                    t0 = time.perf_counter()
                    try:
                        resp = pipeline._http.get(
                            args.stream_url,
                            timeout=2.0,
                            proxies=pipeline._request_proxies(args.stream_url),
                        )
                        frame, frame_ts, last_snapshot_etag, snapshot_state = _consume_http_snapshot_response(
                            resp,
                            last_snapshot_etag,
                            max_age_sec=getattr(pipeline, "frame_max_age_sec", None),
                        )
                        if frame is not None:
                            evs = pipeline.process_frame(frame, frame_ts=frame_ts)
                            for ev in evs:
                                print(
                                    f"[ALPR LIVE] {args.camera} | {ev['detected_plate']} ({ev['plate_color']}, {ev['vehicle_type']}) "
                                    f"conf={ev['confidence']} votes={ev['votes']}",
                                    flush=True,
                                )
                        elif snapshot_state in ("duplicate_etag", "stale_frame", "missing_timestamp"):
                            if snapshot_state != last_snapshot_state:
                                print(
                                    f"[ALPR LIVE] Bo qua snapshot ({snapshot_state}) — giu nguyen trang thai lan.",
                                    flush=True,
                                )
                        else:
                            # 503 / snapshot lỗi / body hỏng: KHÔNG xử lý frame, KHÔNG cộng vote,
                            # KHÔNG coi làn trống (reset lane-state continuity).
                            pipeline._note_camera_unavailable()
                            if snapshot_state != last_snapshot_state:
                                print(
                                    f"[ALPR LIVE] Snapshot khong san sang ({snapshot_state}) — bo qua frame, KHONG coi la lan trong.",
                                    flush=True,
                                )
                        last_snapshot_state = None if frame is not None else snapshot_state
                    except requests.exceptions.RequestException as e:
                        pipeline._note_camera_unavailable()
                        print(f"[ALPR LIVE] Tam gian doan ket noi stream ({args.stream_url}): {e}", flush=True)
                    sleep_time = max(0.02, interval - (time.perf_counter() - t0))
                    time.sleep(sleep_time)
            except KeyboardInterrupt:
                print("\n[ALPR] Dung theo yeu cau nguoi dung.")
            finally:
                pipeline.stop_offline_flush_worker()
        else:
            from stream_reader import RTSPStreamReader
            reader = RTSPStreamReader(rtsp_url=args.stream_url, camera_name=args.camera)
            reader.start(async_connect=True)
            last_ts = 0.0
            try:
                while True:
                    t0 = time.perf_counter()
                    ret, frame, f_ts = reader.read()
                    if ret and frame is not None and f_ts != last_ts:
                        last_ts = f_ts
                        evs = pipeline.process_frame(frame)
                        for ev in evs:
                            print(
                                f"[ALPR LIVE] {args.camera} | {ev['detected_plate']} ({ev['plate_color']}, {ev['vehicle_type']}) "
                                f"conf={ev['confidence']} votes={ev['votes']}",
                                flush=True,
                            )
                    sleep_time = max(0.02, interval - (time.perf_counter() - t0))
                    time.sleep(sleep_time)
            except KeyboardInterrupt:
                print("\n[ALPR] Dung theo yeu cau nguoi dung.")
            finally:
                pipeline.stop_offline_flush_worker()
                reader.stop()
    elif args.video:
        import cv2
        cap = cv2.VideoCapture(args.video)
        if not cap.isOpened():
            print(f"[ALPR] Khong the mo video: {args.video}")
            sys.exit(1)

        fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
        frame_idx = 0
        processed_frames = 0
        all_events = []
        stride = max(1, args.stride)
        started_at = time.perf_counter()
        print(f"[ALPR] Bat dau xu ly video: {args.video} (stride={stride}, send_api={pipeline.send_api})")
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            if frame_idx % stride != 0:
                continue
            processed_frames += 1
            evs = pipeline.process_frame(frame, frame_ts=frame_idx / fps)
            for ev in evs:
                ev["video_ts_sec"] = round(frame_idx / fps, 1)
                all_events.append(ev)
        cap.release()
        for ev in pipeline.finalize_pending_tracks(now_ts=frame_idx / fps if fps > 0 else None):
            ev["video_ts_sec"] = round(frame_idx / fps, 1) if fps > 0 else 0.0
            all_events.append(ev)
        elapsed_sec = max(0.0, time.perf_counter() - started_at)
        print(f"\n[ALPR] Hoan thanh video. Tong so su kien dong thuan: {len(all_events)}")

        if args.benchmark_json:
            active_plate = os.path.abspath(str(pipeline.detector.plate_model_path or ""))
            weights_info = {}
            if active_plate:
                weights_info[os.path.basename(active_plate)] = {
                    "path": active_plate,
                    "sha256": sha256_file(active_plate),
                }
            named_plates = [
                ev.get("detected_plate", "")
                for ev in all_events
                if ev.get("detected_plate") not in (None, "UNKNOWN", "UNVERIFIED")
            ]
            benchmark = {
                "clip": os.path.abspath(args.video),
                "camera_code": args.camera,
                "gate_type": args.gate,
                "mock_mode": pipeline._is_mock_mode(),
                "send_api": bool(pipeline.send_api),
                "sharp_filter": bool(pipeline.enable_sharp_filter),
                "weights": weights_info,
                "detector": {
                    "backend": pipeline.detector.backend,
                    "device": pipeline.detector.device_label,
                    "execution_provider": pipeline.detector.execution_provider,
                    "mock": bool(pipeline.detector.is_mock),
                },
                "ocr": {
                    "backend": pipeline.ocr_engine.backend_name,
                    "device": pipeline.ocr_engine.device_label,
                },
                "video_fps": round(float(fps), 3),
                "stride": stride,
                "frames_read": frame_idx,
                "frames_processed": processed_frames,
                "elapsed_sec": round(elapsed_sec, 3),
                "processing_fps": round(processed_frames / elapsed_sec, 3) if elapsed_sec > 0 else 0.0,
                "events": len(all_events),
                "unique_plates": sorted(set(named_plates)),
                "unverified_events": sum(1 for ev in all_events if ev.get("detected_plate") == "UNVERIFIED"),
                "events_detail": all_events,
                "timestamp": datetime.now().isoformat(),
            }
            out_path = os.path.abspath(args.benchmark_json)
            out_dir = os.path.dirname(out_path)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as fh:
                json.dump(benchmark, fh, ensure_ascii=False, indent=2)
            print(f"[ALPR] Da ghi benchmark JSON: {out_path}")
        for ev in all_events:
            print(
                f"  - [{ev['video_ts_sec']:6.1f}s] Track #{ev['track_id']} | "
                f"{ev['detected_plate']} ({ev['plate_color']}, {ev['vehicle_type']}) | "
                f"conf={ev['confidence']} | votes={ev['votes']}"
            )


if __name__ == "__main__":
    main()
