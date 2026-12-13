# -*- coding: utf-8 -*-
"""Xuat anh overlay so sanh TRUOC/SAU cho A/B trigger_zone.

Moi cap xe: panel trai = frame luc chot o baseline (trigger cu, do), panel phai =
frame luc chot o candidate (trigger moi, xanh la). Kem ROI lon (xanh duong) + bbox bien.
"""
import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path.cwd()
OUT = ROOT / "runs/eval_audit/roi_ab"
BASE = json.loads((OUT / "roi_baseline.json").read_text(encoding="utf-8"))
CAND = json.loads((OUT / "roi_candidate.json").read_text(encoding="utf-8"))
PANEL_W = 760


def imread_u(path):
    try:
        buf = np.fromfile(str(path), dtype=np.uint8)
        return cv2.imdecode(buf, cv2.IMREAD_COLOR)
    except Exception:
        return None


def imwrite_u(path, img, quality=88):
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if ok:
        Path(path).write_bytes(buf.tobytes())
    return ok


def poly_px(poly, w, h):
    return np.array([[int(round(x * w)), int(round(y * h))] for x, y in poly], dtype=np.int32)


def draw_panel(frame, cam, arm, bbox, header, sub):
    h, w = frame.shape[:2]
    ov = frame.copy()
    roi = BASE[cam]["detection_roi"]
    trig = BASE[cam]["trigger_zone"] if arm == "baseline" else CAND[cam]["trigger_zone"]
    cv2.polylines(ov, [poly_px(roi, w, h)], True, (255, 160, 0), 4)
    color = (0, 0, 255) if arm == "baseline" else (0, 220, 0)
    cv2.polylines(ov, [poly_px(trig, w, h)], True, color, 5)
    if bbox and len(bbox) == 4:
        x1, y1, x2, y2 = [int(v) for v in bbox]
        cv2.rectangle(ov, (x1, y1), (x2, y2), (0, 255, 255), 3)
    scale = PANEL_W / float(w)
    panel = cv2.resize(ov, (PANEL_W, int(round(h * scale))), interpolation=cv2.INTER_AREA)
    bar_h = 64
    canvas = np.zeros((panel.shape[0] + bar_h, PANEL_W, 3), np.uint8)
    canvas[bar_h:] = panel
    cv2.putText(canvas, header, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(canvas, sub, (12, 54), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 255), 2, cv2.LINE_AA)
    # chu thich mau polygon
    cv2.line(canvas, (PANEL_W - 250, 20), (PANEL_W - 210, 20), (255, 160, 0), 4)
    cv2.putText(canvas, "ROI lon", (PANEL_W - 200, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.line(canvas, (PANEL_W - 250, 46), (PANEL_W - 210, 46), color, 4)
    cv2.putText(canvas, "trigger_" + ("truoc" if arm == "baseline" else "sau"),
                (PANEL_W - 200, 53), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return canvas


def load_arm(arm, clip):
    return json.loads((OUT / f"bench_{arm}_{clip}.json").read_text(encoding="utf-8"))


def named_events(run):
    return [e for e in run["events_detail"] if e.get("detected_plate") not in (None, "UNKNOWN", "UNVERIFIED")]


def unv_events(run):
    return [e for e in run["events_detail"] if e.get("detected_plate") == "UNVERIFIED"]


def match_pairs(nb, nc):
    used = set()
    pairs = []
    for b in nb:
        best_i, best_dt = None, None
        for i, c in enumerate(nc):
            if i in used or c["detected_plate"] != b["detected_plate"]:
                continue
            dt = float(c["video_ts_sec"]) - float(b["video_ts_sec"])
            if best_dt is None or abs(dt) < abs(best_dt):
                best_i, best_dt = i, dt
        if best_i is not None:
            used.add(best_i)
            pairs.append((b, nc[best_i], best_dt))
    return pairs


CLIPS = ["CAM_IN_01_Highlight_98s", "CAM_OUT_01_Highlight_146s", "night_gate_highlight_v2"]
CAM = {"CAM_IN_01_Highlight_98s": "CAM_IN_01", "CAM_OUT_01_Highlight_146s": "CAM_OUT_01",
       "night_gate_highlight_v2": "CAM_IN_01"}
made = []
for clip in CLIPS:
    cam = CAM[clip]
    rb, rc = load_arm("baseline", clip), load_arm("candidate", clip)
    pairs = match_pairs(named_events(rb), named_events(rc))
    for b, c, dt in pairs:
        img_b = imread_u(b["snapshot_path"])
        img_c = imread_u(c["snapshot_path"])
        if img_b is None or img_c is None:
            print("WARN thieu snapshot", clip, b["detected_plate"])
            continue
        panel_b = draw_panel(
            img_b, cam, "baseline", b.get("raw_bbox"),
            f"TRUOC (baseline): t={b['video_ts_sec']:.1f}s",
            f"bien {b['detected_plate']} | votes={b.get('votes')}",
        )
        panel_c = draw_panel(
            img_c, cam, "candidate", c.get("raw_bbox"),
            f"SAU (trigger moi): t={c['video_ts_sec']:.1f}s",
            f"bien {c['detected_plate']} | votes={c.get('votes')} | dt={dt:+.1f}s",
        )
        hh = max(panel_b.shape[0], panel_c.shape[0])
        if panel_b.shape[0] < hh:
            panel_b = cv2.copyMakeBorder(panel_b, 0, hh - panel_b.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        if panel_c.shape[0] < hh:
            panel_c = cv2.copyMakeBorder(panel_c, 0, hh - panel_c.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        sep = np.full((hh, 8, 3), 40, np.uint8)
        sheet = np.hstack([panel_b, sep, panel_c])
        name = f"ab_{clip}_{b['detected_plate']}.jpg"
        imwrite_u(OUT / name, sheet)
        made.append(name)

    # UNVERIFIED events: so sanh cap gan nhau nhat (khong theo bien)
    ubs, ucs = unv_events(rb), unv_events(rc)
    used = set()
    for ub in ubs:
        best_i, best_dt = None, None
        for i, uc in enumerate(ucs):
            if i in used:
                continue
            dt = float(uc["video_ts_sec"]) - float(ub["video_ts_sec"])
            if best_dt is None or abs(dt) < abs(best_dt):
                best_i, best_dt = i, dt
        if best_i is None:
            continue
        used.add(best_i)
        uc = ucs[best_i]
        img_b = imread_u(ub["snapshot_path"])
        img_c = imread_u(uc["snapshot_path"])
        if img_b is None or img_c is None:
            continue
        cand_txt = ub.get("candidate_plate") or "-"
        panel_b = draw_panel(
            img_b, cam, "baseline", ub.get("raw_bbox"),
            f"TRUOC (baseline): t={ub['video_ts_sec']:.1f}s",
            f"UNVERIFIED | ung vien={cand_txt} | votes={ub.get('votes')}",
        )
        panel_c = draw_panel(
            img_c, cam, "candidate", uc.get("raw_bbox"),
            f"SAU (trigger moi): t={uc['video_ts_sec']:.1f}s",
            f"UNVERIFIED | ung vien={uc.get('candidate_plate') or '-'} | dt={best_dt:+.1f}s",
        )
        hh = max(panel_b.shape[0], panel_c.shape[0])
        pad_b = cv2.copyMakeBorder(panel_b, 0, hh - panel_b.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        pad_c = cv2.copyMakeBorder(panel_c, 0, hh - panel_c.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        sep = np.full((hh, 8, 3), 40, np.uint8)
        name = f"ab_unverified_{clip}_t{str(ub['video_ts_sec']).replace('.', 'p')}.jpg"
        imwrite_u(OUT / name, np.hstack([pad_b, sep, pad_c]))
        made.append(name)

print("overlays", len(made))
for m in made:
    print(" -", m)
