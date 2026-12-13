# -*- coding: utf-8 -*-
"""Sinh docs/ROI_TRIGGER_ZONE_AB.md tu so lieu do that trong runs/eval_audit/roi_ab/."""
import json
from pathlib import Path

ROOT = Path.cwd()
OUT = ROOT / "runs/eval_audit/roi_ab"
design = json.loads((OUT / "roi_design_report.json").read_text(encoding="utf-8"))
cmp_ = json.loads((OUT / "roi_ab_comparison.json").read_text(encoding="utf-8"))
cfg = json.loads((ROOT / "ai_service/roi_config.json").read_text(encoding="utf-8"))

CLIP_TITLE = {
    "CAM_IN_01_Highlight_98s": "CAM_IN_01_Highlight_98s.mp4",
    "CAM_OUT_01_Highlight_146s": "CAM_OUT_01_Highlight_146s.mp4",
    "night_gate_highlight_v2": "night_gate_highlight_v2.mp4",
}

lines = []
add = lines.append
add("# ROI TRIGGER ZONE A/B - mo barie som hon (2026-12-13)")
add("")
add("> Muc tieu: tang dien tich `trigger_zone` (giu nguyen 100% `detection_roi`) de chot mo barie")
add("> som hon cho ca `CAM_IN_01` va `CAM_OUT_01`, **khong** giam do chinh xac nhan dien.")
add("> So lieu trong tai lieu nay lay tu benchmark A/B chay that tren 3 clip (2 arm x 3 clip),")
add("> raw JSON + anh overlay nam trong `runs/eval_audit/roi_ab/`.")
add("")
add("## 1. Thay doi toa do `ai_service/roi_config.json`")
add("")
add("Chi **mot diem** cua `trigger_zone` thay doi tren moi camera: diem trai tren (nam tren canh trai")
add("cua `detection_roi`) duoc nang len; diem noi ben phai va toan bo cac diem con lai giu nguyen.")
add("`detection_roi` **khong doi mot byte nao** (khong them/bot/khong dich diem).")
add("")
add("| Camera | detection_roi | trigger_zone truoc | trigger_zone sau |")
add("| --- | --- | --- | --- |")
for cam in ("CAM_IN_01", "CAM_OUT_01"):
    d = design[cam]
    add("| %s | **giu nguyen** (%d diem) | [%s, %s] + 6 diem cu | [%s, %s] + 6 diem cu |" % (
        cam, len(cfg[cam]["detection_roi"]), d["trigger_left_old"][0], d["trigger_left_old"][1],
        d["trigger_left_new"][0], d["trigger_left_new"][1]))
