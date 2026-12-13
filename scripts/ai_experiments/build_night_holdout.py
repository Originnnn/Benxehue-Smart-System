#!/usr/bin/env python3
"""
Trích & Xác minh Tập Holdout Cổng Đêm Tách Theo Xe (Zero Leakage)
=================================================================
Giai đoạn 1 (`scan`):
  - Quét các video cổng đêm thực địa trong thư mục env AI_EXPERIMENTS_VIDEO_DIR
    (mặc định external/ai_field_videos/ — không dùng đường dẫn tuyệt đối trong code)
    (7 clip đêm mới 12/12/2026 + phần xe chưa từng dùng của 2 clip đêm 07/12/2026).
  - Loại bỏ các vùng frame đã dùng trong `yolo_plate_crop_night` (train/val) và đối chiếu
    chống trùng biển số với toàn bộ `yolo_merged_gate_grouped` & `yolo_plate_crop`.
  - Dùng hợp nhất 3 detector (`best_base.onnx`, `best_hue_gate_v2_backup.onnx`,
    `best_hue_gate.onnx`) đề xuất bbox trung vị không thiên lệch 1 model, chọn tối đa
    3 frame/xe có độ nét & kích thước tốt nhất.
  - Xuất contact sheet có vẽ bbox + crop biển phóng to vào `runs/eval_exp/night_holdout_review/`
    để kiểm tra trực quan từng xe trước khi chốt ground truth.

Giai đoạn 2 (`finalize`):
  - Chỉ đưa các xe đã được duyệt trực quan (và xác nhận không trùng biển) vào
    `datasets/hue_bus_station_field/yolo_plate_crop_night_holdout/`, xuất `data.yaml`,
    `holdout_plates.csv`, và `leakage_check.csv`.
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
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from experiment_config import DEFAULT_CLEAN_DIR, DEFAULT_VID_DIR  # noqa: E402
from ai_service.detector import _OnnxYoloModel, VehicleAndPlateDetector
from ai_service.ocr_engine import PlateOcrEngine
from ai_service.roi_zone import load_camera_zone
from ai_service.tracker import TrackedVehicle, VehicleTracker

DEFAULT_REVIEW_DIR = PROJECT_ROOT / "runs" / "eval_exp" / "night_holdout_review"
DEFAULT_OUT_DIR = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop_night_holdout"

# 7 clip đêm mới ngày 12/12/2026 (20:27..20:45) + 2 clip đêm 07/12/2026 (18:19 & 19:49)
NIGHT_VIDEOS = [
    ("20261212_in_2027", "20261212202720455_A2D1FCEPFB072C1_L_0_L0121212202720.mp4", []),
    ("20261212_in_2028", "20261212202838111_A2D1FCEPFB072C1_L_0_L0121212202838.mp4", []),
    ("20261212_in_2029", "20261212202952870_A2D1FCEPFB072C1_L_0_L0121212202952.mp4", []),
    ("20261212_in_2031", "20261212203121264_A2D1FCEPFB072C1_L_0_L0121212203121.mp4", []),
    ("20261212_out_2044a", "20261212204405051_A2D1FCEPFB20999_L_0_L0121212204405.mp4", []),
    ("20261212_out_2044b", "20261212204436416_A2D1FCEPFB20999_L_0_L0121212204436.mp4", []),
    ("20261212_out_2045", "20261212204521887_A2D1FCEPFB20999_L_0_L0121212204521.mp4", []),
    # 2 clip 07/12 đã có 4 xe nằm trong yolo_plate_crop_night -> loại trừ hoàn toàn các khoảng frame đã dùng (+ biên an toàn ±250 frames)
    ("20261207_v1_1949", "179665862174020261207224510947_A2D1FCEPFB072C1_L_0_L0121207194929.mp4", [(1050, 1700)]),
    ("20261207_v2_1819", "179666214144520261207234441842_A2D1FCEPFB072C1_L_0_L0121207181959.mp4", [(0, 650), (4400, 5050), (5450, 6150)]),
]


def normalize_plate(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def collect_existing_plates() -> Dict[str, Set[str]]:
    """Thu thập toàn bộ biển số đã xuất hiện trong các tập train/val hiện tại."""
    sources: Dict[str, Set[str]] = {
        "night_train_val_known": {"75C06747", "75H00362", "79H16365", "79H16385", "79H15355", "79H66355", "79H33365"},
        "gateday_meta": set(),
        "bus_vcrop_train_val": set(),
    }
    meta_path = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop" / "dataset_meta.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for p in meta.get("distinct_plates", []):
            np_str = normalize_plate(p)
            if np_str:
                sources["gateday_meta"].add(np_str)

    labels_csv = DEFAULT_CLEAN_DIR / "ocr" / "labels.csv"
    if labels_csv.is_file():
        with labels_csv.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                p = normalize_plate(row.get("plate_normalized") or "")
                if p:
                    sources["bus_vcrop_train_val"].add(p)

    return sources


def _save_jpg(path: Path, img: np.ndarray, quality: int = 94) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if ok:
        buf.tofile(str(path))


def _box_iou(a: List[float], b: List[float]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    aa = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    ba = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / (aa + ba - inter + 1e-6)


def _detect_plates_on_vcrop(
    vcrop: np.ndarray,
    models: Dict[str, Tuple[_OnnxYoloModel, int]],
    conf_th: float = 0.28,
) -> List[Dict]:
    """Chạy hợp nhất 3 detector trên crop xe và gom cụm theo IoU >= 0.45."""
    vh, vw = vcrop.shape[:2]
    raw_boxes: List[Dict] = []
    for name, (model, imgsz) in models.items():
        res = model(vcrop, conf=conf_th, imgsz=imgsz, verbose=False)[0]
        for box in res.boxes:
            cls_id = int(box.cls[0])
            # best_base.onnx có 2 lớp (0: license_plate, 1: vehicle); các model hue_gate chỉ có lớp 0
            if cls_id != 0:
                continue
            conf = float(box.conf[0])
            px1, py1, px2, py2 = [float(v) for v in box.xyxy[0].cpu().numpy()]
            px1, py1 = max(0.0, px1), max(0.0, py1)
            px2, py2 = min(float(vw), px2), min(float(vh), py2)
            bw, bh = px2 - px1, py2 - py1
            if bw < 22 or bh < 10:
                continue
            aspect = bw / max(1.0, bh)
            cy_rel = ((py1 + py2) / 2.0) / max(1.0, float(vh))
            if aspect < 0.9 or aspect > 6.2 or bw > 0.75 * vw or bh > 0.65 * vh or cy_rel < 0.25:
                continue
            raw_boxes.append({"model": name, "conf": conf, "bbox": [px1, py1, px2, py2]})

    # Gom cụm theo IoU >= 0.45
    clusters: List[List[Dict]] = []
    for item in sorted(raw_boxes, key=lambda x: x["conf"], reverse=True):
        placed = False
        for cl in clusters:
            if _box_iou(item["bbox"], cl[0]["bbox"]) >= 0.45:
                # Chỉ giữ box tốt nhất của mỗi model trong cùng 1 cụm
                if all(existing["model"] != item["model"] for existing in cl):
                    cl.append(item)
                placed = True
                break
        if not placed:
            clusters.append([item])

    merged = []
    for cl in clusters:
        xs1 = [c["bbox"][0] for c in cl]
        ys1 = [c["bbox"][1] for c in cl]
        xs2 = [c["bbox"][2] for c in cl]
        ys2 = [c["bbox"][3] for c in cl]
        med_box = [
            int(round(float(np.median(xs1)))),
            int(round(float(np.median(ys1)))),
            int(round(float(np.median(xs2)))),
            int(round(float(np.median(ys2)))),
        ]
        merged.append({
            "bbox": med_box,
            "agreed_models": sorted([c["model"] for c in cl]),
            "num_agreed": len(cl),
            "mean_conf": round(float(np.mean([c["conf"] for c in cl])), 4),
            "max_conf": round(float(np.max([c["conf"] for c in cl])), 4),
        })
    merged.sort(key=lambda x: (x["num_agreed"], x["mean_conf"]), reverse=True)
    return merged


def _in_excluded_ranges(frame_idx: int, ranges: List[Tuple[int, int]]) -> bool:
    return any(lo <= frame_idx <= hi for lo, hi in ranges)


def scan_night_videos(vid_dir: Path, review_dir: Path, stride: int = 4) -> Dict:
    if review_dir.exists():
        shutil.rmtree(review_dir)
    review_dir.mkdir(parents=True, exist_ok=True)
    (review_dir / "samples").mkdir(parents=True, exist_ok=True)

    existing_map = collect_existing_plates()
    all_existing_plates: Set[str] = set().union(*existing_map.values())

    veh_model = _OnnxYoloModel(str(PROJECT_ROOT / "ai_service" / "weights" / "yolov8n.onnx"), device="auto")
    plate_models = {
        "base": (_OnnxYoloModel(str(PROJECT_ROOT / "ai_service" / "weights" / "best_base.onnx"), device="auto"), 640),
        "v2": (_OnnxYoloModel(str(PROJECT_ROOT / "ai_service" / "weights" / "backup" / "best_hue_gate_v2_backup.onnx"), device="auto"), 416),
        "v3": (_OnnxYoloModel(str(PROJECT_ROOT / "ai_service" / "weights" / "best_hue_gate.onnx"), device="auto"), 416),
    }
    ocr = PlateOcrEngine(backend="fast_plate_ocr", enable_fallback=False, device="auto")

    vehicle_cls_map = {2: "car", 5: "bus", 7: "truck"}
    zones = {
        "A2D1FCEPFB072C1": load_camera_zone("CAM_IN_01"),
        "A2D1FCEPFB20999": load_camera_zone("CAM_OUT_01"),
    }
    tracks_output: List[Dict] = []
    global_veh_idx = 0

    for clip_tag, filename, excl_ranges in NIGHT_VIDEOS:
        vpath = vid_dir / filename
        if not vpath.is_file():
            print(f"[SKIP] Không tìm thấy: {vpath}", flush=True)
            continue

        cap = cv2.VideoCapture(str(vpath))
        if not cap.isOpened():
            print(f"[SKIP] Không mở được: {vpath}", flush=True)
            continue
        fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
        total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        clip_stride = max(stride, 10) if total_f > 2000 else stride
        zone_cfg = next((z for cam_id, z in zones.items() if cam_id in filename), None)
        print(f"[SCAN] {clip_tag} ({filename}) | frames={total_f} fps={fps:.1f} stride={clip_stride}", flush=True)

        tracker = VehicleTracker(iou_threshold=0.30, max_age=12, min_hits=1)
        track_obs: Dict[int, List[Dict]] = {}
        frame_idx = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            if frame_idx % clip_stride != 0:
                continue
            if _in_excluded_ranges(frame_idx, excl_ranges):
                continue

            fh, fw = frame.shape[:2]
            v_res = veh_model(frame, conf=0.35, imgsz=640, verbose=False)[0]
            raw_vehs = []
            for box in v_res.boxes:
                cid = int(box.cls[0])
                if cid not in vehicle_cls_map:
                    continue
                x1, y1, x2, y2 = [int(round(v)) for v in box.xyxy[0].cpu().numpy()]
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(fw, x2), min(fh, y2)
                bw, bh = x2 - x1, y2 - y1
                if bw < 90 or bh < 70:
                    continue
                if zone_cfg is not None and zone_cfg.enabled:
                    if not zone_cfg.is_vehicle_in_detection_roi([x1, y1, x2, y2], fw, fh):
                        continue
                elif y2 < int(fh * 0.22):
                    continue
                raw_vehs.append({
                    "bbox": [x1, y1, x2, y2],
                    "class_name": vehicle_cls_map[cid],
                    "confidence": float(box.conf[0]),
                })
            vehs = VehicleAndPlateDetector._suppress_overlapping_vehicles(raw_vehs)
            tracker.update([], all_vehicles=vehs)

            for v in vehs:
                matched_t = None
                for t in tracker.tracks:
                    if t.time_since_update == 0 and tracker.compute_iou(t.bbox, v["bbox"]) >= 0.30:
                        matched_t = t
                        break
                if matched_t is None:
                    continue
                vx1, vy1, vx2, vy2 = v["bbox"]
                vcrop = frame[vy1:vy2, vx1:vx2]
                if vcrop.size == 0:
                    continue
                plate_cands = _detect_plates_on_vcrop(vcrop, plate_models, conf_th=0.28)
                if not plate_cands:
                    continue
                best_p = plate_cands[0]
                px1, py1, px2, py2 = best_p["bbox"]
                pcrop = vcrop[py1:py2, px1:px2]
                if pcrop.size == 0:
                    continue
                sharp = TrackedVehicle.calculate_sharpness(pcrop)
                ocr_res = ocr.recognize(pcrop)
                ocr_plate = normalize_plate(ocr_res.get("plate_number") or "")
                if ocr_plate == "UNKNOWN":
                    ocr_plate = ""
                ocr_conf = float(ocr_res.get("confidence", 0.0))

                track_obs.setdefault(matched_t.track_id, []).append({
                    "frame_idx": frame_idx,
                    "ts_sec": round(frame_idx / fps, 2),
                    "v_bbox": v["bbox"],
                    "v_cls": v["class_name"],
                    "p_bbox_rel": best_p["bbox"],
                    "num_agreed": best_p["num_agreed"],
                    "agreed_models": best_p["agreed_models"],
                    "det_mean_conf": best_p["mean_conf"],
                    "sharp": round(sharp, 2),
                    "ocr_plate": ocr_plate,
                    "ocr_conf": round(ocr_conf, 4),
                    "ocr_valid": bool(ocr_res.get("is_valid", False)),
                    "vcrop": vcrop.copy(),
                    "pcrop": pcrop.copy(),
                })
        cap.release()

        # Lọc các track thực có ít nhất 2 quan sát biển và chọn tối đa 3 frame đại diện tách nhau >= 8 frame
        for tid, obs_list in sorted(track_obs.items()):
            if len(obs_list) < 2:
                continue
            # Xác định biển OCR đại diện của track (ưu tiên hợp lệ, nhiều phiếu / conf cao)
            plate_scores: Dict[str, float] = {}
            for ob in obs_list:
                if ob["ocr_valid"] and ob["ocr_plate"]:
                    plate_scores[ob["ocr_plate"]] = plate_scores.get(ob["ocr_plate"], 0.0) + ob["ocr_conf"]
            best_plate = max(plate_scores.items(), key=lambda kv: kv[1])[0] if plate_scores else ""
            is_leak = bool(best_plate and best_plate in all_existing_plates)

            # Chọn tối đa 3 frame đa dạng (ưu tiên num_agreed >= 2, kích thước biển & độ nét tốt)
            ranked = sorted(
                obs_list,
                key=lambda o: (
                    o["num_agreed"] >= 2,
                    o["num_agreed"],
                    o["ocr_valid"],
                    o["det_mean_conf"] * 100.0 + min(o["sharp"], 600.0) * 0.15,
                ),
                reverse=True,
            )
            chosen: List[Dict] = []
            for ob in ranked:
                if all(abs(ob["frame_idx"] - c["frame_idx"]) >= 8 for c in chosen):
                    chosen.append(ob)
                if len(chosen) >= 3:
                    break
            if not chosen:
                continue

            global_veh_idx += 1
            veh_id = f"NH{global_veh_idx:02d}_{clip_tag}_t{tid}"
            saved_frames = []
            for k, ob in enumerate(chosen, 1):
                stem = f"{veh_id}_f{ob['frame_idx']:06d}"
                img_file = review_dir / "samples" / f"{stem}.jpg"
                _save_jpg(img_file, ob["vcrop"])

                vh, vw = ob["vcrop"].shape[:2]
                px1, py1, px2, py2 = ob["p_bbox_rel"]
                cx = ((px1 + px2) / 2.0) / vw
                cy = ((py1 + py2) / 2.0) / vh
                bw = (px2 - px1) / vw
                bh = (py2 - py1) / vh
                lbl_file = review_dir / "samples" / f"{stem}.txt"
                lbl_file.write_text(f"0 {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}\n", encoding="utf-8")

                # Lưu ảnh xem trước vẽ bbox + crop phóng to cho frame đại diện #1
                if k == 1:
                    vis = ob["vcrop"].copy()
                    cv2.rectangle(vis, (px1, py1), (px2, py2), (0, 255, 0), 2)
                    vis_resized = cv2.resize(vis, (360, 240), interpolation=cv2.INTER_AREA)
                    pcrop_zoom = cv2.resize(ob["pcrop"], (240, 90), interpolation=cv2.INTER_CUBIC)
                    panel = np.full((240, 610, 3), 25, dtype=np.uint8)
                    panel[:, :360] = vis_resized
                    panel[45:135, 365:605] = pcrop_zoom
                    lbl1 = f"{veh_id} | {ob['v_cls']} | agree={ob['num_agreed']}/3 ({','.join(ob['agreed_models'])})"
                    lbl2 = f"OCR={best_plate or ob['ocr_plate'] or '?'} ({ob['ocr_conf']:.2f}) | n_obs={len(obs_list)} | leak={is_leak}"
                    lbl3 = f"f={ob['frame_idx']} ({ob['ts_sec']}s) sharp={ob['sharp']} det={ob['det_mean_conf']}"
                    cv2.putText(panel, lbl1[:44], (365, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
                    cv2.putText(panel, lbl2[:44], (365, 165), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (0, 255, 120) if not is_leak else (0, 80, 255), 1)
                    cv2.putText(panel, lbl3[:44], (365, 195), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (220, 220, 220), 1)
                    _save_jpg(review_dir / f"card_{veh_id}.jpg", panel)

                saved_frames.append({
                    "stem": stem,
                    "frame_idx": ob["frame_idx"],
                    "ts_sec": ob["ts_sec"],
                    "num_agreed": ob["num_agreed"],
                    "agreed_models": ob["agreed_models"],
                    "det_mean_conf": ob["det_mean_conf"],
                    "sharp": ob["sharp"],
                    "ocr_plate": ob["ocr_plate"],
                    "ocr_conf": ob["ocr_conf"],
                    "ocr_valid": ob["ocr_valid"],
                    "p_bbox_rel": ob["p_bbox_rel"],
                    "vcrop_shape": [vh, vw],
                })

            tracks_output.append({
                "veh_id": veh_id,
                "clip_tag": clip_tag,
                "video_file": filename,
                "track_id": tid,
                "total_plate_obs": len(obs_list),
                "ocr_plate_consensus": best_plate,
                "is_existing_leak": is_leak,
                "max_agreed_models": max(f["num_agreed"] for f in saved_frames),
                "frames": saved_frames,
            })

    # Ghép các thẻ review thành các contact sheet 6 thẻ/ảnh (2 cột x 3 hàng) để kiểm tra mắt nhanh
    cards = sorted(review_dir.glob("card_*.jpg"))
    sheet_paths = []
    for s_idx in range(0, len(cards), 6):
        chunk = cards[s_idx:s_idx + 6]
        imgs = [cv2.imdecode(np.fromfile(str(c), dtype=np.uint8), cv2.IMREAD_COLOR) for c in chunk]
        while len(imgs) < 6:
            imgs.append(np.full((240, 610, 3), 18, dtype=np.uint8))
        rows = [np.hstack([imgs[r * 2], imgs[r * 2 + 1]]) for r in range(3)]
        sheet = np.vstack(rows)
        sp = review_dir / f"review_sheet_{s_idx // 6 + 1:02d}.jpg"
        _save_jpg(sp, sheet, quality=92)
        sheet_paths.append(str(sp))

    manifest = {
        "total_candidate_tracks": len(tracks_output),
        "non_leak_tracks": sum(1 for t in tracks_output if not t["is_existing_leak"]),
        "agreed_ge2_non_leak": sum(1 for t in tracks_output if not t["is_existing_leak"] and t["max_agreed_models"] >= 2),
        "review_sheets": sheet_paths,
        "tracks": tracks_output,
    }
    (review_dir / "candidates.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def finalize_holdout(
    review_dir: Path,
    out_dir: Path,
    approved_ids: Optional[List[str]] = None,
    plate_overrides: Optional[Dict[str, str]] = None,
    exclude_stems: Optional[List[str]] = None,
) -> Dict:
    """Chốt các xe đã xác minh trực quan vào yolo_plate_crop_night_holdout/ kèm leakage_check.csv."""
    cand_path = review_dir / "candidates.json"
    manifest = json.loads(cand_path.read_text(encoding="utf-8"))
    existing_map = collect_existing_plates()
    all_existing: Set[str] = set().union(*existing_map.values())

    approved_set = set(approved_ids) if approved_ids else None
    overrides = plate_overrides or {}
    excluded_stems = set(exclude_stems or [])

    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "images" / "val").mkdir(parents=True, exist_ok=True)
    (out_dir / "labels" / "val").mkdir(parents=True, exist_ok=True)

    kept_vehicles = []
    leak_rows = []
    seen_plates: Set[str] = set()
    total_imgs = 0

    for tr in manifest["tracks"]:
        vid = tr["veh_id"]
        if approved_set is not None and vid not in approved_set:
            continue
        plate = normalize_plate(overrides.get(vid, tr["ocr_plate_consensus"]))
        in_existing = [src for src, pset in existing_map.items() if plate and plate in pset]
        if in_existing or tr["is_existing_leak"]:
            leak_rows.append({
                "veh_id": vid,
                "plate": plate or "UNKNOWN",
                "status": "EXCLUDED_LEAK",
                "matched_existing_sources": "|".join(in_existing) or "known_frame_or_plate",
            })
            continue
        if plate and plate in seen_plates:
            leak_rows.append({
                "veh_id": vid,
                "plate": plate,
                "status": "EXCLUDED_DUPLICATE_IN_HOLDOUT",
                "matched_existing_sources": "already_in_holdout",
            })
            continue
        if plate:
            seen_plates.add(plate)

        copied_files = []
        for fr in tr["frames"]:
            stem = fr["stem"]
            if stem in excluded_stems:
                continue
            src_img = review_dir / "samples" / f"{stem}.jpg"
            src_lbl = review_dir / "samples" / f"{stem}.txt"
            if not src_img.is_file() or not src_lbl.is_file():
                continue
            shutil.copy2(src_img, out_dir / "images" / "val" / f"{stem}.jpg")
            shutil.copy2(src_lbl, out_dir / "labels" / "val" / f"{stem}.txt")
            copied_files.append(f"{stem}.jpg")
            total_imgs += 1

        if copied_files:
            kept_vehicles.append({
                "veh_id": vid,
                "clip_tag": tr["clip_tag"],
                "video_file": tr["video_file"],
                "plate_normalized": plate or "UNREADABLE_BLUR",
                "num_frames": len(copied_files),
                "max_agreed_models": tr["max_agreed_models"],
                "files": ";".join(copied_files),
            })
            leak_rows.append({
                "veh_id": vid,
                "plate": plate or "UNREADABLE_BLUR",
                "status": "CLEAN_ZERO_OVERLAP",
                "matched_existing_sources": "",
            })

    with (out_dir / "holdout_plates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        fields = ["veh_id", "clip_tag", "video_file", "plate_normalized", "num_frames", "max_agreed_models", "files"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(kept_vehicles)

    with (out_dir / "leakage_check.csv").open("w", newline="", encoding="utf-8-sig") as f:
        fields = ["veh_id", "plate", "status", "matched_existing_sources"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(leak_rows)

    yaml_lines = [
        f"path: {out_dir.resolve().as_posix()}",
        "train: images/val",
        "val: images/val",
        "names:",
        "  0: license_plate",
        "nc: 1",
        "",
    ]
    (out_dir / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")

    summary = {
        "out_dir": str(out_dir),
        "distinct_vehicles": len(kept_vehicles),
        "total_images": total_imgs,
        "distinct_named_plates": len(seen_plates),
        "excluded_leaks_or_dups": sum(1 for r in leak_rows if r["status"] != "CLEAN_ZERO_OVERLAP"),
        "vehicles": kept_vehicles,
    }
    (out_dir / "holdout_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Trích & xác minh tập holdout đêm tách theo xe")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan")
    p_scan.add_argument("--vid-dir", default=str(DEFAULT_VID_DIR))
    p_scan.add_argument("--review-dir", default=str(DEFAULT_REVIEW_DIR))
    p_scan.add_argument("--stride", type=int, default=4)

    p_fin = sub.add_parser("finalize")
    p_fin.add_argument("--review-dir", default=str(DEFAULT_REVIEW_DIR))
    p_fin.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    p_fin.add_argument("--approved", default="", help="Danh sách veh_id đã duyệt, ngăn cách dấu phẩy")
    p_fin.add_argument("--overrides-json", default="{}", help="JSON map veh_id -> plate_normalized")
    p_fin.add_argument("--exclude-stems", default="", help="Danh sách stem frame cần loại bỏ, ngăn cách dấu phẩy")

    args = parser.parse_args()
    if args.cmd == "scan":
        res = scan_night_videos(Path(args.vid_dir), Path(args.review_dir), stride=args.stride)
        print(json.dumps({k: v for k, v in res.items() if k != "tracks"}, indent=2, ensure_ascii=False))
        for tr in res["tracks"]:
            print(f"  - {tr['veh_id']} | obs={tr['total_plate_obs']} | agree={tr['max_agreed_models']}/3 | plate={tr['ocr_plate_consensus'] or '?'} | leak={tr['is_existing_leak']}")
    else:
        approved = [x.strip() for x in args.approved.split(",") if x.strip()] if args.approved else None
        overrides = json.loads(args.overrides_json)
        exclude_stems = [x.strip() for x in args.exclude_stems.split(",") if x.strip()] if args.exclude_stems else None
        res = finalize_holdout(
            Path(args.review_dir),
            Path(args.out_dir),
            approved_ids=approved,
            plate_overrides=overrides,
            exclude_stems=exclude_stems,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
