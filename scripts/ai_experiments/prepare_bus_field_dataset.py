#!/usr/bin/env python3
"""
Chuẩn hóa & Làm sạch Tập Ảnh Thực địa Xe Khách Bến xe Huế (OCR + YOLO)
========================================================================
Chuyển đổi dữ liệu quét thô (ảnh sân bãi + scan_results_v2.json + export_manifest.csv)
thành 2 bộ dữ liệu sạch tách biệt cho huấn luyện/đánh giá và danh sách cần duyệt tay:

1. `ocr/`: Ảnh crop biển số (có lề an toàn 6%), chia train/val/test theo `bus_id`
   kèm `labels.csv`, `train.txt`, `val.txt`, `test.txt`.
2. `yolo/`: Ảnh đầy đủ đã xoay dựng thẳng (EXIF + `rot` 90/180/270), file nhãn `.txt`
   chuẩn YOLOv8 (`0 cx cy bw bh`, 1 class `license_plate`) và `data.yaml`.
3. `review_needed/`: Các ảnh lệch biển số, nghi ngờ decal thân xe hoặc không khớp đuôi biển
   kèm `review_manifest.csv` để tránh nhiễm bẩn nhãn (`label poisoning`).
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
import hashlib
import json
import random
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv2
import numpy as np
from PIL import Image, ImageOps

try:
    from ai_service.plate_parser import PlateParser
except ImportError:
    from plate_parser import PlateParser


from experiment_config import (  # noqa: E402
    DEFAULT_MANIFEST_CSV,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_RAW_DIR,
    DEFAULT_SCAN_JSON,
)

ROTATE_CODES = {
    "90": cv2.ROTATE_90_CLOCKWISE,
    "180": cv2.ROTATE_180,
    "270": cv2.ROTATE_90_COUNTERCLOCKWISE,
}


def save_jpeg(path: Path, image: np.ndarray, quality: int = 95) -> bool:
    """Lưu JPEG qua imencode + tofile để an toàn với đường dẫn tiếng Việt trên Windows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    if not ok:
        return False
    buf.tofile(str(path))
    return path.is_file()


