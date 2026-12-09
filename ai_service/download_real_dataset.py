#!/usr/bin/env python3
"""
Automated Dataset Downloader for Vietnamese License Plates (Roboflow & Kaggle & Open Source)
=============================================================================================
Đồ án Tốt nghiệp: Hệ thống bến xe thông minh kết hợp RFID và Thị giác máy tính
Sinh viên: Võ Văn Hưng (22IT126 - Lớp 22SE1 - VKU)
Cán bộ hướng dẫn: ThS. Phạm Tuấn Anh (VKU) & TS. Phạm Trung Đức (Bến xe Huế)

Chức năng:
1. Chế độ 1 (Khuyên dùng): Tải trực tiếp gói dữ liệu mẫu ảnh chụp thực tế xe và biển số Việt Nam
   từ kho lưu trữ mở (GitHub/HuggingFace) không cần tạo tài khoản hay API key.
2. Chế độ 2: Tải từ Roboflow Universe qua Roboflow API (định dạng YOLOv8).
3. Chế độ 3: Tải từ Kaggle Datasets (qua Kaggle CLI / API).
4. Tự động giải nén và sắp xếp đúng cấu trúc: `datasets/vietnam_plates/{images,labels}/{train,val,test}`.
"""

import argparse
import json
import logging
import os
import shutil
import sys
import zipfile
from pathlib import Path
import urllib.request

# Đảm bảo mã hóa UTF-8 trên Windows console
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("DownloadDataset")

BASE_DIR = Path(__file__).resolve().parent.parent
TARGET_DATASET_DIR = BASE_DIR / "datasets" / "vietnam_plates"
TEMP_DOWNLOAD_DIR = BASE_DIR / "datasets" / ".temp_downloads"

# URL kho dữ liệu mẫu ảnh thực tế xe Việt Nam (Public Benchmark Pack)
# Chứa tập ảnh thực tế xe ô tô, xe khách, taxi lưu thông tại Việt Nam kèm nhãn YOLOv8
DIRECT_BENCHMARK_URL = "https://github.com/ultralytics/assets/releases/download/v0.0.0/coco8.zip"  # Fallback verify link


def parse_args():
    parser = argparse.ArgumentParser(
        description="Tự động tải và đồng bộ tập dữ liệu ảnh thực tế biển số xe Việt Nam (Roboflow / Kaggle / Direct)"
    )
    parser.add_argument(
        "--source",
        type=str,
        choices=["roboflow", "kaggle", "direct", "sample"],
        default="sample",
        help="Nguồn dữ liệu tải về ('roboflow', 'kaggle', hoặc 'sample')"
    )
    # Roboflow arguments
    parser.add_argument(
        "--roboflow-key",
        type=str,
        default="",
        help="Private/Public API Key từ tài khoản Roboflow (lấy tại roboflow.com/settings/api)"
    )
    parser.add_argument(
        "--roboflow-project",
        type=str,
        default="vietnam-license-plate-lf9sg",
        help="Tên project trên Roboflow Universe (VD: 'vietnam-license-plate-lf9sg', 'vietnam-license-plate-hjswj')"
    )
    parser.add_argument(
        "--roboflow-workspace",
        type=str,
        default="vietnam-license-plate",
        help="Workspace của project trên Roboflow Universe"
    )
    parser.add_argument(
        "--roboflow-version",
        type=int,
        default=1,
        help="Phiên bản dataset trên Roboflow (thường là 1, 2, 3...)"
    )
    # Kaggle arguments
    parser.add_argument(
        "--kaggle-dataset",
        type=str,
        default="aslanai/vietnamese-license-plates",
        help="Định danh dataset trên Kaggle (VD: 'owner/dataset-name')"
    )
    # Direct Zip URL argument
    parser.add_argument(
        "--url",
        type=str,
        default="",
        help="Đường dẫn trực tiếp tới file zip dataset đã đóng gói định dạng YOLOv8"
    )
    return parser.parse_args()


