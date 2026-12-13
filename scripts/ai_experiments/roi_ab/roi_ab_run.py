# -*- coding: utf-8 -*-
"""A/B benchmark ROI: chay pipeline THAT voi 2 roi_config tren 3 clip.

Arm:
- baseline : ai_service/roi_config.json (trigger_zone hien tai)
- candidate: runs/eval_audit/roi_ab/roi_candidate.json (trigger_zone mo rong)

Moi arm ghi 1 JSON giong --benchmark-json cua alpr_pipeline (events_detail co video_ts_sec).
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ai_service"))

import cv2

from alpr_pipeline import AlprPipeline

OUT = ROOT / "runs/eval_audit/roi_ab"
OUT.mkdir(parents=True, exist_ok=True)

STRIDE = 4
ARMS = {
    "baseline": str(ROOT / "runs/eval_audit/roi_ab/roi_baseline.json"),
    "candidate": str(ROOT / "runs/eval_audit/roi_ab/roi_candidate.json"),
}
CLIPS = [
    ("CAM_IN_01_Highlight_98s", "CAM_IN_01", "in", ROOT / "docs/demo_videos/CAM_IN_01_Highlight_98s.mp4"),
    ("CAM_OUT_01_Highlight_146s", "CAM_OUT_01", "out", ROOT / "docs/demo_videos/CAM_OUT_01_Highlight_146s.mp4"),
    ("night_gate_highlight_v2", "CAM_IN_01", "in", ROOT / "datasets/hue_gate_night_eval/night_gate_highlight_v2.mp4"),
]


def run_one(arm: str, clip_name: str, camera: str, gate: str, video: Path) -> dict:
    snap_dir = OUT / "snaps" / arm / clip_name
    snap_dir.mkdir(parents=True, exist_ok=True)
    pipe = AlprPipeline(
        camera_code=camera,
        gate_type=gate,
        snapshots_dir=str(snap_dir),
        send_api=False,
        overlay_url=None,
        roi_config_path=ARMS[arm],
        enable_roi=True,
        device="auto",
    )
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"Khong mo duoc video: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    frame_idx = 0
    processed = 0
    events = []
    t0 = time.perf_counter()
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame_idx += 1
        if frame_idx % STRIDE != 0:
            continue
        processed += 1
        evs = pipe.process_frame(frame, frame_ts=frame_idx / fps)
        for ev in evs:
            ev["video_ts_sec"] = round(frame_idx / fps, 2)
            events.append(ev)
    cap.release()
    for ev in pipe.finalize_pending_tracks(now_ts=frame_idx / fps if fps > 0 else None):
        ev["video_ts_sec"] = round(frame_idx / fps, 2) if fps > 0 else 0.0
        events.append(ev)
    elapsed = time.perf_counter() - t0

    named = [e["detected_plate"] for e in events if e.get("detected_plate") not in (None, "UNKNOWN", "UNVERIFIED")]
    result = {
        "arm": arm,
        "clip": clip_name,
        "camera_code": camera,
        "gate_type": gate,
        "video": str(video),
        "roi_config": ARMS[arm],
        "video_fps": round(float(fps), 3),
        "stride": STRIDE,
        "frames_read": frame_idx,
        "frames_processed": processed,
        "elapsed_sec": round(elapsed, 3),
        "processing_fps": round(processed / elapsed, 3) if elapsed > 0 else 0.0,
        "events": len(events),
        "unique_plates": sorted(set(named)),
        "unverified_events": sum(1 for e in events if e.get("detected_plate") == "UNVERIFIED"),
        "events_detail": events,
    }
    out_path = OUT / f"bench_{arm}_{clip_name}.json"
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[{arm}] {clip_name}: events={len(events)} unique_plates={result['unique_plates']} "
        f"unverified={result['unverified_events']} fps={result['processing_fps']}",
        flush=True,
    )
    return result


def main():
    summary = []
    for arm in ("baseline", "candidate"):
        for clip_name, camera, gate, video in CLIPS:
            summary.append(run_one(arm, clip_name, camera, gate, video))
    (OUT / "bench_summary_raw.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("DONE", len(summary), "runs", flush=True)


if __name__ == "__main__":
    main()
