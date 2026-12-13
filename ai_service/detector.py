"""
Vehicle and License Plate Detector using YOLOv8 (PyTorch & ONNX Runtime)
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
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np

try:
    from ai_service.device_utils import (
        allow_mock_mode,
        create_ort_session,
        describe_provider,
        normalize_device_preference,
        resolve_torch_device,
    )
    from ai_service.roi_zone import GateZoneConfig
except ImportError:
    from device_utils import (
        allow_mock_mode,
        create_ort_session,
        describe_provider,
        normalize_device_preference,
        resolve_torch_device,
    )
    from roi_zone import GateZoneConfig


logger = logging.getLogger("alpr.detector")


class _BoxCoordTensor:
    """Wrapper nhẹ mô phỏng tensor `.cpu().numpy()` để tương thích interface Ultralytics."""

    def __init__(self, coords: np.ndarray):
        self._coords = np.asarray(coords, dtype=np.float32)

    def cpu(self) -> "_BoxCoordTensor":
        return self

    def numpy(self) -> np.ndarray:
        return self._coords


class _SimpleBox:
    """Biểu diễn một bounding box tương thích `box.cls`, `box.conf`, `box.xyxy`."""

    def __init__(self, cls_id: int, score: float, xyxy: np.ndarray):
        self.cls = [int(cls_id)]
        self.conf = [float(score)]
        self.xyxy = [_BoxCoordTensor(xyxy)]


class _SimpleResult:
    """Biểu diễn kết quả detect một khung hình tương thích `r.boxes`."""

    def __init__(self, boxes: List[_SimpleBox]):
        self.boxes = boxes


class _OnnxYoloModel:
    """Wrapper suy luận YOLOv8 trực tiếp qua ONNX Runtime hỗ trợ GPU (DirectML/CUDA) và fallback CPU."""

    def __init__(self, model_path: str, device: str = "auto", default_imgsz: int = 640):
        self.model_path = str(model_path)
        self.device = normalize_device_preference(device)
        self.session, self.active_provider = create_ort_session(self.model_path, device=self.device)
        inp = self.session.get_inputs()[0]
        self.input_name = inp.name
        shape = inp.shape
        h_dim = shape[2] if len(shape) >= 4 and isinstance(shape[2], int) and shape[2] > 0 else default_imgsz
        w_dim = shape[3] if len(shape) >= 4 and isinstance(shape[3], int) and shape[3] > 0 else default_imgsz
        self.input_h = int(h_dim)
        self.input_w = int(w_dim)

    @staticmethod
    def _letterbox(img: np.ndarray, new_h: int, new_w: int) -> Tuple[np.ndarray, float, int, int]:
        """Resize giữ tỷ lệ khung hình kèm viền xám (114, 114, 114) chuẩn YOLOv8."""
        import cv2

        h, w = img.shape[:2]
        r = min(new_h / float(h), new_w / float(w))
        unpad_w, unpad_h = int(round(w * r)), int(round(h * r))
        dw, dh = (new_w - unpad_w) / 2.0, (new_h - unpad_h) / 2.0

        if (w, h) != (unpad_w, unpad_h):
            resized = cv2.resize(img, (unpad_w, unpad_h), interpolation=cv2.INTER_LINEAR)
        else:
            resized = img

        top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
        left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
        padded = cv2.copyMakeBorder(
            resized,
            top,
            bottom,
            left,
            right,
            cv2.BORDER_CONSTANT,
            value=(114, 114, 114),
        )
        return padded, r, left, top

    def _run_session(self, blob: np.ndarray) -> List[np.ndarray]:
        """Chạy suy luận ONNX; nếu GPU lỗi lúc runtime sẽ tự động chuyển về CPU."""
        try:
            return self.session.run(None, {self.input_name: blob})
        except Exception as exc:
            if self.active_provider == "CPUExecutionProvider":
                raise
            print(f"[Detector] Lỗi runtime trên {self.active_provider} ({exc}), tự chuyển về CPU...")
            self.session, self.active_provider = create_ort_session(self.model_path, device="cpu")
            return self.session.run(None, {self.input_name: blob})

    def __call__(
        self,
        image: np.ndarray,
        conf: float = 0.25,
        imgsz: Optional[int] = None,
        verbose: bool = False,
        iou: float = 0.45,
        **kwargs,
    ) -> List[_SimpleResult]:
        import cv2

        if image is None or image.size == 0:
            return [_SimpleResult([])]

        orig_h, orig_w = image.shape[:2]
        padded, ratio, pad_left, pad_top = self._letterbox(image, self.input_h, self.input_w)
        rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
        blob = np.transpose(rgb.astype(np.float32) / 255.0, (2, 0, 1))
        blob = np.ascontiguousarray(blob[None, ...])

        outputs = self._run_session(blob)
        out = np.asarray(outputs[0])
        if out.ndim == 3:
            pred = out[0].T if out.shape[1] < out.shape[2] else out[0]
        elif out.ndim == 2:
            pred = out.T if out.shape[0] < out.shape[1] else out
        else:
            return [_SimpleResult([])]

        if pred.shape[0] == 0 or pred.shape[1] < 5:
            return [_SimpleResult([])]

        boxes_cxcywh = pred[:, :4]
        cls_scores = pred[:, 4:]
        if cls_scores.shape[1] == 1:
            cls_ids = np.zeros(pred.shape[0], dtype=np.int32)
            confs = cls_scores[:, 0]
        else:
            cls_ids = np.argmax(cls_scores, axis=1).astype(np.int32)
            confs = cls_scores[np.arange(pred.shape[0]), cls_ids]

        mask = confs >= float(conf)
        if not np.any(mask):
            return [_SimpleResult([])]

        boxes_cxcywh = boxes_cxcywh[mask]
        confs = confs[mask]
        cls_ids = cls_ids[mask]

        cx = boxes_cxcywh[:, 0]
        cy = boxes_cxcywh[:, 1]
        bw = boxes_cxcywh[:, 2]
        bh = boxes_cxcywh[:, 3]

        x1 = np.clip((cx - bw / 2.0 - pad_left) / ratio, 0.0, float(orig_w))
        y1 = np.clip((cy - bh / 2.0 - pad_top) / ratio, 0.0, float(orig_h))
        x2 = np.clip((cx + bw / 2.0 - pad_left) / ratio, 0.0, float(orig_w))
        y2 = np.clip((cy + bh / 2.0 - pad_top) / ratio, 0.0, float(orig_h))

        # Class-aware NMS tương đương Ultralytics
        max_wh = 7680.0
        offsets = cls_ids.astype(np.float32) * max_wh
        nms_boxes = [
            [float(x1[i] + offsets[i]), float(y1[i] + offsets[i]), float(x2[i] - x1[i]), float(y2[i] - y1[i])]
            for i in range(len(confs))
        ]
        indices = cv2.dnn.NMSBoxes(
            nms_boxes,
            confs.astype(float).tolist(),
            score_threshold=float(conf),
            nms_threshold=float(iou),
        )
        if indices is None or len(indices) == 0:
            return [_SimpleResult([])]

        keep_idx = np.asarray(indices, dtype=np.int32).reshape(-1)
        keep_idx = keep_idx[np.argsort(-confs[keep_idx])][:300]

        simple_boxes = [
            _SimpleBox(
                int(cls_ids[idx]),
                float(confs[idx]),
                np.array([x1[idx], y1[idx], x2[idx], y2[idx]], dtype=np.float32),
            )
            for idx in keep_idx
        ]
        return [_SimpleResult(simple_boxes)]


class VehicleAndPlateDetector:
    """
    Tầng 1 của Pipeline ALPR:
    1. Phát hiện đối tượng phương tiện (bus, coach, minibus, car) trong khung hình camera 2K.
    2. Phát hiện vị trí biển số (license_plate) gắn trên đầu xe trước barie.
    3. Ghép cặp hình học (Spatial Association): Gán biển số vào đúng xe tương ứng.
    4. Hỗ trợ đa backend suy luận: ONNX Runtime (Tốc độ cao trên Edge IPC) hoặc PyTorch (.pt).
    """

    # Ánh xạ nhãn COCO sang danh mục phương tiện bến xe Huế
    COCO_VEHICLE_CLASSES = {
        2: 'car',
        5: 'bus_45',      # Xe buýt lớn / Xe khách 45 chỗ
        7: 'truck',       # Xe tải chở hàng vào bến
    }

    def __init__(
        self,
        vehicle_model_path: Optional[str] = None,
        plate_model_path: Optional[str] = None,
        prefer_onnx: bool = True,
        device: str = "auto",
    ):
        current_dir = Path(__file__).parent
        default_vehicle = str(current_dir / "weights" / "yolov8n.pt")
        hue_gate_onnx = current_dir / "weights" / "best_hue_gate.onnx"
        hue_gate_pt = current_dir / "weights" / "best_hue_gate.pt"
        if hue_gate_onnx.exists() or hue_gate_pt.exists():
            default_plate = str(hue_gate_pt)
        else:
            default_plate = str(current_dir / "weights" / "best_base.pt")

        self.vehicle_model_path = vehicle_model_path or default_vehicle
        self.plate_model_path = plate_model_path or default_plate
        self.prefer_onnx = prefer_onnx
        self.device = normalize_device_preference(device)

        self.vehicle_model = None
        self.plate_model = None
        self.plate_imgsz = 640
        self.is_mock = False
        self.backend = "none"
        self.execution_provider = "CPUExecutionProvider"
        self.device_label = "CPU"
        self.torch_device = "cpu"

        self._load_models()

    def _resolve_model_path(self, model_path: str) -> str:
        """Kiểm tra và tự động ưu tiên model .onnx nếu prefer_onnx=True"""
        p = Path(model_path)
        if not p.is_absolute():
            # Thử tìm tương đối so với file detector.py
            current_dir = Path(__file__).parent
            cand1 = current_dir / p
            cand2 = current_dir / "weights" / p.name
            if cand1.exists():
                p = cand1
            elif cand2.exists():
                p = cand2

        if self.prefer_onnx:
            onnx_path = p.with_suffix(".onnx")
            if onnx_path.exists():
                return str(onnx_path)

        if p.exists():
            return str(p)

        # Fallback tìm trong weights/
        current_dir = Path(__file__).parent
        fallback_onnx = current_dir / "weights" / f"{p.stem}.onnx"
        if self.prefer_onnx and fallback_onnx.exists():
            return str(fallback_onnx)

        fallback_pt = current_dir / "weights" / f"{p.stem}.pt"
        if fallback_pt.exists():
            return str(fallback_pt)

        return str(p)

    def _load_single_model(self, model_path: str, default_imgsz: int):
        """Nạp 1 model YOLO: ONNX Runtime GPU-first cho file .onnx (lỗi là raise), Ultralytics YOLO cho file .pt."""
        if model_path.endswith(".onnx"):
            try:
                model = _OnnxYoloModel(model_path, device=self.device, default_imgsz=default_imgsz)
                return model, "onnx", model.active_provider
            except Exception as exc:
                # device_utils đã thử GPU rồi CPU trước khi tới đây; Ultralytics cho file .onnx
                # cũng chạy qua ONNX Runtime nên không thể cứu file hỏng/không tương thích.
                # Fail-fast thay vì nuốt lỗi rồi để service "sống" mà inference chết.
                raise RuntimeError(f"Không nạp được ONNX model {model_path}: {exc}") from exc

        from ultralytics import YOLO

        model = YOLO(model_path, task="detect")
        torch_dev = resolve_torch_device(self.device)
        return model, "pytorch", torch_dev

    def _load_models(self):
        """Nạp YOLOv8 (ONNX ưu tiên GPU / PyTorch) và model biển số.

        FAIL-FAST: thiếu weights hoặc lỗi import/runtime/load đều raise ngay khi khởi tạo.
        Chỉ được rơi về mock heuristic khi bật ALPR_ALLOW_MOCK=1 (dev/kiểm thử) và bắt
        buộc ghi log WARNING để không ai nhầm production đang chạy model thật.
        """
        resolved_vehicle = self._resolve_model_path(self.vehicle_model_path)
        resolved_plate = self._resolve_model_path(self.plate_model_path) if self.plate_model_path else None

        problems: List[str] = []
        if not Path(resolved_vehicle).exists():
            problems.append(f"thiếu vehicle weights: {resolved_vehicle}")
        if not resolved_plate:
            problems.append("chưa cấu hình plate_model (weights biển số là bắt buộc)")
        elif not Path(resolved_plate).exists():
            problems.append(f"thiếu plate weights: {resolved_plate}")
        if problems:
            self._fallback_or_raise("; ".join(problems))
            return

        try:
            self.vehicle_model, self.backend, provider_or_dev = self._load_single_model(resolved_vehicle, 640)
            self.vehicle_model_path = resolved_vehicle
            if self.backend == "onnx":
                self.execution_provider = provider_or_dev
                self.device_label = describe_provider(self.execution_provider)
            else:
                self.torch_device = provider_or_dev
                self.device_label = "GPU (CUDA)" if "cuda" in self.torch_device else "CPU"

            self.plate_imgsz = 416 if "best_hue_gate" in Path(resolved_plate).name.lower() else 640
            self.plate_model, _, _ = self._load_single_model(resolved_plate, self.plate_imgsz)
            self.plate_model_path = resolved_plate
        except Exception as exc:
            self.vehicle_model = None
            self.plate_model = None
            self._fallback_or_raise(f"lỗi nạp model: {exc}")
            return

        if self.vehicle_model is None or self.plate_model is None:
            self.vehicle_model = None
            self.plate_model = None
            self._fallback_or_raise("model rỗng sau khi nạp")

    def _fallback_or_raise(self, reason: str) -> None:
        """Rơi về mock heuristic CHỈ khi ALPR_ALLOW_MOCK=1; ngược lại raise RuntimeError rõ ràng."""
        if allow_mock_mode():
            logger.warning(
                "[Detector] Không nạp được model thật (%s) — chuyển sang MOCK heuristic vì ALPR_ALLOW_MOCK=1. "
                "CHỈ dùng cho kiểm thử, KHÔNG dùng tại cổng thật.",
                reason,
            )
            self.is_mock = True
            self.backend = "heuristic_mock"
            self.device_label = "CPU"
            return
        raise RuntimeError(
            "[Detector] Khởi tạo thất bại, không được phép chạy mock: "
            f"{reason}. Đặt ALPR_ALLOW_MOCK=1 nếu thật sự muốn chạy mock (chỉ kiểm thử)."
        )

    def detect(
        self,
        frame: np.ndarray,
        conf_threshold: float = 0.45,
        detect_vehicles: bool = True,
        detect_plates: bool = True,
        roi_polygon: Optional[List[List[float]]] = None,
        plate_pad_ratio: float = 0.0,
    ) -> Dict:
        """
        Thực hiện inference trên một khung hình BGR:
        Trả về danh sách phương tiện và danh sách biển số phát hiện được kèm ảnh crop.
        Tách biệt detect_vehicles và detect_plates để tối ưu hiệu năng CPU (High-FPS).
        """
        if frame is None or frame.size == 0:
            return {"vehicles": [], "plates": [], "matches": []}

        h, w = frame.shape[:2]

        if self.is_mock or self.vehicle_model is None:
            # Mô phỏng phát hiện xe và biển số cho kiểm thử pipeline (giả lập xe khách tại cổng Bến xe Huế)
            v_x1, v_y1, v_x2, v_y2 = int(w * 0.15), int(h * 0.20), int(w * 0.85), int(h * 0.90)
            p_x1, p_y1, p_x2, p_y2 = int(w * 0.42), int(h * 0.72), int(w * 0.58), int(h * 0.82)

            vehicle_crop = frame[v_y1:v_y2, v_x1:v_x2]
            plate_crop = frame[p_y1:p_y2, p_x1:p_x2]

            vehicles = [{
                "bbox": [v_x1, v_y1, v_x2, v_y2],
                "class_name": "bus_45",
                "confidence": 0.94,
                "crop": vehicle_crop
            }] if detect_vehicles else []

            plates = [{
                "bbox": [p_x1, p_y1, p_x2, p_y2],
                "confidence": 0.92,
                "crop": plate_crop
            }] if detect_plates else []

            matches = [{
                "vehicle": vehicles[0],
                "plate": plates[0]
            }] if (vehicles and plates) else []

            return {"vehicles": vehicles, "plates": plates, "matches": matches}

        # Chạy inference thực tế với YOLO (hỗ trợ cả .onnx và .pt)
        vehicles = []
        plates = []
        matches = []

        try:
            if detect_vehicles and self.vehicle_model is not None:
                if self.backend == "pytorch":
                    results = self.vehicle_model(frame, conf=conf_threshold, device=self.torch_device, verbose=False)
                else:
                    results = self.vehicle_model(frame, conf=conf_threshold, verbose=False)
                for r in results:
                    for box in r.boxes:
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0])
                        xyxy = box.xyxy[0].cpu().numpy().astype(int)
                        x1, y1, x2, y2 = int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3])

                        # Giới hạn tọa độ trong ảnh
                        x1, y1 = max(0, x1), max(0, y1)
                        x2, y2 = min(w, x2), min(h, y2)

                        if cls_id in self.COCO_VEHICLE_CLASSES:
                            class_name = self.COCO_VEHICLE_CLASSES[cls_id]
                            # Tinh chỉnh loại xe khách theo tỷ lệ bounding box
                            bw = x2 - x1
                            bh = y2 - y1
                            if class_name == 'bus_45' and bw > 0:
                                ratio = bh / bw
                                if ratio > 1.1:
                                    class_name = 'coach_29'

                            vehicles.append({
                                "bbox": [int(x1), int(y1), int(x2), int(y2)],
                                "class_name": class_name,
                                "confidence": round(conf, 3),
                                "crop": frame[y1:y2, x1:x2]
                            })

            vehicles = self._suppress_overlapping_vehicles(vehicles)

            if roi_polygon and len(roi_polygon) >= 3 and vehicles:
                vehicles = [
                    v for v in vehicles
                    if GateZoneConfig.point_in_polygon(
                        GateZoneConfig.vehicle_ground_anchor(v["bbox"]),
                        roi_polygon,
                        w,
                        h,
                    )
                ]

            # Phát hiện biển số bằng plate_model chuyên dụng
            if detect_vehicles and detect_plates and self.plate_model is not None:
                plate_conf_thresh = min(conf_threshold, 0.25)
                for v in vehicles:
                    vx1, vy1, vx2, vy2 = v["bbox"]
                    vw = vx2 - vx1
                    vh = vy2 - vy1
                    vcrop = v["crop"]
                    if vcrop is None or vcrop.size == 0 or vw < 40 or vh < 40:
                        continue

                    if self.backend == "pytorch":
                        p_results = self.plate_model(
                            vcrop,
                            conf=plate_conf_thresh,
                            imgsz=self.plate_imgsz,
                            device=self.torch_device,
                            verbose=False,
                        )
                    else:
                        p_results = self.plate_model(
                            vcrop,
                            conf=plate_conf_thresh,
                            imgsz=self.plate_imgsz,
                            verbose=False,
                        )
                    best_plate = None
                    for r in p_results:
                        for box in r.boxes:
                            conf = float(box.conf[0])
                            xyxy = box.xyxy[0].cpu().numpy().astype(int)
                            px1 = max(0, int(xyxy[0]))
                            py1 = max(0, int(xyxy[1]))
                            px2 = min(vw, int(xyxy[2]))
                            py2 = min(vh, int(xyxy[3]))

                            bw = px2 - px1
                            bh = py2 - py1
                            if bw < 24 or bh < 12:
                                continue
                            ratio = bw / float(bh)
                            if not (0.95 <= ratio <= 6.0):
                                continue
                            if bw > vw * 0.75 or bh > vh * 0.65:
                                continue
                            if bw > w * 0.18 or bh > h * 0.115:
                                continue
                            plate_cy_rel = ((py1 + py2) / 2.0) / float(max(1, vh))
                            if plate_cy_rel < 0.30:
                                continue
                            if roi_polygon and len(roi_polygon) >= 3:
                                plate_cx_full = vx1 + (px1 + px2) * 0.5
                                plate_cy_full = vy1 + (py1 + py2) * 0.5
                                if not GateZoneConfig.point_in_polygon(
                                    (plate_cx_full, plate_cy_full),
                                    roi_polygon,
                                    w,
                                    h,
                                ):
                                    continue

                            score = conf + (0.08 if plate_cy_rel >= 0.42 else 0.0)
                            if best_plate is None or score > best_plate["score"]:
                                best_plate = {
                                    "px1": px1,
                                    "py1": py1,
                                    "px2": px2,
                                    "py2": py2,
                                    "conf": conf,
                                    "score": score,
                                }

                    if best_plate is not None:
                        fx1 = max(0, min(w, int(vx1 + best_plate["px1"])))
                        fy1 = max(0, min(h, int(vy1 + best_plate["py1"])))
                        fx2 = max(0, min(w, int(vx1 + best_plate["px2"])))
                        fy2 = max(0, min(h, int(vy1 + best_plate["py2"])))
                        if fx2 > fx1 and fy2 > fy1:
                            if plate_pad_ratio > 0:
                                pad_x = max(2, int((fx2 - fx1) * plate_pad_ratio))
                                pad_y = max(2, int((fy2 - fy1) * plate_pad_ratio))
                                cx1 = max(0, fx1 - pad_x)
                                cy1 = max(0, fy1 - pad_y)
                                cx2 = min(w, fx2 + pad_x)
                                cy2 = min(h, fy2 + pad_y)
                            else:
                                cx1, cy1, cx2, cy2 = fx1, fy1, fx2, fy2
                            fb_pad_x = max(2, int((fx2 - fx1) * 0.06))
                            fb_pad_y = max(2, int((fy2 - fy1) * 0.06))
                            px1_pad = max(0, fx1 - fb_pad_x)
                            py1_pad = max(0, fy1 - fb_pad_y)
                            px2_pad = min(w, fx2 + fb_pad_x)
                            py2_pad = min(h, fy2 + fb_pad_y)
                            plate_dict = {
                                "bbox": [int(fx1), int(fy1), int(fx2), int(fy2)],
                                "confidence": round(best_plate["conf"], 3),
                                "crop": frame[cy1:cy2, cx1:cx2],
                                "padded_crop": frame[py1_pad:py2_pad, px1_pad:px2_pad],
                            }
                            plates.append(plate_dict)
                            matches.append({"vehicle": v, "plate": plate_dict})
            elif not detect_vehicles and detect_plates and self.plate_model is not None:
                if self.backend == "pytorch":
                    p_results = self.plate_model(
                        frame,
                        conf=conf_threshold,
                        imgsz=self.plate_imgsz,
                        device=self.torch_device,
                        verbose=False,
                    )
                else:
                    p_results = self.plate_model(
                        frame,
                        conf=conf_threshold,
                        imgsz=self.plate_imgsz,
                        verbose=False,
                    )
                for r in p_results:
                    for box in r.boxes:
                        conf = float(box.conf[0])
                        xyxy = box.xyxy[0].cpu().numpy().astype(int)
                        x1 = max(0, int(xyxy[0]))
                        y1 = max(0, int(xyxy[1]))
                        x2 = min(w, int(xyxy[2]))
                        y2 = min(h, int(xyxy[3]))
                        if x2 > x1 and y2 > y1:
                            plates.append({
                                "bbox": [int(x1), int(y1), int(x2), int(y2)],
                                "confidence": round(conf, 3),
                                "crop": frame[y1:y2, x1:x2],
                            })
            elif detect_plates:
                # Nếu chưa nạp model biển số riêng, heuristic tìm vùng dưới đầu xe
                for v in vehicles:
                    vx1, vy1, vx2, vy2 = v["bbox"]
                    vw = vx2 - vx1
                    vh = vy2 - vy1
                    px1 = int(vx1 + vw * 0.30)
                    px2 = int(vx1 + vw * 0.70)
                    py1 = int(vy1 + vh * 0.65)
                    py2 = int(vy1 + vh * 0.90)
                    plates.append({
                        "bbox": [int(px1), int(py1), int(px2), int(py2)],
                        "confidence": 0.85,
                        "crop": frame[py1:py2, px1:px2]
                    })
                matches = self.associate_plate_to_vehicle(vehicles, plates)

        except Exception as exc:
            # KHÔNG nuốt lỗi inference: nổi lên process_frame() để bộ đếm lỗi liên tiếp xử lý.
            logger.error("[Detector] Lỗi suy luận trên khung hình: %s", exc, exc_info=True)
            raise

        return {"vehicles": vehicles, "plates": plates, "matches": matches}

    @staticmethod
    def _suppress_overlapping_vehicles(
        vehicles: List[Dict],
        iou_thresh: float = 0.55,
        contain_thresh: float = 0.82,
    ) -> List[Dict]:
        """Khử trùng lặp box phương tiện liên lớp (VD: car và minibus_16 cùng bao 1 xe)."""
        if len(vehicles) <= 1:
            return vehicles

        ordered = sorted(vehicles, key=lambda item: float(item.get("confidence", 0.0)), reverse=True)
        keep = [True] * len(ordered)

        def _box_area(box: List[int]) -> float:
            return float(max(0, box[2] - box[0]) * max(0, box[3] - box[1]))

        for i in range(len(ordered)):
            if not keep[i]:
                continue
            box_i = ordered[i]["bbox"]
            area_i = _box_area(box_i)
            conf_i = float(ordered[i].get("confidence", 0.0))

            for j in range(i + 1, len(ordered)):
                if not keep[j]:
                    continue
                box_j = ordered[j]["bbox"]
                area_j = _box_area(box_j)
                conf_j = float(ordered[j].get("confidence", 0.0))

                x_a = max(box_i[0], box_j[0])
                y_a = max(box_i[1], box_j[1])
                x_b = min(box_i[2], box_j[2])
                y_b = min(box_i[3], box_j[3])
                inter = float(max(0, x_b - x_a) * max(0, y_b - y_a))
                if inter <= 0:
                    continue

                iou = inter / float(area_i + area_j - inter + 1e-6)
                containment = inter / float(min(area_i, area_j) + 1e-6)
                if iou >= iou_thresh or containment >= contain_thresh:
                    # Ưu tiên giữ box lớn hơn nếu confidence không thua kém quá 0.12 (trọn vẹn đầu xe)
                    if area_j > area_i and conf_j >= (conf_i - 0.12):
                        keep[i] = False
                        break
                    if area_i >= area_j and conf_i >= (conf_j - 0.12):
                        keep[j] = False
                    elif conf_i >= conf_j:
                        keep[j] = False
                    else:
                        keep[i] = False
                        break

        return [v for idx, v in enumerate(ordered) if keep[idx]]

    @staticmethod
    def associate_plate_to_vehicle(vehicles: List[Dict], plates: List[Dict]) -> List[Dict]:
        """
        Ghép cặp biển số vào phương tiện: Biển số phải nằm bên trong vùng bounding box của xe.
        """
        matches = []
        for plate in plates:
            px1, py1, px2, py2 = plate["bbox"]
            p_center_x = (px1 + px2) / 2
            p_center_y = (py1 + py2) / 2

            best_vehicle = None
            for v in vehicles:
                vx1, vy1, vx2, vy2 = v["bbox"]
                if vx1 <= p_center_x <= vx2 and vy1 <= p_center_y <= vy2:
                    best_vehicle = v
                    break

            if best_vehicle is not None:
                matches.append({
                    "vehicle": best_vehicle,
                    "plate": plate
                })

        return matches
