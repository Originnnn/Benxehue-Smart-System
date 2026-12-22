#!/usr/bin/env python3
"""Rebuild split zero-leak cho các dataset ALPR trong repo (Phase 3 / FR-P3-01.2).

Nguyên tắc:
- KHÔNG sửa/xoá dataset gốc; luôn ghi ra thư mục canonical mới (*_grouped /
  hue_gate_weather_labeled).
- Union-Find: 2 ảnh bị gộp chung nhóm nếu (a) cùng group-id (passage/xe/biển/clip),
  hoặc (b) cùng SHA-256, hoặc (c) dHash 64-bit Hamming <= 6.
- Cả nhóm (component) được gán trọn vào MỘT split -> bảo đảm 0 cặp chéo split.

Quyết định gán split:
- day  (yolo_plate_crop): majority-vote theo split gốc; hoà -> train; loại 3 ảnh pos_ label rỗng.
- night: 4 nhóm xe không có nhóm nào chỉ thuộc val -> giữ 3 nhóm lớn ở train, nhóm nhỏ nhất
  (v2_truck75C, 6 ảnh) làm val; ghi rõ val chỉ 1 xe, không dùng thay holdout.
- vietnam_plates: majority-vote rồi greedy rebalance về ~mục tiêu gốc 358/103/53.
- weather: chỉ 57 ảnh CÓ label; toàn bộ vào train (52/57 cùng 1 dHash component + 2 clip);
  KHÔNG tạo val; 201 ảnh chưa label bị loại khỏi data.yaml.
- holdout: KHÔNG đụng tới (47 ảnh / 17 xe, eval-only).
"""

import json
import re
import shutil
import sys
from collections import Counter, defaultdict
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
    try:
        from console_encoding import configure_console_encoding
    except ImportError:
        configure_console_encoding = lambda: None

configure_console_encoding()

from audit_dataset_leakage import (  # noqa: E402
    CANONICAL_DATASETS,
    DHASH_THRESHOLD,
    dhash64,
    group_id_for,
    hamming,
    sha256_file,
)

DATASETS = PROJECT_ROOT / "datasets"
FIELD = DATASETS / "hue_bus_station_field"


class DSU:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def load_items(dataset_dir: Path):
    """Trả list dict {split, path, name, sha, dhash, group} cho mọi split hiện có."""
    items = []
    for split in ("train", "val", "test"):
        idir = dataset_dir / "images" / split
        if not idir.is_dir():
            continue
        for p in sorted(x for x in idir.iterdir() if x.is_file() and x.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}):
            lp = dataset_dir / "labels" / split / (p.stem + ".txt")
            labeled = lp.is_file() and lp.read_text(encoding="utf-8", errors="ignore").strip() != ""
            items.append({"split": split, "path": p, "name": p.name, "label": lp if lp.is_file() else None, "labeled": labeled})
    return items


def annotate_and_union(items, group_rule):
    n = len(items)
    dsu = DSU(n)
    by = defaultdict(list)
    for i, it in enumerate(items):
        it["sha"] = sha256_file(it["path"])
        it["dhash"] = dhash64(it["path"])
        it["group"] = group_id_for(group_rule, it["name"])
        by[("g", it["group"])].append(i)
        by[("s", it["sha"])].append(i)
    for idx in by.values():
        for j in idx[1:]:
            dsu.union(idx[0], j)
    for i in range(n):
        for j in range(i + 1, n):
            if hamming(items[i]["dhash"], items[j]["dhash"]) <= DHASH_THRESHOLD:
                dsu.union(i, j)
    comps = defaultdict(list)
    for i in range(n):
        comps[dsu.find(i)].append(i)
    return list(comps.values())


