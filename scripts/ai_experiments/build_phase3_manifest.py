#!/usr/bin/env python3
"""Sinh lại dataset_manifest.json cho Phase 3 (sau rebuild + leakage audit).

- Canonical datasets (zero-leak) nằm trong `datasets`; legacy gốc (leaky) chỉ để đối chứng
  trong `legacy_datasets` và KHÔNG được generate_report kiểm kê.
- splits labels = số file .txt trong labels/<split> (kể cả file rỗng của ảnh negative) để
  khớp cách generate_report.ps1 đếm thực tế trên đĩa; labeled_images = số label KHÔNG rỗng;
  blank_label_files = số file .txt rỗng; unlabeled_images = ảnh không có file .txt.
- Đọc logs/checkpoint/p3/data_leakage_audit_after.json + ...before.json để nhúng leakage_audit.
"""

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]
for p in (str(PROJECT_ROOT), str(SCRIPT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    configure_console_encoding = lambda: None
configure_console_encoding()

P3_LOG_DIR = PROJECT_ROOT / "logs" / "checkpoint" / "p3"
OUT = PROJECT_ROOT / "dataset_manifest.json"

CANONICAL = [
    "hue_bus_station_field/yolo_plate_crop_grouped",
    "hue_bus_station_field/yolo_plate_crop_night_grouped",
    "hue_bus_station_field/yolo_plate_crop_night_holdout",
    "vietnam_plates_grouped",
    "hue_gate_weather_labeled",
    "hue_gate_night_eval",
]
LEGACY = [
    "hue_bus_station_field/yolo_plate_crop",
    "hue_bus_station_field/yolo_plate_crop_night",
    "vietnam_plates",
    "hue_gate_weather",
]

SOURCE = {
    "hue_bus_station_field/yolo_plate_crop_grouped": "Rebuild từ datasets/hue_bus_station_field/yolo_plate_crop (ảnh thực địa camera Imou cổng bến, ban ngày). 3 ảnh pos_ label rỗng bị loại.",
    "hue_bus_station_field/yolo_plate_crop_night_grouped": "Rebuild từ datasets/hue_bus_station_field/yolo_plate_crop_night (ảnh thực địa ban đêm 07/12/2026).",
    "hue_bus_station_field/yolo_plate_crop_night_holdout": "Holdout đêm tách theo xe (clip 12/12/2026 + phần chưa dùng của 07/12/2026), zero-leakage, KHÔNG đổi.",
    "vietnam_plates_grouped": "Rebuild từ datasets/vietnam_plates (dataset biển số VN tổng quát, 2 class license_plate/vehicle).",
    "hue_gate_weather_labeled": "Chỉ 57 ảnh CÓ label từ datasets/hue_gate_weather (đã loại 201 ảnh chưa label). Train-only.",
    "hue_gate_night_eval": "Clip đêm thực địa (highlight) + JSON benchmark cũ — không phải YOLO dataset.",
}
USAGE = {
    "hue_bus_station_field/yolo_plate_crop_grouped": "Canonical day split (zero-leak) cho train/eval tương lai; KHÔNG dùng số liệu production cũ.",
    "hue_bus_station_field/yolo_plate_crop_night_grouped": "Canonical night split (zero-leak); val=6 ảnh/1 xe, không dùng thay holdout.",
    "hue_bus_station_field/yolo_plate_crop_night_holdout": "EVAL ONLY — đánh giá độc lập, KHÔNG huấn luyện.",
    "vietnam_plates_grouped": "Canonical fallback/base dataset (zero-leak).",
    "hue_gate_weather_labeled": "Pool ảnh có label để train/tham chiếu; KHÔNG chấm mAP (train-only, cùng clip).",
    "hue_gate_night_eval": "Benchmark end-to-end cũ; KHÔNG phải YOLO dataset.",
}


def dir_stats(ds_dir: Path):
    """Đếm images/labels thực tế trên đĩa theo đúng cách generate_report.ps1 đếm."""
    splits = {}
    for sp in ("train", "val", "test"):
        idir = ds_dir / "images" / sp
        if not idir.is_dir():
            continue
        imgs = sorted(p for p in idir.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"})
        ldir = ds_dir / "labels" / sp
        txt = sorted(ldir.rglob("*.txt")) if ldir.is_dir() else []
        bases = {p.stem for p in txt}
        labeled = 0
        blank = 0
        for p in txt:
            try:
                if p.read_text(encoding="utf-8", errors="ignore").strip():
                    labeled += 1
                else:
                    blank += 1
            except OSError:
                pass
        unlabeled_no_file = sum(1 for p in imgs if p.stem not in bases)
        splits[sp] = {
            "images": len(imgs),
            "labels": len(txt),
            "labeled_images": labeled,
            "blank_label_files": blank,
            "unlabeled_images": unlabeled_no_file,
        }
    return splits


def file_list_sha(ds_dir: Path) -> str:
    rels = sorted(p.relative_to(ds_dir).as_posix() for p in ds_dir.rglob("*") if p.is_file())
    return hashlib.sha256("\n".join(rels).encode("utf-8")).hexdigest()


def build_dataset_entry(name: str, *, canonical: bool):
    ds_dir = PROJECT_ROOT / "datasets" / name
    splits = dir_stats(ds_dir)
    entry = {
        "path": "datasets/" + name,
        "data_yaml": ("datasets/" + name + "/data.yaml") if (ds_dir / "data.yaml").is_file() else None,
        "available_in_repo": False,
        "available_on_disk": True,
        "eval_only": "holdout" in name,
        "canonical": canonical,
        "source": SOURCE.get(name, ""),
        "usage": USAGE.get(name, ""),
        "splits": splits,
        "files_total": sum(1 for p in ds_dir.rglob("*") if p.is_file()),
        "file_list_sha256": file_list_sha(ds_dir),
    }
    if "holdout" in name:
        csv_path = ds_dir / "holdout_plates.csv"
        n = 0
        if csv_path.is_file():
            import csv
            with csv_path.open(encoding="utf-8-sig", newline="") as fh:
                n = sum(1 for row in csv.DictReader(fh) if any((v or "").strip() for v in row.values()))
        entry["holdout_vehicles"] = n
        entry["holdout_csv"] = "datasets/" + name + "/holdout_plates.csv"
        entry["notes"] = "EVAL ONLY — 47 ảnh / 47 label / 17 xe; zero-leakage đã kiểm bằng audit (holdout vs mọi dataset canonical = 0 cặp)."
    elif name == "hue_gate_weather_labeled":
        entry["notes"] = "57 ảnh CÓ label (train-only); 201 ảnh chưa label đã loại khỏi data.yaml. Không tách val vì 52/57 cùng 1 dHash component + chỉ 2 clip."
    elif name.endswith("_grouped"):
        entry["notes"] = "Rebuild zero-leak: union-find(group-id, sha256, dhash<=6). Chi tiết: rebuild_meta.json trong thư mục dataset."
    elif name == "hue_gate_night_eval":
        entry["notes"] = "Video clip + JSON benchmark; không phải YOLO dataset (splits rỗng)."
        entry["files"] = entry["files_total"]
    return entry


def main():
    after_path = P3_LOG_DIR / "data_leakage_audit_after.json"
    before_path = P3_LOG_DIR / "data_leakage_audit_before.json"
    if not after_path.is_file() or not before_path.is_file():
        print("[ERROR] Thiếu data_leakage_audit_after/before.json — chạy audit_dataset_leakage.py trước.", file=sys.stderr)
        return 2
    after = json.loads(after_path.read_text(encoding="utf-8"))
    before = json.loads(before_path.read_text(encoding="utf-8"))

    manifest = {
        "schema_version": 2,
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "project": "Kiosk_Rental_System / ai_service ALPR",
        "phase": "Phase 3 (2026-12-22) — dataset leak audit + rebuild + manifest",
        "weight_production": "v3_nightboost/seed_42 (best_hue_gate.onnx sha 9a0b63db…; xem ai_service/weights/MANIFEST.json)",
        "notes": "datasets/ bị .gitignore (available_in_repo=false, available_on_disk=true). Số đo chuẩn: docs/reports/PROJECT_FACTS.md; số AI: docs/AI_SERVICE_EVAL.md. Legacy leaky gốc giữ trong legacy_datasets để đối chứng, KHÔNG kiểm kê.",
        "datasets": {},
        "legacy_datasets": {},
        "external_datasets": {
            "yolo_merged_gate_grouped": {
                "available_in_repo": False,
                "env_var": "AI_EXPERIMENTS_CLEAN_DIR",
                "relative_under_clean_dir": "yolo_merged_gate_grouped",
                "usage": "Nguồn grouped split (zero leakage) cho v3_grouped",
            },
            "yolo_merged_gate_grouped_nightboost": {
                "available_in_repo": False,
                "env_var": "AI_EXPERIMENTS_NIGHTBOOST_YAML",
                "relative_under_clean_dir": "yolo_merged_gate_grouped_nightboost",
                "usage": "Train 3 seed v3 (42/123/2026), 12 epochs, imgsz=416",
            },
            "yolo_vcrop_grouped": {
                "available_in_repo": False,
                "env_var": "AI_EXPERIMENTS_VCROP_GROUPED_YAML",
                "relative_under_clean_dir": "yolo_vcrop_grouped",
                "usage": "vcrop grouped test (134 ảnh) để đo tổng quát hóa",
            },
        },
    }

    for name in CANONICAL:
        manifest["datasets"][name] = build_dataset_entry(name, canonical=True)
    for name in LEGACY:
        e = build_dataset_entry(name, canonical=False)
        e["canonical"] = False
        e["legacy_leaky"] = True
        e["notes"] = "LEGACY/LẠC HẬU — split gốc có rò rỉ; giữ lại để đối chứng (xem logs/checkpoint/p3/data_leakage_audit_before.json). KHÔNG dùng train/eval."
        manifest["legacy_datasets"][name] = e

    la = after["totals"]
    lb = before["totals"]
    manifest["leakage_audit"] = {
        "generated_at": after["generated_at"],
        "script": "scripts/ai_experiments/audit_dataset_leakage.py",
        "report_json": "logs/checkpoint/p3/data_leakage_audit_after.json",
        "report_csv": "logs/checkpoint/p3/data_leakage_pairs_after.csv",
        "thresholds": after["thresholds"],
        "result": {
            "passed": bool(la["passed"]),
            "cross_split_pairs_sha": int(la["sha256"]),
            "cross_split_pairs_dhash": int(la["dhash"]),
            "cross_split_pairs_group": int(la["group"]),
            "holdout_cross_split_pairs": dict(la["holdout_cross_dataset"]),
            "datasets_checked": list(after["datasets"].keys()),
        },
        "before_rebuild": {
            "report_json": "logs/checkpoint/p3/data_leakage_audit_before.json",
            "report_csv": "logs/checkpoint/p3/data_leakage_pairs_before.csv",
            "scope": "legacy (4 dataset gốc)",
            "cross_split_pairs_sha": int(lb["sha256"]),
            "cross_split_pairs_dhash": int(lb["dhash"]),
            "cross_split_pairs_group": int(lb["group"]),
            "holdout_cross_split_pairs": dict(lb["holdout_cross_dataset"]),
            "datasets": {k: v["cross_split"] for k, v in before["datasets"].items()},
        },
    }

    hold = manifest["datasets"]["hue_bus_station_field/yolo_plate_crop_night_holdout"]
    day = manifest["datasets"]["hue_bus_station_field/yolo_plate_crop_grouped"]
    night = manifest["datasets"]["hue_bus_station_field/yolo_plate_crop_night_grouped"]
    wl = manifest["datasets"]["hue_gate_weather_labeled"]
    manifest["inventory"] = {
        "canonical_datasets": len(CANONICAL),
        "canonical_images": sum(e["splits"][sp]["images"] for e in manifest["datasets"].values() for sp in e["splits"]),
        "canonical_labels": sum(e["splits"][sp]["labels"] for e in manifest["datasets"].values() for sp in e["splits"]),
        "holdout_images": hold["splits"]["val"]["images"],
        "holdout_labels": hold["splits"]["val"]["labels"],
        "holdout_vehicles": hold["holdout_vehicles"],
        "day_grouped_train_images": day["splits"]["train"]["images"],
        "day_grouped_val_images": day["splits"]["val"]["images"],
        "night_grouped_train_images": night["splits"]["train"]["images"],
        "night_grouped_val_images": night["splits"]["val"]["images"],
        "weather_labeled_images": wl["splits"]["train"]["images"],
        "weather_unlabeled_excluded": 201,
    }

    manifest["rebuild"] = {
        "date": "2026-12-22",
        "script": "scripts/ai_experiments/rebuild_leak_free_splits.py",
        "summary": "datasets/phase3_rebuild_summary.json",
        "excluded_blank_pos_labels": [
            "pos_v0_p005_f06456_0010.jpg",
            "pos_v0_p013_f10464_0025.jpg",
            "pos_v1_p016_f00760_0037.jpg",
        ],
        "impact": "day val 38 -> 15 (14 pos + 1 neg), day train 116 -> 136 (sau khi loại 3 pos rỗng); night val 29 -> 6 (1 xe v2_truck75C), night train 100 -> 123; vn giữ 358/103/53 nhưng đổi thành viên; weather 258 -> 57 labeled train-only. Val/day/night cũ KHÔNG còn hợp lệ — không tuyên bố số cũ là sạch. Holdout KHÔNG đổi (47 ảnh/17 xe).",
    }

    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[wrote] {OUT.relative_to(PROJECT_ROOT)}")
    print(json.dumps(manifest["inventory"], ensure_ascii=False, indent=1))
    print(json.dumps(manifest["leakage_audit"]["result"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
