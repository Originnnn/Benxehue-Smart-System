#!/usr/bin/env python3
"""
Tinh chỉnh Nhãn OCR Thật & Gộp Dataset Vehicle-Crop cho Cổng Bến xe Huế
=======================================================================
1. Cập nhật nhãn OCR cho các ca đã kiểm chứng trực quan (xe đổi seri B->F/H/E
   hoặc gõ nhầm số trong DB cũ) và tách các crop bị cắt mất ký tự sang `review_needed/`.
   Ghi đầy đủ nhật ký đối chiếu trước/sau tại `ocr/label_corrections_audit.csv`.
2. Chạy `yolov8n.onnx` cắt crop khung phương tiện (`vcrop`) từ các ảnh xe khách sạch
   để đồng nhất 100% miền đầu vào với `best_hue_gate` trong `detector.py`, xuất `yolo_vcrop/`.
3. Gộp `yolo_vcrop/` với dữ liệu thực địa camera Imou cổng (`yolo_plate_crop/` ngày
   + `yolo_plate_crop_night/` đêm) thành `yolo_merged_gate/` (giữ nguyên split train/val/test
   tách biệt hoàn toàn, không rò rỉ dữ liệu).
"""

# Bootstrap sys.path khi chạy trực tiếp từ scripts/ai_experiments/ (repo root + ai_service).
import sys as _sys
from pathlib import Path as _Path

_PROJECT_ROOT_BOOT = _Path(__file__).resolve().parents[2]
for _boot_path in (str(_PROJECT_ROOT_BOOT), str(_PROJECT_ROOT_BOOT / "ai_service")):
    if _boot_path not in _sys.path:
        _sys.path.insert(0, _boot_path)

try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import argparse
import csv
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from ai_service.detector import _OnnxYoloModel, VehicleAndPlateDetector
from prepare_bus_field_dataset import (  # noqa: E402
    DEFAULT_OUTPUT_DIR,
    run_ocr_benchmark,
    save_jpeg,
)