def load_upright_bgr(img_path: Path, rot: str) -> np.ndarray:
    """Nạp ảnh theo EXIF rồi xoay dựng thẳng đúng góc mà scanner đã chạy inference."""
    with Image.open(img_path) as im:
        rgb = np.array(ImageOps.exif_transpose(im).convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    rot_code = ROTATE_CODES.get(str(rot))
    if rot_code is not None:
        bgr = cv2.rotate(bgr, rot_code)
    return bgr


def normalize_plate_label(raw_license: str, parser: PlateParser) -> str:
    """Chuẩn hóa nhãn biển số về dạng không dấu gạch/chấm (vd: 75B01323)."""
    parsed = parser.parse([raw_license]) if raw_license else {}
    if parsed.get("is_valid") and parsed.get("normalized_plate"):
        return str(parsed["normalized_plate"])
    return re.sub(r"[^A-Z0-9]", "", str(raw_license or "").upper())


def box_iou(a: Dict, b: Dict) -> float:
    """Tính IoU giữa 2 detection dạng chuẩn hóa (cx, cy, bw, bh)."""
    ax1, ay1 = float(a["cx"]) - float(a["bw"]) / 2.0, float(a["cy"]) - float(a["bh"]) / 2.0
    ax2, ay2 = float(a["cx"]) + float(a["bw"]) / 2.0, float(a["cy"]) + float(a["bh"]) / 2.0
    bx1, by1 = float(b["cx"]) - float(b["bw"]) / 2.0, float(b["cy"]) - float(b["bh"]) / 2.0
    bx2, by2 = float(b["cx"]) + float(b["bw"]) / 2.0, float(b["cy"]) + float(b["bh"]) / 2.0

    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = float(a["bw"]) * float(a["bh"]) + float(b["bw"]) * float(b["bh"]) - inter
    return inter / union if union > 0.0 else 0.0


def select_clean_detection(record: Dict) -> Tuple[Optional[Dict], str, List[str]]:
    """
    Chọn detection khớp biển số đáng tin cậy nhất (không lấy mù detections[0]).
    Trả về: (selected_det_or_None, status_reason, review_flags).
    """
    detections = record.get("detections") or []
    if not detections:
        return None, "no_detections", []

    tails = [d for d in detections if d.get("tail_match")]
    if not tails:
        has_vn = any(d.get("vn_regex") for d in detections)
        return None, ("vn_regex_mismatch" if has_vn else "no_tail_match"), []

    best = max(tails, key=lambda d: float(d.get("conf", 0.0)))
    cx = float(best.get("cx", -1.0))
    cy = float(best.get("cy", -1.0))
    bw = float(best.get("bw", 0.0))
    bh = float(best.get("bh", 0.0))
    area_ratio = bw * bh

    if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < bw <= 1.0 and 0.0 < bh <= 1.0):
        return None, "invalid_bbox", []

    # Loại số điện thoại thật (vd: DTH0965.801.339 khớp đuôi 1339), giữ nguyên biển thật dính số viền (675800996)
    ocr_upper = str(best.get("ocr", "")).upper()
    ocr_digits = re.sub(r"\D", "", ocr_upper)
    is_dotted_phone = bool(re.search(r"(?:09|08|07|03|05|02)\d{2}[.\-\s]?\d{3}[.\-\s]?\d{3}", ocr_upper))
    is_phone_keyword = any(kw in ocr_upper for kw in ("DT", "HOTLINE", "1900", "LH")) and len(ocr_digits) >= 8
    if is_dotted_phone or is_phone_keyword or (
        len(ocr_digits) >= 10 and ocr_digits.startswith(("09", "08", "07", "03", "05", "02"))
    ):
        return None, "phone_number_false_tail", []

    # Loại decal sơn cỡ lớn trên hông/cửa xe (vd: 75B-01.000 dán thân xe Transit)
    if area_ratio > 0.04 or bw > 0.45 or bh > 0.17:
        return None, "giant_body_decal_outlier", []

    flags: List[str] = []
    if best is not detections[0]:
        flags.append("selected_non_top0")
    if float(best.get("conf", 0.0)) < 0.45:
        flags.append("low_conf")
    if any(
        (d is not best) and d.get("vn_regex") and not d.get("tail_match") and box_iou(best, d) < 0.25
        for d in detections
    ):
        flags.append("has_disjoint_extra_vn_box")

    return best, "clean_tail_match", flags


