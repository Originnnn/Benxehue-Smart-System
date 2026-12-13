"""
Export YOLOv8 PyTorch (.pt) weights to ONNX format
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import os
import sys
import argparse
from pathlib import Path

def export_model(weights_path: str, imgsz: int = 640, dynamic: bool = True, half: bool = False):
    from ultralytics import YOLO

    path = Path(weights_path)
    if not path.exists():
        print(f"[ERROR] Weights file not found: {weights_path}")
        return None

    print(f"[EXPORT] Loading PyTorch model from {weights_path}...")
    model = YOLO(str(path))

    print(f"[EXPORT] Exporting to ONNX (imgsz={imgsz}, dynamic={dynamic}, half={half})...")
    output_path = model.export(
        format="onnx",
        imgsz=imgsz,
        dynamic=dynamic,
        half=half,
        simplify=True
    )
    print(f"[SUCCESS] Exported ONNX model to: {output_path}")
    return output_path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export YOLOv8 to ONNX")
    parser.add_argument("--weights", type=str, default="ai_service/weights/best_base.pt", help="Path to .pt weights")
    parser.add_argument("--imgsz", type=int, default=640, help="Image size")
    parser.add_argument("--dynamic", action="store_true", default=False, help="Use dynamic shape")
    parser.add_argument("--half", action="store_true", default=False, help="FP16 Half precision")
    args = parser.parse_args()

    export_model(args.weights, imgsz=args.imgsz, dynamic=args.dynamic, half=args.half)