# Các bản sửa nhãn đã kiểm chứng trực quan 100% trên ảnh crop thật (tên file crop -> (nhãn mới, lý do))
VERIFIED_CROP_LABEL_CORRECTIONS: Dict[str, Tuple[str, str]] = {
    "14B-003.93_1_crop.jpg": ("14F00393", "series_changed_on_plate_B_to_F"),
    "14B-003.93_2_crop.jpg": ("14F00393", "series_changed_on_plate_B_to_F"),
    "75B-030.06_1_crop.jpg": ("75H03006", "series_changed_on_plate_B_to_H"),
    "75B-030.06_2_crop.jpg": ("75H03006", "series_changed_on_plate_B_to_H"),
    "75B-003.46_1_crop.jpg": ("75F00346", "series_changed_on_plate_B_to_F"),
    "75B-003.46_2_crop.jpg": ("75F00346", "series_changed_on_plate_B_to_F"),
    "93B-009.09_2_crop.jpg": ("93B00998", "db_typo_09_vs_plate_98"),
    "75B-008.28_1_crop.jpg": ("75B01828", "db_typo_008_vs_plate_018"),
    "75B-008.28_2_crop.jpg": ("75B01828", "db_typo_008_vs_plate_018"),
    "73B-004.17_1_crop.jpg": ("73E00417", "series_changed_on_plate_B_to_E"),
    "73B-004.17_2_crop.jpg": ("73E00417", "series_changed_on_plate_B_to_E"),
    "73B-004.03_1_crop.jpg": ("73F00403", "series_changed_on_plate_B_to_F"),
    "73B-004.03_2_crop.jpg": ("73F00403", "series_changed_on_plate_B_to_F"),
    "73B-004.03_3_crop.jpg": ("73F00403", "series_changed_on_plate_B_to_F"),
    "73B-000.37_1_crop.jpg": ("73F00037", "series_changed_on_plate_B_to_F"),
    "73B-004.85_1_crop.jpg": ("73F00485", "series_changed_on_plate_B_to_F"),
    "73B-004.85_2_crop.jpg": ("73F00485", "series_changed_on_plate_B_to_F"),
    "73B-000.67_1_crop.jpg": ("73F00067", "series_changed_on_plate_B_to_F"),
    "73B-000.67_2_crop.jpg": ("73F00067", "series_changed_on_plate_B_to_F"),
    "75B-016.25_1_crop.jpg": ("75H01625", "series_changed_on_plate_B_to_H"),
    "75B-016.25_2_crop.jpg": ("75H01625", "series_changed_on_plate_B_to_H"),
    "74B-006.26_1_crop.jpg": ("74E00626", "series_changed_on_plate_B_to_E"),
    "74B-006.26_2_crop.jpg": ("74E00626", "series_changed_on_plate_B_to_E"),
    "74B-005.18_2_crop.jpg": ("74F00518", "series_changed_on_plate_B_to_F"),
    "74B-005.18_3_crop.jpg": ("74F00518", "series_changed_on_plate_B_to_F"),
    "75B-001.67_1_crop.jpg": ("75F00167", "series_changed_on_plate_B_to_F"),
    "75B-001.67_2_crop.jpg": ("75F00167", "series_changed_on_plate_B_to_F"),
    "75B-002.05_1_crop.jpg": ("75F00205", "series_changed_on_plate_B_to_F"),
    "75B-002.05_2_crop.jpg": ("75F00205", "series_changed_on_plate_B_to_F"),
    "51H-688.07_1_crop.jpg": ("50H68807", "db_typo_province_51_vs_plate_50"),
    "51H-688.07_2_crop.jpg": ("50H68807", "db_typo_province_51_vs_plate_50"),
    "50F-032.27_1_crop.jpg": ("50F03237", "db_typo_27_vs_plate_37"),
    "50F-032.27_2_crop.jpg": ("50F03237", "db_typo_27_vs_plate_37"),
    "75B-001.54_1_crop.jpg": ("75F00154", "series_changed_on_plate_B_to_F"),
    "75B-001.54_2_crop.jpg": ("75F00154", "series_changed_on_plate_B_to_F"),
    "75B-001.54_3_crop.jpg": ("75F00154", "series_changed_on_plate_B_to_F"),
    "74B-000.16_1_crop.jpg": ("74F00016", "series_changed_on_plate_B_to_F"),
    "74B-000.16_2_crop.jpg": ("74F00016", "series_changed_on_plate_B_to_F"),
    "75B-003.69_1_crop.jpg": ("75F00369", "series_changed_on_plate_B_to_F"),
    "74B-000.30_1_crop.jpg": ("74F00030", "series_changed_on_plate_B_to_F"),
    "74B-000.30_2_crop.jpg": ("74F00030", "series_changed_on_plate_B_to_F"),
    "81B-002.02_1_crop.jpg": ("81F00202", "series_changed_on_plate_B_to_F"),
    "81B-002.02_2_crop.jpg": ("81F00202", "series_changed_on_plate_B_to_F"),
    "47B-004.87_1_crop.jpg": ("47F00487", "series_changed_on_plate_B_to_F"),
    "47B-004.87_2_crop.jpg": ("47F00487", "series_changed_on_plate_B_to_F"),
    "37B-005.23_1_crop.jpg": ("37F00523", "series_changed_on_plate_B_to_F"),
    "37B-005.23_3_crop.jpg": ("37F00523", "series_changed_on_plate_B_to_F"),
    "37B-005.29_1_crop.jpg": ("37F00529", "series_changed_on_plate_B_to_F"),
    "37B-005.29_2_crop.jpg": ("37F00529", "series_changed_on_plate_B_to_F"),
    "75B-001.15_1_crop.jpg": ("75F00115", "series_changed_on_plate_B_to_F"),
    "75B-001.15_2_crop.jpg": ("75F00115", "series_changed_on_plate_B_to_F"),
    "73F-015.53_1_crop.jpg": ("73H01553", "series_changed_on_plate_F_to_H"),
    "73F-015.53_2_crop.jpg": ("73H01553", "series_changed_on_plate_F_to_H"),
    "75B-019.71_2_crop.jpg": ("75H01971", "series_changed_on_plate_B_to_H"),
}

CLIPPED_CROP_REMOVALS: Dict[str, str] = {
    "75B-009.54_2_crop.jpg": "clipped_top_line_75B_cut_off",
    "51B-267.90_2_crop.jpg": "clipped_right_digits_90_cut_off",
}


def format_display_plate(norm_plate: str) -> str:
    """Định dạng biển chuẩn hóa (vd 75H03006 -> 75H-030.06) phục vụ bảng đối chiếu."""
    if len(norm_plate) >= 8 and norm_plate[:2].isdigit() and norm_plate[2].isalpha():
        prefix, order = norm_plate[:3], norm_plate[3:]
        if len(order) == 5 and order.isdigit():
            return f"{prefix}-{order[:3]}.{order[3:]}"
        return f"{prefix}-{order}"
    return norm_plate


