"""
Hardware-Agnostic Device Selection & ONNX Runtime Helpers (GPU-First with CPU Fallback)
Author: Vo Van Hung (22IT126 - VKU)
"""


try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    from console_encoding import configure_console_encoding

configure_console_encoding()

import os
from typing import Any, List, Optional, Sequence, Tuple


_VALID_DEVICE_PREFS = {"auto", "gpu", "cuda", "dml", "cpu"}
_GPU_PROVIDER_PRIORITY = [
    "CUDAExecutionProvider",
    "DmlExecutionProvider",
    "ROCMExecutionProvider",
    "CoreMLExecutionProvider",
    "OpenVINOExecutionProvider",
]
_PROVIDER_LABELS = {
    "CUDAExecutionProvider": "GPU (CUDA)",
    "DmlExecutionProvider": "GPU (DirectML)",
    "ROCMExecutionProvider": "GPU (ROCm)",
    "CoreMLExecutionProvider": "GPU/ANE (CoreML)",
    "OpenVINOExecutionProvider": "GPU/NPU (OpenVINO)",
    "CPUExecutionProvider": "CPU",
}


def env_flag(name: str, default: bool = False) -> bool:
    """Đọc cờ boolean từ biến môi trường: '1/true/yes/on' = bật, rỗng/khác = tắt."""
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return bool(default)
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


def allow_mock_mode() -> bool:
    """Chỉ cho phép rơi về chế độ Mock khi bật ALPR_ALLOW_MOCK=1 (dev/kiểm thử).

    Dùng chung cho detector.py và ocr_engine.py để tránh lặp logic và tránh lệch hành vi.
    """
    return env_flag("ALPR_ALLOW_MOCK", default=False)


def normalize_device_preference(device: Optional[str] = None) -> str:
    """Chuẩn hóa tùy chọn thiết bị ('auto', 'gpu', 'cuda', 'dml', 'cpu'); đọc ALPR_DEVICE nếu None."""
    raw = os.getenv("ALPR_DEVICE", "auto") if device is None else device
    pref = str(raw).strip().lower()
    return pref if pref in _VALID_DEVICE_PREFS else "auto"


def resolve_ort_providers(
    device: Optional[str] = None,
    available_providers: Optional[Sequence[str]] = None,
) -> List[str]:
    """Trả về danh sách ONNX Runtime Execution Providers theo thứ tự ưu tiên GPU -> CPU."""
    pref = normalize_device_preference(device)
    if pref == "cpu":
        return ["CPUExecutionProvider"]

    if available_providers is not None:
        avail = list(available_providers)
    else:
        try:
            import onnxruntime as ort

            avail = list(ort.get_available_providers())
        except Exception:
            return ["CPUExecutionProvider"]

    if pref == "dml":
        priority = ["DmlExecutionProvider", "CUDAExecutionProvider"] + _GPU_PROVIDER_PRIORITY[2:]
    else:
        priority = list(_GPU_PROVIDER_PRIORITY)

    ordered = [p for p in priority if p in avail]
    if "CPUExecutionProvider" in avail or not ordered:
        ordered.append("CPUExecutionProvider")
    return ordered or ["CPUExecutionProvider"]


def _build_session_options(ort_module: Any, intra_op_num_threads: Optional[int], use_dml: bool) -> Any:
    opts = ort_module.SessionOptions()
    if intra_op_num_threads is not None:
        opts.intra_op_num_threads = int(intra_op_num_threads)
    if use_dml:
        # Bắt buộc với DirectML khi chạy nhiều model/tiến trình song song để tránh lỗi cấp phát VRAM
        opts.enable_mem_pattern = False
        opts.execution_mode = ort_module.ExecutionMode.ORT_SEQUENTIAL
    return opts


def create_ort_session(
    model_path: str,
    device: Optional[str] = None,
    intra_op_num_threads: Optional[int] = None,
) -> Tuple[Any, str]:
    """Khởi tạo ONNX Runtime InferenceSession ưu tiên GPU và tự fallback sang CPU nếu gặp lỗi."""
    import onnxruntime as ort

    providers = resolve_ort_providers(device)
    opts = _build_session_options(
        ort,
        intra_op_num_threads=intra_op_num_threads,
        use_dml=("DmlExecutionProvider" in providers),
    )

    try:
        session = ort.InferenceSession(str(model_path), sess_options=opts, providers=providers)
        active = session.get_providers()[0] if session.get_providers() else "CPUExecutionProvider"
        return session, active
    except Exception as exc:
        if providers == ["CPUExecutionProvider"]:
            raise
        print(f"[DeviceUtils] Khởi tạo GPU provider {providers} thất bại ({exc}), fallback sang CPU...")
        cpu_opts = _build_session_options(ort, intra_op_num_threads=intra_op_num_threads, use_dml=False)
        session = ort.InferenceSession(
            str(model_path),
            sess_options=cpu_opts,
            providers=["CPUExecutionProvider"],
        )
        active = session.get_providers()[0] if session.get_providers() else "CPUExecutionProvider"
        return session, active


def resolve_torch_device(device: Optional[str] = None) -> str:
    """Xác định chuỗi device cho PyTorch ('cuda:0', 'mps' hoặc 'cpu')."""
    pref = normalize_device_preference(device)
    if pref == "cpu":
        return "cpu"
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda:0"
        mps = getattr(getattr(torch, "backends", None), "mps", None)
        if mps is not None and mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


def describe_provider(provider: str) -> str:
    """Ánh xạ tên provider ONNX Runtime sang nhãn thân thiện."""
    return _PROVIDER_LABELS.get(provider, provider or "CPU")
