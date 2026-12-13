#!/usr/bin/env python3
"""
High-Performance Threaded RTSP Stream Reader
============================================
Đọc luồng RTSP từ Camera Imou Bullet 2E thời gian thực với cơ chế:
- Chạy đa luồng (Threaded Frame Grabber) loại bỏ hoàn toàn hiện tượng trễ đệm hình (0-latency).
- Tự động kết nối lại khi mất mạng (Auto-reconnection with backoff).
- Hỗ trợ trích xuất ảnh snapshot và kiểm tra sức khỏe thiết bị.
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import logging
import os
import sys
import threading
import time
from typing import Optional, Tuple

try:
    import cv2
    import numpy as np
except ImportError:
    print("[WARNING] Thư viện opencv-python chưa được cài đặt. Chạy: pip install opencv-python")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("RTSPStreamReader")


class RTSPStreamReader:
    """
    Trình đọc luồng video RTSP đa luồng tốc độ cao, ngăn chặn tràn buffer
    và đảm bảo khung hình lấy ra luôn là thời điểm thực tế mới nhất (Real-time).
    """

    def __init__(
        self,
        rtsp_url: str,
        camera_name: str = "CAM_GATE",
        reconnect_delay: float = 3.0,
        max_reconnect_attempts: int = 10,
        buffer_size: int = 1,
        connect_timeout_sec: float = 5.0,
        loop_file: bool = True,
        max_consecutive_drops: int = 5,
    ):
        self.rtsp_url = rtsp_url
        self.camera_name = camera_name
        self.reconnect_delay = reconnect_delay
        self.max_reconnect_attempts = max_reconnect_attempts
        self.buffer_size = buffer_size
        self.connect_timeout_sec = connect_timeout_sec
        self.loop_file = loop_file
        self.max_consecutive_drops = max(1, int(max_consecutive_drops))
        self.is_file_source = ("://" not in str(rtsp_url)) and os.path.isfile(str(rtsp_url))
        self.source_fps: float = 0.0

        self.cap: Optional[cv2.VideoCapture] = None
        self.grabbed: bool = False
        self.frame: Optional[np.ndarray] = None
        self.last_frame_time: float = 0.0

        self._running: bool = False
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._reconnect_count: int = 0
        self._consecutive_drops: int = 0
        self._reconnect_limit_reached: bool = False

    def start(self, async_connect: bool = False) -> "RTSPStreamReader":
        """Khởi động luồng đọc nền"""
        if self._running:
            logger.warning(f"[{self.camera_name}] Luồng đọc đã đang chạy.")
            return self

        logger.info(f"[{self.camera_name}] Đang khởi tạo kết nối RTSP: {self._sanitize_url(self.rtsp_url)}")
        self._stop_event.clear()
        self._running = True

        if not async_connect and not self._connect():
            logger.warning(f"[{self.camera_name}] Kết nối ban đầu thất bại. Sẽ tự động kết nối lại trong nền.")

        self._thread = threading.Thread(target=self._capture_loop, name=f"RTSP-{self.camera_name}", daemon=True)
        self._thread.start()
        return self

    def _sanitize_url(self, url: str) -> str:
        """Ẩn mật khẩu trong URL khi ghi log (an toàn cả khi mật khẩu chứa '@')"""
        if "@" in url and "://" in url:
            prefix, rest = url.split("://", 1)
            auth, host = rest.rsplit("@", 1)
            user = auth.split(":", 1)[0]
            return f"{prefix}://{user}:***@{host}"
        return url

    @staticmethod
    def normalize_rtsp_url(url: str) -> str:
        """Chuẩn hóa URL RTSP, tự động encode ký tự '@' trong mật khẩu thành '%40'."""
        if not url or "://" not in url or "@" not in url:
            return url
        prefix, rest = url.split("://", 1)
        if rest.count("@") <= 1:
            return url
        auth, host = rest.rsplit("@", 1)
        if ":" in auth:
            user, password = auth.split(":", 1)
            password = password.replace("@", "%40")
            return f"{prefix}://{user}:{password}@{host}"
        return url

    def _connect(self) -> bool:
        """Thực hiện kết nối tới luồng RTSP với các cấu hình tối ưu độ trễ"""
        if not self._running:
            return False

        try:
            if self.cap is not None:
                self.cap.release()
                self.cap = None

            # Ép FFmpeg dùng RTSP qua TCP (tránh vỡ hình Imou) và timeout 5s không treo thread
            timeout_us = int(max(1.0, self.connect_timeout_sec) * 1_000_000)
            timeout_ms = int(max(1.0, self.connect_timeout_sec) * 1000)
            os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", f"rtsp_transport;tcp|timeout;{timeout_us}")
            normalized_url = self.normalize_rtsp_url(self.rtsp_url)

            cap_params = []
            if hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC") and hasattr(cv2, "CAP_PROP_READ_TIMEOUT_MSEC"):
                cap_params = [
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout_ms,
                    cv2.CAP_PROP_READ_TIMEOUT_MSEC, timeout_ms,
                ]

            if self.is_file_source:
                self.cap = cv2.VideoCapture(normalized_url)
            elif cap_params:
                self.cap = cv2.VideoCapture(normalized_url, cv2.CAP_FFMPEG, cap_params)
            else:
                self.cap = cv2.VideoCapture(normalized_url, cv2.CAP_FFMPEG)

            if not self._running or self._stop_event.is_set():
                if self.cap is not None:
                    self.cap.release()
                    self.cap = None
                return False

            # Ép kích thước buffer = 1 để loại bỏ đệm cũ
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, self.buffer_size)

            if self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    with self._lock:
                        self.grabbed = True
                        self.frame = frame
                        self.last_frame_time = time.time()
                    self._reconnect_count = 0
                    width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    fps = float(self.cap.get(cv2.CAP_PROP_FPS) or 0.0)
                    if self.is_file_source:
                        self.source_fps = fps if 1.0 <= fps <= 60.0 else 20.0
                    logger.info(f"[{self.camera_name}] Kết nối RTSP thành công! Độ phân giải: {width}x{height}, FPS: {fps:.1f}")
                    return True

            if self.cap is not None:
                self.cap.release()
                self.cap = None

            logger.error(f"[{self.camera_name}] Không thể mở luồng RTSP hoặc không lấy được khung hình đầu tiên.")
            return False
        except Exception as e:
            if self.cap is not None:
                try:
                    self.cap.release()
                except Exception:
                    pass
                self.cap = None
            logger.error(f"[{self.camera_name}] Ngoại lệ khi mở kết nối RTSP: {str(e)}")
            return False

    def _capture_loop(self):
        """Vòng lặp đọc khung hình liên tục trong luồng riêng"""
        first_attempt = True
        try:
            while self._running and not self._stop_event.is_set():
                if self.cap is None or not self.cap.isOpened():
                    if first_attempt:
                        first_attempt = False
                        if self._connect():
                            continue
                    self._handle_reconnect()
                    continue

                first_attempt = False
                t_loop = time.perf_counter()
                ret, frame = self.cap.read()

                if (not ret or frame is None) and self.is_file_source and self.loop_file and self.cap is not None:
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self.cap.read()

                if ret and frame is not None:
                    self._consecutive_drops = 0
                    self._reconnect_limit_reached = False
                    with self._lock:
                        self.grabbed = True
                        self.frame = frame
                        self.last_frame_time = time.time()
                else:
                    self._consecutive_drops += 1
                    if self._consecutive_drops >= self.max_consecutive_drops:
                        logger.warning(
                            f"[{self.camera_name}] Rớt {self._consecutive_drops} khung hình liên tiếp "
                            f"(ngưỡng {self.max_consecutive_drops}), tiến hành kết nối lại..."
                        )
                        with self._lock:
                            self.grabbed = False
                        self._consecutive_drops = 0
                        self._handle_reconnect()

                # Điều tiết 1x theo FPS gốc nếu là file MP4, ngược lại giữ độ trễ tối thiểu cho RTSP live
                if self.is_file_source and self.source_fps > 0:
                    wait_sec = max(0.005, (1.0 / self.source_fps) - (time.perf_counter() - t_loop))
                    self._stop_event.wait(wait_sec)
                else:
                    self._stop_event.wait(0.005)
        finally:
            if self.cap is not None:
                try:
                    self.cap.release()
                except Exception:
                    pass
                self.cap = None

    def _handle_reconnect(self):
        """Xử lý kết nối lại với độ trễ tăng dần (Exponential backoff) & ngưỡng cảnh báo."""
        if not self._running or self._stop_event.is_set():
            return

        if self.max_reconnect_attempts > 0 and self._reconnect_count >= self.max_reconnect_attempts:
            self._reconnect_limit_reached = True
            logger.error(
                f"[{self.camera_name}] ALERT: Đã vượt ngưỡng {self.max_reconnect_attempts} lần reconnect thất bại! "
                "Tạm nghỉ 30s trước khi thử chu kỳ mới."
            )
            if self._stop_event.wait(30.0):
                return
            self._reconnect_count = 0

        self._reconnect_count += 1
        wait_time = min(self.reconnect_delay * (1.2 ** min(self._reconnect_count, 8)), 30.0)
        logger.info(f"[{self.camera_name}] Thử kết nối lại lần {self._reconnect_count} sau {wait_time:.1f}s...")
        if self._stop_event.wait(wait_time):
            return
        self._connect()

    def read(self) -> Tuple[bool, Optional[np.ndarray], float]:
        """
        Lấy khung hình mới nhất tại thời điểm hiện tại.
        
        Returns:
            Tuple (is_valid: bool, frame: np.ndarray, timestamp: float)
        """
        with self._lock:
            if not self.grabbed or self.frame is None:
                return False, None, 0.0
            return True, self.frame.copy(), self.last_frame_time

    def get_fps_stats(self) -> dict:
        """Lấy thông số hiệu năng hiện tại của luồng"""
        now = time.time()
        latency = (now - self.last_frame_time) if self.last_frame_time > 0 else -1
        is_healthy = latency >= 0 and latency < 3.0
        return {
            "camera_name": self.camera_name,
            "is_alive": self._running and self.grabbed,
            "latency_seconds": round(latency, 3),
            "is_healthy": is_healthy and not self._reconnect_limit_reached,
            "reconnect_count": self._reconnect_count,
            "consecutive_drops": self._consecutive_drops,
            "reconnect_limit_reached": self._reconnect_limit_reached,
        }

    def stop(self):
        """Dừng luồng đọc và giải phóng tài nguyên phần cứng"""
        logger.info(f"[{self.camera_name}] Đang giải phóng luồng RTSP...")
        self._running = False
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=max(2.0, self.connect_timeout_sec + 1.5))
        if (self._thread is None or not self._thread.is_alive()) and self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None
        logger.info(f"[{self.camera_name}] Đã đóng luồng RTSP an toàn.")


# Chạy test độc lập từ dòng lệnh
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test kết nối và hiển thị luồng RTSP Camera cổng bến")
    parser.add_argument(
        "--url",
        default=os.getenv("CAM_IN_01_RTSP", ""),
        help="Đường dẫn luồng RTSP hoặc file MP4 test (đọc mặc định từ CAM_IN_01_RTSP)"
    )
    parser.add_argument("--name", default="CAM_IN_TEST", help="Tên camera")
    parser.add_argument("--display", action="store_true", help="Hiển thị cửa sổ xem hình ảnh trực tiếp (GUI)")
    args = parser.parse_args()

    print(f"Khởi động RTSP Reader: {args.name}")
    reader = RTSPStreamReader(rtsp_url=args.url, camera_name=args.name)
    reader.start()

    try:
        frame_count = 0
        start_time = time.time()

        while True:
            ret, frame, frame_time = reader.read()
            if ret and frame is not None:
                frame_count += 1
                fps = frame_count / (time.time() - start_time)

                if frame_count % 30 == 0:
                    stats = reader.get_fps_stats()
                    print(f"[{args.name}] Đã nhận {frame_count} frames | FPS: {fps:.1f} | Độ trễ: {stats['latency_seconds']}s")

                if args.display:
                    cv2.putText(frame, f"FPS: {fps:.1f}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.imshow(f"Live Stream - {args.name}", frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
            else:
                time.sleep(0.05)

    except KeyboardInterrupt:
        print("\nNgười dùng dừng kiểm thử.")
    finally:
        reader.stop()
        if args.display:
            cv2.destroyAllWindows()
