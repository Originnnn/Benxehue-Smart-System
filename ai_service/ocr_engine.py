"""
License Plate OCR Engine with Perspective Rectification and CLAHE Enhancement
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import logging
import os
from typing import Dict, List, Optional, Tuple
import numpy as np
from ai_service.plate_parser import PlateParser

try:
    from ai_service.device_utils import (
        allow_mock_mode,
        describe_provider,
        env_flag,
        normalize_device_preference,
        resolve_ort_providers,
        resolve_torch_device,
    )
except ImportError:
    from device_utils import (
        allow_mock_mode,
        describe_provider,
        env_flag,
        normalize_device_preference,
        resolve_ort_providers,
        resolve_torch_device,
    )


logger = logging.getLogger("alpr.ocr")

# Cờ bật fallback EasyOCR (mặc định TẮT ở production để tránh đứng hình 11-14s/biển
# do EasyOCR tiếng Anh tổng quát chạy lazy-load ngay giữa ca trực — F2-BUG-01).
EASYOCR_FALLBACK_ENV = "ALPR_ENABLE_EASYOCR_FALLBACK"


class PlateOcrEngine:
    """
    Tầng 2 của Pipeline ALPR:
    1. Căn chỉnh hình học phối cảnh (Perspective Rectification): Nắn thẳng biển số chụp nghiêng 15°-20°.
    2. Cân bằng tương phản thích ứng (CLAHE): Làm rõ ký tự trong điều kiện đèn xe chói hoặc ánh sáng yếu.
    3. Nhận dạng ký tự (OCR) hỗ trợ đa backend: PaddleOCR / EasyOCR / Tesseract / Heuristic Mock.
    4. Tích hợp PlateParser để sửa lỗi quang học và chuẩn hóa kết quả.
    """

    def __init__(
        self,
        backend: str = "auto",
        lang: str = "en",
        enable_fallback: bool = True,
        fast_ocr_model: str = "cct-s-v2-global-model",
        device: str = "auto",
    ):
        self.backend_name = backend
        self.lang = lang
        # enable_fallback: giữ nguyên tham số cũ (điều khiển Pass 3/lprnet fail-safe).
        self.enable_fallback = bool(enable_fallback)
        # Cờ riêng cho EasyOCR: mặc định TẮT; chỉ bật tường minh qua env (xem EASYOCR_FALLBACK_ENV).
        self.enable_easyocr_fallback = env_flag(EASYOCR_FALLBACK_ENV, default=False)
        self.fast_ocr_model = fast_ocr_model
        self.device = normalize_device_preference(device)
        self.active_provider = "CPUExecutionProvider"
        self.device_label = "CPU"
        self.ocr_instance = None
        self.lprnet_engine = None
        self.fast_ocr_engine = None
        self._easyocr_fallback = None
        self.pass3_invoked = 0
        self.pass3_rescued = 0
        self.is_mock = False
        self.parser = PlateParser()
        # Bảng ký tự chuẩn CSGT Việt Nam (Loại bỏ chữ thường, dấu ngoặc, ký tự lạ)
        self.allowlist = "0123456789ABCDEFGHKLMNPQRSTUVWXYZ.- "
        self._init_backend()
        # Nếu bật EasyOCR fallback: preload NGAY trong __init__ (không lazy-load giữa ca trực).
        self._preload_easyocr_fallback_if_enabled()

    @property
    def backend(self) -> str:
        return self.backend_name

    def _activate_mock(self, reason: str) -> None:
        """Kích hoạt mock heuristic + log WARNING (chỉ khi ALPR_ALLOW_MOCK=1)."""
        logger.warning(
            "[OCR] Không nạp được OCR backend thật (%s) — chuyển sang MOCK heuristic vì ALPR_ALLOW_MOCK=1. "
            "CHỈ dùng cho kiểm thử, KHÔNG dùng tại cổng thật.",
            reason,
        )
        self.backend_name = "heuristic_mock"
        self.is_mock = True
        self.ocr_instance = None
        self.fast_ocr_engine = None
        self.lprnet_engine = None
        self.device_label = "CPU"
        self.active_provider = "CPUExecutionProvider"

    def _init_backend(self):
        """Khởi tạo backend OCR: FastPlateOCR -> LPRNet-VN -> PaddleOCR -> EasyOCR.

        FAIL-FAST: nếu không backend nào nạp được (hoặc backend được chỉ định rõ nhưng
        chưa ready) thì raise RuntimeError ngay. Chỉ rơi về heuristic mock khi
        ALPR_ALLOW_MOCK=1, kèm log WARNING.
        """
        requested = self.backend_name
        explicit = requested != "auto"
        failures: List[str] = []

        def _handle_failure(backend: str, reason: object) -> None:
            failures.append(f"{backend}: {reason}")
            if not explicit:
                return
            if allow_mock_mode():
                return
            raise RuntimeError(
                f"[OCR] Không khởi tạo được backend '{backend}': {reason}. "
                "Đặt ALPR_ALLOW_MOCK=1 nếu thật sự muốn chạy mock (chỉ kiểm thử)."
            )

        # 1. Ưu tiên cao nhất: fast-plate-ocr (ONNX Runtime CCT-S v2, ~7-18ms/biển)
        if requested in ("auto", "fast_plate_ocr"):
            try:
                from fast_plate_ocr import LicensePlateRecognizer

                providers = resolve_ort_providers(self.device)
                try:
                    self.fast_ocr_engine = LicensePlateRecognizer(
                        hub_ocr_model=self.fast_ocr_model,
                        providers=providers,
                    )
                except Exception as gpu_err:
                    if providers == ["CPUExecutionProvider"]:
                        raise
                    print(f"[OCR INIT] Khởi tạo FastPlateOCR trên {providers} thất bại ({gpu_err}), fallback sang CPU...")
                    self.fast_ocr_engine = LicensePlateRecognizer(
                        hub_ocr_model=self.fast_ocr_model,
                        providers=["CPUExecutionProvider"],
                    )
                sess = getattr(self.fast_ocr_engine, "ort_session", None) or getattr(self.fast_ocr_engine, "session", None)
                if sess is not None and hasattr(sess, "get_providers") and sess.get_providers():
                    self.active_provider = sess.get_providers()[0]
                else:
                    self.active_provider = providers[0] if providers else "CPUExecutionProvider"
                self.device_label = describe_provider(self.active_provider)
                self.backend_name = "fast_plate_ocr"
                print(
                    f"[OCR INIT] Đã kích hoạt FastPlateOCR ({self.fast_ocr_model}, Device={self.device_label} [{self.active_provider}])"
                )
                return
            except Exception as exc:
                _handle_failure("fast_plate_ocr", exc)

        # 2. Mạng LPRNet chuyên dụng Biển số Việt Nam (lazy EasyOCR fallback khi cần)
        if requested in ("auto", "lprnet"):
            try:
                from ai_service.lprnet import LPRNetRecognizer
                self.lprnet_engine = LPRNetRecognizer(device=self.device)
            except Exception as exc:
                _handle_failure("lprnet", exc)
            else:
                if self.lprnet_engine.is_ready:
                    self.backend_name = "lprnet"
                    self.active_provider = getattr(self.lprnet_engine, "active_provider", "CPUExecutionProvider")
                    self.device_label = describe_provider(self.active_provider)
                    print(f"[OCR INIT] Đã kích hoạt LPRNet-VN (Device={self.device_label})")
                    return
                _handle_failure("lprnet", "LPRNet chưa sẵn sàng (is_ready=False)")

        if requested in ("auto", "paddle"):
            try:
                from paddleocr import PaddleOCR
                # use_angle_cls=True tự động xoay hướng văn bản
                self.ocr_instance = PaddleOCR(use_angle_cls=True, lang=self.lang, show_log=False)
                self.backend_name = "paddle"
                return
            except Exception as exc:
                _handle_failure("paddle", exc)

        if requested in ("auto", "easyocr"):
            try:
                import easyocr
                use_gpu = resolve_torch_device(self.device) != "cpu"
                try:
                    self.ocr_instance = easyocr.Reader(['en'], gpu=use_gpu)
                    self.device_label = "GPU (CUDA)" if use_gpu else "CPU"
                except Exception:
                    self.ocr_instance = easyocr.Reader(['en'], gpu=False)
                    self.device_label = "CPU"
                self.backend_name = "easyocr"
                return
            except Exception as exc:
                _handle_failure("easyocr", exc)

        if explicit and requested not in ("fast_plate_ocr", "lprnet", "paddle", "easyocr"):
            _handle_failure(requested, "backend không được hỗ trợ")

        reason = "; ".join(failures) or "không có backend OCR nào khả dụng"
        if allow_mock_mode():
            self._activate_mock(reason)
            return
        raise RuntimeError(
            "[OCR] Khởi tạo thất bại, không được phép chạy mock: "
            f"{reason}. Đặt ALPR_ALLOW_MOCK=1 nếu thật sự muốn chạy mock (chỉ kiểm thử)."
        )

    def _preload_easyocr_fallback_if_enabled(self) -> None:
        """Preload EasyOCR ngay trong __init__ khi ALPR_ENABLE_EASYOCR_FALLBACK=1.

        Mục tiêu: loại bỏ F2-BUG-01 (freeze 11-14s lần đầu gặp biển khó vì lazy-load
        EasyOCR ngay trong recognize()/process_frame()). Mặc định production TẮT.
        """
        if not self.enable_easyocr_fallback:
            return
        if self.backend_name == "easyocr" and self.ocr_instance is not None:
            return
        try:
            import easyocr

            print("[OCR INIT] Preload EasyOCR fallback (ALPR_ENABLE_EASYOCR_FALLBACK=1)...", flush=True)
            self._easyocr_fallback = easyocr.Reader(["en"], gpu=False)
            print("[OCR INIT] EasyOCR fallback đã sẵn sàng (preload trong __init__).", flush=True)
        except Exception as exc:  # noqa: BLE001 - fallback là tuỳ chọn, không được giết service
            logger.warning("[OCR INIT] Không preload được EasyOCR fallback: %s", exc)
            self._easyocr_fallback = None

    def _get_easyocr_fallback(self):
        """Trả về EasyOCR fallback đã preload (nếu được bật); TUYỆT ĐỐI không lazy-load tại frame."""
        if not self.enable_fallback:
            return None
        if self.ocr_instance is not None:
            return self.ocr_instance
        if not self.enable_easyocr_fallback:
            return None
        return self._easyocr_fallback

    def _run_fast_plate_ocr(self, img: np.ndarray) -> Tuple[str, float]:
        """Chạy suy luận FastPlateOCR với đúng không gian màu và trích xuất độ tin cậy."""
        if self.fast_ocr_engine is None or img is None or img.size == 0:
            return "", 0.0

        import cv2
        color_mode = str(getattr(self.fast_ocr_engine.config, "image_color_mode", "rgb")).lower()
        if "gray" in color_mode:
            inp = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        else:
            inp = cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)

        pred = self.fast_ocr_engine.run_one(inp, return_confidence=True, remove_pad_char=True)
        plate_str = str(getattr(pred, "plate", "") or "").replace("_", "").strip().upper()
        probs = getattr(pred, "char_probs", None)
        if probs is not None and len(probs) > 0:
            valid_probs = probs[:len(plate_str)] if len(plate_str) > 0 else probs
            avg_conf = float(np.mean(valid_probs)) if len(valid_probs) > 0 else 0.0
        else:
            avg_conf = 0.0
        return plate_str, avg_conf

    def _run_easyocr_on(self, img: np.ndarray) -> Tuple[List[str], List[float]]:
        """Chạy EasyOCR reader trên một ảnh crop và trả về (raw_texts, confidences).

        Chỉ dùng reader đã có sẵn (backend easyocr hoặc preload trong __init__);
        TUYỆT ĐỐI không lazy-load EasyOCR trong lúc xử lý frame (F2-BUG-01).
        """
        if self.backend_name == "easyocr":
            reader = self.ocr_instance
        elif self.enable_fallback and self.enable_easyocr_fallback:
            reader = self._easyocr_fallback
        else:
            reader = None
        if reader is None or img is None or img.size == 0:
            return [], []
        texts: List[str] = []
        confs: List[float] = []
        results = reader.readtext(img, allowlist=self.allowlist)
        for _, text, conf in results:
            cleaned_t = text.strip().upper()
            if cleaned_t:
                texts.append(cleaned_t)
                confs.append(float(conf))
        return texts, confs

    def reduce_headlight_glare(self, image: np.ndarray) -> np.ndarray:
        """
        Khử hiện tượng lóa đèn pha (Headlight Glare Reduction):
        Phát hiện các vùng bị cháy sáng (Value >= 240 trong không gian màu HSV),
        áp dụng hiệu chỉnh Gamma phi tuyến (Gamma Correction) và phân tách ký tự.
        """
        if image is None or image.size == 0:
            return image

        try:
            import cv2
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            v = hsv[:, :, 2]
            glare_mask = v >= 235
            glare_ratio = np.sum(glare_mask) / float(v.size)

            # Nếu tỷ lệ lóa sáng vượt quá 5% diện tích biển
            if glare_ratio > 0.05:
                # 1. Hiệu chỉnh Gamma động (gamma > 1 để giảm sáng vùng cháy)
                gamma = 1.8 if glare_ratio > 0.20 else 1.4
                inv_gamma = 1.0 / gamma
                table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in range(256)]).astype("uint8")
                adjusted = cv2.LUT(image, table)

                # 2. Làm mờ nhẹ vùng cháy và tăng độ đậm cho nét chữ dập nổi
                gray = cv2.cvtColor(adjusted, cv2.COLOR_BGR2GRAY)
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
                tophat = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, kernel)
                blackhat = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel)
                enhanced_gray = cv2.add(gray, tophat)
                enhanced_gray = cv2.subtract(enhanced_gray, blackhat)

                return cv2.cvtColor(enhanced_gray, cv2.COLOR_GRAY2BGR)

            return image
        except Exception:
            return image

    def enhance_contrast_clahe(self, image: np.ndarray) -> np.ndarray:
        """
        Cân bằng độ tương phản thích ứng giới hạn độ dốc (CLAHE) trên kênh L (Độ sáng):
        Giúp tách bạch chữ dập nổi màu đen trên nền biển vàng/trắng ngay cả khi đèn pha xe chiếu lóa.
        """
        if image is None or image.size == 0:
            return image

        try:
            import cv2
            # Khử lóa đèn pha trước khi áp dụng CLAHE
            deglared = self.reduce_headlight_glare(image)

            lab = cv2.cvtColor(deglared, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)

            # Nếu ảnh ban đêm quá tối (mean L < 65), nâng sáng thích ứng nhẹ trước khi CLAHE
            mean_l = float(np.mean(l))
            if mean_l < 65.0:
                gamma = 0.65 if mean_l < 40.0 else 0.80
                lut = np.array([((i / 255.0) ** gamma) * 255 for i in range(256)], dtype=np.uint8)
                l = cv2.LUT(l, lut)

            clahe = cv2.createCLAHE(clipLimit=2.8, tileGridSize=(8, 8))
            cl = clahe.apply(l)

            enhanced_lab = cv2.merge((cl, a, b))
            enhanced_bgr = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
            return enhanced_bgr
        except Exception:
            return image

    def rectify_perspective(self, plate_crop: np.ndarray) -> np.ndarray:
        """
        Nắn thẳng phối cảnh biển số (Perspective Transform):
        Triệt tiêu góc nghiêng lắp đặt 15°-20° của camera tại bốt bảo vệ để trả về ảnh chữ nhật phẳng.
        """
        if plate_crop is None or plate_crop.size == 0:
            return plate_crop

        try:
            import cv2
            gray = cv2.cvtColor(plate_crop, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edged = cv2.Canny(blurred, 50, 200)

            contours, _ = cv2.findContours(edged.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]

            for c in contours:
                peri = cv2.arcLength(c, True)
                approx = cv2.approxPolyDP(c, 0.02 * peri, True)
                if len(approx) == 4:
                    pts = approx.reshape(4, 2)
                    rect = self._order_points(pts)
                    (tl, tr, br, bl) = rect

                    width_a = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
                    width_b = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
                    max_w = max(int(width_a), int(width_b))

                    height_a = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
                    height_b = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
                    max_h = max(int(height_a), int(height_b))

                    contour_area = cv2.contourArea(c)
                    total_area = float(plate_crop.shape[0] * plate_crop.shape[1])
                    aspect_ratio = max_w / float(max(1, max_h))

                    # Chỉ nắn phối cảnh nếu contour bao phủ ít nhất 50% diện tích crop và tỷ lệ hợp lý
                    if contour_area >= 0.50 * total_area and 1.1 <= aspect_ratio <= 5.5:
                        dst = np.array([
                            [0, 0],
                            [max_w - 1, 0],
                            [max_w - 1, max_h - 1],
                            [0, max_h - 1]
                        ], dtype="float32")

                        m = cv2.getPerspectiveTransform(rect, dst)
                        warped = cv2.warpPerspective(plate_crop, m, (max_w, max_h))
                        return warped

            return plate_crop
        except Exception:
            return plate_crop

    @staticmethod
    def _order_points(pts: np.ndarray) -> np.ndarray:
        """Sắp xếp 4 điểm theo thứ tự: top-left, top-right, bottom-right, bottom-left"""
        rect = np.zeros((4, 2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]

        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]
        return rect

    def super_resolve_and_sharpen(self, image: np.ndarray) -> np.ndarray:
        """
        Nâng cao độ phân giải siêu mẫu (Bicubic Super-Resolution) và làm nét cạnh ký tự (Unsharp Masking):
        - Tự động phóng đại ảnh crop nếu chiều cao < 130px để mô hình OCR nhận diện nét chữ chuẩn xác.
        - Khử lóa, cân bằng tương phản CLAHE và làm sắc nét biên dập nổi chữ số.
        """
        if image is None or image.size == 0:
            return image

        try:
            import cv2
            h, w = image.shape[:2]
            # 1. Phóng đại siêu mẫu nếu ảnh crop nhỏ
            if h < 130 or w < 240:
                scale = max(1.8, 140.0 / max(1, h))
                upscaled = cv2.resize(image, (0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            else:
                upscaled = image

            # 2. Khử lóa đèn pha
            deglared = self.reduce_headlight_glare(upscaled)

            # 3. Chuyển sang Grayscale và cân bằng CLAHE
            gray = cv2.cvtColor(deglared, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.4, tileGridSize=(8, 8))
            cl = clahe.apply(gray)

            # 4. Mặt nạ làm nét Unsharp Masking
            gaussian = cv2.GaussianBlur(cl, (0, 0), 2.0)
            sharpened = cv2.addWeighted(cl, 1.6, gaussian, -0.6, 0)

            return cv2.cvtColor(sharpened, cv2.COLOR_GRAY2BGR)
        except Exception:
            return image

    def upscale_if_small(self, plate_crop: np.ndarray, min_height: int = 36) -> np.ndarray:
        """Phóng đại nội suy bicubic nếu ảnh crop biển số quá nhỏ (< 36px chiều cao)."""
        if plate_crop is None or plate_crop.size == 0:
            return plate_crop
        h, w = plate_crop.shape[:2]
        if h >= min_height or h <= 0 or w <= 0:
            return plate_crop
        try:
            import cv2
            scale = max(2.0, float(min_height) / float(h))
            return cv2.resize(
                plate_crop,
                (int(round(w * scale)), int(round(h * scale))),
                interpolation=cv2.INTER_CUBIC,
            )
        except Exception:
            return plate_crop

    def split_two_line_plate(
        self, plate_crop: np.ndarray
    ) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        """
        Tách biển số 2 dòng (tỉ lệ w/h < 2.2) thành ảnh dòng trên và dòng dưới
        dựa trên đường chiếu ngang có năng lượng biên thấp nhất ở vùng giữa (32%–68%).
        """
        if plate_crop is None or plate_crop.size == 0:
            return None
        h, w = plate_crop.shape[:2]
        if h < 24 or w < 24 or (float(w) / float(h)) >= 2.2:
            return None
        try:
            import cv2
            gray = cv2.cvtColor(plate_crop, cv2.COLOR_BGR2GRAY) if len(plate_crop.shape) == 3 else plate_crop
            sobel_x = np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3))
            row_energy = np.mean(sobel_x, axis=1)
            y_start = max(8, int(h * 0.32))
            y_end = min(h - 8, int(h * 0.68))
            if y_end <= y_start:
                return None
            split_y = y_start + int(np.argmin(row_energy[y_start:y_end]))
            top = plate_crop[: min(h, split_y + 2), :]
            bot = plate_crop[max(0, split_y - 2) :, :]
            if top.shape[0] < 10 or bot.shape[0] < 10:
                return None
            return top, bot
        except Exception:
            return None

    def recognize(self, plate_crop: np.ndarray) -> Dict:
        """
        Nhận diện ký tự biển số từ ảnh cắt:
        - Ưu tiên ảnh sạch tự nhiên trước, chỉ áp dụng khử lóa / CLAHE / EasyOCR fallback khi cần.
        - Tránh tiền xử lý phá nét ký tự trên ảnh đã rõ.
        - Chuyển tiếp cho PlateParser chuẩn hóa và phân loại màu.
        """
        if plate_crop is None or plate_crop.size == 0:
            return {
                "plate_number": "UNKNOWN",
                "confidence": 0.0,
                "is_valid": False,
                "plate_color": "yellow",
                "backend": self.backend_name,
                "raw_lines": []
            }

        # Chế độ kiểm thử giả lập (tránh chạy model thật trên ảnh đen mock)
        if self.backend_name == "heuristic_mock" or getattr(self, "is_mock", False):
            raw_texts = ["75B", "012.34"]
            avg_conf = 0.955
            parse_result = self.parser.parse(raw_texts, plate_crop=plate_crop)
            return {
                "plate_number": parse_result["normalized_plate"],
                "display_plate": parse_result["display_plate"],
                "plate_color": parse_result["plate_color"],
                "layout": parse_result["layout"],
                "is_valid": parse_result["is_valid"],
                "confidence": round(avg_conf, 3),
                "backend": self.backend_name,
                "raw_lines": raw_texts,
                "province_code": parse_result["province_code"],
                "series": parse_result["series"],
                "order_number": parse_result["order_number"]
            }

        raw_texts: List[str] = []
        confidences: List[float] = []

        # 2. Xử lý qua backend tương ứng
        if self.backend_name == "fast_plate_ocr" and getattr(self, "fast_ocr_engine", None) is not None:
            import cv2

            # Pass 1: Ảnh sạch tự nhiên (không thêm viền giả hoặc lọc sáng làm mất nét ký tự biên)
            txt1, conf1 = self._run_fast_plate_ocr(plate_crop)
            parsed1 = self.parser.parse([txt1], plate_crop=plate_crop) if txt1 else {"is_valid": False}
            best_texts = [txt1] if txt1 else []
            best_confs = [conf1] if txt1 else []
            best_valid = bool(parsed1.get("is_valid", False))
            best_conf = conf1
            txt2 = ""

            # Pass 2: Cứu nét nhẹ bằng nắn phối cảnh + CLAHE (và khử lóa nếu cháy sáng mạnh) nếu Pass 1 invalid hoặc conf < 0.75
            if not best_valid or best_conf < 0.75:
                try:
                    rectified = self.rectify_perspective(plate_crop)
                    clahe_crop = self.enhance_contrast_clahe(rectified)
                    txt2, conf2 = self._run_fast_plate_ocr(clahe_crop)
                    parsed2 = self.parser.parse([txt2], plate_crop=plate_crop) if txt2 else {"is_valid": False}
                    valid2 = bool(parsed2.get("is_valid", False))
                    if (valid2 and not best_valid) or (valid2 == best_valid and conf2 > best_conf):
                        best_texts = [txt2] if txt2 else best_texts
                        best_confs = [conf2] if txt2 else best_confs
                        best_valid = valid2
                        best_conf = conf2
                except Exception:
                    pass

                if not best_valid or best_conf < 0.75:
                    try:
                        hsv = cv2.cvtColor(plate_crop, cv2.COLOR_BGR2HSV)
                        if float(np.mean(hsv[:, :, 2] >= 235)) > 0.30:
                            deglared = self.reduce_headlight_glare(plate_crop)
                            txt_g, conf_g = self._run_fast_plate_ocr(deglared)
                            parsed_g = self.parser.parse([txt_g], plate_crop=plate_crop) if txt_g else {"is_valid": False}
                            valid_g = bool(parsed_g.get("is_valid", False))
                            if (valid_g and not best_valid) or (valid_g == best_valid and conf_g > best_conf):
                                best_texts = [txt_g] if txt_g else best_texts
                                best_confs = [conf_g] if txt_g else best_confs
                                best_valid = valid_g
                                best_conf = conf_g
                                if not txt2 and txt_g:
                                    txt2 = txt_g
                    except Exception:
                        pass

                # Pass 2b: Phóng đại crop nhỏ (<36px) hoặc tách biển 2 dòng (xe khách/tải/xe máy)
                if not best_valid or best_conf < 0.78:
                    try:
                        if plate_crop.shape[0] < 36:
                            up_crop = self.upscale_if_small(plate_crop)
                            txt_u, conf_u = self._run_fast_plate_ocr(up_crop)
                            parsed_u = self.parser.parse([txt_u], plate_crop=plate_crop) if txt_u else {"is_valid": False}
                            valid_u = bool(parsed_u.get("is_valid", False))
                            if (valid_u and not best_valid) or (valid_u == best_valid and conf_u > best_conf):
                                best_texts = [txt_u] if txt_u else best_texts
                                best_confs = [conf_u] if txt_u else best_confs
                                best_valid = valid_u
                                best_conf = conf_u
                    except Exception:
                        pass

                if not best_valid or best_conf < 0.78:
                    try:
                        split = self.split_two_line_plate(plate_crop)
                        if split is not None:
                            top_img, bot_img = split
                            t_top, c_top = self._run_fast_plate_ocr(self.upscale_if_small(top_img))
                            t_bot, c_bot = self._run_fast_plate_ocr(self.upscale_if_small(bot_img))
                            if t_top and t_bot:
                                parsed_2l = self.parser.parse([t_top, t_bot], plate_crop=plate_crop)
                                valid_2l = bool(parsed_2l.get("is_valid", False))
                                conf_2l = (float(c_top) + float(c_bot)) / 2.0
                                if (valid_2l and not best_valid) or (valid_2l == best_valid and conf_2l > best_conf):
                                    best_texts = [t_top, t_bot]
                                    best_confs = [float(c_top), float(c_bot)]
                                    best_valid = valid_2l
                                    best_conf = conf_2l
                    except Exception:
                        pass

            # Pass 3: Lazy EasyOCR fail-safe chỉ khi Pass 1 hoặc Pass 2 nhìn thấy ký tự (>= 3 ký tự) nhưng format chưa chuẩn
            if not best_valid and self.enable_fallback and (len(txt1) >= 3 or len(txt2) >= 3):
                self.pass3_invoked += 1
                rescued = False
                try:
                    easy_texts, easy_confs = self._run_easyocr_on(plate_crop)
                    easy_parsed = self.parser.parse(easy_texts, plate_crop=plate_crop) if easy_texts else {"is_valid": False}
                    if not easy_parsed.get("is_valid", False):
                        rectified = self.rectify_perspective(plate_crop)
                        enhanced = self.super_resolve_and_sharpen(rectified)
                        enh_texts, enh_confs = self._run_easyocr_on(enhanced)
                        enh_parsed = self.parser.parse(enh_texts, plate_crop=plate_crop) if enh_texts else {"is_valid": False}
                        if enh_parsed.get("is_valid", False) or (not easy_texts and enh_texts):
                            easy_texts, easy_confs, easy_parsed = enh_texts, enh_confs, enh_parsed

                    if easy_parsed.get("is_valid", False) or (not best_texts and easy_texts):
                        best_texts = easy_texts
                        best_confs = easy_confs
                        if easy_parsed.get("is_valid", False):
                            rescued = True
                            self.pass3_rescued += 1
                except Exception:
                    pass
                print(
                    f"[OCR PASS3] invoked={self.pass3_invoked} rescued={self.pass3_rescued} "
                    f"rescued_this={rescued} txt1={txt1!r} txt2={txt2!r}",
                    flush=True,
                )

            raw_texts = best_texts
            confidences = best_confs

        elif self.backend_name == "lprnet" and getattr(self, "lprnet_engine", None) is not None and self.lprnet_engine.is_ready:
            try:
                lpr_res = self.lprnet_engine.recognize(plate_crop)
                raw_texts = [t for t in lpr_res.get("raw_lines", []) if t]
                conf = lpr_res.get("confidence", 0.0)
                if conf > 0:
                    confidences.append(float(conf))
            except Exception as e:
                print(f"[LPRNet Error] {e}")

            # Dự phòng Fail-safe Đa tầng: thử ảnh gốc trước khi thử super-resolve
            lpr_parsed = self.parser.parse(raw_texts, plate_crop=plate_crop) if raw_texts else {}
            if (not raw_texts or not lpr_parsed.get("is_valid", False)) and self.enable_fallback:
                try:
                    easy_texts, easy_confs = self._run_easyocr_on(plate_crop)
                    easy_parsed = self.parser.parse(easy_texts, plate_crop=plate_crop) if easy_texts else {"is_valid": False}
                    if not easy_parsed.get("is_valid", False):
                        rectified = self.rectify_perspective(plate_crop)
                        enhanced = self.super_resolve_and_sharpen(rectified)
                        enh_texts, enh_confs = self._run_easyocr_on(enhanced)
                        enh_parsed = self.parser.parse(enh_texts, plate_crop=plate_crop) if enh_texts else {"is_valid": False}
                        if enh_parsed.get("is_valid", False) or (not easy_texts and enh_texts):
                            easy_texts, easy_confs, easy_parsed = enh_texts, enh_confs, enh_parsed

                    if easy_parsed.get("is_valid", False) or not raw_texts:
                        raw_texts = easy_texts
                        confidences = easy_confs
                except Exception:
                    pass

        elif self.backend_name == "paddle" and self.ocr_instance is not None:
            try:
                rectified = self.rectify_perspective(plate_crop)
                enhanced = self.super_resolve_and_sharpen(rectified)
                results = self.ocr_instance.ocr(enhanced, cls=True)
                if results and results[0]:
                    for line in results[0]:
                        text, conf = line[1]
                        if text and text.strip():
                            raw_texts.append(text.strip().upper())
                            confidences.append(float(conf))
            except Exception:
                pass

        elif self.backend_name == "easyocr" and self.ocr_instance is not None:
            try:
                raw_texts, confidences = self._run_easyocr_on(plate_crop)
                raw_parsed = self.parser.parse(raw_texts, plate_crop=plate_crop) if raw_texts else {"is_valid": False}
                if not raw_parsed.get("is_valid", False):
                    rectified = self.rectify_perspective(plate_crop)
                    enhanced = self.super_resolve_and_sharpen(rectified)
                    enh_texts, enh_confs = self._run_easyocr_on(enhanced)
                    enh_parsed = self.parser.parse(enh_texts, plate_crop=plate_crop) if enh_texts else {"is_valid": False}
                    if enh_parsed.get("is_valid", False) or (not raw_texts and enh_texts):
                        raw_texts, confidences = enh_texts, enh_confs
            except Exception:
                pass

        # 3. Nếu không trích xuất được văn bản hợp lệ
        if not raw_texts:
            return {
                "plate_number": "UNKNOWN",
                "display_plate": "Khong doc duoc",
                "plate_color": "unknown",
                "layout": "unknown",
                "is_valid": False,
                "confidence": 0.0,
                "backend": self.backend_name,
                "raw_lines": [],
                "province_code": "",
                "series": "",
                "order_number": ""
            }

        avg_conf = float(np.mean(confidences)) if confidences else 0.0

        # 4. Hậu xử lý qua PlateParser
        parse_result = self.parser.parse(raw_texts, plate_crop=plate_crop)

        return {
            "plate_number": parse_result["normalized_plate"],
            "display_plate": parse_result["display_plate"],
            "plate_color": parse_result["plate_color"],
            "layout": parse_result["layout"],
            "is_valid": parse_result["is_valid"],
            "confidence": round(avg_conf, 3),
            "backend": self.backend_name,
            "raw_lines": raw_texts,
            "province_code": parse_result["province_code"],
            "series": parse_result["series"],
            "order_number": parse_result["order_number"]
        }