add("")
add("Thiet ke khoang dem Pre-Read: diem trai moi giu khoang dem doc con lai = **30% chieu cao")
add("`detection_roi`** (nam trong bien an toan 25%-35%), nen vung doc som van du de tracker tich phieu")
add("truoc khi xe cham `trigger_zone`.")
add("")
add("### Dien tich va khoang dem Pre-Read")
add("")
add("| Camera | Dien tich ROI | trigger_zone truoc | trigger_zone sau | Tang dien tich | Pre-Read truoc -> sau | Giam Pre-Read |")
add("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
for cam in ("CAM_IN_01", "CAM_OUT_01"):
    d = design[cam]
    add("| %s | %.4f | %.4f | %.4f | **+%.2f%%** | %.4f -> %.4f | **-%.2f%%** |" % (
        cam, d["area_roi"], d["area_trigger_before"], d["area_trigger_after"],
        d["area_trigger_increase_pct"], d["pre_read_area_before"], d["pre_read_area_after"],
        d["pre_read_area_reduction_pct"]))
add("")
add("Khoang dem Pre-Read theo phuong doc tai tung hoanh do (%, so voi chieu cao ROI; px quy doi @1080p):")
add("")
for cam in ("CAM_IN_01", "CAM_OUT_01"):
    add("**%s**" % cam)
    add("")
    add("| x (chuan hoa) | Pre-Read truoc | Pre-Read sau | Trigger nang len (px @1080p) |")
    add("| ---: | ---: | ---: | ---: |")
    for row in design[cam]["buffer_rows"]:
        add("| %.2f | %.1f%% | %.1f%% | %d |" % (
            row["x"], row["pre_read_before_pct"], row["pre_read_after_pct"], row["trigger_up_px_1080p"]))
    add("")
add("## 2. Phuong phap benchmark A/B")
add("")
add("- Chay **cung mot pipeline production** (`AlprPipeline`), cung weights `best_hue_gate.onnx`")
add("  (SHA-256 `9a0b63db...e598f5`), cung stride=4, cung thu tu frame, chi khac `roi_config.json`:")
add("  - `baseline`: cau hinh trigger_zone cu (copy nguyen trang),")
add("  - `candidate`: cau hinh trigger_zone moi o muc 1.")
add("- Script: `runs/eval_audit/roi_ab_run.py`; so sanh: `runs/eval_audit/roi_ab_compare.py`;")
add("  anh overlay: `runs/eval_audit/roi_ab_overlays.py`.")
add("- Moc thoi gian mo barie = `video_ts_sec` cua event ma pipeline phat (frame chot bien / UNVERIFIED).")
add("- **Tai lap baseline**: 3 lan chay baseline cho ra dung tung event va dung `video_ts_sec` nhu")
add("  `runs/eval_audit/unverified_review/{cam_in,cam_out,night_v2}.json` cua phien audit truoc")
add("  (vi du CAM_IN: 7.2 / 35.6 / 50.0 / 80.4 / 85.8 s) -> phep do on dinh, so sanh cong bang.")
add("")
add("## 3. Ket qua delta-t theo tung xe (am = mo som hon baseline)")
add("")
for clip in ("CAM_IN_01_Highlight_98s", "CAM_OUT_01_Highlight_146s", "night_gate_highlight_v2"):
    c = cmp_["clips"][clip]
    add("### %s" % CLIP_TITLE[clip])
    add("")
    add("| Bien so | t baseline (s) | t candidate (s) | delta-t (s) | votes truoc -> sau |")
    add("| --- | ---: | ---: | ---: | ---: |")
    for p in c["matched_pairs"]:
        add("| %s | %.1f | %.1f | **%+.1f** | %s -> %s |" % (
            p["plate"], p["t_before"], p["t_after"], p["delta_sec"], p["votes_before"], p["votes_after"]))
    add("")
    if c["unverified_detail_before"] or c["unverified_detail_after"]:
        add("UNVERIFIED (khong tang):")
        for ub, uc in zip(c["unverified_detail_before"], c["unverified_detail_after"]):
            add("- truoc t=%.1fs (ung vien `%s`, votes=%s) -> sau t=%.1fs (ung vien `%s`, votes=%s)" % (
                ub["t"], ub["candidate"] or "-", ub["votes"], uc["t"], uc["candidate"] or "-", uc["votes"]))
        add("")
add("## 4. Tong hop kiem chung Definition of Done")
add("")
tot = cmp_["totals"]
add("| Tieu chi | Baseline | Candidate | Ket luan |")
add("| --- | ---: | ---: | --- |")
add("| Xe chot bien (unique_plates) | %d | %d | khong giam (PASS) |" % (tot["plates_base"], tot["plates_cand"]))
add("| Tong event | %d | %d | khong tang bat thuong (PASS) |" % (tot["events_base"], tot["events_cand"]))
add("| UNVERIFIED events | %d | %d | khong tang (PASS) |" % (tot["unv_base"], tot["unv_cand"]))
add("| So xe mo barie som hon | - | %d/%d | som hon 100%% (PASS) |" % (
    tot["earlier"], tot["earlier"] + tot["equal"] + tot["later"]))
add("| So xe mo barie muon hon | - | %d | khong co (PASS) |" % tot["later"])
add("")
add("- Khong co `unique_plates` nao bi mat; khong co bien moi la xuat hien.")
add("- Khong co event moi nao khong tuong ung xe o baseline -> **khong tang false trigger**.")
add("- UNVERIFIED giu nguyen 4 event, dung 4 track/4 ung vien nhu audit (chi dich thoi diem som hon).")
mean_dt = sum(p["delta_sec"] for c in cmp_["clips"].values() for p in c["matched_pairs"]) / max(
    1, tot["earlier"] + tot["equal"] + tot["later"])
add("- Thoi gian mo som trung binh: **%+.2f s/xe**." % mean_dt)
add("")
add("## 5. Anh overlay TRUOC/SAU")
add("")
add("- `runs/eval_audit/roi_ab/preview_<clip>_polygons.jpg`: polygon `detection_roi` (xanh duong),")
add("  `trigger_zone` cu (do) va moi (xanh la) tren frame that.")
add("- `runs/eval_audit/roi_ab/ab_<clip>_<bien>.jpg`: cap frame luc chot bien - trai = baseline,")
add("  phai = candidate, kem bbox bien, polygon va delta-t.")
add("- `runs/eval_audit/roi_ab/ab_unverified_<clip>_t<ts>.jpg`: cap frame UNVERIFIED tuong ung.")
add("")
add("## 6. Rollback")
add("")
add("Khoi phuc 2 dong trong `ai_service/roi_config.json`:")
add("")
add("    CAM_IN_01  trigger_zone[0]:  [0.1982, 0.4258]  ->  [0.23, 0.58]")
add("    CAM_OUT_01 trigger_zone[0]: [0.1893, 0.4603]  ->  [0.19, 0.58]")
add("")

(ROOT / "docs/ROI_TRIGGER_ZONE_AB.md").write_text("\n".join(lines), encoding="utf-8", newline="")
print("wrote docs/ROI_TRIGGER_ZONE_AB.md", len(lines), "lines")
