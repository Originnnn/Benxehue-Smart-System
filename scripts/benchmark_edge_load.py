#!/usr/bin/env python3
"""
Edge Load Benchmark Runner — F2
===============================
Đo tải thực tế (không sửa code nghiệp vụ):
  - Modes: gpu (DirectML RTX 3050, device_id=0), igpu (DirectML Radeon iGPU, device_id=1), cpu (CPUExecutionProvider)
  - Baseline hệ thống 10s trước khi chạy
  - Loại bỏ warmup (--warmup 60s) khỏi thống kê tổng hợp (vẫn ghi CSV với is_warmup=1/0)
  - Ghi CPU/RSS/GPU-Engine (RTX & Radeon) riêng từng tiến trình + CPU temp (LibreHardwareMonitor WMI) + GPU temp/clock
  - Xuất CSV sự kiện: run_id, camera, timestamp_iso, video_loop, video_pos_sec, plate, track_id, http_status
  - Đặt Power Plan High performance trong lúc đo và khôi phục sau khi đo
  - Mặc định dùng video Imou 3K (2880x1620 @ 20fps) có cả cảnh xe và cảnh vắng (Spaced30s)
"""

import argparse
import csv
import ctypes
import ctypes.wintypes as w
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np
import psutil
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
AI_DIR = REPO_ROOT / "ai_service"
LARAVEL_DIR = REPO_ROOT / "kiosk_rental"
HIGH_PERF_GUID = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"


def percentile(values: List[float], pct: float) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    if len(s) == 1:
        return round(float(s[0]), 2)
    idx = (len(s) - 1) * (pct / 100.0)
    lo = int(idx)
    hi = min(lo + 1, len(s) - 1)
    frac = idx - lo
    return round(float(s[lo] * (1.0 - frac) + s[hi] * frac), 2)