def write_dataset(out_dir: Path, items, assign, *, names=None):
    """Ghi bản sao ảnh/label theo assign; ghi data.yaml (relative) + rebuild_meta.json."""
    names = names or ["license_plate"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    splits = sorted(set(assign.values()), key=lambda s: (s != "train", s))
    for sp in splits:
        (out_dir / "images" / sp).mkdir(parents=True, exist_ok=True)
        (out_dir / "labels" / sp).mkdir(parents=True, exist_ok=True)
    for i, it in enumerate(items):
        sp = assign[i]
        shutil.copy2(it["path"], out_dir / "images" / sp / it["name"])
        if it["label"] is not None:
            shutil.copy2(it["label"], out_dir / "labels" / sp / (it["path"].stem + ".txt"))
    yaml_lines = ["path: ."]
    for sp in splits:
        yaml_lines.append(f"{sp}: images/{sp}")
    yaml_lines.append("names:")
    for i, nm in enumerate(names):
        yaml_lines.append(f"  {i}: {nm}")
    yaml_lines += [f"nc: {len(names)}", ""]
    (out_dir / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")
    return splits


def rebuild_day():
    src = FIELD / "yolo_plate_crop"
    out = FIELD / "yolo_plate_crop_grouped"
    items = load_items(src)
    before = Counter(it["split"] for it in items)
    excluded = [it["name"] for it in items if it["name"].startswith("pos_") and not it["labeled"]]
    items = [it for it in items if not (it["name"].startswith("pos_") and not it["labeled"])]
    comps = annotate_and_union(items, "passage")
    assign = {}
    for comp in comps:
        votes = Counter(items[i]["split"] for i in comp)
        best = max(("train", "val"), key=lambda s: (votes[s], s == "train"))
        for i in comp:
            assign[i] = best
    after = Counter(assign.values())
    splits = write_dataset(out, items, assign)
    meta = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "script": "scripts/ai_experiments/rebuild_leak_free_splits.py",
        "source": "datasets/hue_bus_station_field/yolo_plate_crop",
        "group_rule": "passage (regex _(p\\d+)_)",
        "method": "union-find(group-id, sha256, dhash<=6) + majority-vote split; hoà -> train",
        "components": len(comps),
        "counts_before_exclusion": dict(before),
        "counts_after": dict(after),
        "excluded_blank_pos_labels": excluded,
        "notes": [
            "3 ảnh pos_ label rỗng bị loại khỏi split mới (không tự bịa label).",
            "Bản gốc còn nguyên tại datasets/hue_bus_station_field/yolo_plate_crop (legacy, có rò rỉ) — chỉ để đối chứng.",
            "Số val cũ (38) không còn hợp lệ; val grouped mới nhỏ hơn nhiều (15 ảnh).",
        ],
    }
    (out / "rebuild_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return out, items, assign, meta


def rebuild_night():
    src = FIELD / "yolo_plate_crop_night"
    out = FIELD / "yolo_plate_crop_night_grouped"
    items = load_items(src)
    before = Counter(it["split"] for it in items)
    comps = annotate_and_union(items, "vehicle")
    # Chọn component nhỏ nhất làm val (giữ tối đa dữ liệu train); hoà -> tên nhóm nhỏ hơn.
    comp_info = sorted(comps, key=lambda c: (len(c), items[c[0]]["group"]))
    val_comp = comp_info[0]
    assign = {}
    for comp in comps:
        for i in comp:
            assign[i] = "val" if comp is val_comp else "train"
    after = Counter(assign.values())
    write_dataset(out, items, assign)
    meta = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "script": "scripts/ai_experiments/rebuild_leak_free_splits.py",
        "source": "datasets/hue_bus_station_field/yolo_plate_crop_night",
        "group_rule": "vehicle (prefix trước _f<num>)",
        "method": "union-find(group-id, sha256, dhash<=6); 4 nhóm xe (v1_taxi, v2_taxi, v2_truck75C, v2_truck75H00362) -> giữ 3 nhóm ở train, nhóm nhỏ nhất ở val",
        "components": len(comps),
        "val_groups": sorted({items[i]["group"] for i in val_comp}),
        "val_images": len(val_comp),
        "counts_before": dict(before),
        "counts_after": dict(after),
        "notes": [
            "Val grouped = 6 ảnh / 1 xe (v2_truck75C) — quá nhỏ và production checkpoint đã thấy dữ liệu này khi train (gatenight), KHÔNG dùng thay holdout.",
            "Bản gốc còn nguyên tại datasets/hue_bus_station_field/yolo_plate_crop_night (legacy, có rò rỉ).",
        ],
    }
    (out / "rebuild_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return out, items, assign, meta


def rebuild_vn():
    src = DATASETS / "vietnam_plates"
    out = DATASETS / "vietnam_plates_grouped"
    items = load_items(src)
    before = Counter(it["split"] for it in items)
    comps = annotate_and_union(items, "plate_or_stem")
    assign = {}
    for comp in comps:
        votes = Counter(items[i]["split"] for i in comp)
        best = max(("train", "val", "test"), key=lambda s: (votes[s], s == "train"))
        for i in comp:
            assign[i] = best
    # Greedy rebalance về kích thước gốc 358/103/53 (chỉ dời nguyên component nhỏ).
    target = {"train": 358, "val": 103, "test": 53}
    cur = Counter(assign.values())
    comps_sorted = sorted(comps, key=len)
    for _ in range(1000):
        over = max(target, key=lambda s: cur[s] - target[s])
        excess = cur[over] - target[over]
        if excess <= 0:
            break
        under = min(target, key=lambda s: cur[s] - target[s])
        moved = False
        for comp in comps_sorted:
            if assign[comp[0]] == over and len(comp) <= excess:
                for i in comp:
                    assign[i] = under
                cur[over] -= len(comp)
                cur[under] += len(comp)
                moved = True
                break
        if not moved:
            break
    after = Counter(assign.values())
    write_dataset(out, items, assign, names=["license_plate", "vehicle"])
    meta = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "script": "scripts/ai_experiments/rebuild_leak_free_splits.py",
        "source": "datasets/vietnam_plates",
        "group_rule": "plate (vn_plate_* có biển cuối tên) hoặc stem trước _jpg.rf.<hash>",
        "method": "union-find(group-id, sha256, dhash<=6) + majority-vote + greedy rebalance về 358/103/53",
        "components": len(comps),
        "counts_before": dict(before),
        "counts_after": dict(after),
        "notes": [
            "Xoá rò rỉ SHA giữa train/test (vn_plate_001_futa_bus_75B01234 vs vn_plate_012_test_futa_exit_75B01234) và các cặp dHash<=6.",
            "Bản gốc còn nguyên tại datasets/vietnam_plates (legacy, có rò rỉ).",
        ],
    }
    (out / "rebuild_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return out, items, assign, meta


def rebuild_weather_labeled():
    src = DATASETS / "hue_gate_weather"
    out = DATASETS / "hue_gate_weather_labeled"
    all_items = load_items(src)
    labeled = [it for it in all_items if it["labeled"]]
    unlabeled = [it for it in all_items if not it["labeled"]]
    assign = {i: "train" for i in range(len(labeled))}
    after = Counter(assign.values())
    write_dataset(out, labeled, assign)
    meta = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "script": "scripts/ai_experiments/rebuild_leak_free_splits.py",
        "source": "datasets/hue_gate_weather",
        "group_rule": "clip (prefix trước _f<num>)",
        "method": "chỉ giữ ảnh CÓ label; toàn bộ 57 ảnh vào train; KHÔNG tạo val",
        "counts_before": {"images": len(all_items), "labeled": len(labeled), "unlabeled": len(unlabeled)},
        "counts_after": dict(after),
        "unlabeled_excluded_from_data_yaml": len(unlabeled),
        "notes": [
            "201 ảnh chưa label (159 train + 42 val) KHÔNG còn trong data.yaml.",
            "52/57 ảnh labeled cùng 1 dHash component và chỉ có 2 clip -> không thể tách val group-disjoint; train-only, KHÔNG chấm mAP.",
        ],
    }
    (out / "rebuild_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return out, labeled, assign, meta


def main():
    results = {}
    for name, fn in (("day", rebuild_day), ("night", rebuild_night), ("vietnam_plates", rebuild_vn), ("weather_labeled", rebuild_weather_labeled)):
        out, items, assign, meta = fn()
        after = Counter(assign.values())
        results[name] = {
            "output": out.relative_to(PROJECT_ROOT).as_posix(),
            "images": len(items),
            "counts_after": dict(after),
            "components": meta.get("components"),
            "excluded_blank_pos_labels": meta.get("excluded_blank_pos_labels", []),
            "unlabeled_excluded_from_data_yaml": meta.get("unlabeled_excluded_from_data_yaml"),
        }
        print(f"[{name}] -> {out.relative_to(PROJECT_ROOT)} | images={len(items)} | counts={dict(after)}")
    summary = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "script": "scripts/ai_experiments/rebuild_leak_free_splits.py",
        "results": results,
    }
    out_summary = DATASETS / "phase3_rebuild_summary.json"
    out_summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[wrote] {out_summary.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
