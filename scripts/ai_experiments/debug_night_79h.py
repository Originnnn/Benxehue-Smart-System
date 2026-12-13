#!/usr/bin/env python3
"""
Điều tra chuyên sâu ca đêm 79H16365 vs 79H66355 & Quét ngưỡng conf ban đêm
===========================================================================
1. Chạy song song detector baseline (best_hue_gate.onnx) và v3 trên các frame
   của Track #5 (đoạn t=25s..38s) trong night_gate_highlight_v2.mp4.
2. Lưu crop xe (kèm bbox 2 màu: Xanh dương = baseline, Xanh lá = v3), crop biển số
   của từng model và bảng kết quả OCR từng frame vào `runs/eval_exp/night_79H_debug/`.
3. Chạy pipeline v3 với stride=1, stride=2, stride=4 trên đoạn clip đêm để kiểm tra độ ổn định.
4. Đánh giá P/R/mAP50/mAP50-95 trên yolo_plate_crop_night/val ở các ngưỡng conf
   (0.25, 0.35, 0.45, 0.55) cho cả baseline và v3.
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
import sys
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from ai_service.alpr_pipeline import AlprPipeline
from ai_service.detector import VehicleAndPlateDetector
from ai_service.evaluate import run_evaluation
from ai_service.ocr_engine import PlateOcrEngine
from ai_service.roi_zone import load_camera_zone


def _bbox_iou(b1: Optional[List[int]], b2: Optional[List[int]]) -> float:
    if not b1 or not b2:
        return 0.0
    ix1, iy1 = max(b1[0], b2[0]), max(b1[1], b2[1])
    ix2, iy2 = min(b1[2], b2[2]), min(b1[3], b2[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    a1 = max(0, b1[2] - b1[0]) * max(0, b1[3] - b1[1])
    a2 = max(0, b2[2] - b2[0]) * max(0, b2[3] - b2[1])
    union = a1 + a2 - inter
    return round(inter / float(union), 4) if union > 0 else 0.0


def _save_jpg(path: Path, img: np.ndarray) -> None:
    if img is None or img.size == 0:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    if ok:
        buf.tofile(str(path))


def debug_night_79h_frames(
    video_path: Path,
    baseline_onnx: Path,
    candidate_onnx: Path,
    out_dir: Path,
) -> Dict:
    """So sánh từng frame của ca xe đêm 79H (baseline vs v3) ở stride=4."""
    out_dir.mkdir(parents=True, exist_ok=True)
    zone = load_camera_zone("CAM_IN_01")
    roi_poly = zone.detection_roi if zone else None

    det_base = VehicleAndPlateDetector(plate_model_path=str(baseline_onnx), device="auto")
    det_v3 = VehicleAndPlateDetector(plate_model_path=str(candidate_onnx), device="auto")
    ocr = PlateOcrEngine(backend="fast_plate_ocr", enable_fallback=False, device="auto")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    frame_idx = 0
    rows: List[Dict] = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame_idx += 1
        if frame_idx % 4 != 0:
            continue
        ts_sec = frame_idx / fps
        if ts_sec < 25.0 or ts_sec > 38.0:
            continue

        res_base = det_base.detect(frame, conf_threshold=0.35, roi_polygon=roi_poly)
        res_v3 = det_v3.detect(frame, conf_threshold=0.35, roi_polygon=roi_poly)

        m_base = res_base["matches"][0] if res_base["matches"] else None
        m_v3 = res_v3["matches"][0] if res_v3["matches"] else None
        v_box = (
            (m_v3["vehicle"]["bbox"] if m_v3 else None)
            or (m_base["vehicle"]["bbox"] if m_base else None)
            or (res_v3["vehicles"][0]["bbox"] if res_v3["vehicles"] else None)
        )
        if not m_base and not m_v3:
            continue

        b_box = m_base["plate"]["bbox"] if m_base else None
        v3_box = m_v3["plate"]["bbox"] if m_v3 else None

        b_ocr = ocr.recognize(m_base["plate"]["crop"]) if m_base else {}
        v3_ocr = ocr.recognize(m_v3["plate"]["crop"]) if m_v3 else {}

        tag = f"f{frame_idx:04d}_{ts_sec:.1f}s"
        if m_base:
            _save_jpg(out_dir / f"{tag}_plate_base.jpg", m_base["plate"]["crop"])
        if m_v3:
            _save_jpg(out_dir / f"{tag}_plate_v3.jpg", m_v3["plate"]["crop"])

        if v_box is not None:
            vx1, vy1, vx2, vy2 = v_box
            vcrop = frame[vy1:vy2, vx1:vx2].copy()
            if b_box:
                cv2.rectangle(
                    vcrop,
                    (b_box[0] - vx1, b_box[1] - vy1),
                    (b_box[2] - vx1, b_box[3] - vy1),
                    (255, 140, 0),  # Xanh dương = Baseline
                    2,
                )
            if v3_box:
                cv2.rectangle(
                    vcrop,
                    (v3_box[0] - vx1, v3_box[1] - vy1),
                    (v3_box[2] - vx1, v3_box[3] - vy1),
                    (0, 230, 0),  # Xanh lá = v3
                    2,
                )
            cv2.putText(
                vcrop,
                f"Base(Blue): {b_ocr.get('plate_number','-')} ({b_ocr.get('confidence',0):.2f})",
                (10, 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 160, 40),
                2,
            )
            cv2.putText(
                vcrop,
                f"v3(Green): {v3_ocr.get('plate_number','-')} ({v3_ocr.get('confidence',0):.2f})",
                (10, 56),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 230, 0),
                2,
            )
            _save_jpg(out_dir / f"{tag}_vehicle_bbox_compare.jpg", vcrop)

        rows.append({
            "frame_idx": frame_idx,
            "ts_sec": round(ts_sec, 2),
            "base_plate_bbox": json.dumps(b_box),
            "base_det_conf": m_base["plate"]["confidence"] if m_base else None,
            "base_ocr_plate": b_ocr.get("plate_number", ""),
            "base_ocr_raw": "|".join(b_ocr.get("raw_lines", [])),
            "base_ocr_conf": b_ocr.get("confidence", 0.0),
            "v3_plate_bbox": json.dumps(v3_box),
            "v3_det_conf": m_v3["plate"]["confidence"] if m_v3 else None,
            "v3_ocr_plate": v3_ocr.get("plate_number", ""),
            "v3_ocr_raw": "|".join(v3_ocr.get("raw_lines", [])),
            "v3_ocr_conf": v3_ocr.get("confidence", 0.0),
            "bbox_iou": _bbox_iou(b_box, v3_box),
        })

    cap.release()

    with (out_dir / "frame_comparison.csv").open("w", newline="", encoding="utf-8-sig") as f:
        if rows:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    return {"frames_logged": len(rows), "rows": rows}


def run_stride_stability(video_path: Path, candidate_onnx: Path, out_dir: Path) -> Dict:
    """Chạy v3 với stride=1, 2, 4 trên clip đêm để kiểm tra độ ổn định consensus."""
    results = {}
    for stride in (1, 2, 4):
        snap_dir = out_dir / f"stride_{stride}_snapshots"
        snap_dir.mkdir(parents=True, exist_ok=True)
        pipeline = AlprPipeline(
            camera_code="CAM_IN_01",
            gate_type="in",
            snapshots_dir=str(snap_dir),
            send_api=False,
            plate_model_path=str(candidate_onnx),
            offline_queue_db=str(out_dir / f"tmp_stride_{stride}.db"),
        )
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
        frame_idx = 0
        events = []
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            if frame_idx % stride != 0:
                continue
            evs = pipeline.process_frame(frame, frame_ts=frame_idx / fps)
            for ev in evs:
                ev["video_ts_sec"] = round(frame_idx / fps, 2)
                events.append(ev)
        cap.release()
        results[f"stride_{stride}"] = [
            {
                "video_ts_sec": ev["video_ts_sec"],
                "detected_plate": ev["detected_plate"],
                "confidence": ev["confidence"],
                "votes": ev["votes"],
                "plate_crop_path": ev["plate_crop_path"],
            }
            for ev in events
        ]
    (out_dir / "stride_comparison.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return results


def run_night_conf_sweep(
    baseline_pt: Path,
    baseline_onnx: Path,
    candidate_pt: Path,
    candidate_onnx: Path,
    night_yaml: Path,
    out_json: Path,
) -> Dict:
    """Quét conf=0.25, 0.35, 0.45, 0.55 trên yolo_plate_crop_night/val."""
    models = {
        "baseline_pt": baseline_pt,
        "baseline_onnx": baseline_onnx,
        "v3_pt": candidate_pt,
        "v3_onnx": candidate_onnx,
    }
    confs = [0.25, 0.35, 0.45, 0.55]
    sweep: Dict[str, Dict] = {}

    for m_name, w_path in models.items():
        sweep[m_name] = {}
        for conf in confs:
            args = argparse.Namespace(
                weights=str(w_path),
                data=str(night_yaml),
                split="val",
                conf=conf,
                iou=0.50,
                out_json=None,
            )
            payload = run_evaluation(args)
            sweep[m_name][str(conf)] = {
                "precision": round(payload["metrics"]["precision"], 4),
                "recall": round(payload["metrics"]["recall"], 4),
                "map50": round(payload["metrics"]["map50"], 4),
                "map50_95": round(payload["metrics"]["map50_95"], 4),
            }

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(sweep, indent=2, ensure_ascii=False), encoding="utf-8")
    return sweep


def main():
    parser = argparse.ArgumentParser(description="Debug ca đêm 79H và quét conf trên yolo_plate_crop_night/val")
    parser.add_argument("--baseline-pt", default="ai_service/weights/best_hue_gate.pt")
    parser.add_argument("--baseline-onnx", default="ai_service/weights/best_hue_gate.onnx")
    parser.add_argument("--candidate-pt", required=True)
    parser.add_argument("--candidate-onnx", required=True)
    parser.add_argument("--video", default="datasets/hue_gate_night_eval/night_gate_highlight_v2.mp4")
    parser.add_argument("--night-yaml", default="datasets/hue_bus_station_field/yolo_plate_crop_night/data.yaml")
    parser.add_argument("--out-dir", default="runs/eval_exp/night_79H_debug")
    parser.add_argument("--sweep-json", default="runs/eval_exp/night_conf_sweep.json")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    frame_info = debug_night_79h_frames(
        Path(args.video), Path(args.baseline_onnx), Path(args.candidate_onnx), out_dir
    )
    stride_info = run_stride_stability(Path(args.video), Path(args.candidate_onnx), out_dir)
    sweep_info = run_night_conf_sweep(
        Path(args.baseline_pt),
        Path(args.baseline_onnx),
        Path(args.candidate_pt),
        Path(args.candidate_onnx),
        Path(args.night_yaml),
        Path(args.sweep_json),
    )

    print("\n[NIGHT 79H STRIDE COMPARISON]")
    print(json.dumps(stride_info, indent=2, ensure_ascii=False))
    print("\n[NIGHT CONF SWEEP]")
    print(json.dumps(sweep_info, indent=2, ensure_ascii=False))
    print(f"\n[DONE] Logged {frame_info['frames_logged']} frames to {out_dir}")


if __name__ == "__main__":
    main()