def refine_ocr_and_clipped_samples(dataset_root: Path) -> Tuple[List[Dict], Dict]:
    """Áp dụng 54 bản sửa nhãn thật + tách 2 crop bị cắt cụt, ghi log đối chiếu đầy đủ."""
    ocr_root = dataset_root / "ocr"
    yolo_root = dataset_root / "yolo"
    review_root = dataset_root / "review_needed"
    labels_csv = ocr_root / "labels.csv"

    with labels_csv.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
        fieldnames = list(rows[0].keys()) if rows else []

    audit_rows: List[Dict] = []
    kept_rows: List[Dict] = []
    removed_rows: List[Dict] = []
    split_txt_lines: Dict[str, List[str]] = {"train": [], "val": [], "test": []}

    for row in rows:
        crop_name = Path(row["crop_path"]).name
        split = row["split"]

        if crop_name in CLIPPED_CROP_REMOVALS:
            reason = CLIPPED_CROP_REMOVALS[crop_name]
            src_crop = ocr_root / row["crop_path"]
            stem = Path(row["source_image"]).stem
            yolo_img = yolo_root / "images" / split / f"{stem}.jpg"
            yolo_lbl = yolo_root / "labels" / split / f"{stem}.txt"

            if yolo_img.exists():
                shutil.move(str(yolo_img), str(review_root / "images" / yolo_img.name))
            if yolo_lbl.exists():
                yolo_lbl.unlink()
            if src_crop.exists():
                src_crop.unlink()

            audit_rows.append({
                "crop_path": row["crop_path"],
                "bus_id": row["bus_id"],
                "source_image": row["source_image"],
                "action": "moved_to_review_needed",
                "old_license": row["license"],
                "old_normalized": row["plate_normalized"],
                "new_normalized": "",
                "reason": reason,
            })
            removed_rows.append({
                "dest_name": row["source_image"],
                "bus_id": row["bus_id"],
                "license": row["license"],
                "review_reason": reason,
                "rot": row["rot_applied"],
                "selected_ocr": row["ocr_easyocr_raw"],
                "selected_conf": row["conf"],
                "cx": "",
                "cy": "",
                "bw": "",
                "bh": "",
                "rel_path": "",
            })
            continue

        if crop_name in VERIFIED_CROP_LABEL_CORRECTIONS:
            new_norm, reason = VERIFIED_CROP_LABEL_CORRECTIONS[crop_name]
            old_lic = row["license"]
            old_norm = row["plate_normalized"]
            row["license"] = format_display_plate(new_norm)
            row["plate_normalized"] = new_norm
            row["flags"] = "|".join(f for f in [row.get("flags", ""), "verified_label_corrected"] if f)
            audit_rows.append({
                "crop_path": row["crop_path"],
                "bus_id": row["bus_id"],
                "source_image": row["source_image"],
                "action": "label_corrected",
                "old_license": old_lic,
                "old_normalized": old_norm,
                "new_normalized": new_norm,
                "reason": reason,
            })

        kept_rows.append(row)
        split_txt_lines[split].append(f"{row['crop_path']}\t{row['plate_normalized']}")

    with labels_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(kept_rows)

    for split in ("train", "val", "test"):
        (ocr_root / f"{split}.txt").write_text(
            "\n".join(split_txt_lines[split]) + ("\n" if split_txt_lines[split] else ""),
            encoding="utf-8",
        )

    audit_fields = [
        "crop_path", "bus_id", "source_image", "action",
        "old_license", "old_normalized", "new_normalized", "reason",
    ]
    with (ocr_root / "label_corrections_audit.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=audit_fields)
        writer.writeheader()
        writer.writerows(audit_rows)

    if removed_rows:
        rev_csv = review_root / "review_manifest.csv"
        with rev_csv.open("r", encoding="utf-8-sig", newline="") as f:
            existing_rev = list(csv.DictReader(f))
            rev_fields = list(existing_rev[0].keys())
        existing_names = {r["dest_name"] for r in existing_rev}
        for r in removed_rows:
            if r["dest_name"] not in existing_names:
                existing_rev.append(r)
        with rev_csv.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=rev_fields)
            writer.writeheader()
            writer.writerows(existing_rev)

    ocr_records = [
        {
            **r,
            "crop_abs_path": str(ocr_root / r["crop_path"]),
            "crop_w": int(r["crop_w"]),
            "crop_h": int(r["crop_h"]),
        }
        for r in kept_rows
    ]
    stats = {
        "kept_clean_total": len(kept_rows),
        "labels_corrected_count": sum(1 for a in audit_rows if a["action"] == "label_corrected"),
        "clipped_removed_count": len(removed_rows),
    }
    return ocr_records, stats


