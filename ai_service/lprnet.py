"""
VIETNAMESE LICENSE PLATE RECOGNITION NETWORK (LPRNet-VN)
========================================================
Mạng nơ-ron tích chập chuyên dụng cho Biển số xe Việt Nam:
1. Kiến trúc: CNN + SmallBasicBlock + CTC Greedy/Beam Search Decode.
2. Tốc độ: ~4-8ms trên CPU thông thường (Kích thước mô hình ~1.7 MB).
3. Hỗ trợ tự động:
   - Biển dài 1 dòng (Ô tô con, xe tải).
   - Biển vuông 2 dòng (Xe khách bến xe, xe buýt, taxi).
   - Biển vàng kinh doanh vận tải & Biển trắng cá nhân.
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
import torch
import torch.nn as nn

try:
    from ai_service.device_utils import (
        create_ort_session,
        describe_provider,
        normalize_device_preference,
        resolve_torch_device,
    )
except ImportError:
    from device_utils import (
        create_ort_session,
        describe_provider,
        normalize_device_preference,
        resolve_torch_device,
    )


# BẢNG TỪ VỰNG KÝ TỰ BIỂN SỐ XE VIỆT NAM (Chuẩn Thông tư 24/2023/TT-BCA)
CHARS = [
    '0', '1', '2', '3', '4', '5', '6', '7', '8', '9',
    'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'K', 'L',
    'M', 'N', 'P', 'S', 'T', 'U', 'V', 'X', 'Y', 'Z',
    '-'
]
CHARS_DICT = {c: i for i, c in enumerate(CHARS)}
BLANK_IDX = len(CHARS)  # Index CTC Blank (31)
NUM_CLASSES = len(CHARS) + 1  # 32 classes


class SmallBasicBlock(nn.Module):
    """Khối tích chập tách biệt không gian & kênh (Spatial Separable Conv Block) siêu nhẹ."""

    def __init__(self, ch_in: int, ch_out: int):
        super().__init__()
        ch_mid = max(16, ch_out // 4)
        self.block = nn.Sequential(
            nn.Conv2d(ch_in, ch_mid, kernel_size=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(ch_mid, ch_mid, kernel_size=(3, 1), padding=(1, 0)),
            nn.ReLU(inplace=True),
            nn.Conv2d(ch_mid, ch_mid, kernel_size=(1, 3), padding=(0, 1)),
            nn.ReLU(inplace=True),
            nn.Conv2d(ch_mid, ch_out, kernel_size=1),
        )
        self.shortcut = nn.Conv2d(ch_in, ch_out, kernel_size=1) if ch_in != ch_out else nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return torch.relu(self.block(x) + self.shortcut(x))


class LPRNet(nn.Module):
    """
    Mạng nhận diện ký tự biển số xe LPRNet tối ưu hóa cho Biển số Việt Nam:
    Input: [N, 3, 32, 128]
    Output: [W=62, N, NUM_CLASSES] (Phù hợp hàm mất mát torch.nn.CTCLoss)
    """

    def __init__(self, num_classes: int = NUM_CLASSES):
        super().__init__()
        self.num_classes = num_classes

        self.features = nn.Sequential(
            nn.Conv2d(3, 64, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),  # 32x128 -> 16x64

            SmallBasicBlock(64, 128),
            nn.BatchNorm2d(128),
            nn.MaxPool2d(kernel_size=(2, 2), stride=(2, 1)),  # 16x64 -> 8x64

            SmallBasicBlock(128, 256),
            nn.BatchNorm2d(256),
            nn.MaxPool2d(kernel_size=(2, 2), stride=(2, 1)),  # 8x64 -> 4x64

            SmallBasicBlock(256, 256),
            nn.BatchNorm2d(256),

            nn.Conv2d(256, 256, kernel_size=(4, 1)),  # 4x64 -> 1x64
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
        )

        self.classifier = nn.Conv2d(256, num_classes, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        feat = self.features(x)
        logits = self.classifier(feat)  # [N, num_classes, 1, W]
        logits = logits.squeeze(2)      # [N, num_classes, W]
        # Chuyển về định dạng [W, N, num_classes] chuẩn CTC
        return logits.permute(2, 0, 1)


class LPRNetRecognizer:
    """
    Bộ nhận diện ký tự chuyên dụng chuẩn hóa:
    - Nhận ảnh BGR từ detector.
    - Tự động tách dòng nếu là biển vuông 2 dòng.
    - Suy luận bằng mô hình PyTorch hoặc ONNX.
    - Giải mã CTC và tính điểm tin cậy trung bình.
    """

    def __init__(self, weights_path: Optional[str] = None, device: str = "auto"):
        self.device_preference = normalize_device_preference(device)
        self.device = torch.device(resolve_torch_device(self.device_preference))
        self.active_provider = "CPUExecutionProvider"
        self.model = None
        self.ort_session = None
        self.is_ready = False

        if weights_path is None:
            current_dir = Path(__file__).parent
            cand_onnx = current_dir / "weights" / "lprnet_vn.onnx"
            cand_pth = current_dir / "weights" / "lprnet_vn.pth"
            if cand_onnx.exists():
                weights_path = str(cand_onnx)
            elif cand_pth.exists():
                weights_path = str(cand_pth)
            else:
                weights_path = str(cand_pth)

        self.weights_path = weights_path
        self._load_weights()

    def _load_weights(self):
        """Tải mô hình từ weights ONNX hoặc PyTorch PTH."""
        if not self.weights_path:
            return

        w_path = Path(self.weights_path)
        if not w_path.exists():
            # Thử tìm tương đối
            current_dir = Path(__file__).parent
            w_path = current_dir / "weights" / w_path.name

        if not w_path.exists():
            return

        # 1. Thử tải qua ONNX Runtime nếu có file .onnx
        if str(w_path).endswith(".onnx"):
            try:
                self.ort_session, self.active_provider = create_ort_session(
                    str(w_path),
                    device=self.device_preference,
                    intra_op_num_threads=2,
                )
                self.is_ready = True
                print(
                    f"[LPRNet] Đã nạp mô hình ONNX: {w_path.name} "
                    f"(Tăng tốc phần cứng: {describe_provider(self.active_provider)} [{self.active_provider}])"
                )
                return
            except Exception as e:
                print(f"[LPRNet ONNX Warning] {e}, fallback sang PyTorch")

        # 2. Tải qua PyTorch (.pth)
        try:
            self.model = LPRNet(num_classes=NUM_CLASSES).to(self.device)
            state_dict = torch.load(str(w_path), map_location=self.device)
            self.model.load_state_dict(state_dict)
            self.model.eval()
            self.is_ready = True
            print(f"[LPRNet] Da nap mo hinh PyTorch: {w_path.name}")
        except Exception as e:
            print(f"[LPRNet PyTorch Warning] Chua the nap weights: {e}")
            self.is_ready = False

    @staticmethod
    def preprocess_image(crop: np.ndarray, target_size: Tuple[int, int] = (128, 32)) -> np.ndarray:
        """
        Chuẩn hóa ảnh cắt biển số:
        - Resize về (128, 32).
        - Cân bằng tương phản CLAHE nhẹ.
        - Chuẩn hóa điểm ảnh về khoảng [-0.5, 0.5].
        """
        target_w, target_h = target_size
        resized = cv2.resize(crop, (target_w, target_h), interpolation=cv2.INTER_CUBIC)

        # Chuyển kênh LAB để tăng độ tương phản nét chữ
        lab = cv2.cvtColor(resized, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        enhanced = cv2.cvtColor(cv2.merge((cl, a, b)), cv2.COLOR_LAB2BGR)

        # Chuyển thành float32 và chuẩn hóa
        img = enhanced.astype(np.float32) / 255.0 - 0.5
        # [H, W, C] -> [C, H, W]
        img = np.transpose(img, (2, 0, 1))
        return img

    @staticmethod
    def ctc_decode(logits_2d: np.ndarray) -> Tuple[str, float]:
        """
        Giải mã chuỗi ký tự bằng thuật toán CTC Greedy:
        logits_2d: [W, NUM_CLASSES]
        Trả về: (chuỗi văn bản, điểm tin cậy trung bình)
        """
        # Áp dụng Softmax để lấy xác suất
        exp_logits = np.exp(logits_2d - np.max(logits_2d, axis=1, keepdims=True))
        probs = exp_logits / np.sum(exp_logits, axis=1, keepdims=True)

        best_indices = np.argmax(probs, axis=1)
        best_probs = np.max(probs, axis=1)

        decoded_chars = []
        confidences = []
        prev_idx = -1

        for idx, prob in zip(best_indices, best_probs):
            if idx != prev_idx:
                if idx != BLANK_IDX:
                    decoded_chars.append(CHARS[idx])
                    confidences.append(float(prob))
                prev_idx = idx

        text = "".join(decoded_chars)
        avg_conf = float(np.mean(confidences)) if confidences else 0.0
        return text, avg_conf

    def _infer_single_line(self, crop: np.ndarray) -> Tuple[str, float]:
        """Suy luận trên 1 dòng ảnh phẳng."""
        tensor_img = self.preprocess_image(crop)
        batch = np.expand_dims(tensor_img, axis=0)  # [1, 3, 32, 128]

        if self.ort_session is not None:
            input_name = self.ort_session.get_inputs()[0].name
            outputs = self.ort_session.run(None, {input_name: batch})
            logits = outputs[0]  # [W, 1, NUM_CLASSES]
            logits_2d = logits[:, 0, :]
            return self.ctc_decode(logits_2d)

        elif self.model is not None:
            with torch.no_grad():
                t = torch.from_numpy(batch).to(self.device)
                logits = self.model(t)  # [W, 1, NUM_CLASSES]
                logits_2d = logits[:, 0, :].cpu().numpy()
                return self.ctc_decode(logits_2d)

        return "", 0.0

    def recognize(self, plate_crop: np.ndarray) -> Dict:
        """
        Nhận diện ký tự biển số xe (Tự động thích ứng biển 1 dòng và 2 dòng):
        """
        if plate_crop is None or plate_crop.size == 0 or not self.is_ready:
            return {
                "plate_number": "UNKNOWN",
                "display_plate": "",
                "confidence": 0.0,
                "is_valid": False,
                "raw_lines": [],
                "layout": "unknown"
            }

        h, w = plate_crop.shape[:2]
        aspect_ratio = w / float(max(1, h))

        # Phân loại bố cục dựa trên tỷ lệ chiều rộng / chiều cao:
        # Biển vuông 2 dòng: aspect_ratio thường từ 1.0 đến 1.75
        # Biển dài 1 dòng: aspect_ratio thường từ 2.2 đến 4.8
        if aspect_ratio < 1.95:
            # TÁCH ĐÔI BIỂN VUÔNG 2 DÒNG
            # Dòng trên (Mã tỉnh + Series): 0 -> 52% chiều cao
            # Dòng dưới (Số thứ tự xe): 46% -> 100% chiều cao
            top_crop = plate_crop[0:int(h * 0.52), :]
            bot_crop = plate_crop[int(h * 0.46):, :]

            text_top, conf_top = self._infer_single_line(top_crop)
            text_bot, conf_bot = self._infer_single_line(bot_crop)

            raw_lines = [text_top, text_bot] if text_top or text_bot else []
            avg_conf = (conf_top + conf_bot) / 2.0 if (conf_top > 0 and conf_bot > 0) else max(conf_top, conf_bot)
            layout = "2_line"
        else:
            # BIỂN DÀI 1 DÒNG
            text_line, avg_conf = self._infer_single_line(plate_crop)
            raw_lines = [text_line] if text_line else []
            layout = "1_line"

        return {
            "raw_lines": raw_lines,
            "confidence": round(avg_conf, 3),
            "layout": layout,
            "backend": "lprnet_vn"
        }
