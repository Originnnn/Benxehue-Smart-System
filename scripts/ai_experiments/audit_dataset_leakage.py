#!/usr/bin/env python3
"""Audit rò rỉ dữ liệu ALPR theo SHA-256, dHash và group-id (Phase 3 / FR-P3-01).

Mục tiêu: tái lập được, tất định, không phụ thuộc thư viện hash ngoài.

- SHA-256: băm toàn bộ byte file ảnh (trùng tuyệt đối).
- dHash: ảnh xám resize LANCZOS về 9x8, so sánh cặp pixel kề ngang -> 64 bit;
  cặp gần trùng khi Hamming <= 6 (mặc định).
- group-id: suy ra từ tên file/metadata theo từng dataset (passage / vehicle /
  holdout-vehicle / plate / clip); fallback = stem file.

Exit code 0 CHỈ KHI không có bất kỳ cặp ảnh chéo split nào theo cả 3 tiêu chí
(và holdout không trùng bất kỳ dataset canonical nào khác).
Ngược lại exit 1 (có bằng chứng rò rỉ) hoặc exit 2 (lỗi cấu hình/đọc file).
"""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    try:
        from console_encoding import configure_console_encoding
    except ImportError:
        configure_console_encoding = lambda: None

configure_console_encoding()

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLIT_ORDER = ("train", "val", "test")
DHASH_SIZE = 8  # 8x8 so sánh ngang -> 64 bit
DHASH_THRESHOLD = 6

# Dataset canonical (đã rebuild zero-leak) + dataset legacy (bản gốc còn rò rỉ).
# group_rule: cách suy ra group-id từ tên file (xem group_id_for()).
CANONICAL_DATASETS = {
    "hue_bus_station_field/yolo_plate_crop_grouped": "passage",
    "hue_bus_station_field/yolo_plate_crop_night_grouped": "vehicle",
    "hue_bus_station_field/yolo_plate_crop_night_holdout": "holdout_vehicle",
    "vietnam_plates_grouped": "plate_or_stem",
    "hue_gate_weather_labeled": "clip",
}
LEGACY_DATASETS = {
    "hue_bus_station_field/yolo_plate_crop": "passage",
    "hue_bus_station_field/yolo_plate_crop_night": "vehicle",
    "vietnam_plates": "plate_or_stem",
    "hue_gate_weather": "clip",
}
HOLDOUT_NAME = "hue_bus_station_field/yolo_plate_crop_night_holdout"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash64(path: Path) -> int:
    """dHash 64-bit: grayscale 9x8 (LANCZOS), bit=1 nếu pixel trái > pixel phải."""
    from PIL import Image

    with Image.open(path) as im:
        gray = im.convert("L").resize((DHASH_SIZE + 1, DHASH_SIZE), Image.Resampling.LANCZOS)
        px = gray.tobytes()
    bits = 0
    width = DHASH_SIZE + 1
    for y in range(DHASH_SIZE):
        row = px[y * width:(y + 1) * width]
        for x in range(DHASH_SIZE):
            bits = (bits << 1) | (1 if row[x] > row[x + 1] else 0)
    return bits


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def group_id_for(rule: str, name: str) -> str:
    """Suy ra group-id theo rule; fallback = stem file (nhóm đơn lẻ)."""
    stem = Path(name).stem
    if rule == "passage":
        m = re.search(r"_(p\d+)_", name)
        if m:
            return "passage:" + m.group(1)
    elif rule == "vehicle":
        prefix = re.split(r"_f\d+", stem)[0]
        return "vehicle:" + prefix
    elif rule == "holdout_vehicle":
        prefix = re.split(r"_f\d+", stem)[0]
        return "holdout:" + prefix
    elif rule == "plate_or_stem":
        # vn_plate_001_futa_bus_75B01234.jpg -> plate:75B01234 (bắt cả cặp trùng biển)
        m = re.search(r"(?:^|_)(\d{2}[A-Z]\d?[._-]?\d{3,5})\.jpg$", name, flags=re.IGNORECASE)
        if m:
            return "plate:" + re.sub(r"[^A-Z0-9]", "", m.group(1).upper())
        # Roboflow/Internet: tên gốc trước hậu tố _jpg.rf.<hash> -> nhóm theo ảnh gốc
        base = re.sub(r"_jpg\.rf\.[0-9a-f]+\.jpg$", "", name, flags=re.IGNORECASE)
        return "stem:" + base
    elif rule == "clip":
        prefix = re.split(r"_f\d+", stem)[0]
        return "clip:" + prefix
    return "stem:" + stem