def build_vehicle_crops_yolo(
    dataset_root: Path,
    vehicle_weights: Path,
    device: str = "auto",
) -> Dict:
    """Chạy yolov8n cắt khung xe từ ảnh yolo/ để khớp miền input của best_hue_gate."""
    yolo_root = dataset_root / "yolo"
    vcrop_root = dataset_root / "yolo_vcrop"
    if vcrop_root.exists():
        shutil.rmtree(vcrop_root)

    for sp in ("train", "val", "test"):
        (vcrop_root / "images" / sp).mkdir(parents=True, exist_ok=True)
        (vcrop_root / "labels" / sp).mkdir(parents=True, exist_ok=True)

    vehicle_model = _OnnxYoloModel(str(vehicle_weights), device=device, default_imgsz=640)
    stats = Counter()
    split_counts = Counter()

    for sp in ("train", "val", "test"):
        for img_path in sorted((yolo_root / "images" / sp).glob("*.jpg")):
            lbl_path = yolo_root / "labels" / sp / f"{img_path.stem}.txt"
            parts = lbl_path.read_text(encoding="utf-8").strip().split()
            if len(parts) != 5:
                continue
            _, p_cx, p_cy, p_bw, p_bh = [float(v) for v in parts]

            raw_bytes = np.fromfile(str(img_path), dtype=np.uint8)
            bgr = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
            if bgr is None:
                continue
            img_h, img_w = bgr.shape[:2]

            px1 = (p_cx - p_bw / 2.0) * img_w
            py1 = (p_cy - p_bh / 2.0) * img_h
            px2 = (p_cx + p_bw / 2.0) * img_w
            py2 = (p_cy + p_bh / 2.0) * img_h
            p_area = max(1.0, (px2 - px1) * (py2 - py1))
            p_mid_x, p_mid_y = (px1 + px2) * 0.5, (py1 + py2) * 0.5

            results = vehicle_model(bgr, conf=0.35, verbose=False)
            candidates = []
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    if cls_id not in VehicleAndPlateDetector.COCO_VEHICLE_CLASSES:
                        continue
                    xyxy = box.xyxy[0].cpu().numpy().astype(int)
                    vx1, vy1 = max(0, int(xyxy[0])), max(0, int(xyxy[1]))
                    vx2, vy2 = min(img_w, int(xyxy[2])), min(img_h, int(xyxy[3]))
                    if vx2 <= vx1 + 40 or vy2 <= vy1 + 40:
                        continue
                    candidates.append({
                        "bbox": [vx1, vy1, vx2, vy2],
                        "class_name": VehicleAndPlateDetector.COCO_VEHICLE_CLASSES[cls_id],
                        "confidence": float(box.conf[0]),
                    })

            candidates = VehicleAndPlateDetector._suppress_overlapping_vehicles(candidates)

            best_v = None
            best_score = -1.0
            for cand in candidates:
                vx1, vy1, vx2, vy2 = cand["bbox"]
                ix1, iy1 = max(px1, vx1), max(py1, vy1)
                ix2, iy2 = min(px2, vx2), min(py2, vy2)
                inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
                contain = inter / p_area
                center_in = (vx1 <= p_mid_x <= vx2) and (vy1 <= p_mid_y <= vy2)
                if contain >= 0.85 and center_in:
                    area_norm = ((vx2 - vx1) * (vy2 - vy1)) / float(img_w * img_h)
                    score = contain * 10.0 + area_norm + cand["confidence"] * 0.1
                    if score > best_score:
                        best_score = score
                        best_v = cand

            if best_v is not None:
                vx1, vy1, vx2, vy2 = best_v["bbox"]
                crop_bgr = bgr[vy1:vy2, vx1:vx2]
                vw, vh = vx2 - vx1, vy2 - vy1
                nx1 = max(0.0, min(float(vw), px1 - vx1))
                ny1 = max(0.0, min(float(vh), py1 - vy1))
                nx2 = max(0.0, min(float(vw), px2 - vx1))
                ny2 = max(0.0, min(float(vh), py2 - vy1))
                ncx = ((nx1 + nx2) * 0.5) / float(vw)
                ncy = ((ny1 + ny2) * 0.5) / float(vh)
                nbw = (nx2 - nx1) / float(vw)
                nbh = (ny2 - ny1) / float(vh)
                stats["matched_yolov8n_vcrop"] += 1
            else:
                # Fallback cho ảnh chụp quá cận khung xe (toàn khung đã là crop đầu xe)
                crop_bgr = bgr
                ncx, ncy, nbw, nbh = p_cx, p_cy, p_bw, p_bh
                stats["fallback_full_frame"] += 1

            out_img = vcrop_root / "images" / sp / img_path.name
            out_lbl = vcrop_root / "labels" / sp / lbl_path.name
            save_jpeg(out_img, crop_bgr, quality=95)
            out_lbl.write_text(
                f"0 {max(0.0, min(1.0, ncx)):.6f} {max(0.0, min(1.0, ncy)):.6f} "
                f"{max(0.0, min(1.0, nbw)):.6f} {max(0.0, min(1.0, nbh)):.6f}\n",
                encoding="utf-8",
            )
            split_counts[sp] += 1

    yaml_lines = [
        f"path: {vcrop_root.resolve().as_posix()}",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        "names:",
        "  0: license_plate",
        "nc: 1",
        "",
    ]
    (vcrop_root / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")

    return {
        "vcrop_dir": str(vcrop_root),
        "splits": dict(split_counts),
        "crop_source": dict(stats),
        "vehicle_provider": vehicle_model.active_provider,
    }


def merge_gate_datasets(dataset_root: Path, project_root: Path) -> Dict:
    """Gộp yolo_vcrop (xe khách mới) + yolo_plate_crop (cổng ngày) + yolo_plate_crop_night (cổng đêm)."""
    vcrop_root = dataset_root / "yolo_vcrop"
    gate_day_root = project_root / "datasets" / "hue_bus_station_field" / "yolo_plate_crop"
    gate_night_root = project_root / "datasets" / "hue_bus_station_field" / "yolo_plate_crop_night"
    merged_root = dataset_root / "yolo_merged_gate"

    if merged_root.exists():
        shutil.rmtree(merged_root)
    for sp in ("train", "val", "test"):
        (merged_root / "images" / sp).mkdir(parents=True, exist_ok=True)
        (merged_root / "labels" / sp).mkdir(parents=True, exist_ok=True)

    counts = Counter()

    def _copy_split(src_root: Path, src_split: str, dst_split: str, prefix: str) -> int:
        copied = 0
        img_dir = src_root / "images" / src_split
        lbl_dir = src_root / "labels" / src_split
        if not img_dir.exists():
            return 0
        for img_path in sorted(img_dir.glob("*")):
            if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                continue
            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            if not lbl_path.exists():
                continue
            dst_name = f"{prefix}_{img_path.name}"
            shutil.copy2(img_path, merged_root / "images" / dst_split / dst_name)
            shutil.copy2(lbl_path, merged_root / "labels" / dst_split / f"{prefix}_{img_path.stem}.txt")
            copied += 1
        return copied

    for sp in ("train", "val", "test"):
        c = _copy_split(vcrop_root, sp, sp, "busvcrop")
        counts[f"{sp}_busvcrop"] = c

    for sp in ("train", "val"):
        counts[f"{sp}_gate_day"] = _copy_split(gate_day_root, sp, sp, "gateday")
        counts[f"{sp}_gate_night"] = _copy_split(gate_night_root, sp, sp, "gatenight")

    yaml_lines = [
        f"path: {merged_root.resolve().as_posix()}",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        "names:",
        "  0: license_plate",
        "nc: 1",
        "",
    ]
    (merged_root / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")

    return {
        "merged_dir": str(merged_root),
        "counts": dict(counts),
        "totals": {
            "train": counts["train_busvcrop"] + counts["train_gate_day"] + counts["train_gate_night"],
            "val": counts["val_busvcrop"] + counts["val_gate_day"] + counts["val_gate_night"],
            "test": counts["test_busvcrop"],
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Tinh chỉnh nhãn OCR + tạo yolo_vcrop & yolo_merged_gate")
    parser.add_argument("--dataset-dir", default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--skip-ocr-benchmark", action="store_true")
    args = parser.parse_args()

    dataset_root = Path(args.dataset_dir)
    ocr_records, refine_stats = refine_ocr_and_clipped_samples(dataset_root)
    vcrop_stats = build_vehicle_crops_yolo(
        dataset_root,
        vehicle_weights=PROJECT_ROOT / "ai_service" / "weights" / "yolov8n.onnx",
        device=args.device,
    )
    merged_stats = merge_gate_datasets(dataset_root, PROJECT_ROOT)

    summary = {
        "refine_stats": refine_stats,
        "vcrop_stats": vcrop_stats,
        "merged_stats": merged_stats,
    }
    (dataset_root / "merged_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    if not args.skip_ocr_benchmark:
        bench = run_ocr_benchmark(ocr_records, dataset_root, device=args.device)
        print("\n[REFINED OCR BENCHMARK - fast_plate_ocr]")
        print(json.dumps({k: v for k, v in bench.items() if k != "sample_mismatches"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