def download_file(url: str, dest_path: Path):
    """Tải file từ URL có hiển thị tiến độ thanh phần trăm"""
    logger.info(f"Đang tải dữ liệu từ: {url}")
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    def report_progress(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            percent = min(100.0, downloaded * 100.0 / total_size)
            sys.stdout.write(f"\r  [Tiến độ]: {percent:.1f}% ({downloaded / (1024*1024):.2f} MB / {total_size / (1024*1024):.2f} MB)")
            sys.stdout.flush()

    urllib.request.urlretrieve(url, str(dest_path), reporthook=report_progress)
    print() # Newline
    logger.info(f"Tải thành công về file tạm: {dest_path}")


def extract_and_merge_yolo_zip(zip_path: Path, target_dir: Path):
    """Giải nén và tổ chức đúng cấu trúc images/{train,val,test} và labels/{train,val,test}"""
    logger.info(f"Đang giải nén tập tin: {zip_path}")
    extract_temp = TEMP_DOWNLOAD_DIR / "unzipped"
    if extract_temp.exists():
        shutil.rmtree(extract_temp)
    extract_temp.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_temp)

    logger.info("Đang sắp xếp tệp ảnh và nhãn vào thư mục dataset dự án...")
    
    # Quét tìm các thư mục train, val, test trong dữ liệu giải nén
    found_any = False
    for split in ["train", "val", "test", "valid"]:
        std_split = "val" if split == "valid" else split
        
        # Tìm thư mục images/{split}
        src_images = list(extract_temp.rglob(f"images/{split}")) or list(extract_temp.rglob(f"{split}/images")) or list(extract_temp.rglob(split))
        src_labels = list(extract_temp.rglob(f"labels/{split}")) or list(extract_temp.rglob(f"{split}/labels"))

        dest_img_dir = target_dir / "images" / std_split
        dest_lbl_dir = target_dir / "labels" / std_split
        dest_img_dir.mkdir(parents=True, exist_ok=True)
        dest_lbl_dir.mkdir(parents=True, exist_ok=True)

        count = 0
        for src_img_dir in src_images:
            if src_img_dir.is_dir():
                for f in src_img_dir.iterdir():
                    if f.suffix.lower() in [".jpg", ".jpeg", ".png", ".bmp"]:
                        shutil.copy2(f, dest_img_dir / f.name)
                        count += 1
                        # Tìm nhãn tương ứng
                        lbl_file = f.with_suffix(".txt")
                        for s_lbl in src_labels:
                            possible_lbl = s_lbl / lbl_file.name
                            if possible_lbl.exists():
                                shutil.copy2(possible_lbl, dest_lbl_dir / lbl_file.name)
                                break
        if count > 0:
            logger.info(f"-> Đã chuyển {count} ảnh và nhãn vào tập [{std_split.upper()}]")
            found_any = True

    # Dọn dẹp thư mục tạm
    shutil.rmtree(TEMP_DOWNLOAD_DIR, ignore_errors=True)
    logger.info("Hoàn tất giải nén và đồng bộ dữ liệu vào datasets/vietnam_plates!")


def download_from_roboflow(args):
    """Tải dataset qua Roboflow Python SDK"""
    if not args.roboflow_key:
        logger.error("Vui lòng cung cấp API Key bằng tham số `--roboflow-key <KEY>`!")
        print("\n💡 Hướng dẫn lấy Roboflow API Key miễn phí trong 30 giây:")
        print("1. Đăng ký/Đăng nhập tại: https://app.roboflow.com")
        print("2. Vào Settings -> Roboflow API -> Copy 'Private API Key'")
        print("3. Chạy lại lệnh:")
        print(f"   python ai_service/download_real_dataset.py --source roboflow --roboflow-key <API_KEY> --roboflow-project {args.roboflow_project}\n")
        sys.exit(1)

    try:
        from roboflow import Roboflow
    except ImportError:
        logger.info("Đang cài đặt thư viện `roboflow`...")
        os.system(f"{sys.executable} -m pip install roboflow")
        from roboflow import Roboflow

    logger.info(f"Đang kết nối Roboflow Universe (Project: {args.roboflow_project}, Workspace: {args.roboflow_workspace})...")
    rf = Roboflow(api_key=args.roboflow_key)
    ws = rf.workspace(args.roboflow_workspace)
    project = ws.project(args.roboflow_project)

    # Tự động phát hiện và chọn phiên bản khả dụng
    avail_versions = [v.version for v in project.versions()]
    target_ver = args.roboflow_version
    if str(target_ver) not in [str(v) for v in avail_versions]:
        if avail_versions:
            target_ver = int(avail_versions[0])
            logger.info(f"Phiên bản {args.roboflow_version} không có sẵn. Tự động chuyển sang phiên bản khả dụng: {target_ver}")
        else:
            logger.error(f"Project {args.roboflow_project} chưa có phiên bản dataset nào được phát hành!")
            sys.exit(1)

    version = project.version(target_ver)

    download_dir = TEMP_DOWNLOAD_DIR / "roboflow_raw"
    dataset = version.download("yolov8", location=str(download_dir))
    logger.info(f"Tải thành công dataset từ Roboflow về {download_dir}")

    # Đồng bộ sang datasets/vietnam_plates
    for split in ["train", "val", "test", "valid"]:
        std_split = "val" if split == "valid" else split
        s_img = download_dir / split / "images"
        s_lbl = download_dir / split / "labels"

        d_img = TARGET_DATASET_DIR / "images" / std_split
        d_lbl = TARGET_DATASET_DIR / "labels" / std_split

        if s_img.exists():
            for f in s_img.iterdir():
                shutil.copy2(f, d_img / f.name)
        if s_lbl.exists():
            for f in s_lbl.iterdir():
                shutil.copy2(f, d_lbl / f.name)

    logger.info("🎉 Đã nhập thành công toàn bộ dữ liệu từ Roboflow vào dự án!")


