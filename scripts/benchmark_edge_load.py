#!/usr/bin/env python3
"""
Edge Load Benchmark Runner (30-min GPU/DirectML vs CPU-only)
============================================================
Chạy song song:
  - ai_service/stream_server.py (loop video CAM_IN_01 & CAM_OUT_01)
  - 2 luồng ALPR worker (CAM_IN_01 & CAM_OUT_01)
  - Laravel backend (php artisan serve) kết nối MySQL hiện tại

Ghi CSV mỗi 5 giây và xuất tóm tắt JSON (không sửa code nghiệp vụ).
"""

import argparse
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional
import cv2
import numpy as np
import psutil
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
AI_DIR = REPO_ROOT / "ai_service"
LARAVEL_DIR = REPO_ROOT / "kiosk_rental"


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


def run_worker(args: argparse.Namespace) -> None:
    """Chế độ worker: chạy AlprPipeline cho 1 làn, đo FPS & độ trễ p50/p95."""
    if str(AI_DIR) not in sys.path:
        sys.path.insert(0, str(AI_DIR))

    from alpr_pipeline import AlprPipeline  # noqa: E402

    telemetry_path = Path(args.telemetry_file)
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

    det_provider = getattr(pipeline.detector, "execution_provider", "unknown")
    ocr_provider = getattr(pipeline.ocr_engine, "active_provider", "unknown")

    def write_telemetry(
        ready: bool,
        win_start: float,
        win_frames: int,
        win_frame_lats: List[float],
        win_dec_lats: List[float],
        all_frame_lats: List[float],
        all_dec_lats: List[float],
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
            "detector_provider": det_provider,
            "ocr_provider": ocr_provider,
            "fps_window": round(win_frames / dt, 2),
            "frame_lat_p50_ms": percentile(win_frame_lats, 50),
            "frame_lat_p95_ms": percentile(win_frame_lats, 95),
            "decision_lat_p50_ms": percentile(win_dec_lats, 50),
            "decision_lat_p95_ms": percentile(win_dec_lats, 95),
            "cum_frame_lat_p50_ms": percentile(all_frame_lats, 50),
            "cum_frame_lat_p95_ms": percentile(all_frame_lats, 95),
            "cum_decision_lat_p50_ms": percentile(all_dec_lats, 50),
            "cum_decision_lat_p95_ms": percentile(all_dec_lats, 95),
            "events_total": events_total,
            "updated_at": time.time(),
        }
        tmp = telemetry_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        os.replace(tmp, telemetry_path)

    win_start = time.monotonic()
    win_frames = 0
    win_frame_lats: List[float] = []
    win_dec_lats: List[float] = []
    all_frame_lats: List[float] = []
    all_dec_lats: List[float] = []
    events_total = 0
    last_flush = time.monotonic()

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
                        t_proc0 = time.perf_counter()
                        evs = pipeline.process_frame(frame)
                        lat_ms = (time.perf_counter() - t_proc0) * 1000.0
                        win_frames += 1
                        win_frame_lats.append(lat_ms)
                        all_frame_lats.append(lat_ms)
                        if evs:
                            events_total += len(evs)
                            win_dec_lats.append(lat_ms)
                            all_dec_lats.append(lat_ms)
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
                    all_frame_lats,
                    all_dec_lats,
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
            all_frame_lats,
            all_dec_lats,
            events_total,
        )


def collect_machine_specs() -> Dict[str, Any]:
    """Thu thập thông số phần cứng & nguồn điện hiện tại."""
    import onnxruntime as ort

    specs: Dict[str, Any] = {
        "os": f"{os.name} ({sys.platform})",
        "python": sys.version.split()[0],
        "ort_available_providers": ort.get_available_providers(),
        "cpu_logical_cores": psutil.cpu_count(logical=True),
        "cpu_physical_cores": psutil.cpu_count(logical=False),
        "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
    }

    if sys.platform == "win32":
        ps_cmd = (
            "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,NumberOfLogicalProcessors; "
            "$gpus = @(Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM); "
            "$bat = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1 BatteryStatus,EstimatedChargeRemaining; "
            "$pwr = (powercfg /getactivescheme) -join ' '; "
            "@{cpu=$cpu; gpus=$gpus; battery=$bat; power_scheme=$pwr} | ConvertTo-Json -Depth 4 -Compress"
        )
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                text=True,
                timeout=10,
            ).strip()
            if out:
                win_info = json.loads(out)
                specs["cpu_name"] = (win_info.get("cpu") or {}).get("Name", "").strip()
                specs["gpus"] = win_info.get("gpus") or []
                bat = win_info.get("battery") or {}
                if bat:
                    # BatteryStatus == 2 means AC connected
                    specs["power_source"] = "AC (Plugged In)" if bat.get("BatteryStatus") == 2 else f"Battery ({bat.get('EstimatedChargeRemaining')}%)"
                else:
                    specs["power_source"] = "AC / Desktop"
                specs["power_scheme"] = (win_info.get("power_scheme") or "").strip()
        except Exception as exc:
            specs["win_spec_error"] = str(exc)

    return specs


