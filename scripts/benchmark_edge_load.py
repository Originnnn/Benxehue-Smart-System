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


import sys


def _configure_console_encoding() -> None:
    """Force UTF-8 console output so Vietnamese log lines never crash on cp1258."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()

import argparse
import csv
import ctypes
import ctypes.wintypes as w
from datetime import datetime
import faulthandler
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import threading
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


def safe_replace_json(path: Path, payload: Dict[str, Any], label: str = "json") -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            return
        except (PermissionError, OSError) as exc:
            if attempt == 5:
                print(f"[{label}] write_json replace failed: {exc}", file=sys.stderr, flush=True)
                return
            time.sleep(0.015 * (attempt + 1))


def resolve_adapter_for_mode(mode: str, adapters: List[Dict[str, Any]]) -> Tuple[str, Optional[int], str]:
    """Ánh xạ mode (gpu/igpu/cpu/stream_probe) -> (alpr_device, dml_device_id, adapter_name)."""
    if mode == "stream_probe":
        return "none", None, "StreamProbeOnly"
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
    faulthandler.enable()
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
        safe_replace_json(telemetry_path, payload, label=f"WORKER {args.camera}")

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

    last_err_log = 0.0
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
                            wall_loop = int(stream_elapsed // video_duration) + 1
                            wall_pos = round(stream_elapsed % video_duration, 2)
                            st_all = read_json_safe(Path(args.stream_telemetry_file)) if args.stream_telemetry_file else {}
                            st_cam = (st_all.get("cameras") or {}).get(args.camera, {})
                            real_loop = st_cam.get("loop_real") or wall_loop
                            real_pos = st_cam.get("video_pos_real_sec")
                            if real_pos is None:
                                real_pos = wall_pos
                            frame_pos = st_cam.get("frame_pos")
                            with open(events_log_path, "a", encoding="utf-8") as ef:
                                for ev in evs:
                                    ef.write(json.dumps({
                                        "run_id": args.run_id,
                                        "camera": args.camera,
                                        "timestamp_iso": datetime.now().isoformat(timespec="seconds"),
                                        "video_loop": real_loop,
                                        "video_pos_sec": real_pos,
                                        "frame_pos": frame_pos,
                                        "wall_loop": wall_loop,
                                        "wall_pos_sec": wall_pos,
                                        "plate": ev.get("detected_plate"),
                                        "track_id": ev.get("track_id"),
                                        "http_status": last_api_status,
                                    }) + "\n")
            except Exception as exc:
                now_err = time.monotonic()
                if (now_err - last_err_log) >= 10.0:
                    print(f"[WORKER {args.camera}] loop exception: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
                    last_err_log = now_err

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
    except BaseException:
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.stderr.flush()
        raise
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


def run_stream_wrapper(args: argparse.Namespace) -> None:
    """Chế độ wrapper không sửa ai_service/: bọc cap.read() để đo FPS nguồn, vị trí frame và số vòng thật."""
    if str(AI_DIR) not in sys.path:
        sys.path.insert(0, str(AI_DIR))

    import stream_reader  # noqa: E402
    import stream_server  # noqa: E402

    telemetry_path = Path(args.stream_telemetry_file)
    telemetry_path.parent.mkdir(parents=True, exist_ok=True)

    cam_stats: Dict[str, Dict[str, Any]] = {}
    stats_lock = threading.Lock()
    winmm_active = False
    if sys.platform == "win32":
        try:
            ctypes.windll.winmm.timeBeginPeriod(1)
            winmm_active = True
        except Exception:
            pass

    class _TrackedVideoCapture:
        def __init__(self, cap: cv2.VideoCapture, cam_name: str) -> None:
            self._cap = cap
            self._cam_name = cam_name
            native_fps = float(cap.get(cv2.CAP_PROP_FPS) or 20.0)
            if not (1.0 <= native_fps <= 120.0):
                native_fps = 20.0
            self.frame_period = 1.0 / native_fps
            self.t0_perf: Optional[float] = None
            self.next_deadline: Optional[float] = None
            frame_total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0))
            now_m = time.monotonic()
            with stats_lock:
                cam_stats[cam_name] = {
                    "camera": cam_name,
                    "native_fps": round(native_fps, 2),
                    "frame_total": frame_total,
                    "duration_sec": round(frame_total / native_fps, 2),
                    "t0": now_m,
                    "last_read_t": None,
                    "prev_pos": 0,
                    "frame_pos": 0,
                    "frames_read_total": 0,
                    "loop_real": 1,
                    "win_start": now_m,
                    "win_frames": 0,
                    "win_decode_ms": [],
                    "win_wait_ms": [],
                    "win_inter_ms": [],
                    "fps_real_win": 0.0,
                }

        def set(self, prop_id: int, value: float) -> bool:
            res = self._cap.set(prop_id, value)
            if prop_id == cv2.CAP_PROP_POS_FRAMES and int(value) == 0:
                with stats_lock:
                    st = cam_stats.get(self._cam_name)
                    if st is not None and st["frames_read_total"] > 0:
                        st["loop_real"] += 1
            return res

        def read(self):
            if self.t0_perf is None:
                self.t0_perf = time.perf_counter()
                now_init = time.monotonic()
                with stats_lock:
                    st = cam_stats.get(self._cam_name)
                    if st is not None:
                        st["t0"] = now_init
                        st["win_start"] = now_init
            t0 = time.perf_counter()
            ret, frame = self._cap.read()
            decode_ms = (time.perf_counter() - t0) * 1000.0
            if ret and frame is not None:
                now_m = time.monotonic()
                pos = int(self._cap.get(cv2.CAP_PROP_POS_FRAMES) or 0)
                with stats_lock:
                    st = cam_stats.get(self._cam_name)
                    if st is not None:
                        st["prev_pos"] = pos
                        st["frame_pos"] = pos
                        st["frames_read_total"] += 1
                        self.next_deadline = self.t0_perf + st["frames_read_total"] * self.frame_period
                        st["win_frames"] += 1
                        st["win_decode_ms"].append(decode_ms)
                        if st["last_read_t"] is not None:
                            inter_ms = (now_m - st["last_read_t"]) * 1000.0
                            st["win_inter_ms"].append(inter_ms)
                            st["win_wait_ms"].append(max(0.0, inter_ms - decode_ms))
                        st["last_read_t"] = now_m
                        dt = now_m - st["win_start"]
                        if dt >= 5.0:
                            st["fps_real_win"] = round(st["win_frames"] / dt, 2)
                            st["win_start"] = now_m
                            st["win_frames"] = 0
                            st["win_decode_ms"] = st["win_decode_ms"][-100:]
                            st["win_wait_ms"] = st["win_wait_ms"][-100:]
                            st["win_inter_ms"] = st["win_inter_ms"][-100:]
            return ret, frame

        def __getattr__(self, item: str) -> Any:
            return getattr(self._cap, item)

    class _PacedStopEvent:
        """Điều tiết nhịp đọc đúng deadline 1/fps mà không sửa stream_reader.py."""

        def __init__(self, real_event: threading.Event, cap_tracker: _TrackedVideoCapture) -> None:
            self._real = real_event
            self.cap_tracker = cap_tracker

        def set(self) -> None:
            self._real.set()

        def clear(self) -> None:
            self._real.clear()

        def is_set(self) -> bool:
            return self._real.is_set()

        def wait(self, timeout: Optional[float] = None) -> bool:
            deadline = self.cap_tracker.next_deadline
            if timeout is None or timeout >= 0.5 or deadline is None:
                return self._real.wait(timeout)
            rem = deadline - time.perf_counter()
            if rem <= 0.0:
                return self._real.is_set()
            if rem > 0.002:
                if self._real.wait(rem - 0.0015):
                    return True
            while time.perf_counter() < deadline:
                if self._real.is_set():
                    return True
            return self._real.is_set()

        def __getattr__(self, item: str) -> Any:
            return getattr(self._real, item)

    _orig_connect = stream_reader.RTSPStreamReader._connect

    def _wrapped_connect(self_reader) -> bool:
        ok = _orig_connect(self_reader)
        if ok and self_reader.cap is not None:
            if not isinstance(self_reader.cap, _TrackedVideoCapture):
                self_reader.cap = _TrackedVideoCapture(self_reader.cap, self_reader.camera_name)
            if isinstance(self_reader._stop_event, _PacedStopEvent):
                self_reader._stop_event.cap_tracker = self_reader.cap
            else:
                self_reader._stop_event = _PacedStopEvent(self_reader._stop_event, self_reader.cap)
        return ok

    stream_reader.RTSPStreamReader._connect = _wrapped_connect

    configs = stream_server.load_camera_configs(in_url=args.in_url, out_url=args.out_url)
    registry = stream_server.CameraStreamRegistry(configs)
    registry.start_all()

    shutdown_event = threading.Event()

    def _flush_loop() -> None:
        while not shutdown_event.is_set():
            now_m = time.monotonic()
            snap_cams: Dict[str, Dict[str, Any]] = {}
            with stats_lock:
                for cname, st in cam_stats.items():
                    wall_elapsed = max(0.001, now_m - st["t0"])
                    nfps = st["native_fps"]
                    dur = max(1.0, st["duration_sec"])
                    vpos = round(st["frame_pos"] / nfps, 2)
                    velapsed = round((st["loop_real"] - 1) * dur + vpos, 2)
                    win_dt = max(0.001, now_m - st["win_start"])
                    fps_win = round(st["win_frames"] / win_dt, 2) if win_dt >= 1.0 else (st["fps_real_win"] or round(st["win_frames"] / win_dt, 2))
                    snap_cams[cname] = {
                        "camera": cname,
                        "native_fps": nfps,
                        "frame_total": st["frame_total"],
                        "duration_sec": st["duration_sec"],
                        "frame_pos": st["frame_pos"],
                        "frames_read_total": st["frames_read_total"],
                        "loop_real": st["loop_real"],
                        "video_pos_real_sec": vpos,
                        "video_elapsed_real_sec": velapsed,
                        "wall_elapsed_sec": round(wall_elapsed, 2),
                        "wall_loop_expected": int(wall_elapsed // dur) + 1,
                        "wall_pos_expected_sec": round(wall_elapsed % dur, 2),
                        "drift_sec": round(wall_elapsed - velapsed, 2),
                        "source_fps_real_win": fps_win,
                        "source_fps_real_cum": round(st["frames_read_total"] / wall_elapsed, 2),
                        "decode_p50_ms": percentile(st["win_decode_ms"], 50),
                        "decode_p95_ms": percentile(st["win_decode_ms"], 95),
                        "wait_est_p50_ms": percentile(st["win_wait_ms"], 50),
                        "inter_frame_p50_ms": percentile(st["win_inter_ms"], 50),
                    }
            safe_replace_json(telemetry_path, {"updated_at": time.time(), "cameras": snap_cams}, label="STREAM_WRAPPER")
            shutdown_event.wait(1.0)

    flusher = threading.Thread(target=_flush_loop, name="stream-telemetry-flush", daemon=True)
    flusher.start()

    server = stream_server.ReusableThreadingHTTPServer(
        ("127.0.0.1", int(args.stream_port)),
        stream_server.make_handler(registry, target_fps=20.0, shutdown_event=shutdown_event),
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        shutdown_event.set()
        server.server_close()
        registry.stop_all()
        if winmm_active and sys.platform == "win32":
            try:
                ctypes.windll.winmm.timeEndPeriod(1)
            except Exception:
                pass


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


_GPU_ENGINE_FULL_RE = re.compile(r"^pid_(\d+)_luid_(0x[0-9a-fA-F]+_0x[0-9a-fA-F]+)_.*engtype_(.+)$", re.IGNORECASE)
_TEMP_NUM_RE = re.compile(r"(-?\d+(?:[.,]\d+)?)")
_CPU_TEXT_RE = re.compile(r"(ryzen|intel|core\s*i\d|xeon|epyc|\bcpu\b)", re.IGNORECASE)


def parse_lhm_cpu_temp(data: Any) -> Tuple[Optional[float], Optional[str]]:
    """Phân tích JSON từ LibreHardwareMonitor Remote Web Server để lấy nhiệt độ CPU (°C)."""
    candidates: List[Tuple[int, float, str]] = []

    def _walk(node: Any, in_cpu_hw: bool, in_temps: bool) -> None:
        if isinstance(node, list):
            for item in node:
                _walk(item, in_cpu_hw, in_temps)
            return
        if not isinstance(node, dict):
            return

        text = str(node.get("Text") or "").strip()
        sensor_id = str(node.get("SensorId") or "").lower()
        image_url = str(node.get("ImageURL") or "").lower()
        node_type = str(node.get("Type") or "").lower()
        children = node.get("Children") or []

        is_cpu = in_cpu_hw or ("cpu.png" in image_url) or ("/amdcpu/" in sensor_id) or ("/intelcpu/" in sensor_id)
        if not is_cpu and children and _CPU_TEXT_RE.search(text):
            is_cpu = True

        is_temp = in_temps or (text.lower() == "temperatures") or (node_type == "temperature") or ("/temperature/" in sensor_id)

        val_raw = str(node.get("Value") or "").strip()
        if is_cpu and is_temp and val_raw and not children:
            m = _TEMP_NUM_RE.search(val_raw)
            if m:
                try:
                    val = float(m.group(1).replace(",", "."))
                except ValueError:
                    val = -1.0
                if 0.0 < val < 125.0:
                    low = text.lower()
                    if "tctl/tdie" in low:
                        prio = 0
                    elif "cpu package" in low or low == "package":
                        prio = 1
                    elif "tdie" in low or "core average" in low or "core max" in low:
                        prio = 2
                    else:
                        prio = 3
                    candidates.append((prio, val, text or "CPU Temp"))

        if children:
            _walk(children, is_cpu, is_temp)

    _walk(data, False, False)
    if not candidates:
        return None, None
    candidates.sort(key=lambda item: (item[0], -item[1]))
    _, best_val, best_name = candidates[0]
    return round(best_val, 1), best_name


def parse_lhm_cpu_clock(data: Any) -> Optional[float]:
    """Lấy xung CPU thực (Cores Average MHz) từ JSON LibreHardwareMonitor."""
    candidates: List[Tuple[int, float]] = []

    def _walk(node: Any, in_cpu_hw: bool, in_clocks: bool) -> None:
        if isinstance(node, list):
            for item in node:
                _walk(item, in_cpu_hw, in_clocks)
            return
        if not isinstance(node, dict):
            return
        text = str(node.get("Text") or "").strip()
        sensor_id = str(node.get("SensorId") or "").lower()
        image_url = str(node.get("ImageURL") or "").lower()
        node_type = str(node.get("Type") or "").lower()
        children = node.get("Children") or []

        is_cpu = in_cpu_hw or ("cpu.png" in image_url) or ("/amdcpu/" in sensor_id) or ("/intelcpu/" in sensor_id)
        if not is_cpu and children and _CPU_TEXT_RE.search(text):
            is_cpu = True
        is_clk = in_clocks or (text.lower() == "clocks") or (node_type == "clock") or ("/clock/" in sensor_id)

        val_raw = str(node.get("Value") or "").strip()
        if is_cpu and is_clk and val_raw and not children and "effective" not in text.lower() and "bus" not in text.lower():
            m = _TEMP_NUM_RE.search(val_raw)
            if m:
                try:
                    val = float(m.group(1).replace(",", "."))
                except ValueError:
                    val = -1.0
                if 400.0 <= val <= 7000.0:
                    prio = 0 if "average" in text.lower() else 1
                    candidates.append((prio, val))
        if children:
            _walk(children, is_cpu, is_clk)

    _walk(data, False, False)
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], -item[1]))
    return round(candidates[0][1], 1)


def query_lhm_cpu_telemetry(lhm_url: str) -> Tuple[Optional[float], Optional[str], Optional[float], str]:
    """Đọc nhiệt độ CPU (°C) và xung CPU thực (MHz) từ LibreHardwareMonitor."""
    if not lhm_url:
        return None, None, None, "disabled"
    try:
        resp = requests.get(lhm_url, timeout=1.5, proxies={"http": None, "https": None})
        resp.raise_for_status()
        data = resp.json()
        temp_c, sensor_name = parse_lhm_cpu_temp(data)
        clk_mhz = parse_lhm_cpu_clock(data)
        if temp_c is not None:
            return temp_c, sensor_name, clk_mhz, "ok"
        return None, None, clk_mhz, "ok_no_cpu_temp_sensor"
    except Exception as exc:
        return None, None, None, f"unreachable: {type(exc).__name__}"


def query_lhm_cpu_temp(lhm_url: str) -> Tuple[Optional[float], Optional[str], str]:
    """Đọc nhiệt độ CPU từ LibreHardwareMonitor Remote Web Server (localhost:8085/data.json)."""
    temp_c, sensor_name, _, status = query_lhm_cpu_telemetry(lhm_url)
    return temp_c, sensor_name, status


class _PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [("CStatus", w.DWORD), ("_pad", w.DWORD), ("doubleValue", ctypes.c_double)]


class _PDH_FMT_COUNTERVALUE_ITEM_W(ctypes.Structure):
    _fields_ = [("szName", w.LPWSTR), ("FmtValue", _PDH_FMT_COUNTERVALUE)]


class GpuEngineSampler:
    """Thread lấy mẫu Windows PDH '\\GPU Engine(*)\\Utilization Percentage' mỗi 1 giây theo (PID, LUID, engtype)."""

    _PDH_FMT_DOUBLE = 0x00000200

    def __init__(self, interval_sec: float = 1.0) -> None:
        self.interval_sec = max(0.25, float(interval_sec))
        self._lock = threading.Lock()
        self._window_ticks: List[Dict[Tuple[int, str], Dict[str, Any]]] = []
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._pdh = ctypes.windll.pdh if sys.platform == "win32" else None
        self._query = w.HANDLE()
        self._counter = w.HANDLE()
        self._ready = False
        self.error: Optional[str] = None

    def start(self) -> bool:
        if sys.platform != "win32" or self._pdh is None:
            self.error = "non-win32"
            return False
        try:
            if self._pdh.PdhOpenQueryW(None, 0, ctypes.byref(self._query)) != 0:
                self.error = "PdhOpenQueryW failed"
                return False
            if self._pdh.PdhAddEnglishCounterW(
                self._query,
                r"\GPU Engine(*)\Utilization Percentage",
                0,
                ctypes.byref(self._counter),
            ) != 0:
                self.error = "PdhAddEnglishCounterW failed"
                self._pdh.PdhCloseQuery(self._query)
                return False
            self._pdh.PdhCollectQueryData(self._query)
            self._ready = True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run, name="pdh-gpu-engine", daemon=True)
            self._thread.start()
            return True
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            return False

    def _collect_once(self) -> Dict[Tuple[int, str], Dict[str, Any]]:
        tick: Dict[Tuple[int, str], Dict[str, Any]] = {}
        if not self._ready or self._pdh is None:
            return tick
        if self._pdh.PdhCollectQueryData(self._query) != 0:
            return tick
        sz = w.DWORD(0)
        cnt = w.DWORD(0)
        self._pdh.PdhGetFormattedCounterArrayW(self._counter, self._PDH_FMT_DOUBLE, ctypes.byref(sz), ctypes.byref(cnt), None)
        if sz.value == 0 or cnt.value == 0:
            return tick
        buf = ctypes.create_string_buffer(sz.value)
        if self._pdh.PdhGetFormattedCounterArrayW(self._counter, self._PDH_FMT_DOUBLE, ctypes.byref(sz), ctypes.byref(cnt), buf) != 0:
            return tick
        items = ctypes.cast(buf, ctypes.POINTER(_PDH_FMT_COUNTERVALUE_ITEM_W))
        for i in range(cnt.value):
            fmt = items[i].FmtValue
            if fmt.CStatus not in (0, 1):
                continue
            val = float(fmt.doubleValue)
            if val <= 0.001:
                continue
            name = items[i].szName or ""
            m = _GPU_ENGINE_FULL_RE.match(name)
            if not m:
                continue
            pid = int(m.group(1))
            luid = m.group(2).lower()
            eng = m.group(3)
            key = (pid, luid)
            entry = tick.get(key)
            if entry is None:
                entry = {"total": 0.0, "engines": {}}
                tick[key] = entry
            entry["total"] += val
            entry["engines"][eng] = entry["engines"].get(eng, 0.0) + val
        return tick

    def _run(self) -> None:
        next_t = time.monotonic() + self.interval_sec
        while not self._stop_event.is_set():
            wait_s = next_t - time.monotonic()
            if wait_s > 0:
                if self._stop_event.wait(wait_s):
                    break
            tick = self._collect_once()
            with self._lock:
                self._window_ticks.append(tick)
            next_t += self.interval_sec
            if next_t < time.monotonic():
                next_t = time.monotonic() + self.interval_sec

    def drain_window(self) -> List[Dict[Tuple[int, str], Dict[str, Any]]]:
        with self._lock:
            ticks = list(self._window_ticks)
            self._window_ticks.clear()
        return ticks

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        if self._ready and self._pdh is not None:
            try:
                self._pdh.PdhCloseQuery(self._query)
            except Exception:
                pass
            self._ready = False


def summarize_pdh_gpu_processes(
    ticks: List[Dict[Tuple[int, str], Dict[str, Any]]],
    luid_desc_map: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Tổng hợp danh sách tiến trình sử dụng GPU trong một tập mẫu PDH 1s."""
    n_ticks = max(1, len(ticks))
    agg: Dict[Tuple[int, str], Dict[str, Any]] = {}
    for tick in ticks:
        for (pid, luid), info in tick.items():
            rec = agg.get((pid, luid))
            if rec is None:
                rec = {"sum_total": 0.0, "peak_total": 0.0, "active_ticks": 0, "engines_sum": {}}
                agg[(pid, luid)] = rec
            tval = float(info["total"])
            rec["sum_total"] += tval
            if tval > rec["peak_total"]:
                rec["peak_total"] = tval
            rec["active_ticks"] += 1
            for eng, ev in info["engines"].items():
                rec["engines_sum"][eng] = rec["engines_sum"].get(eng, 0.0) + float(ev)

    proc_names: Dict[int, str] = {}
    results: List[Dict[str, Any]] = []
    for (pid, luid), rec in agg.items():
        if pid not in proc_names:
            try:
                proc_names[pid] = psutil.Process(pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                proc_names[pid] = "system/exited"
        results.append({
            "pid": pid,
            "name": proc_names[pid],
            "luid": luid,
            "adapter": luid_desc_map.get(luid, "unknown"),
            "avg_total_pct": round(rec["sum_total"] / n_ticks, 2),
            "peak_total_pct": round(rec["peak_total"], 2),
            "active_ticks": rec["active_ticks"],
            "total_ticks": len(ticks),
            "engines_avg_pct": {k: round(v / n_ticks, 2) for k, v in sorted(rec["engines_sum"].items())},
        })
    results.sort(key=lambda item: (-item["avg_total_pct"], -item["peak_total_pct"], item["pid"]))
    return results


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


def measure_idle_baseline(
    luid_desc_map: Dict[str, str],
    lhm_url: str,
    seconds: float = 10.0,
) -> Dict[str, Any]:
    psutil.cpu_percent(interval=None)
    cpus: List[float] = []
    rams: List[float] = []
    gpus: List[float] = []
    cpu_temps: List[float] = []
    lhm_statuses: List[str] = []
    temp_sensor: Optional[str] = None

    gpu_sampler = GpuEngineSampler(interval_sec=1.0)
    gpu_sampler.start()
    try:
        steps = max(2, int(seconds / 2.0))
        for _ in range(steps):
            time.sleep(2.0)
            cpus.append(psutil.cpu_percent(interval=None))
            rams.append(psutil.virtual_memory().used / (1024 ** 2))
            nv = query_nvidia_telemetry()
            if nv["gpu_util_pct"] is not None:
                gpus.append(float(nv["gpu_util_pct"]))
            t_c, s_name, lhm_st = query_lhm_cpu_temp(lhm_url)
            lhm_statuses.append(lhm_st)
            if t_c is not None:
                cpu_temps.append(float(t_c))
                temp_sensor = s_name
        ticks = gpu_sampler.drain_window()
    finally:
        gpu_sampler.stop()

    gpu_processes = summarize_pdh_gpu_processes(ticks, luid_desc_map)
    return {
        "duration_sec": seconds,
        "cpu_total_avg_pct": round(statistics.mean(cpus), 2) if cpus else None,
        "cpu_temp_avg_c": round(statistics.mean(cpu_temps), 1) if cpu_temps else None,
        "cpu_temp_sensor": temp_sensor,
        "lhm_status": lhm_statuses[-1] if lhm_statuses else "unknown",
        "ram_used_avg_mb": round(statistics.mean(rams), 2) if rams else None,
        "ram_available_mb": round(psutil.virtual_memory().available / (1024 ** 2), 2),
        "gpu_util_avg_pct": round(statistics.mean(gpus), 2) if gpus else None,
        "gpu_pdh_ticks": len(ticks),
        "gpu_processes": gpu_processes,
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
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    adapters = enumerate_dxgi_adapters()
    luid_vendor_map = {ad["luid"].lower(): ad["vendor_id"] for ad in adapters if ad.get("luid")}
    luid_desc_map = {ad["luid"].lower(): ad["description"] for ad in adapters if ad.get("luid")}
    dxgi_luid_info = {
        ad["luid"].lower(): {
            "device_id": ad["device_id"],
            "description": ad["description"],
            "vendor_id": ad["vendor_id"],
        }
        for ad in adapters
        if ad.get("luid")
    }
    alpr_device, dml_device_id, adapter_name = resolve_adapter_for_mode(args.mode, adapters)

    old_power_guid, active_power_guid = set_high_performance_power_plan()
    stream_proc: Optional[subprocess.Popen] = None
    laravel_proc: Optional[subprocess.Popen] = None
    worker_in_proc: Optional[subprocess.Popen] = None
    worker_out_proc: Optional[subprocess.Popen] = None
    run_gpu_sampler: Optional[GpuEngineSampler] = None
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
        baseline = measure_idle_baseline(luid_desc_map, args.lhm_url, seconds=args.baseline_sec)

        print("=" * 76)
        print(f" [BENCHMARK F2] Mode: {args.mode.upper()} | Adapter: {adapter_name} (dml_id={dml_device_id})")
        print(f" [SCHEDULE]     Duration: {args.duration}s (warmup={args.warmup_sec}s) | Interval: {args.sample_interval}s")
        print(f" [MACHINE]      CPU: {specs.get('cpu_name', 'N/A')} | RAM: {specs.get('ram_total_gb')} GB | {specs.get('power_scheme', '')}")
        print(f" [BASELINE]     CPU={baseline['cpu_total_avg_pct']}% | CPU_TEMP={baseline['cpu_temp_avg_c']}°C ({baseline['lhm_status']}) | RAM={baseline['ram_used_avg_mb']} MB | GPU={baseline['gpu_util_avg_pct']}%")
        if baseline.get("gpu_processes"):
            top_gpu = ", ".join(f"{p['name']}[{p['pid']}]={p['avg_total_pct']}%" for p in baseline["gpu_processes"][:5])
            print(f" [BASELINE GPU] {top_gpu}")
        print(f" [OUTPUT]       CSV: {csv_path}")
        print(f" [EVENTS]       CSV: {events_csv_path}")
        print("=" * 76)

        stream_log = open(work_dir / "stream_server.log", "w", encoding="utf-8")
        laravel_log = open(work_dir / "laravel.log", "w", encoding="utf-8")
        in_log = open(work_dir / "worker_in.log", "w", encoding="utf-8")
        out_log = open(work_dir / "worker_out.log", "w", encoding="utf-8")
        log_files.extend([stream_log, laravel_log, in_log, out_log])

        stream_start_epoch = time.time()
        stream_tel_path = work_dir / "stream_telemetry.json"
        stream_proc = subprocess.Popen(
            [
                sys.executable,
                "-u",
                str(Path(__file__).resolve()),
                "--stream-wrapper",
                "--stream-port",
                str(args.stream_port),
                "--in-url",
                str(in_video),
                "--out-url",
                str(out_video),
                "--stream-telemetry-file",
                str(stream_tel_path),
            ],
            cwd=str(AI_DIR),
            stdout=stream_log,
            stderr=subprocess.STDOUT,
        )

        if not wait_for_http(f"http://127.0.0.1:{args.stream_port}/health", timeout_sec=25.0):
            print("[ERROR] stream_server không sẵn sàng trong 25s.")
            return 1

        tel_in = work_dir / "telemetry_in.json"
        tel_out = work_dir / "telemetry_out.json"
        events_jsonl_in = work_dir / "events_in.jsonl"
        events_jsonl_out = work_dir / "events_out.jsonl"

        is_stream_probe = (args.mode == "stream_probe")
        if not is_stream_probe:
            laravel_proc = subprocess.Popen(
                ["php", "artisan", "serve", "--host=127.0.0.1", f"--port={args.laravel_port}"],
                cwd=str(LARAVEL_DIR),
                stdout=laravel_log,
                stderr=subprocess.STDOUT,
            )
            if not wait_for_http(f"http://127.0.0.1:{args.laravel_port}/up", timeout_sec=25.0):
                print("[ERROR] Laravel server không sẵn sàng trong 25s.")
                return 1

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
                "--stream-telemetry-file",
                str(stream_tel_path),
            ]

            worker_in_proc = subprocess.Popen(
                [sys.executable, "-u", str(Path(__file__).resolve()), "--worker", "--camera", "CAM_IN_01", "--gate", "in", "--video-duration", str(in_dur), "--telemetry-file", str(tel_in), "--events-log-file", str(events_jsonl_in), *common_worker_args],
                cwd=str(REPO_ROOT),
                stdout=in_log,
                stderr=subprocess.STDOUT,
            )
            worker_out_proc = subprocess.Popen(
                [sys.executable, "-u", str(Path(__file__).resolve()), "--worker", "--camera", "CAM_OUT_01", "--gate", "out", "--video-duration", str(out_dur), "--telemetry-file", str(tel_out), "--events-log-file", str(events_jsonl_out), *common_worker_args],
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
        else:
            print(" [STREAM PROBE] Chạy riêng stream_server để đo tốc độ phát nguồn thực tế (không chạy ALPR/Laravel).")

        # Chờ 1s để DirectML/GPU Engine instances ổn định rồi mới mở PDH query 1s
        time.sleep(1.0)
        run_gpu_sampler = GpuEngineSampler(interval_sec=1.0)
        run_gpu_sampler.start()

        mysql_pid = find_mysql_pid()
        proc_cache: Dict[int, psutil.Process] = {}
        psutil.cpu_percent(interval=None)
        for pid in (
            stream_proc.pid,
            worker_in_proc.pid if worker_in_proc else None,
            worker_out_proc.pid if worker_out_proc else None,
            laravel_proc.pid if laravel_proc else None,
            mysql_pid,
        ):
            get_proc_tree_metrics(pid, proc_cache)

        fieldnames = [
            "timestamp_iso",
            "elapsed_sec",
            "is_warmup",
            "mode",
            "dml_adapter",
            "worker_in_alive",
            "worker_out_alive",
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
            "stream_in_fps_real",
            "stream_in_fps_cum",
            "stream_in_frame_pos",
            "stream_in_video_pos_sec",
            "stream_in_loop_real",
            "stream_in_wall_loop",
            "stream_in_drift_sec",
            "stream_in_decode_p50_ms",
            "stream_in_wait_est_p50_ms",
            "stream_out_fps_real",
            "stream_out_fps_cum",
            "stream_out_frame_pos",
            "stream_out_video_pos_sec",
            "stream_out_loop_real",
            "stream_out_wall_loop",
            "stream_out_drift_sec",
            "stream_out_decode_p50_ms",
            "stream_out_wait_est_p50_ms",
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
        pdh_ticks_total = 0
        pdh_ticks_post_warmup = 0
        post_gpu_agg: Dict[Tuple[str, str], Dict[str, Any]] = {}
        lhm_last_status = "not_queried"
        lhm_temp_sensor: Optional[str] = None
        verified_pids_snapshot: Dict[str, List[int]] = {}
        high_temp_start: Optional[float] = None
        thermal_cutoff_triggered = False
        thermal_cutoff_reason: Optional[str] = None
        thermal_cutoff_elapsed: Optional[float] = None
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

                in_alive = 1 if (worker_in_proc is not None and worker_in_proc.poll() is None) else 0
                out_alive = 1 if (worker_out_proc is not None and worker_out_proc.poll() is None) else 0

                m_stream = get_proc_tree_metrics(stream_proc.pid, proc_cache)
                m_in = get_proc_tree_metrics(worker_in_proc.pid if worker_in_proc else None, proc_cache)
                m_out = get_proc_tree_metrics(worker_out_proc.pid if worker_out_proc else None, proc_cache)
                m_lar = get_proc_tree_metrics(laravel_proc.pid if laravel_proc else None, proc_cache)
                m_sql = get_proc_tree_metrics(mysql_pid, proc_cache)

                pid_groups = {
                    "stream": m_stream["pids"],
                    "alpr_in": m_in["pids"],
                    "alpr_out": m_out["pids"],
                    "laravel": m_lar["pids"],
                    "mysql": m_sql["pids"],
                }
                if not verified_pids_snapshot and m_in["pids"] and m_out["pids"]:
                    verified_pids_snapshot = {k: list(v) for k, v in pid_groups.items()}
                pid_to_group: Dict[int, str] = {}
                for gname, pids in pid_groups.items():
                    for p in pids:
                        pid_to_group[p] = gname

                nv = query_nvidia_telemetry()
                cpu_temp_c, sensor_name, cpu_lhm_mhz, lhm_last_status = query_lhm_cpu_telemetry(args.lhm_url)
                if cpu_lhm_mhz is not None:
                    cpu_mhz = cpu_lhm_mhz
                if sensor_name:
                    lhm_temp_sensor = sensor_name

                window_ticks = run_gpu_sampler.drain_window() if run_gpu_sampler is not None else []
                n_ticks = len(window_ticks)
                pdh_ticks_total += n_ticks
                if is_warmup == 0:
                    pdh_ticks_post_warmup += n_ticks

                rtx_tot_ticks: List[float] = []
                rad_tot_ticks: List[float] = []
                rtx_grp_ticks: Dict[str, List[float]] = {k: [] for k in pid_groups}
                rad_grp_ticks: Dict[str, List[float]] = {k: [] for k in pid_groups}

                for tick in window_ticks:
                    rtx_t = 0.0
                    rad_t = 0.0
                    rtx_g = {k: 0.0 for k in pid_groups}
                    rad_g = {k: 0.0 for k in pid_groups}
                    grp_luid_tick: Dict[Tuple[str, str], Dict[str, Any]] = {}

                    for (pid, luid), info in tick.items():
                        val = float(info["total"])
                        vendor = luid_vendor_map.get(luid, "")
                        gname = pid_to_group.get(pid)
                        if vendor == "0x10DE":
                            rtx_t += val
                            if gname:
                                rtx_g[gname] += val
                        elif vendor == "0x1002":
                            rad_t += val
                            if gname:
                                rad_g[gname] += val
                        if gname and is_warmup == 0:
                            gl_rec = grp_luid_tick.get((gname, luid))
                            if gl_rec is None:
                                gl_rec = {"total": 0.0, "engines": {}}
                                grp_luid_tick[(gname, luid)] = gl_rec
                            gl_rec["total"] += val
                            for eng, ev in info["engines"].items():
                                gl_rec["engines"][eng] = gl_rec["engines"].get(eng, 0.0) + float(ev)

                    rtx_tot_ticks.append(rtx_t)
                    rad_tot_ticks.append(rad_t)
                    for k in pid_groups:
                        rtx_grp_ticks[k].append(rtx_g[k])
                        rad_grp_ticks[k].append(rad_g[k])

                    if is_warmup == 0:
                        for (gname, luid), gl_rec in grp_luid_tick.items():
                            agg = post_gpu_agg.get((gname, luid))
                            if agg is None:
                                agg = {"sum_total": 0.0, "peak_total": 0.0, "active_ticks": 0, "engines_sum": {}}
                                post_gpu_agg[(gname, luid)] = agg
                            tval = gl_rec["total"]
                            agg["sum_total"] += tval
                            if tval > agg["peak_total"]:
                                agg["peak_total"] = tval
                            agg["active_ticks"] += 1
                            for eng, ev in gl_rec["engines"].items():
                                agg["engines_sum"][eng] = agg["engines_sum"].get(eng, 0.0) + ev

                rtx_total_pct = round(statistics.mean(rtx_tot_ticks), 2) if rtx_tot_ticks else 0.0
                rad_total_pct = round(statistics.mean(rad_tot_ticks), 2) if rad_tot_ticks else 0.0
                rtx_by_group = {k: (round(statistics.mean(v), 2) if v else 0.0) for k, v in rtx_grp_ticks.items()}
                rad_by_group = {k: (round(statistics.mean(v), 2) if v else 0.0) for k, v in rad_grp_ticks.items()}

                now_epoch = time.time()
                t_in = read_json_safe(tel_in)
                t_out = read_json_safe(tel_out)
                st_all = read_json_safe(stream_tel_path)
                st_cams = st_all.get("cameras") or {}
                st_in = st_cams.get("CAM_IN_01") or {}
                st_out = st_cams.get("CAM_OUT_01") or {}
                in_fresh = bool(in_alive and t_in and (now_epoch - float(t_in.get("updated_at") or 0.0)) <= 10.0)
                out_fresh = bool(out_alive and t_out and (now_epoch - float(t_out.get("updated_at") or 0.0)) <= 10.0)

                fps_in_val = t_in.get("fps_window", 0.0) if in_fresh else 0.0
                fps_out_val = t_out.get("fps_window", 0.0) if out_fresh else 0.0
                lat_in_p50 = t_in.get("frame_lat_p50_ms") if in_fresh else ""
                lat_in_p95 = t_in.get("frame_lat_p95_ms") if in_fresh else ""
                lat_out_p50 = t_out.get("frame_lat_p50_ms") if out_fresh else ""
                lat_out_p95 = t_out.get("frame_lat_p95_ms") if out_fresh else ""

                dec_p50_vals = [
                    v for v in (
                        t_in.get("decision_lat_p50_ms") if in_fresh else None,
                        t_out.get("decision_lat_p50_ms") if out_fresh else None,
                    ) if v is not None
                ]
                dec_p95_vals = [
                    v for v in (
                        t_in.get("decision_lat_p95_ms") if in_fresh else None,
                        t_out.get("decision_lat_p95_ms") if out_fresh else None,
                    ) if v is not None
                ]

                row = {
                    "timestamp_iso": datetime.now().isoformat(timespec="seconds"),
                    "elapsed_sec": elapsed,
                    "is_warmup": is_warmup,
                    "mode": args.mode,
                    "dml_adapter": adapter_name,
                    "worker_in_alive": in_alive,
                    "worker_out_alive": out_alive,
                    "cpu_total_pct": cpu_total,
                    "cpu_freq_mhz": cpu_mhz if cpu_mhz is not None else "",
                    "cpu_temp_c": cpu_temp_c if cpu_temp_c is not None else "",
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
                    "gpu_rtx_total_pct": rtx_total_pct,
                    "gpu_rtx_alpr_in_pct": rtx_by_group["alpr_in"],
                    "gpu_rtx_alpr_out_pct": rtx_by_group["alpr_out"],
                    "gpu_radeon_total_pct": rad_total_pct,
                    "gpu_radeon_alpr_in_pct": rad_by_group["alpr_in"],
                    "gpu_radeon_alpr_out_pct": rad_by_group["alpr_out"],
                    "stream_in_fps_real": st_in.get("source_fps_real_win", ""),
                    "stream_in_fps_cum": st_in.get("source_fps_real_cum", ""),
                    "stream_in_frame_pos": st_in.get("frame_pos", ""),
                    "stream_in_video_pos_sec": st_in.get("video_pos_real_sec", ""),
                    "stream_in_loop_real": st_in.get("loop_real", ""),
                    "stream_in_wall_loop": st_in.get("wall_loop_expected", ""),
                    "stream_in_drift_sec": st_in.get("drift_sec", ""),
                    "stream_in_decode_p50_ms": st_in.get("decode_p50_ms", ""),
                    "stream_in_wait_est_p50_ms": st_in.get("wait_est_p50_ms", ""),
                    "stream_out_fps_real": st_out.get("source_fps_real_win", ""),
                    "stream_out_fps_cum": st_out.get("source_fps_real_cum", ""),
                    "stream_out_frame_pos": st_out.get("frame_pos", ""),
                    "stream_out_video_pos_sec": st_out.get("video_pos_real_sec", ""),
                    "stream_out_loop_real": st_out.get("loop_real", ""),
                    "stream_out_wall_loop": st_out.get("wall_loop_expected", ""),
                    "stream_out_drift_sec": st_out.get("drift_sec", ""),
                    "stream_out_decode_p50_ms": st_out.get("decode_p50_ms", ""),
                    "stream_out_wait_est_p50_ms": st_out.get("wait_est_p50_ms", ""),
                    "fps_in": fps_in_val,
                    "fps_out": fps_out_val,
                    "frame_lat_in_p50_ms": lat_in_p50 if lat_in_p50 is not None else "",
                    "frame_lat_in_p95_ms": lat_in_p95 if lat_in_p95 is not None else "",
                    "frame_lat_out_p50_ms": lat_out_p50 if lat_out_p50 is not None else "",
                    "frame_lat_out_p95_ms": lat_out_p95 if lat_out_p95 is not None else "",
                    "decision_lat_p50_ms": round(max(dec_p50_vals), 2) if dec_p50_vals else "",
                    "decision_lat_p95_ms": round(max(dec_p95_vals), 2) if dec_p95_vals else "",
                    "events_in_total": t_in.get("events_total", 0),
                    "events_out_total": t_out.get("events_total", 0),
                }
                writer.writerow(row)
                f.flush()
                samples.append(row)

                if args.max_cpu_temp > 0 and cpu_temp_c is not None:
                    if cpu_temp_c >= args.max_cpu_temp:
                        if high_temp_start is None:
                            high_temp_start = time.monotonic()
                        streak_s = time.monotonic() - high_temp_start
                        if streak_s > args.max_cpu_temp_sec:
                            thermal_cutoff_triggered = True
                            thermal_cutoff_elapsed = elapsed
                            thermal_cutoff_reason = (
                                f"cpu_temp_c >= {args.max_cpu_temp}C continuously for {round(streak_s, 1)}s "
                                f"(limit={args.max_cpu_temp_sec}s, last={cpu_temp_c}C)"
                            )
                            print(f"\n[THERMAL CUTOFF] {thermal_cutoff_reason} -> Dừng an toàn tại elapsed={elapsed}s!", flush=True)
                            break
                    else:
                        high_temp_start = None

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
            ev_fields = ["run_id", "camera", "timestamp_iso", "video_loop", "video_pos_sec", "frame_pos", "wall_loop", "wall_pos_sec", "plate", "track_id", "http_status"]
            ev_writer = csv.DictWriter(ef, fieldnames=ev_fields)
            ev_writer.writeheader()
            for er in event_rows:
                ev_writer.writerow(er)

        post_samples = [s for s in samples if s["is_warmup"] == 0] or samples
        final_in = read_json_safe(tel_in)
        final_out = read_json_safe(tel_out)
        final_stream = read_json_safe(stream_tel_path)
        final_st_cams = final_stream.get("cameras") or {}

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

        gpu_engine_by_group_luid: List[Dict[str, Any]] = []
        n_post_ticks = max(1, pdh_ticks_post_warmup)
        for (gname, luid), agg in sorted(post_gpu_agg.items()):
            gpu_engine_by_group_luid.append({
                "group": gname,
                "luid": luid,
                "adapter": luid_desc_map.get(luid, "unknown"),
                "avg_total_pct": round(agg["sum_total"] / n_post_ticks, 2),
                "peak_total_pct": round(agg["peak_total"], 2),
                "active_ticks": agg["active_ticks"],
                "total_post_warmup_ticks": pdh_ticks_post_warmup,
                "engines_avg_pct": {k: round(v / n_post_ticks, 2) for k, v in sorted(agg["engines_sum"].items())},
            })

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
            "lhm_url": args.lhm_url,
            "lhm_status": lhm_last_status,
            "cpu_temp_sensor": lhm_temp_sensor,
            "thermal_cutoff_triggered": thermal_cutoff_triggered,
            "thermal_cutoff_reason": thermal_cutoff_reason,
            "thermal_cutoff_elapsed_sec": thermal_cutoff_elapsed,
            "machine_specs": specs,
            "baseline": baseline,
            "worker_health": {
                "in_exit_code": worker_in_proc.poll() if worker_in_proc is not None else None,
                "out_exit_code": worker_out_proc.poll() if worker_out_proc is not None else None,
                "in_alive_post_warmup_samples": sum(int(s["worker_in_alive"]) for s in post_samples),
                "out_alive_post_warmup_samples": sum(int(s["worker_out_alive"]) for s in post_samples),
                "post_warmup_samples_total": len(post_samples),
            },
            "stream_playback_summary": {
                "CAM_IN_01": final_st_cams.get("CAM_IN_01", {}),
                "CAM_OUT_01": final_st_cams.get("CAM_OUT_01", {}),
            },
            "gpu_engine_verification": {
                "sample_interval_sec": 1.0,
                "pdh_ticks_total": pdh_ticks_total,
                "pdh_ticks_post_warmup": pdh_ticks_post_warmup,
                "verified_pids": verified_pids_snapshot,
                "dxgi_luid_map": dxgi_luid_info,
                "by_group_luid": gpu_engine_by_group_luid,
            },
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
                "fps_in_nonzero_samples": len(fps_in_vals),
                "fps_in_p5": percentile(fps_in_vals, 5),
                "fps_in_p50": percentile(fps_in_vals, 50),
                "fps_in_p95": percentile(fps_in_vals, 95),
                "fps_out_nonzero_samples": len(fps_out_vals),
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
        print("Worker Health:", summary["worker_health"])
        print("API Status Counts:", summary["api_status_counts"])
        return 0
    finally:
        if run_gpu_sampler is not None:
            run_gpu_sampler.stop()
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
        logs_out = out_dir / f"logs_{run_id}"
        try:
            logs_out.mkdir(parents=True, exist_ok=True)
            for lname in ("worker_in.log", "worker_out.log", "stream_server.log", "laravel.log"):
                src = work_dir / lname
                if src.is_file():
                    shutil.copy2(src, logs_out / lname)
        except Exception:
            pass
        shutil.rmtree(work_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Edge Load Benchmark F2 (GPU / iGPU / CPU)")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--stream-wrapper", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--mode", default="gpu", choices=["gpu", "igpu", "cpu", "stream_probe"])
    parser.add_argument("--duration", type=int, default=1800)
    parser.add_argument("--warmup-sec", type=float, default=60.0)
    parser.add_argument("--baseline-sec", type=float, default=10.0)
    parser.add_argument("--sample-interval", type=float, default=5.0)
    parser.add_argument("--alpr-interval", type=float, default=0.10)
    parser.add_argument("--stream-port", type=int, default=8554)
    parser.add_argument("--laravel-port", type=int, default=8000)
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "runs" / "benchmark_edge_load_f2"))
    parser.add_argument("--lhm-url", default="http://127.0.0.1:8085/data.json")
    parser.add_argument("--max-cpu-temp", type=float, default=0.0, help="Ngưỡng nhiệt CPU (°C) để tự dừng an toàn (0 = tắt)")
    parser.add_argument("--max-cpu-temp-sec", type=float, default=120.0, help="Thời gian liên tục vượt --max-cpu-temp (giây) trước khi tự dừng")
    parser.add_argument("--in-video", default=str(REPO_ROOT / "docs" / "demo_videos" / "CAM_IN_01_Spaced30s.mp4"))
    parser.add_argument("--out-video", default=str(REPO_ROOT / "docs" / "demo_videos" / "CAM_OUT_01_Spaced30s.mp4"))

    # Worker / Stream-wrapper args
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
    parser.add_argument("--stream-telemetry-file", default="")
    parser.add_argument("--in-url", default="")
    parser.add_argument("--out-url", default="")

    args = parser.parse_args()
    if args.stream_wrapper:
        run_stream_wrapper(args)
        return 0
    if args.worker:
        run_worker(args)
        return 0
    return run_benchmark(args)


if __name__ == "__main__":
    sys.exit(main())
