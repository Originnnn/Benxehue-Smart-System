#!/usr/bin/env python3
"""
Tái cân bằng Dữ liệu Cổng đêm (NightBoost 3x + Augmentation thực địa)
====================================================================
Tạo `yolo_merged_gate_grouped_nightboost/` từ `yolo_merged_gate_grouped/`
(không sửa tập gốc):
- Giữ nguyên 100% `val` và `test`.
- Trong `train`: giữ nguyên `busvcrop_*` và `gateday_*` (1x);
  tăng mẫu `gatenight_*` lên 3x:
    1) 1x ảnh gốc
    2) 1x biến thể giảm sáng + nhiễu cảm biến + nhòe chuyển động (`_dimblur`)
    3) 1x biến thể lóa đèn pha + nhòe chuyển động (`_glareblur`)
  Tất cả nhãn bbox YOLO được giữ nguyên chính xác (biến đổi quang học/lọc, không dịch hình).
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
import random
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np

from experiment_config import (  # noqa: E402
    DEFAULT_NIGHTBOOST_DST as DEFAULT_DST_DIR,
    DEFAULT_NIGHTBOOST_SRC as DEFAULT_SRC_DIR,
)


def _imread_unicode(path: Path) -> np.ndarray:
    buf = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"Không đọc được ảnh: {path}")
    return img


def _imwrite_unicode(path: Path, img: np.ndarray, quality: int = 92) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise RuntimeError(f"Không ghi được ảnh: {path}")
    buf.tofile(str(path))


def _apply_motion_blur(img: np.ndarray, ksize: int, angle_deg: float) -> np.ndarray:
    """Tạo nhòe chuyển động định hướng giống xe chạy qua camera cổng ban đêm."""
    ksize = max(3, int(ksize) | 1)
    kernel = np.zeros((ksize, ksize), dtype=np.float32)
    kernel[ksize // 2, :] = 1.0
    mat = cv2.getRotationMatrix2D((ksize / 2.0 - 0.5, ksize / 2.0 - 0.5), angle_deg, 1.0)
    kernel = cv2.warpAffine(kernel, mat, (ksize, ksize))
    s = float(kernel.sum())
    if s > 0:
        kernel /= s
    return cv2.filter2D(img, -1, kernel)


def _apply_dim_and_blur(img: np.ndarray, rng: random.Random, np_rng: np.random.Generator) -> np.ndarray:
    """Giảm sáng thực tế ban đêm + nhiễu ISO + nhòe chuyển động nhẹ."""
    ksize = rng.choice((5, 7, 9))
    angle = rng.uniform(-18.0, 18.0)
    blurred = _apply_motion_blur(img, ksize=ksize, angle_deg=angle)

    gamma = rng.uniform(1.25, 1.55)
    gain = rng.uniform(0.68, 0.86)
    norm = np.clip(blurred.astype(np.float32) / 255.0, 0.0, 1.0)
    dimmed = np.power(norm, gamma) * (255.0 * gain)
    sigma = rng.uniform(3.0, 7.5)
    noise = np_rng.normal(0.0, sigma, size=dimmed.shape).astype(np.float32)
    return np.clip(dimmed + noise, 0, 255).astype(np.uint8)


def _read_first_yolo_box(lbl_path: Path) -> Tuple[float, float, float, float]:
    """Đọc tâm/kích thước normalized box đầu tiên để đặt quầng lóa đèn gần đầu xe/biển số."""
    for line in lbl_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) >= 5:
            return float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
    return 0.5, 0.7, 0.3, 0.12


def _apply_headlight_glare_and_blur(
    img: np.ndarray,
    box_norm: Tuple[float, float, float, float],
    rng: random.Random,
    np_rng: np.random.Generator,
) -> np.ndarray:
    """Tạo quầng lóa đèn pha không đối xứng + motion blur như xe đi vào cổng đêm."""
    h, w = img.shape[:2]
    ksize = rng.choice((5, 7))
    angle = rng.uniform(-15.0, 15.0)
    work = _apply_motion_blur(img, ksize=ksize, angle_deg=angle).astype(np.float32)

    cx_n, cy_n, bw_n, bh_n = box_norm
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # Đặt 1-2 nguồn lóa ở hai bên mép trên/ngang của biển số (mô phỏng cặp đèn pha xe)
    num_spots = rng.choice((1, 2))
    glare = np.zeros((h, w, 3), dtype=np.float32)
    sides = [-1.0, 1.0]
    rng.shuffle(sides)
    for idx in range(num_spots):
        side = sides[idx]
        gx = np.clip(cx_n + side * max(0.14, bw_n * rng.uniform(0.55, 0.95)), 0.05, 0.95) * w
        gy = np.clip(cy_n - max(0.06, bh_n * rng.uniform(0.45, 1.35)), 0.05, 0.95) * h
        rad = max(24.0, min(h, w) * rng.uniform(0.16, 0.30))
        dist2 = ((xx - gx) ** 2 + (yy - gy) ** 2) / (2.0 * rad * rad)
        intensity = rng.uniform(110.0, 175.0)
        halo = np.exp(-dist2) * intensity
        # Ánh đèn pha hơi ấm/trắng xanh
        tint = np.array([rng.uniform(0.88, 1.0), rng.uniform(0.94, 1.0), 1.0], dtype=np.float32)
        glare += halo[:, :, None] * tint

    # Kết hợp nhẹ giảm phơi sáng nền để tái hiện tương phản gắt ban đêm
    bg_scale = rng.uniform(0.82, 0.95)
    out = work * bg_scale + glare
    noise = np_rng.normal(0.0, rng.uniform(2.0, 5.0), size=out.shape).astype(np.float32)
    return np.clip(out + noise, 0, 255).astype(np.uint8)


def build_nightboost_dataset(src_dir: Path, dst_dir: Path, seed: int = 42) -> Dict:
    if not (src_dir / "data.yaml").is_file():
        raise FileNotFoundError(f"Không tìm thấy nguồn grouped dataset: {src_dir}")

    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    for sp in ("train", "val", "test"):
        (dst_dir / "images" / sp).mkdir(parents=True, exist_ok=True)
        (dst_dir / "labels" / sp).mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    counts: Dict[str, Dict[str, int]] = {"train": {}, "val": {}, "test": {}}

    # Val & Test giữ nguyên hoàn toàn 100%
    for sp in ("val", "test"):
        total = 0
        for img_path in sorted((src_dir / "images" / sp).glob("*")):
            if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                continue
            lbl_path = src_dir / "labels" / sp / f"{img_path.stem}.txt"
            shutil.copy2(img_path, dst_dir / "images" / sp / img_path.name)
            shutil.copy2(lbl_path, dst_dir / "labels" / sp / lbl_path.name)
            total += 1
        counts[sp] = {"total": total}

    # Train: giữ 1x busvcrop & gateday, tăng 3x gatenight (1 gốc + 2 augmented)
    t_other = 0
    t_night_orig = 0
    t_night_dimblur = 0
    t_night_glareblur = 0

    for img_path in sorted((src_dir / "images" / "train").glob("*")):
        if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            continue
        lbl_path = src_dir / "labels" / "train" / f"{img_path.stem}.txt"
        shutil.copy2(img_path, dst_dir / "images" / "train" / img_path.name)
        shutil.copy2(lbl_path, dst_dir / "labels" / "train" / lbl_path.name)

        if not img_path.name.startswith("gatenight_"):
            t_other += 1
            continue

        t_night_orig += 1
        img = _imread_unicode(img_path)
        lbl_text = lbl_path.read_text(encoding="utf-8")
        box_norm = _read_first_yolo_box(lbl_path)

        # Bản 2: giảm sáng + motion blur
        dim_img = _apply_dim_and_blur(img, rng, np_rng)
        dim_stem = f"gatenight_nb_dimblur_{img_path.stem[len('gatenight_'):]}"
        _imwrite_unicode(dst_dir / "images" / "train" / f"{dim_stem}.jpg", dim_img)
        (dst_dir / "labels" / "train" / f"{dim_stem}.txt").write_text(lbl_text, encoding="utf-8")
        t_night_dimblur += 1

        # Bản 3: lóa đèn pha + motion blur
        glare_img = _apply_headlight_glare_and_blur(img, box_norm, rng, np_rng)
        glare_stem = f"gatenight_nb_glareblur_{img_path.stem[len('gatenight_'):]}"
        _imwrite_unicode(dst_dir / "images" / "train" / f"{glare_stem}.jpg", glare_img)
        (dst_dir / "labels" / "train" / f"{glare_stem}.txt").write_text(lbl_text, encoding="utf-8")
        t_night_glareblur += 1

    train_total = t_other + t_night_orig + t_night_dimblur + t_night_glareblur
    counts["train"] = {
        "non_night": t_other,
        "night_original": t_night_orig,
        "night_dimblur": t_night_dimblur,
        "night_glareblur": t_night_glareblur,
        "night_total": t_night_orig + t_night_dimblur + t_night_glareblur,
        "total": train_total,
        "night_ratio": round((t_night_orig + t_night_dimblur + t_night_glareblur) / max(1, train_total), 4),
    }

    yaml_lines = [
        f"path: {dst_dir.resolve().as_posix()}",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        "names:",
        "  0: license_plate",
        "nc: 1",
        "",
    ]
    (dst_dir / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")

    manifest = {
        "source": str(src_dir),
        "destination": str(dst_dir),
        "seed": seed,
        "counts": counts,
    }
    (dst_dir / "nightboost_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return manifest


def main():
    parser = argparse.ArgumentParser(description="Tạo dataset yolo_merged_gate_grouped_nightboost (oversample đêm 3x)")
    parser.add_argument("--src", default=str(DEFAULT_SRC_DIR))
    parser.add_argument("--dst", default=str(DEFAULT_DST_DIR))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    manifest = build_nightboost_dataset(Path(args.src), Path(args.dst), seed=args.seed)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