def collect_images(dataset_dir: Path):
    """Trả list (split, path) theo thứ tự ổn định; và dict counts image/label."""
    items = []
    split_counts = {}
    for split in SPLIT_ORDER:
        idir = dataset_dir / "images" / split
        if not idir.is_dir():
            continue
        ldir = dataset_dir / "labels" / split
        files = sorted(p for p in idir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
        if not files:
            continue
        labels = 0
        unlabeled = 0
        for p in files:
            lp = ldir / (p.stem + ".txt")
            if lp.is_file() and lp.read_text(encoding="utf-8", errors="ignore").strip():
                labels += 1
            else:
                unlabeled += 1
            items.append((split, p))
        split_counts[split] = {"images": len(files), "labels": labels, "unlabeled_images": unlabeled}
    return items, split_counts


def audit_dataset(dataset_dir: Path, rule: str):
    """Tính SHA/dHash/group cho mọi ảnh và trả thống kê cặp chéo split."""
    items, split_counts = collect_images(dataset_dir)
    entries = []
    for split, path in items:
        entries.append({
            "split": split,
            "name": path.name,
            "rel": path.relative_to(dataset_dir).as_posix(),
            "sha": sha256_file(path),
            "dhash": dhash64(path),
            "group": group_id_for(rule, path.name),
        })

    by_sha = defaultdict(list)
    by_group = defaultdict(list)
    for i, e in enumerate(entries):
        by_sha[e["sha"]].append(i)
        by_group[e["group"]].append(i)

    pairs = []  # (kind, split_a, file_a, split_b, file_b, value)
    seen = set()
    for sha, idx in by_sha.items():
        if len(idx) < 2:
            continue
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                i, j = idx[a], idx[b]
                if entries[i]["split"] == entries[j]["split"]:
                    continue
                key = ("sha256", entries[i]["rel"], entries[j]["rel"])
                if key in seen:
                    continue
                seen.add(key)
                pairs.append(("sha256", entries[i]["split"], entries[i]["name"], entries[j]["split"], entries[j]["name"], sha))
    for gid, idx in by_group.items():
        if len(idx) < 2:
            continue
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                i, j = idx[a], idx[b]
                if entries[i]["split"] == entries[j]["split"]:
                    continue
                key = ("group", entries[i]["rel"], entries[j]["rel"])
                if key in seen:
                    continue
                seen.add(key)
                pairs.append(("group", entries[i]["split"], entries[i]["name"], entries[j]["split"], entries[j]["name"], gid))
    # dHash: O(n^2) nhưng n <= ~600/dataset nên nhanh; chỉ xét cặp khác split
    n = len(entries)
    for i in range(n):
        ei = entries[i]
        for j in range(i + 1, n):
            ej = entries[j]
            if ei["split"] == ej["split"]:
                continue
            h = hamming(ei["dhash"], ej["dhash"])
            if h <= DHASH_THRESHOLD:
                pairs.append(("dhash", ei["split"], ei["name"], ej["split"], ej["name"], h))

    counts = {"sha256": 0, "dhash": 0, "group": 0}
    by_pair = defaultdict(lambda: {"sha256": 0, "dhash": 0, "group": 0})
    affected = defaultdict(lambda: defaultdict(set))
    for kind, sa, na, sb, nb, _v in pairs:
        counts[kind] += 1
        pk = "|".join(sorted((sa, sb)))
        by_pair[pk][kind] += 1
        affected[kind][sa].add(na)
        affected[kind][sb].add(nb)
    affected_out = {k: {sp: len(v) for sp, v in sorted(d.items())} for k, d in affected.items()}

    splits = list(split_counts)
    group_counts = defaultdict(set)
    for e in entries:
        group_counts[e["split"]].add(e["group"])

    return {
        "path": dataset_dir.relative_to(PROJECT_ROOT).as_posix() if str(dataset_dir).startswith(str(PROJECT_ROOT)) else str(dataset_dir),
        "group_rule": rule,
        "splits": split_counts,
        "images": n,
        "groups_by_split": {sp: len(group_counts[sp]) for sp in splits},
        "cross_split": counts,
        "images_in_cross_split": affected_out,
        "by_split_pair": {k: dict(v) for k, v in sorted(by_pair.items())},
        "passed": sum(counts.values()) == 0,
        "_entries": entries,
        "_pairs": pairs,
    }


def main():
    parser = argparse.ArgumentParser(description="Audit rò rỉ dữ liệu ALPR (SHA-256 + dHash + group-id)")
    parser.add_argument("--scope", choices=("canonical", "legacy", "all"), default="canonical")
    parser.add_argument("--out-json", default=None)
    parser.add_argument("--out-csv", default=None)
    parser.add_argument("--root", default=str(PROJECT_ROOT / "datasets"))
    args = parser.parse_args()

    root = Path(args.root)
    selected = {}
    if args.scope in ("canonical", "all"):
        selected.update(CANONICAL_DATASETS)
    if args.scope in ("legacy", "all"):
        selected.update(LEGACY_DATASETS)

    missing = [name for name in selected if not (root / name).is_dir()]
    if missing:
        print("[ERROR] Thiếu dataset: " + ", ".join(missing), file=sys.stderr)
        return 2

    report = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "script": "scripts/ai_experiments/audit_dataset_leakage.py",
        "scope": args.scope,
        "thresholds": {
            "dhash_bits": DHASH_SIZE * DHASH_SIZE,
            "dhash_max_hamming": DHASH_THRESHOLD,
            "sha256": "exact file bytes",
        },
        "group_rules": {
            "passage": "regex _(p\\d+)_ trong tên file (nguồn: yolo_plate_crop)",
            "vehicle": "prefix trước _f<num> (nguồn: yolo_plate_crop_night)",
            "holdout_vehicle": "prefix trước _f<num> (holdout, khớp holdout_plates.csv veh_id)",
            "plate_or_stem": "biển số cuối tên vn_plate_*.jpg nếu có; còn lại stem trước _jpg.rf.<hash>",
            "clip": "prefix trước _f<num> (weather; 2 clip)",
        },
        "datasets": {},
    }
    all_pairs = []
    entries_by_ds = {}

    for name, rule in selected.items():
        ds_dir = root / name
        ds = audit_dataset(ds_dir, rule)
        entries = ds.pop("_entries")
        pairs = ds.pop("_pairs")
        report["datasets"][name] = ds
        entries_by_ds[name] = entries
        for kind, sa, fa, sb, fb, val in pairs:
            all_pairs.append({"dataset": name, "kind": kind, "split_a": sa, "file_a": fa, "split_b": sb, "file_b": fb, "value": val})
        print(f"[{name}] images={ds['images']} splits={ {k: v['images'] for k, v in ds['splits'].items()} } ")
        print(f"    cross_split: sha={ds['cross_split']['sha256']} dhash={ds['cross_split']['dhash']} group={ds['cross_split']['group']} -> {'PASS' if ds['passed'] else 'FAIL'}")

    # Holdout zero-leakage chống lại TẤT CẢ dataset còn lại trong scope.
    # Holdout luôn được nạp kể cả scope=legacy để chứng minh holdout sạch với bản gốc.
    holdout_check = {"compared_datasets": [], "sha256": 0, "dhash": 0, "group": 0, "passed": True}
    hold = entries_by_ds.get(HOLDOUT_NAME)
    if hold is None and (root / HOLDOUT_NAME).is_dir():
        hs = audit_dataset(root / HOLDOUT_NAME, CANONICAL_DATASETS[HOLDOUT_NAME])
        hold = hs.pop("_entries")
        hs.pop("_pairs")
        report["holdout_self_audit"] = hs
    if hold is not None:
        for name, entries in entries_by_ds.items():
            if name == HOLDOUT_NAME:
                continue
            holdout_check["compared_datasets"].append(name)
            for ha in hold:
                for he in entries:
                    if ha["sha"] == he["sha"]:
                        holdout_check["sha256"] += 1
                        all_pairs.append({"dataset": HOLDOUT_NAME + " vs " + name, "kind": "sha256", "split_a": ha["split"], "file_a": ha["name"], "split_b": he["split"], "file_b": he["name"], "value": ha["sha"]})
                    if ha["group"] == he["group"]:
                        holdout_check["group"] += 1
                        all_pairs.append({"dataset": HOLDOUT_NAME + " vs " + name, "kind": "group", "split_a": ha["split"], "file_a": ha["name"], "split_b": he["split"], "file_b": he["name"], "value": ha["group"]})
                    if hamming(ha["dhash"], he["dhash"]) <= DHASH_THRESHOLD:
                        holdout_check["dhash"] += 1
                        all_pairs.append({"dataset": HOLDOUT_NAME + " vs " + name, "kind": "dhash", "split_a": ha["split"], "file_a": ha["name"], "split_b": he["split"], "file_b": he["name"], "value": hamming(ha["dhash"], he["dhash"])})
        holdout_check["passed"] = (holdout_check["sha256"] + holdout_check["dhash"] + holdout_check["group"]) == 0
        print(f"[holdout cross-dataset] compared={len(holdout_check['compared_datasets'])} sha={holdout_check['sha256']} dhash={holdout_check['dhash']} group={holdout_check['group']} -> {'PASS' if holdout_check['passed'] else 'FAIL'}")
    report["holdout_cross_dataset"] = holdout_check

    totals = {"sha256": 0, "dhash": 0, "group": 0}
    for ds in report["datasets"].values():
        for k in totals:
            totals[k] += ds["cross_split"][k]
    totals["holdout_cross_dataset"] = {k: holdout_check[k] for k in ("sha256", "dhash", "group")}
    passed = all(ds["passed"] for ds in report["datasets"].values()) and holdout_check["passed"]
    totals["passed"] = passed
    report["totals"] = totals
    report["verdict"] = "PASS" if passed else "FAIL"

    print("\nTOTAL: " + json.dumps(totals, ensure_ascii=False) + " -> " + report["verdict"])

    if args.out_json:
        out = Path(args.out_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[wrote] {out}")
    if args.out_csv:
        out = Path(args.out_csv)
        out.parent.mkdir(parents=True, exist_ok=True)
        fields = ["dataset", "kind", "split_a", "file_a", "split_b", "file_b", "value"]
        with out.open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(all_pairs)
        print(f"[wrote] {out} ({len(all_pairs)} pairs)")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