def assign_bus_splits(
    bus_ids: List[str],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> Dict[str, str]:
    """Chia train/val/test theo bus_id để không rò rỉ cùng một xe giữa các tập."""
    unique_ids = sorted(set(bus_ids), key=lambda x: (len(x), x))
    rng = random.Random(seed)
    rng.shuffle(unique_ids)

    n = len(unique_ids)
    n_train = max(1, int(round(n * train_ratio)))
    n_val = max(1, int(round(n * val_ratio))) if n >= 3 else 0
    if n_train + n_val >= n and n >= 3:
        n_train = max(1, n - 2)
        n_val = 1

    split_map: Dict[str, str] = {}
    for idx, bid in enumerate(unique_ids):
        if idx < n_train:
            split_map[bid] = "train"
        elif idx < n_train + n_val:
            split_map[bid] = "val"
        else:
            split_map[bid] = "test"
    return split_map


def extract_crop_and_yolo_box(
    bgr: np.ndarray,
    det: Dict,
    pad_ratio: float = 0.06,
) -> Tuple[np.ndarray, Tuple[float, float, float, float], Tuple[int, int, int, int]]:
    """Tính tọa độ YOLO chuẩn hóa (clamped) và cắt ảnh crop biển số có lề an toàn."""
    h_img, w_img = bgr.shape[:2]
    cx = float(det["cx"])
    cy = float(det["cy"])
    bw = float(det["bw"])
    bh = float(det["bh"])

    x1 = max(0, int(round((cx - bw / 2.0) * w_img)))
    y1 = max(0, int(round((cy - bh / 2.0) * h_img)))
    x2 = min(w_img, int(round((cx + bw / 2.0) * w_img)))
    y2 = min(h_img, int(round((cy + bh / 2.0) * h_img)))

    if x2 <= x1:
        x2 = min(w_img, x1 + 1)
    if y2 <= y1:
        y2 = min(h_img, y1 + 1)

    yolo_cx = max(0.0, min(1.0, ((x1 + x2) / 2.0) / float(w_img)))
    yolo_cy = max(0.0, min(1.0, ((y1 + y2) / 2.0) / float(h_img)))
    yolo_bw = max(0.0, min(1.0, (x2 - x1) / float(w_img)))
    yolo_bh = max(0.0, min(1.0, (y2 - y1) / float(h_img)))

    pad_x = max(2, int(round((x2 - x1) * pad_ratio)))
    pad_y = max(2, int(round((y2 - y1) * pad_ratio)))
    px1 = max(0, x1 - pad_x)
    py1 = max(0, y1 - pad_y)
    px2 = min(w_img, x2 + pad_x)
    py2 = min(h_img, y2 + pad_y)

    crop = bgr[py1:py2, px1:px2]
    return crop, (yolo_cx, yolo_cy, yolo_bw, yolo_bh), (x1, y1, x2, y2)


def draw_bbox_preview(bgr: np.ndarray, box_xyxy: Tuple[int, int, int, int], label: str) -> np.ndarray:
    """Vẽ khung xanh và nhãn kiểm chứng trực quan."""
    vis = bgr.copy()
    x1, y1, x2, y2 = box_xyxy
    cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 220, 0), 3)
    text_y = max(28, y1 - 10)
    cv2.putText(vis, label, (x1, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 0), 2, cv2.LINE_AA)
    return vis


