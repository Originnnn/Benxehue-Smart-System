"""
VIETNAMESE LPRNET TRAINING & EXPORT SCRIPT
=========================================
Huấn luyện mạng nơ-ron nhận diện biển số xe LPRNet trên tập dữ liệu biển số Việt Nam:
- Tạo mẫu ảnh tổng hợp (Synthetic Data Generator) mô phỏng chính xác phông chữ dập nổi TCVN.
- Bao gồm đầy đủ Biển vàng kinh doanh vận tải (Bến xe Huế) & Biển trắng cá nhân.
- Tự động lưu mô hình PyTorch (.pth) và xuất ONNX Runtime (.onnx).
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""

import os
import sys
import random
import time
from pathlib import Path
import cv2
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from lprnet import LPRNet, CHARS, CHARS_DICT, BLANK_IDX, NUM_CLASSES, LPRNetRecognizer

# 63 Mã tỉnh thành Việt Nam
PROVINCES = [
    "11", "12", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23",
    "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35",
    "36", "37", "38", "43", "47", "48", "49", "50", "51", "52", "53", "54",
    "55", "56", "57", "58", "59", "60", "61", "62", "63", "64", "65", "66",
    "67", "68", "69", "70", "71", "72", "73", "74", "75", "76", "77", "78",
    "79", "81", "82", "83", "84", "85", "86", "88", "89", "90", "92", "93",
    "94", "95", "97", "98", "99"
]
SERIES_LETTERS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'K', 'L', 'M', 'N', 'P', 'S', 'T', 'U', 'V', 'X', 'Y', 'Z']


class SyntheticPlateGenerator:
    """Tạo ảnh biển số xe giả lập cực kỳ chân thực phục vụ huấn luyện."""

    @staticmethod
    def generate_random_plate_text() -> str:
        """Sinh chuỗi biển số hợp lệ (VD: 75B-012.34, 43A-123.45, 29B-999.99)."""
        prov = random.choice(PROVINCES)
        ser = random.choice(SERIES_LETTERS)
        # 80% là biển 5 số, 20% là biển 4 số
        if random.random() < 0.8:
            digits = f"{random.randint(0, 999):03d}.{random.randint(0, 99):02d}"
        else:
            digits = f"{random.randint(0, 9999):04d}"

        r = random.random()
        if r < 0.5:
            return f"{prov}{ser}-{digits}"
        elif r < 0.8:
            return f"{prov}{ser} {digits}"
        else:
            return f"{prov}{ser}{digits.replace('.', '')}"

    @classmethod
    def render_plate_image(cls, text: str, width: int = 128, height: int = 32) -> np.ndarray:
        """Vẽ ảnh biển số chuẩn hóa kích thước (128x32)."""
        # 60% biển vàng (xe khách/xe tải bến xe), 40% biển trắng
        is_yellow = random.random() < 0.60
        if is_yellow:
            bg_b = random.randint(20, 50)
            bg_g = random.randint(180, 215)
            bg_r = random.randint(235, 255)
        else:
            bg_val = random.randint(225, 255)
            bg_b, bg_g, bg_r = bg_val, bg_val, bg_val

        img = np.full((height, width, 3), (bg_b, bg_g, bg_r), dtype=np.uint8)

        # Màu chữ: Đen mờ dập nổi (0-40)
        fg_val = random.randint(10, 45)
        fg_color = (fg_val, fg_val, fg_val)

        # Font chữ nét đậm mô phỏng biển dập nổi
        fonts = [
            cv2.FONT_HERSHEY_SIMPLEX,
            cv2.FONT_HERSHEY_DUPLEX,
        ]
        font = random.choice(fonts)
        scale = random.uniform(0.68, 0.78)
        thickness = random.choice([2, 2, 2, 3])

        (tw, th), baseline = cv2.getTextSize(text, font, scale, thickness)
        tx = max(4, (width - tw) // 2 + random.randint(-3, 3))
        ty = max(20, (height + th) // 2 + random.randint(-2, 2))

        cv2.putText(img, text, (tx, ty), font, scale, fg_color, thickness, cv2.LINE_AA)

        # 1. Thêm nhiễu nhẹ
        if random.random() < 0.4:
            noise = np.random.normal(0, random.uniform(2, 6), img.shape).astype(np.int16)
            img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

        # 2. Làm mờ nhẹ
        if random.random() < 0.3:
            img = cv2.GaussianBlur(img, (3, 3), 0)

        return img


class InMemoryPlateDataset(Dataset):
    """Dataset nạp sẵn toàn bộ tensor vào RAM để tối ưu tốc độ huấn luyện trên CPU."""

    def __init__(self, num_samples: int = 1200):
        print(f"[DATASET] Đang tiền sinh {num_samples} ảnh mẫu biển số xe Việt Nam vào RAM...", flush=True)
        t0 = time.time()
        self.images = []
        self.targets = []
        self.texts = []

        for _ in range(num_samples):
            raw_text = SyntheticPlateGenerator.generate_random_plate_text()
            clean_target = raw_text.replace(" ", "").replace(".", "")
            target_indices = [CHARS_DICT[c] for c in clean_target if c in CHARS_DICT]
            if len(target_indices) >= 5:
                img = SyntheticPlateGenerator.render_plate_image(raw_text)
                tensor_img = LPRNetRecognizer.preprocess_image(img)
                self.images.append(torch.from_numpy(tensor_img))
                self.targets.append(torch.tensor(target_indices, dtype=torch.long))
                self.texts.append(clean_target)

        print(f"[DATASET] Đã tạo xong {len(self.images)} mẫu trong {time.time()-t0:.1f}s!", flush=True)

    def __len__(self) -> int:
        return len(self.images)

    def __getitem__(self, idx: int):
        return self.images[idx], self.targets[idx], self.texts[idx]


def collate_fn(batch):
    images = torch.stack([item[0] for item in batch], dim=0)
    targets = [item[1] for item in batch]
    texts = [item[2] for item in batch]

    target_lengths = torch.tensor([len(t) for t in targets], dtype=torch.long)
    flat_targets = torch.cat(targets, dim=0)
    return images, flat_targets, target_lengths, texts


def train_lprnet(
    epochs: int = 15,
    batch_size: int = 64,
    lr: float = 0.002,
    dataset_size: int = 1200,
    device: str = "cpu"
):
    print("=" * 65, flush=True)
    print("  HUẤN LUYỆN MÔ HÌNH NHẬN DIỆN BIỂN SỐ VIỆT NAM (LPRNET-VN)", flush=True)
    print("=" * 65, flush=True)
    dev = torch.device(device if torch.cuda.is_available() and device == "cuda" else "cpu")
    print(f"[DEVICE] Thiết bị tính toán: {dev}", flush=True)

    dataset = InMemoryPlateDataset(num_samples=dataset_size)
    dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True, collate_fn=collate_fn)

    model = LPRNet(num_classes=NUM_CLASSES).to(dev)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-5)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    ctc_loss_fn = nn.CTCLoss(blank=BLANK_IDX, reduction='mean', zero_infinity=True)

    start_time = time.time()
    for ep in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        correct_count = 0
        total_count = 0

        for imgs, targets, target_lens, raw_texts in dataloader:
            imgs = imgs.to(dev)
            targets = targets.to(dev)

            optimizer.zero_grad()
            logits = model(imgs)  # [W=62, N, NUM_CLASSES]
            log_probs = logits.log_softmax(2)

            input_lens = torch.full((imgs.size(0),), logits.size(0), dtype=torch.long, device=dev)
            loss = ctc_loss_fn(log_probs, targets, input_lens, target_lens)

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optimizer.step()

            total_loss += loss.item()

            # Đánh giá Accuracy
            with torch.no_grad():
                preds_np = logits.permute(1, 0, 2).cpu().numpy()  # [N, W, NUM_CLASSES]
                for p_logits, true_text in zip(preds_np, raw_texts):
                    pred_text, _ = LPRNetRecognizer.ctc_decode(p_logits)
                    p_clean = pred_text.replace("-", "")
                    t_clean = true_text.replace("-", "")
                    if p_clean == t_clean:
                        correct_count += 1
                    total_count += 1

        scheduler.step()
        avg_loss = total_loss / len(dataloader)
        acc = (correct_count / max(1, total_count)) * 100.0
        print(f"Epoch [{ep:02d}/{epochs:02d}] - Loss: {avg_loss:.4f} | Accuracy: {acc:.1f}% | LR: {scheduler.get_last_lr()[0]:.6f}", flush=True)

    total_duration = time.time() - start_time
    print(f"\n[HOÀN TẤT] Thời gian huấn luyện: {total_duration:.1f} giây", flush=True)

    # 1. Lưu trọng số PyTorch (.pth)
    weights_dir = Path(__file__).parent / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    pth_path = weights_dir / "lprnet_vn.pth"
    torch.save(model.state_dict(), str(pth_path))
    print(f"[SAVE] Đã lưu trọng số PyTorch tại: {pth_path}", flush=True)

    # 2. Xuất sang ONNX Runtime (.onnx)
    onnx_path = weights_dir / "lprnet_vn.onnx"
    dummy_input = torch.randn(1, 3, 32, 128, device=dev)
    try:
        torch.onnx.export(
            model,
            dummy_input,
            str(onnx_path),
            input_names=["input"],
            output_names=["output"],
            dynamic_axes={"input": {0: "batch_size"}, "output": {1: "batch_size"}},
            opset_version=14
        )
        print(f"[SAVE] Đã xuất mô hình ONNX Runtime tại: {onnx_path} ({onnx_path.stat().st_size / 1024:.1f} KB)", flush=True)
    except Exception as e:
        print(f"[ONNX EXPORT WARNING] {e}", flush=True)


if __name__ == "__main__":
    train_lprnet(epochs=15, batch_size=64, lr=0.002, dataset_size=1200, device="cpu")