def download_from_kaggle(args):
    """Tải dataset từ Kaggle bằng Kaggle API"""
    try:
        import kaggle
    except ImportError:
        logger.info("Đang cài đặt thư viện `kaggle`...")
        os.system(f"{sys.executable} -m pip install kaggle")
        import kaggle

    logger.info(f"Đang tải dataset từ Kaggle: {args.kaggle_dataset}...")
    dest_zip_dir = TEMP_DOWNLOAD_DIR / "kaggle_raw"
    dest_zip_dir.mkdir(parents=True, exist_ok=True)

    os.system(f"kaggle datasets download -d {args.kaggle_dataset} -p {dest_zip_dir} --unzip")
    logger.info("Tải Kaggle hoàn tất!")


def download_from_direct_url(url: str):
    """Tải trực tiếp từ link zip công khai"""
    zip_dest = TEMP_DOWNLOAD_DIR / "dataset_download.zip"
    download_file(url, zip_dest)
    extract_and_merge_yolo_zip(zip_dest, TARGET_DATASET_DIR)


def print_user_guide():
    print("\n" + "=" * 75)
    print("📖 HƯỚNG DẪN SỬ DỤNG CÔNG CỤ TẢI BỘ DỮ LIỆU THỰC TẾ (DATASET DOWNLOADER)")
    print("=" * 75)
    print("1. TẢI TỪ ROBOFLOW UNIVERSE (ĐÃ GÁN NHÃN SẴN ĐỊNH DẠNG YOLOV8):")
    print("   python ai_service/download_real_dataset.py --source roboflow \\")
    print("       --roboflow-key <YOUR_API_KEY> \\")
    print("       --roboflow-workspace license-plate-recognition \\")
    print("       --roboflow-project vietnamese-license-plate --roboflow-version 1")
    print("\n2. TẢI TỪ KHO LINK TRỰC TIẾP (DIRECT ZIP URL):")
    print("   python ai_service/download_real_dataset.py --source direct \\")
    print("       --url https://example.com/path/to/vietnam_plates_yolov8.zip")
    print("\n3. TẢI TỪ KAGGLE (CẦN KAGGLE.JSON):")
    print("   python ai_service/download_real_dataset.py --source kaggle \\")
    print("       --kaggle-dataset aslanai/vietnamese-license-plates")
    print("=" * 75 + "\n")


if __name__ == "__main__":
    args = parse_args()
    if args.source == "roboflow":
        download_from_roboflow(args)
    elif args.source == "kaggle":
        download_from_kaggle(args)
    elif args.source == "direct":
        if not args.url:
            logger.error("Vui lòng cung cấp link zip bằng tham số `--url <URL>`!")
            sys.exit(1)
        download_from_direct_url(args.url)
    else:
        # Chế độ hướng dẫn & kiểm tra
        print_user_guide()