def levenshtein_distance(a: str, b: str) -> int:
    """Khoảng cách chỉnh sửa ký tự để đo CER trung thực."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def build_datasets(
    scan_json_path: Path,
    manifest_csv_path: Path,
    raw_dir: Path,
    output_dir: Path,
    crop_pad: float = 0.06,
    seed: int = 42,
    max_previews: int = 16,
) -> Dict:
    """Làm sạch, dựng thẳng ảnh, lọc trùng SHA-256 và xuất đủ bộ OCR + YOLO + review_needed."""
    with scan_json_path.open("r", encoding="utf-8") as f:
        scan_records = json.load(f)
    with manifest_csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        manifest_rows = list(csv.DictReader(f))

    by_rel = {item["rel_path"]: item for item in scan_records}
    parser = PlateParser()

    # Phân loại trước theo từng dòng, sau đó mới lọc trùng SHA-256 để ưu tiên giữ bản clean_tail_match
    evaluated: List[Dict] = []
    for row in manifest_rows:
        dest_name = row["dest_name"]
        rel_path = row["rel_path"]
        src_file = raw_dir / dest_name
        if not src_file.exists():
            evaluated.append({"row": row, "src_file": src_file, "hash": None, "det": None, "reason": "missing_file", "flags": [], "scan_rec": None})
            continue
        file_hash = hashlib.sha256(src_file.read_bytes()).hexdigest()
        scan_rec = by_rel.get(rel_path)
        if scan_rec is None:
            evaluated.append({"row": row, "src_file": src_file, "hash": file_hash, "det": None, "reason": "missing_scan_record", "flags": [], "scan_rec": None})
            continue
        det, reason, flags = select_clean_detection(scan_rec)
        evaluated.append({"row": row, "src_file": src_file, "hash": file_hash, "det": det, "reason": reason, "flags": flags, "scan_rec": scan_rec})

    # Đưa các bản clean hợp chuẩn VN lên trước khi khử trùng SHA-256
    def _is_clean_vn(item: Dict) -> bool:
        if item["det"] is None:
            return False
        pn = normalize_plate_label(item["row"]["license"], parser)
        return bool(re.match(r"^(1[1-9]|[2-9]\d)[A-Z]{1,2}\d{4,5}$", pn))

    evaluated.sort(key=lambda item: (0 if _is_clean_vn(item) else 1))

    seen_hashes: Dict[str, str] = {}
    clean_candidates: List[Dict] = []
    review_items: List[Dict] = []
    reason_counts: Counter = Counter()

    for item in evaluated:
        row = item["row"]
        dest_name = row["dest_name"]
        file_hash = item["hash"]
        if file_hash is None:
            review_items.append({**row, "review_reason": item["reason"], "rot": "0", "selected_ocr": "", "selected_conf": ""})
            reason_counts[item["reason"]] += 1
            continue

        if file_hash in seen_hashes:
            review_items.append({
                **row,
                "review_reason": f"duplicate_sha256_of:{seen_hashes[file_hash]}",
                "rot": "0",
                "selected_ocr": "",
                "selected_conf": "",
            })
            reason_counts["duplicate_sha256"] += 1
            continue
        seen_hashes[file_hash] = dest_name

        det = item["det"]
        plate_norm = normalize_plate_label(row["license"], parser) if det is not None else ""
        if det is not None and not re.match(r"^(1[1-9]|[2-9]\d)[A-Z]{1,2}\d{4,5}$", plate_norm):
            det = None
            item["reason"] = "non_vn_plate_format"

        if det is None:
            scan_rec = item["scan_rec"]
            top = (scan_rec.get("detections") or [{}])[0] if scan_rec else {}
            review_items.append({
                **row,
                "review_reason": item["reason"],
                "rot": str(top.get("rot", "0")),
                "selected_ocr": str(top.get("ocr", "")),
                "selected_conf": str(top.get("conf", "")),
                "cx": str(top.get("cx", "")),
                "cy": str(top.get("cy", "")),
                "bw": str(top.get("bw", "")),
                "bh": str(top.get("bh", "")),
            })
            reason_counts[item["reason"]] += 1
            continue

        clean_candidates.append({
            "row": row,
            "src_file": item["src_file"],
            "sha256": file_hash,
            "det": det,
            "flags": item["flags"],
            "plate_norm": plate_norm,
        })
        reason_counts["clean_tail_match"] += 1

    split_by_bus = assign_bus_splits([c["row"]["bus_id"] for c in clean_candidates], seed=seed)

    ocr_root = output_dir / "ocr"
    yolo_root = output_dir / "yolo"
    review_root = output_dir / "review_needed"
    preview_root = output_dir / "preview"

    for stale_dir in (ocr_root / "images", yolo_root / "images", yolo_root / "labels", review_root / "images", preview_root):
        if stale_dir.exists():
            shutil.rmtree(stale_dir)

    for split in ("train", "val", "test"):
        (ocr_root / "images" / split).mkdir(parents=True, exist_ok=True)
        (yolo_root / "images" / split).mkdir(parents=True, exist_ok=True)
        (yolo_root / "labels" / split).mkdir(parents=True, exist_ok=True)
    (review_root / "images").mkdir(parents=True, exist_ok=True)
    preview_root.mkdir(parents=True, exist_ok=True)

    split_counts: Counter = Counter()
    split_buses: Dict[str, set] = defaultdict(set)
    rot_applied_counts: Counter = Counter()
    plate_color_counts: Counter = Counter()
    layout_counts: Counter = Counter()
    flag_counts: Counter = Counter()

    ocr_records: List[Dict] = []
    split_txt_lines: Dict[str, List[str]] = defaultdict(list)
    previews_saved = 0

    for item in clean_candidates:
        row = item["row"]
        det = item["det"]
        flags = item["flags"]
        split = split_by_bus[row["bus_id"]]
        rot = str(det.get("rot", "0"))
        stem = Path(row["dest_name"]).stem

        bgr = load_upright_bgr(item["src_file"], rot=rot)
        crop, (ycx, ycy, ybw, ybh), box_xyxy = extract_crop_and_yolo_box(bgr, det, pad_ratio=crop_pad)
        if crop.size == 0:
            review_items.append({**row, "review_reason": "empty_crop", "rot": rot, "selected_ocr": det.get("ocr", ""), "selected_conf": det.get("conf", "")})
            reason_counts["empty_crop"] += 1
            reason_counts["clean_tail_match"] -= 1
            continue

        yolo_img_path = yolo_root / "images" / split / f"{stem}.jpg"
        yolo_lbl_path = yolo_root / "labels" / split / f"{stem}.txt"
        ocr_crop_rel = f"images/{split}/{stem}_crop.jpg"
        ocr_crop_path = ocr_root / ocr_crop_rel

        if not save_jpeg(yolo_img_path, bgr, quality=95):
            raise RuntimeError(f"Không thể ghi ảnh YOLO: {yolo_img_path}")
        if not save_jpeg(ocr_crop_path, crop, quality=96):
            raise RuntimeError(f"Không thể ghi ảnh crop OCR: {ocr_crop_path}")

        yolo_lbl_path.write_text(f"0 {ycx:.6f} {ycy:.6f} {ybw:.6f} {ybh:.6f}\n", encoding="utf-8")

        plate_color = parser.determine_plate_color(crop)
        ch, cw = crop.shape[:2]
        layout = "2_line" if (cw / float(max(1, ch))) < 1.95 else "1_line"

        split_counts[split] += 1
        split_buses[split].add(row["bus_id"])
        rot_applied_counts[rot] += 1
        plate_color_counts[plate_color] += 1
        layout_counts[layout] += 1
        for fl in flags:
            flag_counts[fl] += 1

        split_txt_lines[split].append(f"{ocr_crop_rel}\t{item['plate_norm']}")
        ocr_records.append({
            "crop_path": ocr_crop_rel,
            "crop_abs_path": str(ocr_crop_path),
            "split": split,
            "bus_id": row["bus_id"],
            "license": row["license"],
            "plate_normalized": item["plate_norm"],
            "plate_color_est": plate_color,
            "layout_est": layout,
            "crop_w": cw,
            "crop_h": ch,
            "conf": float(det["conf"]),
            "src_detector": str(det.get("src", "")),
            "ocr_easyocr_raw": str(det.get("ocr", "")),
            "rot_applied": rot,
            "flags": "|".join(flags),
            "source_image": row["dest_name"],
        })

        # Chọn các ca điển hình (xoay ngang, non-top0, 2 dòng, conf thấp) đưa vào preview/
        want_preview = (
            previews_saved < max_previews
            and (
                rot in ROTATE_CODES
                or "selected_non_top0" in flags
                or layout == "2_line"
                or previews_saved < 4
            )
        )
        if want_preview:
            vis = draw_bbox_preview(bgr, box_xyxy, f"{item['plate_norm']} ({det['conf']:.2f}, rot={rot})")
            save_jpeg(preview_root / f"{stem}_preview.jpg", vis, quality=90)
            previews_saved += 1

    # Ghi labels.csv + train/val/test.txt cho OCR
    ocr_fields = [
        "crop_path", "split", "bus_id", "license", "plate_normalized",
        "plate_color_est", "layout_est", "crop_w", "crop_h", "conf",
        "src_detector", "ocr_easyocr_raw", "rot_applied", "flags", "source_image",
    ]
    with (ocr_root / "labels.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=ocr_fields)
        writer.writeheader()
        for rec in ocr_records:
            writer.writerow({k: rec[k] for k in ocr_fields})

    for split in ("train", "val", "test"):
        (ocr_root / f"{split}.txt").write_text(
            "\n".join(split_txt_lines[split]) + ("\n" if split_txt_lines[split] else ""),
            encoding="utf-8",
        )

    # Ghi data.yaml cho YOLO (1 class license_plate tương thích best_hue_gate)
    yaml_lines = [
        f"path: {yolo_root.resolve().as_posix()}",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        "names:",
        "  0: license_plate",
        "nc: 1",
        "",
    ]
    (yolo_root / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")

    # Xuất review_needed/
    review_fields = [
        "dest_name", "bus_id", "license", "review_reason", "rot",
        "selected_ocr", "selected_conf", "cx", "cy", "bw", "bh", "rel_path",
    ]
    for rev in review_items:
        rev_reason = str(rev.get("review_reason", ""))
        if rev_reason.startswith("duplicate_sha256") or rev_reason == "missing_file":
            continue
        src_file = raw_dir / rev["dest_name"]
        if src_file.exists():
            bgr_rev = load_upright_bgr(src_file, rot=str(rev.get("rot", "0")))
            save_jpeg(review_root / "images" / f"{Path(rev['dest_name']).stem}.jpg", bgr_rev, quality=92)

    with (review_root / "review_manifest.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=review_fields)
        writer.writeheader()
        for rev in review_items:
            writer.writerow({k: rev.get(k, "") for k in review_fields})

    summary = {
        "input_manifest_rows": len(manifest_rows),
        "clean_images_total": len(ocr_records),
        "clean_distinct_buses": len({r["bus_id"] for r in ocr_records}),
        "review_needed_total": len(review_items),
        "reason_breakdown": dict(reason_counts),
        "splits": {
            s: {"images": split_counts[s], "distinct_buses": len(split_buses[s])}
            for s in ("train", "val", "test")
        },
        "rot_applied_clean": dict(rot_applied_counts),
        "plate_color_est": dict(plate_color_counts),
        "layout_est": dict(layout_counts),
        "clean_flags": dict(flag_counts),
        "output_dir": str(output_dir),
    }
    (output_dir / "dataset_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return {"summary": summary, "ocr_records": ocr_records}


def run_ocr_benchmark(ocr_records: List[Dict], output_dir: Path, device: str = "auto") -> Dict:
    """Chấm điểm thực tế PlateOcrEngine (fast_plate_ocr) trên toàn bộ ảnh crop sạch."""
    try:
        from ai_service.ocr_engine import PlateOcrEngine
    except ImportError:
        from ocr_engine import PlateOcrEngine

    t0 = time.time()
    engine = PlateOcrEngine(backend="fast_plate_ocr", enable_fallback=False, device=device)

    total = len(ocr_records)
    exact_norm = 0
    valid_count = 0
    total_chars = 0
    total_edits = 0

    by_layout = defaultdict(lambda: {"total": 0, "exact": 0, "edits": 0, "chars": 0})
    by_color = defaultdict(lambda: {"total": 0, "exact": 0, "edits": 0, "chars": 0})
    by_split = defaultdict(lambda: {"total": 0, "exact": 0})
    mismatches: List[Dict] = []

    for rec in ocr_records:
        img_bytes = np.fromfile(rec["crop_abs_path"], dtype=np.uint8)
        crop = cv2.imdecode(img_bytes, cv2.IMREAD_COLOR)
        if crop is None:
            continue
        res = engine.recognize(crop)
        pred = str(res.get("plate_number") or "UNKNOWN")
        gt = rec["plate_normalized"]
        is_exact = pred == gt
        if res.get("is_valid"):
            valid_count += 1
        if is_exact:
            exact_norm += 1

        pred_eval = "" if pred == "UNKNOWN" else pred
        edits = levenshtein_distance(gt, pred_eval)
        total_chars += len(gt)
        total_edits += edits

        lay = rec["layout_est"]
        col = rec["plate_color_est"]
        spl = rec["split"]

        by_layout[lay]["total"] += 1
        by_layout[lay]["exact"] += int(is_exact)
        by_layout[lay]["edits"] += edits
        by_layout[lay]["chars"] += len(gt)

        by_color[col]["total"] += 1
        by_color[col]["exact"] += int(is_exact)
        by_color[col]["edits"] += edits
        by_color[col]["chars"] += len(gt)

        by_split[spl]["total"] += 1
        by_split[spl]["exact"] += int(is_exact)

        if not is_exact:
            mismatches.append({
                "crop_path": rec["crop_path"],
                "gt": gt,
                "pred": pred,
                "conf": float(res.get("confidence", 0.0)),
                "is_valid": bool(res.get("is_valid", False)),
                "layout": lay,
                "color": col,
                "crop_size": f"{rec['crop_w']}x{rec['crop_h']}",
                "raw_lines": res.get("raw_lines", []),
            })

    series_diff_count = sum(
        1
        for m in mismatches
        if len(m["gt"]) == len(m["pred"])
        and m["gt"][:2] == m["pred"][:2]
        and m["gt"][3:] == m["pred"][3:]
        and m["conf"] >= 0.95
    )

    elapsed = time.time() - t0
    report = {
        "backend": engine.backend_name,
        "device_label": engine.device_label,
        "active_provider": engine.active_provider,
        "total_crops": total,
        "elapsed_sec": round(elapsed, 2),
        "avg_ms_per_crop": round((elapsed * 1000.0) / max(1, total), 2),
        "valid_vn_format_count": valid_count,
        "valid_vn_format_pct": round((valid_count / max(1, total)) * 100.0, 2),
        "exact_match_count": exact_norm,
        "exact_match_pct": round((exact_norm / max(1, total)) * 100.0, 2),
        "mismatch_total": len(mismatches),
        "series_letter_diff_high_conf": series_diff_count,
        "other_mismatches": len(mismatches) - series_diff_count,
        "char_accuracy_pct": round((1.0 - (total_edits / max(1, total_chars))) * 100.0, 2),
        "by_layout": {
            k: {
                "total": v["total"],
                "exact": v["exact"],
                "exact_pct": round((v["exact"] / max(1, v["total"])) * 100.0, 2),
                "char_acc_pct": round((1.0 - (v["edits"] / max(1, v["chars"]))) * 100.0, 2),
            }
            for k, v in by_layout.items()
        },
        "by_color": {
            k: {
                "total": v["total"],
                "exact": v["exact"],
                "exact_pct": round((v["exact"] / max(1, v["total"])) * 100.0, 2),
                "char_acc_pct": round((1.0 - (v["edits"] / max(1, v["chars"]))) * 100.0, 2),
            }
            for k, v in by_color.items()
        },
        "by_split": {
            k: {
                "total": v["total"],
                "exact": v["exact"],
                "exact_pct": round((v["exact"] / max(1, v["total"])) * 100.0, 2),
            }
            for k, v in by_split.items()
        },
        "sample_mismatches": mismatches,
    }
    (output_dir / "ocr_benchmark_fast_plate_ocr.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return report


def parse_args():
    parser = argparse.ArgumentParser(description="Làm sạch ảnh bến xe Huế -> bộ OCR & YOLO chuẩn")
    parser.add_argument("--scan-json", default=DEFAULT_SCAN_JSON)
    parser.add_argument("--manifest-csv", default=DEFAULT_MANIFEST_CSV)
    parser.add_argument("--raw-dir", default=DEFAULT_RAW_DIR)
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--crop-pad", type=float, default=0.06)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--run-ocr-benchmark", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    result = build_datasets(
        scan_json_path=Path(args.scan_json),
        manifest_csv_path=Path(args.manifest_csv),
        raw_dir=Path(args.raw_dir),
        output_dir=Path(args.output_dir),
        crop_pad=args.crop_pad,
        seed=args.seed,
    )
    print(json.dumps(result["summary"], indent=2, ensure_ascii=False))
    if args.run_ocr_benchmark:
        bench = run_ocr_benchmark(result["ocr_records"], Path(args.output_dir), device=args.device)
        print("\n[OCR BENCHMARK SUMMARY]")
        print(json.dumps({k: v for k, v in bench.items() if k != "sample_mismatches"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
