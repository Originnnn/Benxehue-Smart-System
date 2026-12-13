# -*- coding: utf-8 -*-
"""Thiet ke trigger_zone moi cho A/B: tang dien tich, giu detection_roi nguyen ven.

Nguyen tac:
- trigger_zone van la tap con cua detection_roi.
- Diem trai tren canh trai cua detection_roi duoc nang len sao cho khoang dem
  Pre-Read con lai (theo phuong doc) = PRE_READ_RATIO * chieu cao detection_roi.
- Diem noi ben phai (dang nam tren canh tren cua detection_roi) giu nguyen,
  cac diem con lai giu nguyen -> barie chi co the mo som hon, khong doi vung nhan dien.
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np

ROOT = Path.cwd()
CFG = ROOT / "ai_service/roi_config.json"
OUT = ROOT / "runs/eval_audit/roi_ab"
OUT.mkdir(parents=True, exist_ok=True)

PRE_READ_RATIO = 0.30  # 30% chieu cao detection_roi (nam trong khoang an toan 25%-35%)

CAMERAS = ["CAM_IN_01", "CAM_OUT_01"]


def area(poly):
    pts = [(float(x), float(y)) for x, y in poly]
    s = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def y_on_segment(x, a, b):
    """y tren doan thang a-b tai hoanh do x (a,b = (x,y))."""
    (x1, y1), (x2, y2) = a, b
    if abs(x2 - x1) < 1e-12:
        return None
    t = (x - x1) / (x2 - x1)
    if t < -1e-9 or t > 1 + 1e-9:
        return None
    return y1 + t * (y2 - y1)


def top_y(x, top_chain):
    for a, b in zip(top_chain[:-1], top_chain[1:]):
        y = y_on_segment(x, a, b)
        if y is not None:
            return y
    raise ValueError(f"x={x} ngoai top chain")


def x_on_left_edge(y, left_a, left_b):
    """Giao diem duong ngang y voi canh trai (tra ve x)."""
    (x1, y1), (x2, y2) = left_a, left_b
    t = (y - y1) / (y2 - y1)
    return x1 + t * (x2 - x1)


def fmt(v):
    return round(float(v), 4)


cfg = json.loads(CFG.read_text(encoding="utf-8"))
candidate = {}
report = {}

for cam in CAMERAS:
    entry = cfg[cam]
    detection = [list(map(float, p)) for p in entry["detection_roi"]]
    trigger_old = [list(map(float, p)) for p in entry["trigger_zone"]]
    top_chain = detection[:3]
    left_a, left_b = detection[-1], detection[0]  # canh trai: diem cuoi -> diem dau
    roi_ymin = min(p[1] for p in detection)
    roi_ymax = max(p[1] for p in detection)
    roi_h = roi_ymax - roi_ymin

    old_left = trigger_old[0]
    join = trigger_old[1]
    # Xac nhan diem noi nam tren canh tren cua detection_roi
    assert abs(top_y(join[0], top_chain) - join[1]) < 0.01, f"{cam}: join point khong nam tren canh tren"
    assert abs(x_on_left_edge(old_left[1], left_a, left_b) - old_left[0]) < 0.01, f"{cam}: diem trai khong nam tren canh trai"

    target_left_y = top_y(old_left[0], top_chain) + PRE_READ_RATIO * roi_h
    new_left = [fmt(x_on_left_edge(target_left_y, left_a, left_b)), fmt(target_left_y)]
    trigger_new = [new_left] + [list(p) for p in trigger_old[1:]]

    candidate[cam] = dict(entry)
    candidate[cam]["trigger_zone"] = [[fmt(x), fmt(y)] for x, y in trigger_new]

    # Bang khoang dem Pre-Read theo chieu doc (px @1080p, % roi_h)
    rows = []
    for x in [0.22, 0.30, 0.40, 0.50, 0.60, 0.70, 0.74]:
        def trig_top(xq, poly):
            # tim giao voi doan dau (diem trai -> diem noi)
            for a, b in zip(poly[:-1], poly[1:]):
                y = y_on_segment(xq, a, b)
                if y is not None:
                    return y
            return None
        rb = trig_top(x, trigger_old)
        rn = trig_top(x, trigger_new)
        if rb is None:
            continue
        gap_b = (rb - top_y(x, top_chain))
        gap_n = (rn - top_y(x, top_chain))
        rows.append({
            "x": x,
            "pre_read_before_pct": round(gap_b / roi_h * 100, 1),
            "pre_read_after_pct": round(gap_n / roi_h * 100, 1),
            "trigger_up_px_1080p": round((rb - rn) * 1080),
        })

    report[cam] = {
        "detection_roi_unchanged": detection == [list(map(float, p)) for p in entry["detection_roi"]],
        "roi_height_norm": round(roi_h, 4),
        "pre_read_ratio_target": PRE_READ_RATIO,
        "trigger_left_old": [fmt(old_left[0]), fmt(old_left[1])],
        "trigger_left_new": new_left,
        "trigger_join_kept": [fmt(join[0]), fmt(join[1])],
        "area_roi": round(area(detection), 4),
        "area_trigger_before": round(area(trigger_old), 4),
        "area_trigger_after": round(area(trigger_new), 4),
        "area_trigger_increase_pct": round((area(trigger_new) / area(trigger_old) - 1) * 100, 2),
        "pre_read_area_before": round(area(detection) - area(trigger_old), 4),
        "pre_read_area_after": round(area(detection) - area(trigger_new), 4),
        "pre_read_area_reduction_pct": round((1 - (area(detection) - area(trigger_new)) / (area(detection) - area(trigger_old))) * 100, 2),
        "buffer_rows": rows,
        "trigger_zone_new": candidate[cam]["trigger_zone"],
    }

(OUT / "roi_candidate.json").write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(OUT / "roi_baseline.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(OUT / "roi_design_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Anh overlay dinh vi: frame that + polygon truoc/sau
CLIPS = [
    ("CAM_IN_01", ROOT / "docs/demo_videos/CAM_IN_01_Highlight_98s.mp4", 30.0),
    ("CAM_OUT_01", ROOT / "docs/demo_videos/CAM_OUT_01_Highlight_146s.mp4", 55.0),
    ("night_v2", ROOT / "datasets/hue_gate_night_eval/night_gate_highlight_v2.mp4", 30.0),
]
CAM_FOR_CLIP = {"CAM_IN_01": "CAM_IN_01", "CAM_OUT_01": "CAM_OUT_01", "night_v2": "CAM_IN_01"}

def poly_px(poly, w, h):
    return np.array([[int(round(x * w)), int(round(y * h))] for x, y in poly], dtype=np.int32)

for name, clip, ts in CLIPS:
    cam = CAM_FOR_CLIP[name]
    cap = cv2.VideoCapture(str(clip))
    if not cap.isOpened():
        print("WARN khong mo duoc", clip)
        continue
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(ts * fps))
    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        print("WARN khong doc duoc frame", clip)
        continue
    h, w = frame.shape[:2]
    ov = frame.copy()
    roi = cfg[cam]["detection_roi"]
    old = cfg[cam]["trigger_zone"]
    new = candidate[cam]["trigger_zone"]
    cv2.polylines(ov, [poly_px(roi, w, h)], True, (255, 160, 0), 3)        # xanh duong: detection_roi
    cv2.polylines(ov, [poly_px(old, w, h)], True, (0, 0, 255), 3)          # do: trigger cu
    cv2.polylines(ov, [poly_px(new, w, h)], True, (0, 220, 0), 3)          # xanh la: trigger moi
    cv2.putText(ov, "BLUE=detection_roi  RED=trigger truoc  GREEN=trigger sau", (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 4)
    cv2.putText(ov, "BLUE=detection_roi  RED=trigger truoc  GREEN=trigger sau", (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    out_path = OUT / f"preview_{name}_polygons.jpg"
    ok2, buf = cv2.imencode(".jpg", ov, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    if ok2:
        out_path.write_bytes(buf.tobytes())
    print("preview", out_path, w, "x", h)

print(json.dumps(report, ensure_ascii=False, indent=2))
