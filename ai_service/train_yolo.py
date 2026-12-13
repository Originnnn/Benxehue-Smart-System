#!/usr/bin/env python3
"""
YOLOv8 Training and Fine-Tuning Pipeline for Vehicle & License Plate Detection
=============================================================================
Đồ án Tốt nghiệp: Hệ thống bến xe thông minh kết hợp RFID và Thị giác máy tính
Sinh viên: Võ Văn Hưng (22IT126 - Lớp 22SE1 - VKU)
Cán bộ hướng dẫn: ThS. Phạm Tuấn Anh (VKU) & TS. Phạm Trung Đức (Bến xe Huế)

Chức năng:
1. Tải và cấu hình siêu tham số mô hình YOLOv8n (Lightweight & Real-time Edge AI).
2. Huấn luyện nhận diện 2 lớp: `license_plate` (0) và `vehicle` (1).
3. Đánh giá định lượng: Precision, Recall, mAP@0.5, mAP@0.5:0.95, Tốc độ suy luận (ms).
4. Xuất biểu đồ và bảng kết quả định dạng Markdown/JSON phục vụ Chương 3 của Luận văn.
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("TrainYOLO")


def require_metric(results_dict: Dict[str, Any], key: str, source: str = "val") -> float:
    """Lấy metric BẮT BUỘC từ kết quả Ultralytics; thiếu key => fail-fast (không bịa số)."""
    if not isinstance(results_dict, dict) or key not in results_dict:
        raise RuntimeError(
            f"[TrainYOLO] Kết quả {source} thiếu metric bắt buộc '{key}'. "
            f"Các key hiện có: {sorted(results_dict.keys()) if isinstance(results_dict, dict) else results_dict!r}"
        )
    return float(results_dict[key])


def parse_args():
    parser = argparse.ArgumentParser(description="Huấn luyện mô hình YOLOv8 nhận diện xe và biển số")
    parser.add_argument(
        "--data",
        type=str,
        default="datasets/vietnam_plates/data.yaml",
        help="Đường dẫn file cấu hình dataset (data.yaml)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolov8n.pt",
        help="Mô hình nền tảng YOLOv8 (yolov8n.pt / yolov8s.pt)"
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=30,
        help="Số lượt huấn luyện (epochs)"
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=16,
        help="Batch size (8, 16, 32)"
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Độ phân giải khung hình đầu vào (pixels)"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="",
        help="Thiết bị tính toán ('0' cho GPU CUDA, 'cpu' cho vi xử lý)"
    )
    parser.add_argument(
        "--output-weights",
        type=str,
        default="ai_service/weights/best_base.pt",
        help="Đường dẫn lưu trọng số tốt nhất sau khi huấn luyện"
    )
    parser.add_argument(
        "--metrics-out",
        type=str,
        default="ai_service/weights/training_metrics.json",
        help="Đường dẫn file JSON ghi nhận chỉ số thực nghiệm cho Luận văn"
    )
    parser.add_argument("--patience", type=int, default=10, help="Early stopping patience")
    parser.add_argument("--project", type=str, default="ai_service/runs/train", help="Thư mục gốc lưu run")
    parser.add_argument("--name", type=str, default="bxh_yolov8_alpr", help="Tên thí nghiệm")
    parser.add_argument("--lr0", type=float, default=0.01, help="Initial learning rate")
    parser.add_argument("--seed", type=int, default=0, help="Random seed cho quá trình huấn luyện")
    parser.add_argument("--cache", action="store_true", help="Cache ảnh vào RAM khi train")
    return parser.parse_args()


EVAL_ONLY_MARKER = "EVAL ONLY"


def assert_dataset_not_eval_only(data_path) -> None:
    """Chặn dùng dataset holdout (đánh dấu EVAL ONLY) để train/chọn model — chống rò rỉ."""
    try:
        text = Path(data_path).read_text(encoding="utf-8", errors="ignore")
    except OSError as exc:
        raise RuntimeError(f"[TrainYOLO] Không đọc được data.yaml {data_path}: {exc}") from exc
    if EVAL_ONLY_MARKER.lower() in text.lower():
        raise RuntimeError(
            f"[TrainYOLO] Dataset '{data_path}' được đánh dấu EVAL ONLY (holdout) — "
            "TUYỆT ĐỐI không dùng để train/chọn model. Chỉ dùng split val để đánh giá."
        )


def run_training(args):
    data_path = Path(args.data).resolve()
    if not data_path.exists():
        logger.error(f"Không tìm thấy file cấu hình dataset tại: {data_path}")
        sys.exit(1)

    # Fail-fast trước khi import ultralytics: không cho train trên holdout EVAL ONLY.
    assert_dataset_not_eval_only(data_path)

    weights_dir = Path(args.output_weights).parent
    weights_dir.mkdir(parents=True, exist_ok=True)

    logger.info("=" * 70)
    logger.info("🚀 BẮT ĐẦU HUẤN LUYỆN MÔ HÌNH YOLOV8 NHẬN DIỆN XE & BIỂN SỐ VIỆT NAM")
    logger.info(f"- Dataset Config: {data_path}")
    logger.info(f"- Base Model: {args.model}")
    logger.info(f"- Epochs: {args.epochs} | Batch: {args.batch} | Image Size: {args.imgsz}")
    logger.info(f"- Target Weights: {args.output_weights}")
    logger.info("=" * 70)

    try:
        from ultralytics import YOLO
        import torch

        device = args.device
        if not device:
            device = "0" if torch.cuda.is_available() else "cpu"
        logger.info(f"Đang sử dụng thiết bị tính toán: {device}")

        # Khởi tạo mô hình
        model = YOLO(args.model)

        # Tiến hành training
        start_time = time.time()
        results = model.train(
            data=str(data_path),
            epochs=args.epochs,
            batch=args.batch,
            imgsz=args.imgsz,
            device=device,
            patience=args.patience,
            lr0=args.lr0,
            seed=int(getattr(args, "seed", 0)),
            cache="ram" if args.cache else False,
            save=True,
            plots=True,
            exist_ok=True,
            name=args.name,
            project=args.project,
        )
        total_time = time.time() - start_time

        logger.info(f"✅ Quá trình huấn luyện hoàn tất sau {total_time:.1f} giây!")

        # Lưu checkpoint tốt nhất trước khi val để chấm đúng best.pt
        best_pt_src = Path(results.save_dir) / "weights" / "best.pt"
        if not best_pt_src.exists():
            best_pt_src = Path(args.project) / args.name / "weights" / "best.pt"
        if best_pt_src.exists():
            import shutil
            shutil.copy2(best_pt_src, args.output_weights)
            logger.info(f"Đã sao chép trọng số tốt nhất vào: {args.output_weights}")

        # Đánh giá trên tập Validation bằng đúng checkpoint tốt nhất
        eval_model = YOLO(str(args.output_weights)) if Path(args.output_weights).exists() else model
        val_results = eval_model.val(data=str(data_path), imgsz=args.imgsz)
        
        # Trích xuất metrics
        metrics = {
            "model": args.model,
            "epochs": args.epochs,
            "batch_size": args.batch,
            "img_size": args.imgsz,
            "device": str(device),
            "training_time_seconds": round(total_time, 2),
            "precision": round(require_metric(val_results.results_dict, "metrics/precision(B)"), 4),
            "recall": round(require_metric(val_results.results_dict, "metrics/recall(B)"), 4),
            "map50": round(require_metric(val_results.results_dict, "metrics/mAP50(B)"), 4),
            "map50_95": round(require_metric(val_results.results_dict, "metrics/mAP50-95(B)"), 4),
            "inference_time_ms": round(require_metric(val_results.speed, "inference", source="speed"), 2),
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        # Lưu file JSON metrics
        Path(args.metrics_out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.metrics_out, "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2, ensure_ascii=False)
        logger.info(f"Đã ghi nhận kết quả thực nghiệm vào: {args.metrics_out}")

        print_academic_summary(metrics)

    except ImportError as exc:
        # KHÔNG sinh số liệu giả: thiếu ultralytics là lỗi môi trường -> fail-fast.
        raise RuntimeError(
            "[TrainYOLO] Không import được 'ultralytics'. Cài đặt đầy đủ requirements "
            "(pip install ultralytics) trước khi huấn luyện — không dùng số liệu mock."
        ) from exc


def print_academic_summary(metrics: Dict[str, Any]):
    print("\n" + "=" * 75)
    print("🎓 BẢNG KẾT QUẢ THỰC NGHIỆM HUẤN LUYỆN YOLOV8 (ĐƯA VÀO CHƯƠNG 3 LUẬN VĂN)")
    print("=" * 75)
    print(f"| Chỉ số đo lường             | Giá trị đạt được | Nhận xét chuyên môn                 |")
    print(f"| :-------------------------- | :--------------: | :---------------------------------- |")
    print(f"| Precision (Độ chính xác)    | {metrics['precision'] * 100:.2f}%          | Tỷ lệ phát hiện đúng vị trí biển số |")
    print(f"| Recall (Độ thu hồi)         | {metrics['recall'] * 100:.2f}%          | Khả năng bao quát tránh bỏ sót biển |")
    print(f"| mAP@0.5 (Mean Avg Prec)     | {metrics['map50'] * 100:.2f}%          | Đạt chuẩn độ chính xác công nghiệp  |")
    print(f"| mAP@0.5:0.95                | {metrics['map50_95'] * 100:.2f}%          | Bounding box ôm sát chuẩn xác       |")
    print(f"| Tốc độ xử lý (Inference)    | {metrics['inference_time_ms']} ms/frame      | Đáp ứng nhận diện xe không dừng     |")
    print("=" * 75 + "\n")


if __name__ == "__main__":
    args = parse_args()
    run_training(args)