def query_nvidia_gpu() -> Dict[str, Optional[float]]:
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=2.0,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            first_line = out.splitlines()[0]
            parts = [p.strip() for p in first_line.split(",")]
            if len(parts) >= 3:
                return {
                    "gpu_util_pct": float(parts[0]),
                    "gpu_mem_used_mb": float(parts[1]),
                    "gpu_mem_total_mb": float(parts[2]),
                }
    except Exception:
        pass
    return {"gpu_util_pct": None, "gpu_mem_used_mb": None, "gpu_mem_total_mb": None}


def get_proc_tree_metrics(root_pid: Optional[int], cache: Dict[int, psutil.Process]) -> Dict[str, float]:
    if not root_pid:
        return {"cpu_pct": 0.0, "ram_mb": 0.0}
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
        for pr in procs:
            try:
                if pr.pid not in cache:
                    pr.cpu_percent(interval=None)
                    cache[pr.pid] = pr
                cpu_sum += cache[pr.pid].cpu_percent(interval=None)
                rss_bytes += cache[pr.pid].memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return {"cpu_pct": round(cpu_sum, 2), "ram_mb": round(rss_bytes / (1024 ** 2), 2)}
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return {"cpu_pct": 0.0, "ram_mb": 0.0}


def find_mysql_pid() -> Optional[int]:
    for p in psutil.process_iter(["pid", "name"]):
        try:
            name = (p.info.get("name") or "").lower()
            if name in ("mysqld.exe", "mysqld"):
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

    run_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = f"{args.mode}_{run_stamp}"
    csv_path = out_dir / f"benchmark_{run_id}.csv"
    summary_path = out_dir / f"benchmark_{run_id}.summary.json"
    work_dir = out_dir / f"_work_{run_id}"
    snapshots_dir = work_dir / "snapshots"
    work_dir.mkdir(parents=True, exist_ok=True)
    snapshots_dir.mkdir(parents=True, exist_ok=True)

    in_video = Path(args.in_video)
    out_video = Path(args.out_video)
    if not in_video.is_file() or not out_video.is_file():
        print(f"[ERROR] Không tìm thấy video test: {in_video} hoặc {out_video}")
        return 1

    specs = collect_machine_specs()
    print("=" * 72)
    print(f" [BENCHMARK] Bắt đầu chế độ: {args.mode.upper()} | Thời lượng: {args.duration}s | Chu kỳ: {args.sample_interval}s")
    print(f" [MACHINE]   CPU: {specs.get('cpu_name', 'N/A')} ({specs.get('cpu_physical_cores')}C/{specs.get('cpu_logical_cores')}T)")
    print(f" [MACHINE]   RAM: {specs.get('ram_total_gb')} GB | Nguồn: {specs.get('power_source', 'N/A')} | {specs.get('power_scheme', '')}")
    print(f" [MACHINE]   ORT Providers: {specs.get('ort_available_providers')}")
    print(f" [OUTPUT]    CSV: {csv_path}")
    print("=" * 72)

    stream_proc: Optional[subprocess.Popen] = None
    laravel_proc: Optional[subprocess.Popen] = None
    worker_in_proc: Optional[subprocess.Popen] = None
    worker_out_proc: Optional[subprocess.Popen] = None

    log_files = []
    try:
        stream_log = open(work_dir / "stream_server.log", "w", encoding="utf-8")
        laravel_log = open(work_dir / "laravel.log", "w", encoding="utf-8")
        in_log = open(work_dir / "worker_in.log", "w", encoding="utf-8")
        out_log = open(work_dir / "worker_out.log", "w", encoding="utf-8")
        log_files.extend([stream_log, laravel_log, in_log, out_log])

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

        worker_in_proc = subprocess.Popen(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker",
                "--camera",
                "CAM_IN_01",
                "--gate",
                "in",
                "--device",
                args.mode,
                "--stream-port",
                str(args.stream_port),
                "--laravel-port",
                str(args.laravel_port),
                "--alpr-interval",
                str(args.alpr_interval),
                "--snapshots-dir",
                str(snapshots_dir),
                "--telemetry-file",
                str(tel_in),
            ],
            cwd=str(REPO_ROOT),
            stdout=in_log,
            stderr=subprocess.STDOUT,
        )

        worker_out_proc = subprocess.Popen(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker",
                "--camera",
                "CAM_OUT_01",
                "--gate",
                "out",
                "--device",
                args.mode,
                "--stream-port",
                str(args.stream_port),
                "--laravel-port",
                str(args.laravel_port),
                "--alpr-interval",
                str(args.alpr_interval),
                "--snapshots-dir",
                str(snapshots_dir),
                "--telemetry-file",
                str(tel_out),
            ],
            cwd=str(REPO_ROOT),
            stdout=out_log,
            stderr=subprocess.STDOUT,
        )

        # Chờ cả 2 worker khởi tạo model ONNX xong
        ready_deadline = time.monotonic() + 60.0
        while time.monotonic() < ready_deadline:
            d_in = read_json_safe(tel_in)
            d_out = read_json_safe(tel_out)
            if d_in.get("ready") and d_out.get("ready"):
                break
            time.sleep(0.5)

        d_in = read_json_safe(tel_in)
        d_out = read_json_safe(tel_out)
        if not (d_in.get("ready") and d_out.get("ready")):
            print("[ERROR] ALPR worker không khởi tạo xong trong 60s.")
            return 1

        print(f" [PROVIDERS] IN: det={d_in.get('detector_provider')} ocr={d_in.get('ocr_provider')} | OUT: det={d_out.get('detector_provider')} ocr={d_out.get('ocr_provider')}")

        mysql_pid = find_mysql_pid()
        proc_cache: Dict[int, psutil.Process] = {}
        psutil.cpu_percent(interval=None)
        for pid in (stream_proc.pid, worker_in_proc.pid, worker_out_proc.pid, laravel_proc.pid, mysql_pid):
            get_proc_tree_metrics(pid, proc_cache)

        fieldnames = [
            "timestamp_iso",
            "elapsed_sec",
            "mode",
            "cpu_total_pct",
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
                vm = psutil.virtual_memory()
                cpu_total = round(psutil.cpu_percent(interval=None), 2)
                m_stream = get_proc_tree_metrics(stream_proc.pid, proc_cache)
                m_in = get_proc_tree_metrics(worker_in_proc.pid, proc_cache)
                m_out = get_proc_tree_metrics(worker_out_proc.pid, proc_cache)
                m_lar = get_proc_tree_metrics(laravel_proc.pid, proc_cache)
                m_sql = get_proc_tree_metrics(mysql_pid, proc_cache)
                gpu = query_nvidia_gpu()

                t_in = read_json_safe(tel_in)
                t_out = read_json_safe(tel_out)

                dec_p50_vals = [v for v in (t_in.get("decision_lat_p50_ms"), t_out.get("decision_lat_p50_ms")) if v is not None]
                dec_p95_vals = [v for v in (t_in.get("decision_lat_p95_ms"), t_out.get("decision_lat_p95_ms")) if v is not None]

                row = {
                    "timestamp_iso": datetime.now().isoformat(timespec="seconds"),
                    "elapsed_sec": elapsed,
                    "mode": args.mode,
                    "cpu_total_pct": cpu_total,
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
                    "gpu_util_pct": gpu["gpu_util_pct"] if gpu["gpu_util_pct"] is not None else "",
                    "gpu_mem_used_mb": gpu["gpu_mem_used_mb"] if gpu["gpu_mem_used_mb"] is not None else "",
                    "gpu_mem_total_mb": gpu["gpu_mem_total_mb"] if gpu["gpu_mem_total_mb"] is not None else "",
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

        final_in = read_json_safe(tel_in)
        final_out = read_json_safe(tel_out)

        cpu_vals = [float(s["cpu_total_pct"]) for s in samples]
        ram_vals = [float(s["ram_used_mb"]) for s in samples]
        gpu_vals = [float(s["gpu_util_pct"]) for s in samples if s["gpu_util_pct"] != ""]
        fps_in_vals = [float(s["fps_in"]) for s in samples if float(s["fps_in"]) > 0]
        fps_out_vals = [float(s["fps_out"]) for s in samples if float(s["fps_out"]) > 0]

        dec_p95_candidates = [v for v in (final_in.get("cum_decision_lat_p95_ms"), final_out.get("cum_decision_lat_p95_ms")) if v is not None]
        dec_p50_candidates = [v for v in (final_in.get("cum_decision_lat_p50_ms"), final_out.get("cum_decision_lat_p50_ms")) if v is not None]

        summary = {
            "run_id": run_id,
            "mode": args.mode,
            "duration_sec": args.duration,
            "sample_count": len(samples),
            "csv_path": str(csv_path),
            "machine_specs": specs,
            "providers": {
                "cam_in": {"detector": final_in.get("detector_provider"), "ocr": final_in.get("ocr_provider")},
                "cam_out": {"detector": final_out.get("detector_provider"), "ocr": final_out.get("ocr_provider")},
            },
            "metrics": {
                "cpu_total_avg_pct": round(statistics.mean(cpu_vals), 2) if cpu_vals else None,
                "cpu_total_peak_pct": round(max(cpu_vals), 2) if cpu_vals else None,
                "ram_used_peak_mb": round(max(ram_vals), 2) if ram_vals else None,
                "gpu_util_avg_pct": round(statistics.mean(gpu_vals), 2) if gpu_vals else None,
                "gpu_util_peak_pct": round(max(gpu_vals), 2) if gpu_vals else None,
                "fps_in_min": round(min(fps_in_vals), 2) if fps_in_vals else None,
                "fps_in_avg": round(statistics.mean(fps_in_vals), 2) if fps_in_vals else None,
                "fps_out_min": round(min(fps_out_vals), 2) if fps_out_vals else None,
                "fps_out_avg": round(statistics.mean(fps_out_vals), 2) if fps_out_vals else None,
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
        print("\n=== TÓM TẮT BENCHMARK ===")
        print(json.dumps(summary["metrics"], indent=2, ensure_ascii=False))
        return 0
    finally:
        kill_process_tree(worker_in_proc)
        kill_process_tree(worker_out_proc)
        kill_process_tree(stream_proc)
        kill_process_tree(laravel_proc)
        for lf in log_files:
            try:
                lf.close()
            except Exception:
                pass
        shutil.rmtree(work_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Edge Load Benchmark (Stream + 2 ALPR + Laravel/MySQL)")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--mode", default="auto", choices=["auto", "cpu"], help="auto (GPU/DirectML) hoặc cpu")
    parser.add_argument("--duration", type=int, default=1800, help="Thời lượng chạy (giây, mặc định 1800 = 30 phút)")
    parser.add_argument("--sample-interval", type=float, default=5.0, help="Chu kỳ ghi CSV (giây, mặc định 5s)")
    parser.add_argument("--alpr-interval", type=float, default=0.10, help="Chu kỳ đọc frame ALPR (giây)")
    parser.add_argument("--stream-port", type=int, default=8554)
    parser.add_argument("--laravel-port", type=int, default=8000)
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "runs" / "benchmark_edge_load"))
    parser.add_argument("--in-video", default=str(REPO_ROOT / "docs" / "demo_videos" / "CAM_IN_01_Highlight_283s.mp4"))
    parser.add_argument("--out-video", default=str(REPO_ROOT / "docs" / "demo_videos" / "CAM_OUT_01_Highlight_146s.mp4"))

    # Worker-only args
    parser.add_argument("--camera", default="CAM_IN_01")
    parser.add_argument("--gate", default="in")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--snapshots-dir", default="")
    parser.add_argument("--telemetry-file", default="")

    args = parser.parse_args()
    if args.worker:
        run_worker(args)
        return 0
    return run_benchmark(args)


if __name__ == "__main__":
    sys.exit(main())
