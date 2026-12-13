#!/usr/bin/env python3
"""
Huấn luyện Đa Seed (123, 2026) & Tổng hợp A/B trên Night Val / Day Val / Grouped Test / Night Holdout
====================================================================================================
Chạy tuần tự trong một tiến trình duy nhất (không đụng `ai_service/weights/`):
1. Fine-tune `seed_123` và `seed_2026` trên `yolo_merged_gate_grouped_nightboost/data.yaml`
   (12 epochs, imgsz=416, lr0=0.002, patience=5, cache=ram, warm-start từ `best_hue_gate_v2_backup.pt`),
   export ONNX @416.
2. Đánh giá (.pt và .onnx, conf=0.45, iou=0.5) trên:
   - `yolo_plate_crop_night/val`
   - `yolo_plate_crop/val`
   - `yolo_vcrop_grouped/test`
   - `yolo_plate_crop_night_holdout/val` (cho cả baseline v2, v3_grouped, seed_42, seed_123, seed_2026)
3. Chạy 3 video highlight (stride=4) cho `seed_123` và `seed_2026`, so sánh khác biệt với `seed_42`.
4. Tính `mean ± std` (sample std, ddof=1) cho 3 seed (`42, 123, 2026`) và lưu `runs/eval_multiseed/multiseed_summary.json`.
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
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment_config import NIGHTBOOST_YAML, VCROP_GROUPED_YAML  # noqa: E402
NIGHT_VAL_YAML = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop_night" / "data.yaml"
DAY_VAL_YAML = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop" / "data.yaml"
NIGHT_HOLDOUT_YAML = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop_night_holdout" / "data.yaml"

V2_BACKUP_PT = PROJECT_ROOT / "ai_service" / "weights" / "backup" / "best_hue_gate_v2_backup.pt"
V2_BACKUP_ONNX = PROJECT_ROOT / "ai_service" / "weights" / "backup" / "best_hue_gate_v2_backup.onnx"
V3_GROUPED_PT = PROJECT_ROOT / "runs" / "train_exp" / "hue_gate_v3_grouped" / "best_hue_gate_v3.pt"
V3_GROUPED_ONNX = PROJECT_ROOT / "runs" / "train_exp" / "hue_gate_v3_grouped" / "best_hue_gate_v3.onnx"

VIDEOS = [
    ("CAM_IN_01", PROJECT_ROOT / "docs" / "demo_videos" / "CAM_IN_01_Highlight_98s.mp4", "CAM_IN_01", "in"),
    ("CAM_OUT_01", PROJECT_ROOT / "docs" / "demo_videos" / "CAM_OUT_01_Highlight_146s.mp4", "CAM_OUT_01", "out"),
    ("night_v2", PROJECT_ROOT / "datasets" / "hue_gate_night_eval" / "night_gate_highlight_v2.mp4", "CAM_IN_01", "in"),
]


def _run(cmd: List[str]) -> None:
    print(f"\n[CMD] {' '.join(str(c) for c in cmd)}", flush=True)
    proc = subprocess.run([str(c) for c in cmd], cwd=str(PROJECT_ROOT))
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed (exit={proc.returncode}): {' '.join(str(c) for c in cmd)}")


def _eval_model(weights: Path, data_yaml: Path, split: str, out_json: Path) -> Dict:
    out_json.parent.mkdir(parents=True, exist_ok=True)
    _run([
        sys.executable,
        "ai_service/evaluate.py",
        "--weights", str(weights),
        "--data", str(data_yaml),
        "--split", split,
        "--conf", "0.45",
        "--iou", "0.5",
        "--out-json", str(out_json),
    ])
    return json.loads(out_json.read_text(encoding="utf-8"))


def _bench_video(onnx_weights: Path, name: str, vpath: Path, cam: str, gate: str, out_dir: Path, tag: str) -> Dict:
    out_json = out_dir / f"{tag}_onnx_{name}.json"
    snaps_dir = out_dir / f"snaps_{tag}_{name}"
    _run([
        sys.executable,
        "ai_service/alpr_pipeline.py",
        "--video", str(vpath),
        "--camera", cam,
        "--gate", gate,
        "--stride", "4",
        "--no-api",
        "--no-overlay",
        "--plate-model", str(onnx_weights),
        "--snapshots-dir", str(snaps_dir),
        "--benchmark-json", str(out_json),
    ])
    return json.loads(out_json.read_text(encoding="utf-8"))


def _mean_std(vals: List[float]) -> Dict[str, float]:
    n = len(vals)
    mean = sum(vals) / float(n)
    var_sample = sum((x - mean) ** 2 for x in vals) / float(max(1, n - 1)) if n > 1 else 0.0
    return {
        "mean": round(mean, 4),
        "std": round(math.sqrt(var_sample), 4),
        "min": round(min(vals), 4),
        "max": round(max(vals), 4),
        "values": [round(x, 4) for x in vals],
    }


def main():
    parser = argparse.ArgumentParser(description="Chạy multi-seed 123 & 2026 + eval holdout đêm + tổng hợp")
    parser.add_argument("--seeds", default="123,2026", help="Danh sách seed cần train thêm")
    parser.add_argument("--out-dir", default=str(PROJECT_ROOT / "runs" / "eval_multiseed"))
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    new_seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    has_holdout = NIGHT_HOLDOUT_YAML.is_file() and any((NIGHT_HOLDOUT_YAML.parent / "images" / "val").glob("*.jpg"))
    print(f"[INFO] Night holdout ready: {has_holdout} ({NIGHT_HOLDOUT_YAML})", flush=True)

    # 1. Train & Export & Eval từng seed mới (warm-start từ đúng best_hue_gate_v2_backup.pt như seed_42!)
    for seed in new_seeds:
        seed_dir = PROJECT_ROOT / "runs" / "train_exp" / "hue_gate_v3_nightboost" / f"seed_{seed}"
        pt_out = seed_dir / "best_hue_gate_v3.pt"
        onnx_out = seed_dir / "best_hue_gate_v3.onnx"
        met_out = seed_dir / "training_metrics.json"

        _run([
            sys.executable,
            "ai_service/train_yolo.py",
            "--data", str(NIGHTBOOST_YAML),
            "--model", str(V2_BACKUP_PT),
            "--epochs", "12",
            "--imgsz", "416",
            "--lr0", "0.002",
            "--batch", "16",
            "--patience", "5",
            "--seed", str(seed),
            "--cache",
            "--device", "cpu",
            "--project", "runs/train_exp/hue_gate_v3_nightboost",
            "--name", f"seed_{seed}",
            "--output-weights", str(pt_out),
            "--metrics-out", str(met_out),
        ])
        _run([
            sys.executable,
            "ai_service/export_onnx.py",
            "--weights", str(pt_out),
            "--imgsz", "416",
        ])

        tag = f"seed{seed}"
        eval_targets = [
            ("night_val", NIGHT_VAL_YAML, "val"),
            ("day_val", DAY_VAL_YAML, "val"),
            ("vcrop_grouped_test", VCROP_GROUPED_YAML, "test"),
        ]
        if has_holdout:
            eval_targets.append(("night_holdout", NIGHT_HOLDOUT_YAML, "val"))

        for dname, dyaml, split in eval_targets:
            _eval_model(pt_out, dyaml, split, out_dir / f"{tag}_pt_{dname}.json")
            _eval_model(onnx_out, dyaml, split, out_dir / f"{tag}_onnx_{dname}.json")

        for vname, vpath, cam, gate in VIDEOS:
            _bench_video(onnx_out, vname, vpath, cam, gate, out_dir, tag)

    # 2. Chấm bổ sung holdout đêm cho baseline v2, v3_grouped, seed_42
    holdout_results: Dict[str, Dict] = {}
    if has_holdout:
        seed42_dir = PROJECT_ROOT / "runs" / "train_exp" / "hue_gate_v3_nightboost" / "seed_42"
        compare_models = [
            ("baseline_v2_pt", V2_BACKUP_PT),
            ("baseline_v2_onnx", V2_BACKUP_ONNX),
            ("v3_grouped_pt", V3_GROUPED_PT),
            ("v3_grouped_onnx", V3_GROUPED_ONNX),
            ("seed42_pt", seed42_dir / "best_hue_gate_v3.pt"),
            ("seed42_onnx", seed42_dir / "best_hue_gate_v3.onnx"),
        ]
        for label, wpath in compare_models:
            res = _eval_model(wpath, NIGHT_HOLDOUT_YAML, "val", out_dir / f"{label}_night_holdout.json")
            holdout_results[label] = res["metrics"]
        for seed in new_seeds:
            for fmt in ("pt", "onnx"):
                p = out_dir / f"seed{seed}_{fmt}_night_holdout.json"
                if p.is_file():
                    holdout_results[f"seed{seed}_{fmt}"] = json.loads(p.read_text(encoding="utf-8"))["metrics"]

    # 3. Tổng hợp mean ± std trên 3 seed (42, 123, 2026)
    all_seeds = [42] + new_seeds
    eval_sets = ["night_val", "day_val", "vcrop_grouped_test"] + (["night_holdout"] if has_holdout else [])
    per_seed_metrics: Dict[str, Dict] = {}
    aggregate_stats: Dict[str, Dict] = {}

    for fmt in ("onnx", "pt"):
        aggregate_stats[fmt] = {}
        for dname in eval_sets:
            metric_buckets = {"precision": [], "recall": [], "map50": [], "map50_95": []}
            for seed in all_seeds:
                if seed == 42 and dname != "night_holdout":
                    jpath = PROJECT_ROOT / "runs" / "eval_step3" / f"seed42_{fmt}_{dname}.json"
                else:
                    jpath = out_dir / f"seed{seed}_{fmt}_{dname}.json"
                data = json.loads(jpath.read_text(encoding="utf-8"))["metrics"]
                per_seed_metrics.setdefault(f"seed_{seed}", {}).setdefault(fmt, {})[dname] = data
                for mk in metric_buckets:
                    metric_buckets[mk].append(float(data[mk]))
            aggregate_stats[fmt][dname] = {mk: _mean_std(vals) for mk, vals in metric_buckets.items()}

    # 4. So sánh 3 video highlight giữa các seed so với seed_42
    video_summary: Dict[str, Dict] = {}
    for seed in all_seeds:
        seed_key = f"seed_{seed}"
        video_summary[seed_key] = {}
        for vname, _vp, _c, _g in VIDEOS:
            jpath = (
                PROJECT_ROOT / "runs" / "eval_step3" / f"seed42_onnx_{vname}.json"
                if seed == 42
                else out_dir / f"seed{seed}_onnx_{vname}.json"
            )
            vj = json.loads(jpath.read_text(encoding="utf-8"))
            video_summary[seed_key][vname] = {
                "events": vj["events"],
                "unverified_events": vj["unverified_events"],
                "unique_plates": vj["unique_plates"],
                "detail": [
                    {
                        "track_id": d["track_id"],
                        "ts": d["video_ts_sec"],
                        "plate": d["detected_plate"],
                        "candidate": d.get("candidate_plate"),
                        "conf": d["confidence"],
                        "votes": d["votes"],
                    }
                    for d in vj["events_detail"]
                ],
            }

    diffs_vs_seed42 = {}
    for seed in new_seeds:
        sk = f"seed_{seed}"
        diffs_vs_seed42[sk] = {}
        for vname, _vp, _c, _g in VIDEOS:
            s42 = video_summary["seed_42"][vname]
            scur = video_summary[sk][vname]
            same_counts = (s42["events"] == scur["events"] and s42["unverified_events"] == scur["unverified_events"])
            same_plates = (s42["unique_plates"] == scur["unique_plates"])
            s42_cands = [d["candidate"] for d in s42["detail"] if d["plate"] == "UNVERIFIED"]
            scur_cands = [d["candidate"] for d in scur["detail"] if d["plate"] == "UNVERIFIED"]
            diffs_vs_seed42[sk][vname] = {
                "exact_match_counts_and_plates": bool(same_counts and same_plates),
                "same_unverified_candidates": bool(s42_cands == scur_cands),
                "seed42_unv_candidates": s42_cands,
                "cur_unv_candidates": scur_cands,
            }

    summary = {
        "seeds": all_seeds,
        "has_night_holdout": has_holdout,
        "per_seed_metrics": per_seed_metrics,
        "aggregate_mean_std": aggregate_stats,
        "night_holdout_comparison": holdout_results,
        "video_summary": video_summary,
        "video_diffs_vs_seed42": diffs_vs_seed42,
    }
    sum_path = out_dir / "multiseed_summary.json"
    sum_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[DONE] Đã ghi tổng hợp đa seed vào: {sum_path}", flush=True)


if __name__ == "__main__":
    main()
