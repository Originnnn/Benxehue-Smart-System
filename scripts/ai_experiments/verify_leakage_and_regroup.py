#!/usr/bin/env python3
"""
Kiểm tra rò rỉ dữ liệu theo biển số & tái phân chia theo nhóm biển (Grouped Split)
=================================================================================
1. Trích biển số chuẩn hóa (bỏ hậu tố _1/_2/_3, dấu chấm/gạch) từ tên file và
   cột `plate_normalized` trong `ocr/labels.csv` cho toàn bộ `yolo_vcrop` và
   `yolo_merged_gate`.
2. Xuất mọi biển số xuất hiện ở >= 2 split ra `runs/eval_exp/leakage_check.csv`.
3. Nếu phát hiện rò rỉ: tạo `yolo_vcrop_grouped/` và `yolo_merged_gate_grouped/`
   chia hoàn toàn theo nhóm biển số (cùng biển hoặc cùng bus_id => cùng split),
   giữ nguyên nguồn `gateday` và `gatenight`, không sửa tập gốc.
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
import random
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))


from experiment_config import DEFAULT_CLEAN_DIR  # noqa: E402
DEFAULT_LEAKAGE_CSV = PROJECT_ROOT / "runs" / "eval_exp" / "leakage_check.csv"


def extract_plate_from_filename(stem: str) -> str:
    """Bỏ prefix busvcrop_ và hậu tố _1/_2/_3 rồi chuẩn hóa biển số từ tên file."""
    cleaned = re.sub(r"^busvcrop_", "", stem)
    cleaned = re.sub(r"_\d+$", "", cleaned)
    return re.sub(r"[^A-Z0-9]", "", cleaned.upper())


class UnionFind:
    """Gộp các bản ghi liên thông theo cả biển tên file, biển đã sửa và bus_id."""

    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def analyze_leakage(clean_dir: Path, leakage_csv: Path) -> Dict:
    """Kiểm tra rò rỉ trên cả yolo_vcrop và yolo_merged_gate theo cả tên ảnh và ocr/labels.csv."""
    labels_csv = clean_dir / "ocr" / "labels.csv"
    ocr_by_source: Dict[str, Dict] = {}
    with labels_csv.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            ocr_by_source[row["source_image"]] = row

    vcrop_root = clean_dir / "yolo_vcrop"
    merged_root = clean_dir / "yolo_merged_gate"

    # Thu thập xuất hiện theo cả 2 khóa: filename_plate và ocr_plate_normalized
    by_plate: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: {"train": [], "val": [], "test": []})
    by_fn_plate: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: {"train": [], "val": [], "test": []})

    vcrop_records: List[Dict] = []
    for sp in ("train", "val", "test"):
        for img_path in sorted((vcrop_root / "images" / sp).glob("*")):
            if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                continue
            lbl_path = vcrop_root / "labels" / sp / f"{img_path.stem}.txt"
            fn_plate = extract_plate_from_filename(img_path.stem)
            ocr_row = ocr_by_source.get(img_path.name, {})
            ocr_plate = str(ocr_row.get("plate_normalized") or fn_plate).strip().upper()
            bus_id = str(ocr_row.get("bus_id") or "")

            by_fn_plate[fn_plate][sp].append(img_path.name)
            by_plate[ocr_plate][sp].append(img_path.name)
            vcrop_records.append({
                "split": sp,
                "img_path": img_path,
                "lbl_path": lbl_path,
                "filename": img_path.name,
                "stem": img_path.stem,
                "fn_plate": fn_plate,
                "ocr_plate": ocr_plate,
                "bus_id": bus_id,
            })

    # Kiểm tra thêm yolo_merged_gate để xác nhận không sót bản ghi nào ngoài yolo_vcrop
    merged_bus_count = 0
    for sp in ("train", "val", "test"):
        for img_path in sorted((merged_root / "images" / sp).glob("busvcrop_*")):
            merged_bus_count += 1
            raw_name = img_path.name[len("busvcrop_"):]
            fn_plate = extract_plate_from_filename(Path(raw_name).stem)
            ocr_plate = str(ocr_by_source.get(raw_name, {}).get("plate_normalized") or fn_plate).strip().upper()
            # Chỉ đảm bảo trùng khớp 1-1 với yolo_vcrop
            assert raw_name in ocr_by_source or fn_plate in by_fn_plate, f"Unexpected merged item: {img_path.name}"

    # Đối chiếu chéo thêm danh sách distinct_plates trong gateday dataset_meta.json (nếu có)
    meta_path = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop" / "dataset_meta.json"
    gateday_overlap: List[str] = []
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        gateday_plates = {re.sub(r"[^A-Z0-9]", "", p.upper()) for p in meta.get("distinct_plates", [])}
        gateday_overlap = sorted(gateday_plates & (set(by_plate.keys()) | set(by_fn_plate.keys())))

    # Tìm toàn bộ biển xuất hiện ở >= 2 split (kiểm tra cả khóa ocr_plate lẫn fn_plate)
    leaked_rows: List[Dict] = []
    seen_leak_keys: Set[Tuple[str, str]] = set()

    for key_type, mapping in (("ocr_plate_normalized", by_plate), ("filename_plate", by_fn_plate)):
        for plate, splits_dict in sorted(mapping.items()):
            active_splits = [sp for sp in ("train", "val", "test") if splits_dict[sp]]
            if len(active_splits) > 1:
                sig = (key_type, plate)
                if sig in seen_leak_keys:
                    continue
                seen_leak_keys.add(sig)
                leaked_rows.append({
                    "plate": plate,
                    "key_source": key_type,
                    "splits_present": "|".join(active_splits),
                    "train_count": len(splits_dict["train"]),
                    "val_count": len(splits_dict["val"]),
                    "test_count": len(splits_dict["test"]),
                    "train_files": ";".join(splits_dict["train"]),
                    "val_files": ";".join(splits_dict["val"]),
                    "test_files": ";".join(splits_dict["test"]),
                })

    leakage_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "plate", "key_source", "splits_present",
        "train_count", "val_count", "test_count",
        "train_files", "val_files", "test_files",
    ]
    with leakage_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(leaked_rows)

    unique_leaked_plates = sorted({r["plate"] for r in leaked_rows})
    return {
        "vcrop_total": len(vcrop_records),
        "merged_busvcrop_total": merged_bus_count,
        "unique_ocr_plates": len(by_plate),
        "unique_fn_plates": len(by_fn_plate),
        "leakage_rows": len(leaked_rows),
        "unique_leaked_plates": len(unique_leaked_plates),
        "leaked_plates_sample": unique_leaked_plates[:20],
        "gateday_meta_plate_overlap_with_busvcrop": gateday_overlap,
        "vcrop_records": vcrop_records,
        "leakage_csv": str(leakage_csv),
    }


def build_grouped_splits(
    clean_dir: Path,
    vcrop_records: List[Dict],
    target_counts: Tuple[int, int, int] = (592, 129, 134),
    seed: int = 42,
) -> Dict:
    """Tạo yolo_vcrop_grouped và yolo_merged_gate_grouped chia theo nhóm biển số liên thông."""
    n = len(vcrop_records)
    uf = UnionFind(n)
    by_fn: Dict[str, List[int]] = defaultdict(list)
    by_ocr: Dict[str, List[int]] = defaultdict(list)
    by_bus: Dict[str, List[int]] = defaultdict(list)

    for idx, rec in enumerate(vcrop_records):
        by_fn[rec["fn_plate"]].append(idx)
        by_ocr[rec["ocr_plate"]].append(idx)
        if rec["bus_id"]:
            by_bus[rec["bus_id"]].append(idx)

    for bucket in (by_fn, by_ocr, by_bus):
        for indices in bucket.values():
            for j in indices[1:]:
                uf.union(indices[0], j)

    groups_map: Dict[int, List[Dict]] = defaultdict(list)
    for idx, rec in enumerate(vcrop_records):
        groups_map[uf.find(idx)].append(rec)

    groups = list(groups_map.values())
    rng = random.Random(seed)
    rng.shuffle(groups)
    # Xếp nhóm có kích thước lớn trước nhẹ hoặc greedy bin-packing để bám sát 592/129/134
    t_train, t_val, t_test = target_counts
    total_target = float(t_train + t_val + t_test)
    ratios = {"train": t_train / total_target, "val": t_val / total_target, "test": t_test / total_target}

    assigned: Dict[str, List[Dict]] = {"train": [], "val": [], "test": []}
    cur_counts = {"train": 0, "val": 0, "test": 0}

    # Gán tham lam theo tỷ lệ thiếu hụt để giữ chính xác kích thước split
    for grp in sorted(groups, key=lambda g: len(g), reverse=True):
        # Ưu tiên split có (target - current) lớn nhất
        targets = {"train": t_train, "val": t_val, "test": t_test}
        best_sp = max(("train", "val", "test"), key=lambda sp: (targets[sp] - cur_counts[sp]) / max(1, targets[sp]))
        assigned[best_sp].extend(grp)
        cur_counts[best_sp] += len(grp)

    # Xác nhận 0 rò rỉ giữa 3 split mới theo cả fn_plate, ocr_plate, bus_id
    for key in ("fn_plate", "ocr_plate", "bus_id"):
        sets = {
            sp: {r[key] for r in assigned[sp] if r[key]}
            for sp in ("train", "val", "test")
        }
        assert not (sets["train"] & sets["val"]), f"Leak train-val on {key}"
        assert not (sets["train"] & sets["test"]), f"Leak train-test on {key}"
        assert not (sets["val"] & sets["test"]), f"Leak val-test on {key}"

    vcrop_grp_root = clean_dir / "yolo_vcrop_grouped"
    merged_grp_root = clean_dir / "yolo_merged_gate_grouped"
    for root in (vcrop_grp_root, merged_grp_root):
        if root.exists():
            shutil.rmtree(root)
        for sp in ("train", "val", "test"):
            (root / "images" / sp).mkdir(parents=True, exist_ok=True)
            (root / "labels" / sp).mkdir(parents=True, exist_ok=True)

    # Ghi yolo_vcrop_grouped và phần busvcrop của yolo_merged_gate_grouped
    bus_counts = {}
    for sp in ("train", "val", "test"):
        bus_counts[sp] = len(assigned[sp])
        for rec in assigned[sp]:
            shutil.copy2(rec["img_path"], vcrop_grp_root / "images" / sp / rec["filename"])
            shutil.copy2(rec["lbl_path"], vcrop_grp_root / "labels" / sp / f"{rec['stem']}.txt")

            dst_name = f"busvcrop_{rec['filename']}"
            shutil.copy2(rec["img_path"], merged_grp_root / "images" / sp / dst_name)
            shutil.copy2(rec["lbl_path"], merged_grp_root / "labels" / sp / f"busvcrop_{rec['stem']}.txt")

    # Gộp nguyên nguồn cổng ngày và cổng đêm
    gate_day_root = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop"
    gate_night_root = PROJECT_ROOT / "datasets" / "hue_bus_station_field" / "yolo_plate_crop_night"
    gate_counts = {}

    def _copy_gate(src_root: Path, sp: str, prefix: str) -> int:
        c = 0
        for img_path in sorted((src_root / "images" / sp).glob("*")):
            if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                continue
            lbl_path = src_root / "labels" / sp / f"{img_path.stem}.txt"
            if not lbl_path.exists():
                continue
            shutil.copy2(img_path, merged_grp_root / "images" / sp / f"{prefix}_{img_path.name}")
            shutil.copy2(lbl_path, merged_grp_root / "labels" / sp / f"{prefix}_{img_path.stem}.txt")
            c += 1
        return c

    for sp in ("train", "val"):
        gate_counts[f"{sp}_gate_day"] = _copy_gate(gate_day_root, sp, "gateday")
        gate_counts[f"{sp}_gate_night"] = _copy_gate(gate_night_root, sp, "gatenight")

    for root in (vcrop_grp_root, merged_grp_root):
        yaml_lines = [
            f"path: {root.resolve().as_posix()}",
            "train: images/train",
            "val: images/val",
            "test: images/test",
            "names:",
            "  0: license_plate",
            "nc: 1",
            "",
        ]
        (root / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")

    return {
        "vcrop_grouped_dir": str(vcrop_grp_root),
        "merged_grouped_dir": str(merged_grp_root),
        "total_plate_groups": len(groups),
        "busvcrop_splits": bus_counts,
        "gate_counts": gate_counts,
        "merged_totals": {
            "train": bus_counts["train"] + gate_counts["train_gate_day"] + gate_counts["train_gate_night"],
            "val": bus_counts["val"] + gate_counts["val_gate_day"] + gate_counts["val_gate_night"],
            "test": bus_counts["test"],
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Kiểm tra rò rỉ theo biển số và tạo grouped split nếu cần")
    parser.add_argument("--clean-dir", default=str(DEFAULT_CLEAN_DIR))
    parser.add_argument("--leakage-csv", default=str(DEFAULT_LEAKAGE_CSV))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    clean_dir = Path(args.clean_dir)
    leak_info = analyze_leakage(clean_dir, Path(args.leakage_csv))
    vcrop_records = leak_info.pop("vcrop_records")
    print("[LEAKAGE CHECK]")
    print(json.dumps(leak_info, indent=2, ensure_ascii=False))

    if leak_info["leakage_rows"] > 0:
        print("\n[ACTION] Phát hiện rò rỉ dữ liệu -> Đang tạo yolo_vcrop_grouped & yolo_merged_gate_grouped...")
        grp_info = build_grouped_splits(clean_dir, vcrop_records, seed=args.seed)
        print(json.dumps(grp_info, indent=2, ensure_ascii=False))
    else:
        print("\n[OK] Không phát hiện rò rỉ giữa train/val/test.")


if __name__ == "__main__":
    main()
