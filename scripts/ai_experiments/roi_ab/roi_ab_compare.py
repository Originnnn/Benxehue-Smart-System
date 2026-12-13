# -*- coding: utf-8 -*-
"""So sanh A/B trigger_zone: bang Δt theo tung xe, so bien, UNVERIFIED, false trigger."""
import json
from pathlib import Path

ROOT = Path.cwd()
OUT = ROOT / "runs/eval_audit/roi_ab"
runs = json.loads((OUT / "bench_summary_raw.json").read_text(encoding="utf-8"))

by_arm = {}
for r in runs:
    by_arm.setdefault(r["clip"], {})[r["arm"]] = r

clips = ["CAM_IN_01_Highlight_98s", "CAM_OUT_01_Highlight_146s", "night_gate_highlight_v2"]
report = {"clips": {}, "totals": {}}
totals = {"plates_base": 0, "plates_cand": 0, "events_base": 0, "events_cand": 0,
          "unv_base": 0, "unv_cand": 0, "earlier": 0, "equal": 0, "later": 0}

for clip in clips:
    base = by_arm[clip]["baseline"]
    cand = by_arm[clip]["candidate"]

    def named(run):
        rows = []
        for ev in run["events_detail"]:
            plate = ev.get("detected_plate")
            if plate in (None, "UNKNOWN", "UNVERIFIED"):
                continue
            rows.append({
                "plate": plate,
                "t": float(ev["video_ts_sec"]),
                "votes": ev.get("votes"),
                "track_id": ev.get("track_id"),
            })
        return rows

    def unverified(run):
        return [
            {"t": float(ev["video_ts_sec"]), "candidate": ev.get("candidate_plate"),
             "track_id": ev.get("track_id"), "votes": ev.get("votes")}
            for ev in run["events_detail"] if ev.get("detected_plate") == "UNVERIFIED"
        ]

    nb, nc = named(base), named(cand)
    # Ghep xe theo bien so; neu trung bien thi chon cap gan nhau nhat ve thoi gian
    used = set()
    pairs = []
    for b in nb:
        best_i, best_dt = None, None
        for i, c in enumerate(nc):
            if i in used or c["plate"] != b["plate"]:
                continue
            dt = c["t"] - b["t"]
            if best_dt is None or abs(dt) < abs(best_dt):
                best_i, best_dt = i, dt
        if best_i is not None:
            used.add(best_i)
            c = nc[best_i]
            pairs.append({"plate": b["plate"], "t_before": b["t"], "t_after": c["t"],
                          "delta_sec": round(c["t"] - b["t"], 2),
                          "votes_before": b["votes"], "votes_after": c["votes"]})
    # Xe chi co o 1 arm
    only_base = [b for i, b in enumerate(nb) if i not in {j for j, _ in [(k, None) for k in used]}]

    report["clips"][clip] = {
        "events_before": base["events"], "events_after": cand["events"],
        "unique_plates_before": base["unique_plates"], "unique_plates_after": cand["unique_plates"],
        "unique_plates_count_before": len(base["unique_plates"]),
        "unique_plates_count_after": len(cand["unique_plates"]),
        "unverified_before": base["unverified_events"], "unverified_after": cand["unverified_events"],
        "unverified_detail_before": unverified(base), "unverified_detail_after": unverified(cand),
        "fps_before": base["processing_fps"], "fps_after": cand["processing_fps"],
        "matched_pairs": pairs,
        "plates_missing_after": sorted(set(base["unique_plates"]) - set(cand["unique_plates"])),
        "plates_new_after": sorted(set(cand["unique_plates"]) - set(base["unique_plates"])),
    }
    totals["plates_base"] += len(base["unique_plates"])
    totals["plates_cand"] += len(cand["unique_plates"])
    totals["events_base"] += base["events"]
    totals["events_cand"] += cand["events"]
    totals["unv_base"] += base["unverified_events"]
    totals["unv_cand"] += cand["unverified_events"]
    for p in pairs:
        if p["delta_sec"] < 0:
            totals["earlier"] += 1
        elif p["delta_sec"] == 0:
            totals["equal"] += 1
        else:
            totals["later"] += 1

report["totals"] = totals
(OUT / "roi_ab_comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print(json.dumps(report, ensure_ascii=False, indent=2))
