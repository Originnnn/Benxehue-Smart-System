#!/usr/bin/env python3
"""
Evaluation and Benchmark Script for YOLOv8 Vehicle & Plate Detection
====================================================================
Đồ án Tốt nghiệp: Hệ thống bến xe thông minh kết hợp RFID và Thị giác máy tính
Sinh viên: Võ Văn Hưng (22IT126 - VKU)

Chức năng:
1. Đánh giá độc lập trên tập Test/Val ĐÃ CÓ NHÃN (không dùng tập chưa gán nhãn).
2. Fail-fast trung thực: thiếu weights / thiếu ultralytics / thiếu metric key => raise,
   TUYỆT ĐỐI không rơi về model generic hay bịa số liệu.
3. Ghi raw JSON kèm SHA-256 file weights, split, số ảnh/label thực tế, timestamp
   (phục vụ đối chứng Chương 4 luận văn).
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import argparse
import hashlib
import json
import logging
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("EvaluateYOLO")

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def parse_args():
    parser = argparse.ArgumentParser(description="Đánh giá mô hình YOLOv8 trên tập Test/Val có nhãn")
    parser.add_argument(
        "--weights",
        type=str,
        default="ai_service/weights/best_base.pt",
        help="Đường dẫn file trọng số (.pt / .onnx). BẮT BUỘC tồn tại."
    )
    parser.add_argument(
        "--data",
        type=str,
        default="datasets/vietnam_plates/data.yaml",
        help="Đường dẫn file cấu hình dataset"
    )
    parser.add_argument(
        "--split",
        type=str,
        default="test",
        help="Tập dữ liệu đánh giá ('test' hoặc 'val')"
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.45,
        help="Ngưỡng tự tin (confidence threshold)"
    )
    parser.add_argument(
        "--iou",
        type=float,
        default=0.50,
        help="Ngưỡng IoU cho NMS"
    )
    parser.add_argument(
        "--out-json",
        type=str,
        default=None,
        help="Ghi metrics đo thật ra file JSON (kèm SHA-256 weights, split, số ảnh/label)"
    )
    return parser.parse_args()


def sha256_of_file(path: str) -> str:
    """SHA-256 của file; fail-fast nếu không đọc được (không báo cáo metric mồ côi)."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"[EvaluateYOLO] Không tìm thấy file: {path}")
    digest = hashlib.sha256()
    with open(file_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_metric(results_dict: Dict[str, Any], key: str, source: str = "val") -> float:
    """Lấy metric BẮT BUỘC; thiếu key => RuntimeError (không bịa số liệu)."""
    if not isinstance(results_dict, dict) or key not in results_dict:
        available = sorted(results_dict.keys()) if isinstance(results_dict, dict) else results_dict
        raise RuntimeError(
            f"[EvaluateYOLO] Kết quả {source} thiếu metric bắt buộc '{key}'. "
            f"Các key hiện có: {available!r}"
        )
    return float(results_dict[key])


def _parse_dataset_yaml(data_path: Path) -> Dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("[EvaluateYOLO] Thiếu PyYAML để đọc data.yaml.") from exc
    try:
        cfg = yaml.safe_load(data_path.read_text(encoding="utf-8", errors="ignore"))
    except Exception as exc:
        raise RuntimeError(f"[EvaluateYOLO] Không đọc được data.yaml {data_path}: {exc}") from exc
    if not isinstance(cfg, dict):
        raise RuntimeError(f"[EvaluateYOLO] data.yaml không hợp lệ: {data_path}")
    return cfg


def _resolve_dataset_root(data_path: Path, cfg: Dict[str, Any]) -> Path:
    """Xác định thư mục gốc dataset thật trên đĩa.

    data.yaml trong repo có thể ghi 'path:' sai encoding tuyệt đối; ưu tiên thư mục
    chứa 'images/' tồn tại thực tế (cạnh data.yaml hoặc theo path nếu đúng).
    """
    candidates = []
    raw_path = cfg.get("path")
    if raw_path:
        candidates.append(Path(str(raw_path)))
    candidates.append(data_path.parent)
    for candidate in candidates:
        try:
            if (candidate / "images").is_dir():
                return candidate.resolve()
        except OSError:
            continue
    raise RuntimeError(
        f"[EvaluateYOLO] Không tìm thấy thư mục 'images/' của dataset. "
        f"Đã thử: {[str(c) for c in candidates]}"
    )


def _count_split_samples(root: Path, cfg: Dict[str, Any], split: str) -> Dict[str, Any]:
    split_rel = cfg.get(split)
    if not split_rel:
        raise RuntimeError(f"[EvaluateYOLO] data.yaml không khai báo split '{split}'.")
    images_dir = root / str(split_rel)
    labels_rel = str(split_rel).replace("images", "labels", 1)
    labels_dir = root / labels_rel
    if not images_dir.is_dir():
        raise RuntimeError(f"[EvaluateYOLO] Không thấy thư mục ảnh của split '{split}': {images_dir}")
    images = sum(
        1 for p in images_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )
    labels = sum(1 for p in labels_dir.rglob("*.txt")) if labels_dir.is_dir() else 0
    if images == 0:
        raise RuntimeError(f"[EvaluateYOLO] Split '{split}' không có ảnh nào: {images_dir}")
    return {
        "split": split,
        "images": images,
        "labels": labels,
        "images_dir": str(images_dir),
        "labels_dir": str(labels_dir),
    }


def _prepare_dataset_yaml(data_path: Path, cfg: Dict[str, Any], root: Path) -> Path:
    """Ghi bản data.yaml đã sửa 'path' đúng thực tế vào thư mục tạm cho Ultralytics."""
    import yaml

    tmp_dir = Path(tempfile.mkdtemp(prefix="alpr_eval_"))
    merged = dict(cfg)
    merged["path"] = str(root)
    out_path = tmp_dir / "data.yaml"
    out_path.write_text(
        yaml.safe_dump(merged, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return out_path


def run_evaluation(args) -> Dict[str, Any]:
    logger.info("=" * 70)
    logger.info("📊 BẮT ĐẦU ĐÁNH GIÁ MÔ HÌNH TRÊN TẬP DỮ LIỆU CÓ NHÃN")
    logger.info(f"- Weights: {args.weights}")
    logger.info(f"- Dataset: {args.data} (Split: {args.split})")
    logger.info(f"- Conf Threshold: {args.conf} | IoU: {args.iou}")
    logger.info("=" * 70)

    weights_path = Path(args.weights)
    if not weights_path.is_file():
        raise FileNotFoundError(
            f"[EvaluateYOLO] Không tìm thấy weights '{args.weights}'. "
            "Không fallback về yolov8n.pt generic — hãy truyền đúng checkpoint cần đánh giá."
        )
    data_path = Path(args.data)
    if not data_path.is_file():
        raise FileNotFoundError(f"[EvaluateYOLO] Không tìm thấy data.yaml '{args.data}'.")

    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise RuntimeError(
            "[EvaluateYOLO] Không import được 'ultralytics'. Cài requirements trước khi đánh giá."
        ) from exc

    cfg = _parse_dataset_yaml(data_path)
    root = _resolve_dataset_root(data_path, cfg)
    counts = _count_split_samples(root, cfg, args.split)
    tmp_yaml = _prepare_dataset_yaml(data_path, cfg, root)

    try:
        model = YOLO(str(weights_path))
        results = model.val(
            data=str(tmp_yaml),
            split=args.split,
            conf=args.conf,
            iou=args.iou,
            save_json=False,
            verbose=True,
        )
        results_dict = getattr(results, "results_dict", None)
        if not isinstance(results_dict, dict) or not results_dict:
            raise RuntimeError(
                "[EvaluateYOLO] Ultralytics không trả về results_dict — không thể báo cáo metric."
            )
        precision = require_metric(results_dict, "metrics/precision(B)")
        recall = require_metric(results_dict, "metrics/recall(B)")
        map50 = require_metric(results_dict, "metrics/mAP50(B)")
        map50_95 = require_metric(results_dict, "metrics/mAP50-95(B)")
        speed = getattr(results, "speed", None)
        if not isinstance(speed, dict) or not speed:
            raise RuntimeError("[EvaluateYOLO] Ultralytics không trả về speed (ms/ảnh).")
        inference_ms = require_metric(speed, "inference", source="speed")
    finally:
        shutil.rmtree(tmp_yaml.parent, ignore_errors=True)

    names = cfg.get("names")
    payload: Dict[str, Any] = {
        "weights": str(weights_path),
        "weights_sha256": sha256_of_file(str(weights_path)),
        "dataset": str(data_path),
        "dataset_root": str(root),
        "split": args.split,
        "samples": counts,
        "conf": float(args.conf),
        "iou": float(args.iou),
        "classes": names,
        "metrics": {
            "precision": precision,
            "recall": recall,
            "map50": map50,
            "map50_95": map50_95,
        },
        "speed_ms": {str(k): float(v) for k, v in speed.items() if isinstance(v, (int, float))},
        "inference_time_ms": inference_ms,
        "timestamp": __import__("datetime").datetime.now().isoformat(),
    }

    if args.out_json:
        out_path = Path(args.out_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"Đã ghi metrics đo thật: {out_path}")

    print("\n" + "=" * 70)
    print(f"🎯 KẾT QUẢ ĐÁNH GIÁ TRÊN TẬP {args.split.upper()} (weights={weights_path.name}):")
    print(f"- Ảnh/label thực tế: {counts['images']}/{counts['labels']}")
    print(f"- Precision: {precision * 100:.2f}%")
    print(f"- Recall:    {recall * 100:.2f}%")
    print(f"- mAP@0.5:   {map50 * 100:.2f}%")
    print(f"- mAP@0.5:0.95: {map50_95 * 100:.2f}%")
    print(f"- Inference: {inference_ms:.2f} ms/ảnh (CPU/GPU tuỳ môi trường)")
    print("=" * 70 + "\n")
    return payload


if __name__ == "__main__":
    args = parse_args()
    try:
        run_evaluation(args)
    except (FileNotFoundError, RuntimeError) as exc:
        logger.error(str(exc))
        sys.exit(2)