def get_video_duration_sec(video_path: Path) -> float:
    cap = cv2.VideoCapture(str(video_path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
        return max(1.0, float(frames) / max(1.0, float(fps)))
    finally:
        cap.release()


def enumerate_dxgi_adapters() -> List[Dict[str, Any]]:
    """Liệt kê chính xác thứ tự DXGI adapter và LUID cho DirectML / GPU Engine counter."""
    if sys.platform != "win32":
        return []
    try:
        class LUID(ctypes.Structure):
            _fields_ = [("LowPart", w.DWORD), ("HighPart", w.LONG)]

        class DXGI_ADAPTER_DESC1(ctypes.Structure):
            _fields_ = [
                ("Description", ctypes.c_wchar * 128),
                ("VendorId", w.UINT),
                ("DeviceId", w.UINT),
                ("SubSysId", w.UINT),
                ("Revision", w.UINT),
                ("DedicatedVideoMemory", ctypes.c_size_t),
                ("DedicatedSystemMemory", ctypes.c_size_t),
                ("SharedSystemMemory", ctypes.c_size_t),
                ("AdapterLuid", LUID),
                ("Flags", w.UINT),
            ]

        dxgi = ctypes.windll.dxgi
        iid = (ctypes.c_ubyte * 16)(0x78, 0xAE, 0x0A, 0x77, 0x6F, 0xF2, 0xBA, 0x4D, 0xA8, 0x29, 0x25, 0x3C, 0x83, 0xD1, 0xB3, 0x87)
        factory = ctypes.c_void_p()
        dxgi.CreateDXGIFactory1(ctypes.byref(iid), ctypes.byref(factory))
        vtbl = ctypes.cast(ctypes.cast(factory, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        enum_fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, w.UINT, ctypes.POINTER(ctypes.c_void_p))(vtbl[12])
        adapters: List[Dict[str, Any]] = []
        i = 0
        while True:
            adapter = ctypes.c_void_p()
            if enum_fn(factory, i, ctypes.byref(adapter)) != 0:
                break
            avtbl = ctypes.cast(ctypes.cast(adapter, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            get_desc = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(DXGI_ADAPTER_DESC1))(avtbl[10])
            desc = DXGI_ADAPTER_DESC1()
            get_desc(adapter, ctypes.byref(desc))
            luid_str = f"0x{desc.AdapterLuid.HighPart & 0xFFFFFFFF:08x}_0x{desc.AdapterLuid.LowPart:08x}"
            adapters.append({
                "device_id": i,
                "description": desc.Description.strip(),
                "vram_mb": int(desc.DedicatedVideoMemory // (1024 * 1024)),
                "vendor_id": f"0x{desc.VendorId:04X}",
                "luid": luid_str,
                "flags": int(desc.Flags),
            })
            i += 1
        return adapters
    except Exception:
        return []


def resolve_adapter_for_mode(mode: str, adapters: List[Dict[str, Any]]) -> Tuple[str, Optional[int], str]:
    """Ánh xạ mode (gpu/igpu/cpu) -> (alpr_device, dml_device_id, adapter_name)."""
    if mode == "cpu":
        return "cpu", None, "CPUExecutionProvider"
    if mode == "igpu":
        for ad in adapters:
            if ad.get("vendor_id") == "0x1002" and ad.get("flags", 0) == 0:
                return "dml", int(ad["device_id"]), ad["description"]
        return "dml", 1, "AMD Radeon(TM) Graphics (fallback id=1)"
    for ad in adapters:
        if ad.get("vendor_id") == "0x10DE" and ad.get("flags", 0) == 0:
            return "dml", int(ad["device_id"]), ad["description"]
    return "dml", 0, (adapters[0]["description"] if adapters else "DirectML device_id=0")


def run_worker(args: argparse.Namespace) -> None:
    """Chế độ worker: chạy AlprPipeline cho 1 làn, đo FPS, độ trễ & ghi sự kiện CSV."""
    if args.dml_device_id is not None and int(args.dml_device_id) >= 0:
        import onnxruntime as ort

        target_id = int(args.dml_device_id)
        _orig_sess = ort.InferenceSession

        class _PinnedDmlInferenceSession(_orig_sess):
            def __init__(self, path_or_bytes, sess_options=None, providers=None, provider_options=None, **kwargs):
                if providers and "DmlExecutionProvider" in providers:
                    new_providers = []
                    for p in providers:
                        if p == "DmlExecutionProvider":
                            new_providers.append(("DmlExecutionProvider", {"device_id": target_id}))
                        else:
                            new_providers.append(p)
                    providers = new_providers
                    provider_options = None
                super().__init__(path_or_bytes, sess_options=sess_options, providers=providers, provider_options=provider_options, **kwargs)

        ort.InferenceSession = _PinnedDmlInferenceSession

    if str(AI_DIR) not in sys.path:
        sys.path.insert(0, str(AI_DIR))

    from alpr_pipeline import AlprPipeline  # noqa: E402

    telemetry_path = Path(args.telemetry_file)
    events_log_path = Path(args.events_log_file)
    telemetry_path.parent.mkdir(parents=True, exist_ok=True)

    stream_url = f"http://127.0.0.1:{args.stream_port}/snapshot/{args.camera}"
    overlay_url = f"http://127.0.0.1:{args.stream_port}/overlay/{args.camera}"
    api_url = f"http://127.0.0.1:{args.laravel_port}/api/v1/camera/event"
    offline_db = str(telemetry_path.parent / f"offline_{args.camera}.db")

    pipeline = AlprPipeline(
        camera_code=args.camera,
        gate_type=args.gate,
        api_url=api_url,
        snapshots_dir=args.snapshots_dir,
        send_api=True,
        overlay_url=overlay_url,
        enable_roi=True,
        device=args.device,
        offline_queue_db=offline_db,
    )

    api_status_counts: Dict[str, int] = {}
    last_api_status: Optional[int] = None
    _orig_http_post = pipeline._http.post

    def _wrapped_post(url, *pargs, **pkwargs):
        nonlocal last_api_status
        resp = _orig_http_post(url, *pargs, **pkwargs)
        if "/api/v1/camera/event" in str(url):
            last_api_status = int(resp.status_code)
            key = str(resp.status_code)
            api_status_counts[key] = api_status_counts.get(key, 0) + 1
        return resp

    pipeline._http.post = _wrapped_post

    det_provider = getattr(pipeline.detector, "execution_provider", "unknown")
    ocr_provider = getattr(pipeline.ocr_engine, "active_provider", "unknown")

    def write_telemetry(
        ready: bool,
        win_start: float,
        win_frames: int,
        win_frame_lats: List[float],
        win_dec_lats: List[float],
        post_frame_lats: List[float],
        post_dec_lats: List[float],
        events_total: int,
    ) -> None:
        now = time.monotonic()
        dt = max(0.001, now - win_start)
        payload = {
            "ready": ready,
            "pid": os.getpid(),
            "camera": args.camera,
            "gate": args.gate,
            "device": args.device,
            "dml_device_id": args.dml_device_id,
            "detector_provider": det_provider,
            "ocr_provider": ocr_provider,
            "fps_window": round(win_frames / dt, 2),
            "frame_lat_p50_ms": percentile(win_frame_lats, 50),
            "frame_lat_p95_ms": percentile(win_frame_lats, 95),
            "decision_lat_p50_ms": percentile(win_dec_lats, 50),
            "decision_lat_p95_ms": percentile(win_dec_lats, 95),
            "cum_frame_lat_p50_ms": percentile(post_frame_lats, 50),
            "cum_frame_lat_p95_ms": percentile(post_frame_lats, 95),
            "cum_decision_lat_p50_ms": percentile(post_dec_lats, 50),
            "cum_decision_lat_p95_ms": percentile(post_dec_lats, 95),
            "events_total": events_total,
            "api_status_counts": api_status_counts,
            "updated_at": time.time(),
        }
        tmp = telemetry_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        os.replace(tmp, telemetry_path)

    t_worker_start = time.monotonic()
    warmup_sec = float(args.warmup_sec)
    video_duration = max(1.0, float(args.video_duration))
    stream_start_epoch = float(args.stream_start_epoch)
    win_start = t_worker_start
    win_frames = 0
    win_frame_lats: List[float] = []
    win_dec_lats: List[float] = []
    post_frame_lats: List[float] = []
    post_dec_lats: List[float] = []
    events_total = 0
    last_flush = t_worker_start

    write_telemetry(True, win_start, 0, [], [], [], [], 0)
    interval = max(0.02, float(args.alpr_interval))

    try:
        while True:
            t_loop = time.perf_counter()
            try:
                resp = pipeline._http.get(
                    stream_url,
                    timeout=2.0,
                    proxies=pipeline._request_proxies(stream_url),
                )
                if resp.status_code == 200 and resp.content:
                    arr = np.frombuffer(resp.content, dtype=np.uint8)
                    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if frame is not None and frame.size > 0:
                        last_api_status = None
                        t_proc0 = time.perf_counter()
                        evs = pipeline.process_frame(frame)
                        lat_ms = (time.perf_counter() - t_proc0) * 1000.0
                        in_warmup = (time.monotonic() - t_worker_start) < warmup_sec
                        win_frames += 1
                        win_frame_lats.append(lat_ms)
                        if not in_warmup:
                            post_frame_lats.append(lat_ms)
                        if evs:
                            events_total += len(evs)
                            win_dec_lats.append(lat_ms)
                            if not in_warmup:
                                post_dec_lats.append(lat_ms)
                            stream_elapsed = max(0.0, time.time() - stream_start_epoch)
                            v_loop = int(stream_elapsed // video_duration) + 1
                            v_pos = round(stream_elapsed % video_duration, 2)
                            with open(events_log_path, "a", encoding="utf-8") as ef:
                                for ev in evs:
                                    ef.write(json.dumps({
                                        "run_id": args.run_id,
                                        "camera": args.camera,
                                        "timestamp_iso": datetime.now().isoformat(timespec="seconds"),
                                        "video_loop": v_loop,
                                        "video_pos_sec": v_pos,
                                        "plate": ev.get("detected_plate"),
                                        "track_id": ev.get("track_id"),
                                        "http_status": last_api_status,
                                    }) + "\n")
            except Exception:
                pass

            now_m = time.monotonic()
            if (now_m - last_flush) >= 1.0:
                write_telemetry(
                    True,
                    win_start,
                    win_frames,
                    win_frame_lats,
                    win_dec_lats,
                    post_frame_lats,
                    post_dec_lats,
                    events_total,
                )
                last_flush = now_m
                if (now_m - win_start) >= 5.0:
                    win_start = now_m
                    win_frames = 0
                    win_frame_lats = []
                    win_dec_lats = []

            sleep_sec = max(0.005, interval - (time.perf_counter() - t_loop))
            time.sleep(sleep_sec)
    except KeyboardInterrupt:
        pass
    finally:
        write_telemetry(
            True,
            win_start,
            win_frames,
            win_frame_lats,
            win_dec_lats,
            post_frame_lats,
            post_dec_lats,
            events_total,
        )


def get_active_power_scheme() -> Optional[str]:
    if sys.platform != "win32":
        return None
    try:
        out = subprocess.check_output(["powercfg", "/getactivescheme"], text=True, timeout=5)
        for token in out.split():
            if len(token) == 36 and token.count("-") == 4:
                return token
    except Exception:
        pass
    return None


def set_high_performance_power_plan() -> Tuple[Optional[str], Optional[str]]:
    if sys.platform != "win32":
        return None, None
    old_guid = get_active_power_scheme()
    try:
        list_out = subprocess.check_output(["powercfg", "/list"], text=True, timeout=5)
        target_guid = None
        for line in list_out.splitlines():
            if "(High performance)" in line:
                for tok in line.split():
                    if len(tok) == 36 and tok.count("-") == 4:
                        target_guid = tok
                        break
        if not target_guid:
            dup_out = subprocess.check_output(["powercfg", "-duplicatescheme", HIGH_PERF_GUID], text=True, timeout=5)
            for tok in dup_out.split():
                if len(tok) == 36 and tok.count("-") == 4:
                    target_guid = tok
                    break
        if target_guid:
            subprocess.check_call(["powercfg", "/setactive", target_guid], timeout=5)
            return old_guid, get_active_power_scheme()
    except Exception:
        pass
    return old_guid, old_guid


def restore_power_plan(guid: Optional[str]) -> None:
    if sys.platform == "win32" and guid:
        try:
            subprocess.run(["powercfg", "/setactive", guid], timeout=5, check=False)
        except Exception:
            pass


_GPU_ENGINE_RE = re.compile(r"^pid_(\d+)_luid_(0x[0-9a-fA-F]+_0x[0-9a-fA-F]+)_")


def query_windows_gpu_engine_and_lhm(luid_vendor_map: Dict[str, str], pid_groups: Dict[str, List[int]]) -> Dict[str, Any]:
    """Đọc Windows GPU Engine counter theo PID/adapter (RTX & Radeon) + nhiệt độ CPU từ LibreHardwareMonitor."""
    result: Dict[str, Any] = {
        "cpu_temp_c": None,
        "rtx_total_pct": 0.0,
        "radeon_total_pct": 0.0,
        "rtx_by_group": {k: 0.0 for k in pid_groups},
        "radeon_by_group": {k: 0.0 for k in pid_groups},
    }
    if sys.platform != "win32":
        return result

    pid_to_group: Dict[int, str] = {}
    for gname, pids in pid_groups.items():
        for p in pids:
            pid_to_group[p] = gname

    ps_script = (
        "$gpu = @((Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -ErrorAction SilentlyContinue).CounterSamples | "
        "Where-Object { $_.CookedValue -gt 0.01 } | ForEach-Object { @{n=$_.InstanceName; v=[math]::Round($_.CookedValue,2)} }); "
        "$lhm = @(Get-CimInstance -Namespace root\\LibreHardwareMonitor -ClassName Sensor -ErrorAction SilentlyContinue | "
        "Where-Object { $_.SensorType -eq 'Temperature' -and $_.Name -match 'CPU|Core \\(Tctl|Package' } | "
        "Select-Object -First 3 Name,Value); "
        "@{gpu=$gpu; lhm=$lhm} | ConvertTo-Json -Depth 3 -Compress"
    )
    try:
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps_script], text=True, timeout=4.0).strip()
        if not out:
            return result
        parsed = json.loads(out)

        lhm_list = parsed.get("lhm") or []
        if isinstance(lhm_list, dict):
            lhm_list = [lhm_list]
        temps = [float(item["Value"]) for item in lhm_list if item.get("Value") is not None]
        if temps:
            result["cpu_temp_c"] = round(max(temps), 1)

        gpu_list = parsed.get("gpu") or []
        if isinstance(gpu_list, dict):
            gpu_list = [gpu_list]
        for sample in gpu_list:
            inst = str(sample.get("n") or "")
            val = float(sample.get("v") or 0.0)
            m = _GPU_ENGINE_RE.match(inst)
            if not m:
                continue
            pid = int(m.group(1))
            luid = m.group(2).lower()
            vendor = luid_vendor_map.get(luid, "")
            gname = pid_to_group.get(pid)
            if vendor == "0x10DE":
                result["rtx_total_pct"] = round(result["rtx_total_pct"] + val, 2)
                if gname:
                    result["rtx_by_group"][gname] = round(result["rtx_by_group"][gname] + val, 2)
            elif vendor == "0x1002":
                result["radeon_total_pct"] = round(result["radeon_total_pct"] + val, 2)
                if gname:
                    result["radeon_by_group"][gname] = round(result["radeon_by_group"][gname] + val, 2)
    except Exception:
        pass
    return result


def query_nvidia_telemetry() -> Dict[str, Optional[float]]:
    data: Dict[str, Optional[float]] = {
        "gpu_util_pct": None,
        "gpu_mem_used_mb": None,
        "gpu_mem_total_mb": None,
        "gpu_temp_c": None,
        "gpu_clock_mhz": None,
    }
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,clocks.current.graphics",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=2.0,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            parts = [p.strip() for p in out.splitlines()[0].split(",")]
            if len(parts) >= 5:
                data["gpu_util_pct"] = float(parts[0])
                data["gpu_mem_used_mb"] = float(parts[1])
                data["gpu_mem_total_mb"] = float(parts[2])
                data["gpu_temp_c"] = float(parts[3])
                data["gpu_clock_mhz"] = float(parts[4])
    except Exception:
        pass
    return data


def collect_machine_specs(adapters: List[Dict[str, Any]], active_power_guid: Optional[str]) -> Dict[str, Any]:
    import onnxruntime as ort

    specs: Dict[str, Any] = {
        "os": f"{os.name} ({sys.platform})",
        "python": sys.version.split()[0],
        "ort_available_providers": ort.get_available_providers(),
        "dxgi_adapters": adapters,
        "cpu_logical_cores": psutil.cpu_count(logical=True),
        "cpu_physical_cores": psutil.cpu_count(logical=False),
        "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
        "active_power_scheme_guid": active_power_guid,
    }
    if sys.platform == "win32":
        ps_cmd = (
            "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name; "
            "$bat = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1 BatteryStatus,EstimatedChargeRemaining; "
            "$pwr = (powercfg /getactivescheme) -join ' '; "
            "@{cpu=$cpu; battery=$bat; power_scheme=$pwr} | ConvertTo-Json -Depth 3 -Compress"
        )
        try:
            out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps_cmd], text=True, timeout=8).strip()
            if out:
                info = json.loads(out)
                specs["cpu_name"] = (info.get("cpu") or {}).get("Name", "").strip()
                bat = info.get("battery") or {}
                if bat:
                    specs["power_source"] = "AC (Plugged In)" if bat.get("BatteryStatus") == 2 else f"Battery ({bat.get('EstimatedChargeRemaining')}%)"
                else:
                    specs["power_source"] = "AC / Desktop"
                specs["power_scheme"] = (info.get("power_scheme") or "").strip()
        except Exception:
            pass
    return specs


def measure_idle_baseline(luid_vendor_map: Dict[str, str], seconds: float = 10.0) -> Dict[str, Any]:
    psutil.cpu_percent(interval=None)
    cpus: List[float] = []
    rams: List[float] = []
    gpus: List[float] = []
    cpu_temps: List[float] = []
    steps = max(2, int(seconds / 2.0))
    for _ in range(steps):
        time.sleep(2.0)
        cpus.append(psutil.cpu_percent(interval=None))
        rams.append(psutil.virtual_memory().used / (1024 ** 2))
        nv = query_nvidia_telemetry()
        if nv["gpu_util_pct"] is not None:
            gpus.append(float(nv["gpu_util_pct"]))
        win_m = query_windows_gpu_engine_and_lhm(luid_vendor_map, {})
        if win_m["cpu_temp_c"] is not None:
            cpu_temps.append(float(win_m["cpu_temp_c"]))
    return {
        "duration_sec": seconds,
        "cpu_total_avg_pct": round(statistics.mean(cpus), 2) if cpus else None,
        "cpu_temp_avg_c": round(statistics.mean(cpu_temps), 1) if cpu_temps else None,
        "ram_used_avg_mb": round(statistics.mean(rams), 2) if rams else None,
        "ram_available_mb": round(psutil.virtual_memory().available / (1024 ** 2), 2),
        "gpu_util_avg_pct": round(statistics.mean(gpus), 2) if gpus else None,
    }


def get_proc_tree_metrics(root_pid: Optional[int], cache: Dict[int, psutil.Process]) -> Dict[str, Any]:
    if not root_pid:
        return {"cpu_pct": 0.0, "ram_mb": 0.0, "pids": []}
    try:
        if root_pid not in cache:
            p = psutil.Process(root_pid)
            p.cpu_percent(interval=None)
            cache[root_pid] = p
        root = cache[root_pid]
        procs = [root]
        try:
            procs.extend(root.children(recursive=True))
        except Exception:
            pass

        cpu_sum = 0.0
        rss_bytes = 0
        pids: List[int] = []
        for pr in procs:
            try:
                if pr.pid not in cache:
                    pr.cpu_percent(interval=None)
                    cache[pr.pid] = pr
                cpu_sum += cache[pr.pid].cpu_percent(interval=None)
                rss_bytes += cache[pr.pid].memory_info().rss
                pids.append(pr.pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return {"cpu_pct": round(cpu_sum, 2), "ram_mb": round(rss_bytes / (1024 ** 2), 2), "pids": pids}
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return {"cpu_pct": 0.0, "ram_mb": 0.0, "pids": []}


def find_mysql_pid() -> Optional[int]:
    for p in psutil.process_iter(["pid", "name"]):
        try:
            if (p.info.get("name") or "").lower() in ("mysqld.exe", "mysqld"):
                return int(p.info["pid"])
        except Exception:
            continue
    return None


def kill_process_tree(proc: Optional[subprocess.Popen]) -> None:
    if proc is None:
        return
    try:
        parent = psutil.Process(proc.pid)
        children = parent.children(recursive=True)
        for c in children:
            try:
                c.terminate()
            except Exception:
                pass
        parent.terminate()
        _, alive = psutil.wait_procs([parent] + children, timeout=4)
        for a in alive:
            try:
                a.kill()
            except Exception:
                pass
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def read_json_safe(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def wait_for_http(url: str, timeout_sec: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            r = requests.get(url, timeout=1.5, proxies={"http": None, "https": None})
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def run_benchmark(args: argparse.Namespace) -> int:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    adapters = enumerate_dxgi_adapters()
    luid_vendor_map = {ad["luid"].lower(): ad["vendor_id"] for ad in adapters if ad.get("luid")}
    alpr_device, dml_device_id, adapter_name = resolve_adapter_for_mode(args.mode, adapters)

    old_power_guid, active_power_guid = set_high_performance_power_plan()
    stream_proc: Optional[subprocess.Popen] = None
    laravel_proc: Optional[subprocess.Popen] = None
    worker_in_proc: Optional[subprocess.Popen] = None
    worker_out_proc: Optional[subprocess.Popen] = None
    log_files = []

    run_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = f"{args.mode}_{run_stamp}"
    csv_path = out_dir / f"benchmark_{run_id}.csv"
    events_csv_path = out_dir / f"benchmark_{run_id}_events.csv"
    summary_path = out_dir / f"benchmark_{run_id}.summary.json"
    work_dir = out_dir / f"_work_{run_id}"
    snapshots_dir = work_dir / "snapshots"
    work_dir.mkdir(parents=True, exist_ok=True)
    snapshots_dir.mkdir(parents=True, exist_ok=True)

    try:
        in_video = Path(args.in_video)
        out_video = Path(args.out_video)
        if not in_video.is_file() or not out_video.is_file():
            print(f"[ERROR] Không tìm thấy video test: {in_video} hoặc {out_video}")
            return 1

        in_dur = get_video_duration_sec(in_video)
        out_dur = get_video_duration_sec(out_video)
        specs = collect_machine_specs(adapters, active_power_guid)
        baseline = measure_idle_baseline(luid_vendor_map, seconds=args.baseline_sec)

        print("=" * 76)
        print(f" [BENCHMARK F2] Mode: {args.mode.upper()} | Adapter: {adapter_name} (dml_id={dml_device_id})")
        print(f" [SCHEDULE]     Duration: {args.duration}s (warmup={args.warmup_sec}s) | Interval: {args.sample_interval}s")
        print(f" [MACHINE]      CPU: {specs.get('cpu_name', 'N/A')} | RAM: {specs.get('ram_total_gb')} GB | {specs.get('power_scheme', '')}")
        print(f" [BASELINE]     CPU={baseline['cpu_total_avg_pct']}% | CPU_TEMP={baseline['cpu_temp_avg_c']}°C | RAM={baseline['ram_used_avg_mb']} MB | GPU={baseline['gpu_util_avg_pct']}%")
        print(f" [OUTPUT]       CSV: {csv_path}")
        print(f" [EVENTS]       CSV: {events_csv_path}")
        print("=" * 76)

        stream_log = open(work_dir / "stream_server.log", "w", encoding="utf-8")
        laravel_log = open(work_dir / "laravel.log", "w", encoding="utf-8")
        in_log = open(work_dir / "worker_in.log", "w", encoding="utf-8")
        out_log = open(work_dir / "worker_out.log", "w", encoding="utf-8")
        log_files.extend([stream_log, laravel_log, in_log, out_log])

        stream_start_epoch = time.time()
        stream_proc = subprocess.Popen(
            [
                sys.executable,
                str(AI_DIR / "stream_server.py"),
                "--host",
                "127.0.0.1",
                "--port",
                str(args.stream_port),
                "--in-url",
                str(in_video),
                "--out-url",
                str(out_video),
            ],
            cwd=str(AI_DIR),
            stdout=stream_log,
            stderr=subprocess.STDOUT,
        )

        laravel_proc = subprocess.Popen(
            ["php", "artisan", "serve", "--host=127.0.0.1", f"--port={args.laravel_port}"],
            cwd=str(LARAVEL_DIR),
            stdout=laravel_log,
            stderr=subprocess.STDOUT,
        )

        if not wait_for_http(f"http://127.0.0.1:{args.stream_port}/health", timeout_sec=25.0):
            print("[ERROR] stream_server không sẵn sàng trong 25s.")
            return 1
        if not wait_for_http(f"http://127.0.0.1:{args.laravel_port}/up", timeout_sec=25.0):
            print("[ERROR] Laravel server không sẵn sàng trong 25s.")
            return 1

        tel_in = work_dir / "telemetry_in.json"
        tel_out = work_dir / "telemetry_out.json"
        events_jsonl_in = work_dir / "events_in.jsonl"
        events_jsonl_out = work_dir / "events_out.jsonl"

        common_worker_args = [
            "--run-id",
            run_id,
            "--device",
            alpr_device,
            "--dml-device-id",
            str(dml_device_id if dml_device_id is not None else -1),
            "--stream-port",
            str(args.stream_port),
            "--laravel-port",
            str(args.laravel_port),
            "--alpr-interval",
            str(args.alpr_interval),
            "--warmup-sec",
            str(args.warmup_sec),
            "--stream-start-epoch",
            str(stream_start_epoch),
            "--snapshots-dir",
            str(snapshots_dir),
        ]

        worker_in_proc = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--worker", "--camera", "CAM_IN_01", "--gate", "in", "--video-duration", str(in_dur), "--telemetry-file", str(tel_in), "--events-log-file", str(events_jsonl_in), *common_worker_args],
            cwd=str(REPO_ROOT),
            stdout=in_log,
            stderr=subprocess.STDOUT,
        )
        worker_out_proc = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--worker", "--camera", "CAM_OUT_01", "--gate", "out", "--video-duration", str(out_dur), "--telemetry-file", str(tel_out), "--events-log-file", str(events_jsonl_out), *common_worker_args],
            cwd=str(REPO_ROOT),
            stdout=out_log,
            stderr=subprocess.STDOUT,
        )

        ready_deadline = time.monotonic() + 60.0
        while time.monotonic() < ready_deadline:
            if read_json_safe(tel_in).get("ready") and read_json_safe(tel_out).get("ready"):
                break
            time.sleep(0.5)

        d_in = read_json_safe(tel_in)
        d_out = read_json_safe(tel_out)
        if not (d_in.get("ready") and d_out.get("ready")):
            print("[ERROR] ALPR worker không khởi tạo xong trong 60s.")
            return 1

        print(f" [PROVIDERS]    IN: det={d_in.get('detector_provider')} ocr={d_in.get('ocr_provider')} | OUT: det={d_out.get('detector_provider')} ocr={d_out.get('ocr_provider')}")

        mysql_pid = find_mysql_pid()
        proc_cache: Dict[int, psutil.Process] = {}
        psutil.cpu_percent(interval=None)
        for pid in (stream_proc.pid, worker_in_proc.pid, worker_out_proc.pid, laravel_proc.pid, mysql_pid):
            get_proc_tree_metrics(pid, proc_cache)

        fieldnames = [
            "timestamp_iso",
            "elapsed_sec",
            "is_warmup",
            "mode",
            "dml_adapter",
            "cpu_total_pct",
            "cpu_freq_mhz",
            "cpu_temp_c",
            "cpu_stream_pct",
            "cpu_alpr_in_pct",
            "cpu_alpr_out_pct",
            "cpu_laravel_pct",
            "cpu_mysql_pct",
            "ram_used_mb",
            "ram_available_mb",
            "ram_used_pct",
            "ram_stream_mb",
            "ram_alpr_in_mb",
            "ram_alpr_out_mb",
            "ram_laravel_mb",
            "ram_mysql_mb",
            "gpu_util_pct",
            "gpu_mem_used_mb",
            "gpu_mem_total_mb",
            "gpu_temp_c",
            "gpu_clock_mhz",
            "gpu_rtx_total_pct",
            "gpu_rtx_alpr_in_pct",
            "gpu_rtx_alpr_out_pct",
            "gpu_radeon_total_pct",
            "gpu_radeon_alpr_in_pct",
            "gpu_radeon_alpr_out_pct",
            "fps_in",
            "fps_out",
            "frame_lat_in_p50_ms",
            "frame_lat_in_p95_ms",
            "frame_lat_out_p50_ms",
            "frame_lat_out_p95_ms",
            "decision_lat_p50_ms",
            "decision_lat_p95_ms",
            "events_in_total",
            "events_out_total",
        ]

        samples: List[Dict[str, Any]] = []
        t_start = time.monotonic()
        next_tick = t_start + args.sample_interval

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            f.flush()

            while True:
                now_m = time.monotonic()
                if now_m < next_tick:
                    time.sleep(min(0.5, next_tick - now_m))
                    continue

                elapsed = round(time.monotonic() - t_start, 1)
                is_warmup = 1 if elapsed <= args.warmup_sec else 0
                vm = psutil.virtual_memory()
                cpu_total = round(psutil.cpu_percent(interval=None), 2)
                freq_obj = psutil.cpu_freq()
                cpu_mhz = round(float(freq_obj.current), 1) if (freq_obj and freq_obj.current) else None

                m_stream = get_proc_tree_metrics(stream_proc.pid, proc_cache)
                m_in = get_proc_tree_metrics(worker_in_proc.pid, proc_cache)
                m_out = get_proc_tree_metrics(worker_out_proc.pid, proc_cache)
                m_lar = get_proc_tree_metrics(laravel_proc.pid, proc_cache)
                m_sql = get_proc_tree_metrics(mysql_pid, proc_cache)

                pid_groups = {
                    "stream": m_stream["pids"],
                    "alpr_in": m_in["pids"],
                    "alpr_out": m_out["pids"],
                    "laravel": m_lar["pids"],
                    "mysql": m_sql["pids"],
                }
                nv = query_nvidia_telemetry()
                win_m = query_windows_gpu_engine_and_lhm(luid_vendor_map, pid_groups)

                t_in = read_json_safe(tel_in)
                t_out = read_json_safe(tel_out)
                dec_p50_vals = [v for v in (t_in.get("decision_lat_p50_ms"), t_out.get("decision_lat_p50_ms")) if v is not None]
                dec_p95_vals = [v for v in (t_in.get("decision_lat_p95_ms"), t_out.get("decision_lat_p95_ms")) if v is not None]

                row = {
                    "timestamp_iso": datetime.now().isoformat(timespec="seconds"),
                    "elapsed_sec": elapsed,
                    "is_warmup": is_warmup,
                    "mode": args.mode,
                    "dml_adapter": adapter_name,
                    "cpu_total_pct": cpu_total,
                    "cpu_freq_mhz": cpu_mhz if cpu_mhz is not None else "",
                    "cpu_temp_c": win_m["cpu_temp_c"] if win_m["cpu_temp_c"] is not None else "",
                    "cpu_stream_pct": m_stream["cpu_pct"],
                    "cpu_alpr_in_pct": m_in["cpu_pct"],
                    "cpu_alpr_out_pct": m_out["cpu_pct"],
                    "cpu_laravel_pct": m_lar["cpu_pct"],
                    "cpu_mysql_pct": m_sql["cpu_pct"],
                    "ram_used_mb": round(vm.used / (1024 ** 2), 2),
                    "ram_available_mb": round(vm.available / (1024 ** 2), 2),
                    "ram_used_pct": round(vm.percent, 2),
                    "ram_stream_mb": m_stream["ram_mb"],
                    "ram_alpr_in_mb": m_in["ram_mb"],
                    "ram_alpr_out_mb": m_out["ram_mb"],
                    "ram_laravel_mb": m_lar["ram_mb"],
                    "ram_mysql_mb": m_sql["ram_mb"],
                    "gpu_util_pct": nv["gpu_util_pct"] if nv["gpu_util_pct"] is not None else "",
                    "gpu_mem_used_mb": nv["gpu_mem_used_mb"] if nv["gpu_mem_used_mb"] is not None else "",
                    "gpu_mem_total_mb": nv["gpu_mem_total_mb"] if nv["gpu_mem_total_mb"] is not None else "",
                    "gpu_temp_c": nv["gpu_temp_c"] if nv["gpu_temp_c"] is not None else "",
                    "gpu_clock_mhz": nv["gpu_clock_mhz"] if nv["gpu_clock_mhz"] is not None else "",
                    "gpu_rtx_total_pct": win_m["rtx_total_pct"],
                    "gpu_rtx_alpr_in_pct": win_m["rtx_by_group"]["alpr_in"],
                    "gpu_rtx_alpr_out_pct": win_m["rtx_by_group"]["alpr_out"],
                    "gpu_radeon_total_pct": win_m["radeon_total_pct"],
                    "gpu_radeon_alpr_in_pct": win_m["radeon_by_group"]["alpr_in"],
                    "gpu_radeon_alpr_out_pct": win_m["radeon_by_group"]["alpr_out"],
                    "fps_in": t_in.get("fps_window", 0.0),
                    "fps_out": t_out.get("fps_window", 0.0),
                    "frame_lat_in_p50_ms": t_in.get("frame_lat_p50_ms") or "",
                    "frame_lat_in_p95_ms": t_in.get("frame_lat_p95_ms") or "",
                    "frame_lat_out_p50_ms": t_out.get("frame_lat_p50_ms") or "",
                    "frame_lat_out_p95_ms": t_out.get("frame_lat_p95_ms") or "",
                    "decision_lat_p50_ms": round(max(dec_p50_vals), 2) if dec_p50_vals else "",
                    "decision_lat_p95_ms": round(max(dec_p95_vals), 2) if dec_p95_vals else "",
                    "events_in_total": t_in.get("events_total", 0),
                    "events_out_total": t_out.get("events_total", 0),
                }
                writer.writerow(row)
                f.flush()
                samples.append(row)

                if elapsed >= args.duration:
                    break
                next_tick += args.sample_interval

        # Xuất CSV sự kiện chi tiết
        event_rows: List[Dict[str, Any]] = []
        for ep in (events_jsonl_in, events_jsonl_out):
            if ep.exists():
                for line in ep.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        event_rows.append(json.loads(line))
        event_rows.sort(key=lambda r: (r.get("timestamp_iso", ""), r.get("camera", "")))
        with open(events_csv_path, "w", newline="", encoding="utf-8") as ef:
            ev_fields = ["run_id", "camera", "timestamp_iso", "video_loop", "video_pos_sec", "plate", "track_id", "http_status"]
            ev_writer = csv.DictWriter(ef, fieldnames=ev_fields)
            ev_writer.writeheader()
            for er in event_rows:
                ev_writer.writerow(er)

        post_samples = [s for s in samples if s["is_warmup"] == 0] or samples
        final_in = read_json_safe(tel_in)
        final_out = read_json_safe(tel_out)

        cpu_vals = [float(s["cpu_total_pct"]) for s in post_samples]
        cpu_temps = [float(s["cpu_temp_c"]) for s in post_samples if s["cpu_temp_c"] != ""]
        ram_vals = [float(s["ram_used_mb"]) for s in post_samples]
        gpu_vals = [float(s["gpu_util_pct"]) for s in post_samples if s["gpu_util_pct"] != ""]
        gpu_temps = [float(s["gpu_temp_c"]) for s in post_samples if s["gpu_temp_c"] != ""]
        rtx_in_vals = [float(s["gpu_rtx_alpr_in_pct"]) for s in post_samples]
        rtx_out_vals = [float(s["gpu_rtx_alpr_out_pct"]) for s in post_samples]
        rad_in_vals = [float(s["gpu_radeon_alpr_in_pct"]) for s in post_samples]
        rad_out_vals = [float(s["gpu_radeon_alpr_out_pct"]) for s in post_samples]
        cpu_freqs = [float(s["cpu_freq_mhz"]) for s in post_samples if s["cpu_freq_mhz"] != ""]
        fps_in_vals = [float(s["fps_in"]) for s in post_samples if float(s["fps_in"]) > 0]
        fps_out_vals = [float(s["fps_out"]) for s in post_samples if float(s["fps_out"]) > 0]
        stack_ram_vals = [
            float(s["ram_stream_mb"]) + float(s["ram_alpr_in_mb"]) + float(s["ram_alpr_out_mb"]) + float(s["ram_laravel_mb"]) + float(s["ram_mysql_mb"])
            for s in post_samples
        ]

        dec_p50_candidates = [v for v in (final_in.get("cum_decision_lat_p50_ms"), final_out.get("cum_decision_lat_p50_ms")) if v is not None]
        dec_p95_candidates = [v for v in (final_in.get("cum_decision_lat_p95_ms"), final_out.get("cum_decision_lat_p95_ms")) if v is not None]

        summary = {
            "run_id": run_id,
            "mode": args.mode,
            "dml_adapter": adapter_name,
            "dml_device_id": dml_device_id,
            "duration_sec": args.duration,
            "warmup_sec": args.warmup_sec,
            "sample_count_total": len(samples),
            "sample_count_post_warmup": len(post_samples),
            "csv_path": str(csv_path),
            "events_csv_path": str(events_csv_path),
            "machine_specs": specs,
            "baseline": baseline,
            "providers": {
                "cam_in": {"detector": final_in.get("detector_provider"), "ocr": final_in.get("ocr_provider")},
                "cam_out": {"detector": final_out.get("detector_provider"), "ocr": final_out.get("ocr_provider")},
            },
            "api_status_counts": {
                "cam_in": final_in.get("api_status_counts", {}),
                "cam_out": final_out.get("api_status_counts", {}),
            },
            "metrics_post_warmup": {
                "cpu_total_avg_pct": round(statistics.mean(cpu_vals), 2) if cpu_vals else None,
                "cpu_total_peak_pct": round(max(cpu_vals), 2) if cpu_vals else None,
                "cpu_freq_avg_mhz": round(statistics.mean(cpu_freqs), 1) if cpu_freqs else None,
                "cpu_temp_peak_c": round(max(cpu_temps), 1) if cpu_temps else None,
                "ram_used_peak_mb": round(max(ram_vals), 2) if ram_vals else None,
                "stack_rss_peak_mb": round(max(stack_ram_vals), 2) if stack_ram_vals else None,
                "gpu_util_avg_pct": round(statistics.mean(gpu_vals), 2) if gpu_vals else None,
                "gpu_util_peak_pct": round(max(gpu_vals), 2) if gpu_vals else None,
                "gpu_temp_peak_c": round(max(gpu_temps), 1) if gpu_temps else None,
                "gpu_rtx_alpr_in_avg_pct": round(statistics.mean(rtx_in_vals), 2) if rtx_in_vals else None,
                "gpu_rtx_alpr_out_avg_pct": round(statistics.mean(rtx_out_vals), 2) if rtx_out_vals else None,
                "gpu_radeon_alpr_in_avg_pct": round(statistics.mean(rad_in_vals), 2) if rad_in_vals else None,
                "gpu_radeon_alpr_out_avg_pct": round(statistics.mean(rad_out_vals), 2) if rad_out_vals else None,
                "fps_in_p5": percentile(fps_in_vals, 5),
                "fps_in_p50": percentile(fps_in_vals, 50),
                "fps_in_p95": percentile(fps_in_vals, 95),
                "fps_out_p5": percentile(fps_out_vals, 5),
                "fps_out_p50": percentile(fps_out_vals, 50),
                "fps_out_p95": percentile(fps_out_vals, 95),
                "frame_lat_in_cum_p50_ms": final_in.get("cum_frame_lat_p50_ms"),
                "frame_lat_in_cum_p95_ms": final_in.get("cum_frame_lat_p95_ms"),
                "frame_lat_out_cum_p50_ms": final_out.get("cum_frame_lat_p50_ms"),
                "frame_lat_out_cum_p95_ms": final_out.get("cum_frame_lat_p95_ms"),
                "decision_lat_cum_p50_ms": round(max(dec_p50_candidates), 2) if dec_p50_candidates else None,
                "decision_lat_cum_p95_ms": round(max(dec_p95_candidates), 2) if dec_p95_candidates else None,
                "events_in_total": final_in.get("events_total", 0),
                "events_out_total": final_out.get("events_total", 0),
            },
        }
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        print("\n=== TÓM TẮT BENCHMARK F2 (POST-WARMUP) ===")
        print(json.dumps(summary["metrics_post_warmup"], indent=2, ensure_ascii=False))
        print("API Status Counts:", summary["api_status_counts"])
        return 0
    finally:
        kill_process_tree(worker_in_proc)
        kill_process_tree(worker_out_proc)
        kill_process_tree(stream_proc)
        kill_process_tree(laravel_proc)
        restore_power_plan(old_power_guid)
        for lf in log_files:
            try:
                lf.close()
            except Exception:
                pass
        shutil.rmtree(work_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Edge Load Benchmark F2 (GPU / iGPU / CPU)")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--mode", default="gpu", choices=["gpu", "igpu", "cpu"])
    parser.add_argument("--duration", type=int, default=1800)
    parser.add_argument("--warmup-sec", type=float, default=60.0)
    parser.add_argument("--baseline-sec", type=float, default=10.0)
    parser.add_argument("--sample-interval", type=float, default=5.0)
    parser.add_argument("--alpr-interval", type=float, default=0.10)
    parser.add_argument("--stream-port", type=int, default=8554)
    parser.add_argument("--laravel-port", type=int, default=8000)
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "runs" / "benchmark_edge_load_f2"))
    parser.add_argument("--in-video", default=str(REPO_ROOT / "docs" / "demo_videos" / "CAM_IN_01_Spaced30s.mp4"))
    parser.add_argument("--out-video", default=str(REPO_ROOT / "docs" / "demo_videos" / "CAM_OUT_01_Spaced30s.mp4"))

    # Worker-only args
    parser.add_argument("--run-id", default="")
    parser.add_argument("--camera", default="CAM_IN_01")
    parser.add_argument("--gate", default="in")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--dml-device-id", type=int, default=-1)
    parser.add_argument("--video-duration", type=float, default=100.0)
    parser.add_argument("--stream-start-epoch", type=float, default=0.0)
    parser.add_argument("--snapshots-dir", default="")
    parser.add_argument("--telemetry-file", default="")
    parser.add_argument("--events-log-file", default="")

    args = parser.parse_args()
    if args.worker:
        run_worker(args)
        return 0
    return run_benchmark(args)


if __name__ == "__main__":
    sys.exit(main())
