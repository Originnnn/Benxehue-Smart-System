#!/usr/bin/env python3
"""Health check vận hành 24/7 cho Kiosk Rental System (P6-0.6 / FR-P6-06).

Kiểm tra (chỉ đọc, không sửa gì):
  1. queue          — jobs pending + failed_jobs trong DB Laravel (qua scripts/ops_queue_probe.php).
  2. alpr_dead_letters — tổng dead-letter trong ai_service/data/offline_queue/*.db.
  3. alpr_offline_queue — tổng event ALPR đang chờ đồng bộ (offline_camera_events).
  4. gate_offline_whitelist — snapshot whitelist RFID (scripts/gate_offline_cache.db):
       rỗng -> WARN (offline fail-closed, cần đồng bộ trước go-live);
       có dòng stale > --whitelist-max-age-hours -> FAIL.
  5. gate_offline_unsynced — buffered_events synced=0 (chờ đồng bộ).
  6. snapshot_age   — tuổi ảnh mới nhất trong kiosk_rental/public/snapshots.
  7. log_size       — kích thước log runtime (kiosk_rental/storage/logs + logs/services).
  8. disk_free      — dung lượng trống ổ chứa repo.

Exit: 0 nếu không có FAIL (và không có WARN khi --strict); 1 nếu có FAIL (hoặc WARN với --strict).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SNAPSHOT_DIR = "kiosk_rental/public/snapshots"
DEFAULT_OFFLINE_DB = "scripts/gate_offline_cache.db"
DEFAULT_QUEUE_DIR = "ai_service/data/offline_queue"
DEFAULT_LOG_DIRS = ("kiosk_rental/storage/logs", "logs/services")
DEFAULT_QUEUE_PROBE = "scripts/ops_queue_probe.php"
SNAPSHOT_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
STATUS_ORDER = {"OK": 0, "WARN": 1, "FAIL": 2}


def _force_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_ts(raw: Any) -> datetime | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _check(cid: str, status: str, detail: str, **metrics: Any) -> dict[str, Any]:
    return {"id": cid, "status": status, "detail": detail, "metrics": metrics}


def _mb(num_bytes: float) -> float:
    return round(num_bytes / (1024.0 * 1024.0), 2)


def _connect_ro(db_path: Path) -> sqlite3.Connection:
    return sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)


# ---------------------------------------------------------------------------
# 1. Laravel queue
# ---------------------------------------------------------------------------

def check_queue(root: Path, probe_path: Path, max_jobs: int, max_failed: int) -> dict[str, Any]:
    if not probe_path.is_file():
        return _check("queue", "FAIL", f"Không tìm thấy queue probe: {probe_path}")
    try:
        proc = subprocess.run(
            ["php", str(probe_path)],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except FileNotFoundError:
        return _check("queue", "FAIL", "Không chạy được php (không có trong PATH)")
    except subprocess.TimeoutExpired:
        return _check("queue", "FAIL", "queue probe quá 60s")
    except OSError as exc:
        return _check("queue", "FAIL", f"Lỗi chạy queue probe: {type(exc).__name__}: {exc}")

    lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
    payload: dict[str, Any] | None = None
    if lines:
        try:
            parsed = json.loads(lines[-1])
            if isinstance(parsed, dict):
                payload = parsed
        except ValueError:
            payload = None

    if proc.returncode != 0 or payload is None or "error" in payload or "jobs" not in payload:
        err = (proc.stderr or "").strip().splitlines()
        err_text = err[-1] if err else (lines[-1] if lines else "")
        if payload and payload.get("error"):
            err_text = str(payload["error"])
        return _check("queue", "FAIL", f"queue probe lỗi (exit={proc.returncode}): {err_text[:300]}")

    jobs = int(payload.get("jobs") or 0)
    reserved = int(payload.get("jobs_reserved") or 0)
    failed = int(payload.get("failed_jobs") or 0)
    connection = payload.get("queue_connection") or "?"
    oldest = payload.get("jobs_oldest_created_at")
    oldest_age_h = None
    try:
        if oldest is not None:
            oldest_age_h = round((_utcnow().timestamp() - float(oldest)) / 3600.0, 2)
    except (TypeError, ValueError):
        oldest_age_h = None

    metrics = {
        "jobs": jobs,
        "jobs_reserved": reserved,
        "failed_jobs": failed,
        "queue_connection": connection,
        "oldest_job_age_hours": oldest_age_h,
    }
    detail = f"jobs={jobs} (reserved={reserved}), failed_jobs={failed}, connection={connection}"
    if oldest_age_h is not None:
        detail += f", job cũ nhất={oldest_age_h}h"
    if failed > max_failed or jobs > max_jobs:
        return _check("queue", "FAIL", detail, **metrics)
    if jobs > 0 or failed > 0:
        return _check("queue", "WARN", detail, **metrics)
    return _check("queue", "OK", detail, **metrics)


# ---------------------------------------------------------------------------
# 2-3. ALPR offline queue DBs
# ---------------------------------------------------------------------------

def scan_alpr_offline(queue_dir: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "dir": str(queue_dir),
        "dir_exists": queue_dir.is_dir(),
        "dbs": 0,
        "pending": 0,
        "dead_letters": 0,
        "errors": [],
    }
    if not queue_dir.is_dir():
        return result
    for db_path in sorted(queue_dir.glob("*.db")):
        if not db_path.is_file():
            continue
        result["dbs"] += 1
        try:
            conn = _connect_ro(db_path)
            try:
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if "offline_camera_events" in tables:
                    result["pending"] += int(conn.execute("SELECT COUNT(*) FROM offline_camera_events").fetchone()[0])
                if "offline_camera_events_dead_letter" in tables:
                    result["dead_letters"] += int(
                        conn.execute("SELECT COUNT(*) FROM offline_camera_events_dead_letter").fetchone()[0]
                    )
            finally:
                conn.close()
        except sqlite3.Error as exc:
            result["errors"].append(f"{db_path.name}: {exc}")
    return result


def check_alpr_offline(queue_dir: Path, max_pending: int) -> tuple[dict[str, Any], dict[str, Any]]:
    scan = scan_alpr_offline(queue_dir)
    if scan["errors"]:
        detail = "Không đọc được DB offline: " + "; ".join(scan["errors"])[:300]
        dead = _check("alpr_dead_letters", "FAIL", detail)
        pending = _check("alpr_offline_queue", "FAIL", detail)
        return dead, pending
    if not scan["dir_exists"]:
        dead = _check("alpr_dead_letters", "WARN", f"Không có thư mục {queue_dir} (chưa có offline queue)")
        pending = _check("alpr_offline_queue", "WARN", f"Không có thư mục {queue_dir} (chưa có offline queue)")
        return dead, pending

    dead_count = scan["dead_letters"]
    dead_detail = f"dead_letters={dead_count} trên {scan['dbs']} DB offline"
    dead_status = "FAIL" if dead_count > 0 else "OK"
    dead = _check(
        "alpr_dead_letters",
        dead_status,
        dead_detail + (" — cần chạy scripts/review_alpr_dead_letters.py" if dead_count > 0 else ""),
        dead_letters=dead_count,
        dbs=scan["dbs"],
    )

    pending_count = scan["pending"]
    pending_detail = f"pending={pending_count} trên {scan['dbs']} DB offline"
    if pending_count > max_pending:
        pending_status = "FAIL"
    elif pending_count > 0:
        pending_status = "WARN"
    else:
        pending_status = "OK"
    pending = _check("alpr_offline_queue", pending_status, pending_detail, pending=pending_count, dbs=scan["dbs"])
    return dead, pending


# ---------------------------------------------------------------------------
# 4-5. Gate offline cache
# ---------------------------------------------------------------------------

def check_gate_cache(db_path: Path, max_age_hours: float, max_unsynced: int) -> tuple[dict[str, Any], dict[str, Any]]:
    if not db_path.is_file():
        detail = f"Không có {db_path} — offline mode fail-closed"
        return (
            _check("gate_offline_whitelist", "WARN", detail),
            _check("gate_offline_unsynced", "WARN", detail),
        )
    try:
        conn = _connect_ro(db_path)
        try:
            integrity = str(conn.execute("PRAGMA integrity_check").fetchone()[0])
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            whitelist_total = fresh = stale = 0
            latest: datetime | None = None
            if "cached_whitelist" in tables:
                whitelist_total = int(conn.execute("SELECT COUNT(*) FROM cached_whitelist").fetchone()[0])
                for (synced,) in conn.execute("SELECT last_synced_at FROM cached_whitelist"):
                    parsed = _parse_ts(synced)
                    if parsed is None or (_utcnow() - parsed) > timedelta(hours=max_age_hours):
                        stale += 1
                    else:
                        fresh += 1
                    if parsed is not None and (latest is None or parsed > latest):
                        latest = parsed
            unsynced = 0
            if "buffered_events" in tables:
                row = conn.execute("SELECT COUNT(*) FROM buffered_events WHERE COALESCE(synced, 0) = 0").fetchone()
                unsynced = int(row[0])
        finally:
            conn.close()
    except sqlite3.Error as exc:
        detail = f"Không đọc được {db_path.name}: {exc}"
        return (
            _check("gate_offline_whitelist", "FAIL", detail),
            _check("gate_offline_unsynced", "FAIL", detail),
        )

    latest_age_h = None
    if latest is not None:
        latest_age_h = round((_utcnow() - latest).total_seconds() / 3600.0, 2)

    if integrity != "ok":
        wl = _check("gate_offline_whitelist", "FAIL", f"integrity_check='{integrity}'", whitelist_total=whitelist_total)
    elif whitelist_total == 0:
        wl = _check(
            "gate_offline_whitelist",
            "WARN",
            "whitelist=0 dòng — offline mode fail-closed; cần đồng bộ whitelist trước go-live",
            whitelist_total=0,
        )
    elif stale > 0:
        wl = _check(
            "gate_offline_whitelist",
            "FAIL",
            f"whitelist={whitelist_total} (stale={stale} > {max_age_hours:g}h, fresh={fresh}) — chạy cleanup + đồng bộ lại",
            whitelist_total=whitelist_total,
            whitelist_stale=stale,
            whitelist_fresh=fresh,
            latest_sync_age_hours=latest_age_h,
        )
    else:
        wl = _check(
            "gate_offline_whitelist",
            "OK",
            f"whitelist={whitelist_total} (fresh={fresh}), đồng bộ gần nhất {latest_age_h}h trước",
            whitelist_total=whitelist_total,
            whitelist_stale=0,
            whitelist_fresh=fresh,
            latest_sync_age_hours=latest_age_h,
        )

    if unsynced > max_unsynced:
        status = "FAIL"
    elif unsynced > 0:
        status = "WARN"
    else:
        status = "OK"
    uns = _check(
        "gate_offline_unsynced",
        status,
        f"buffered_events chờ đồng bộ={unsynced}",
        buffered_unsynced=unsynced,
    )
    return wl, uns


# ---------------------------------------------------------------------------
# 6. Snapshot age
# ---------------------------------------------------------------------------

def check_snapshots(snapshot_dir: Path, max_age_hours: float) -> dict[str, Any]:
    if not snapshot_dir.is_dir():
        return _check("snapshot_age", "FAIL", f"Không có thư mục snapshot: {snapshot_dir}")
    count = 0
    total_bytes = 0
    newest_mtime: float | None = None
    for path in snapshot_dir.rglob("*"):
        try:
            if not path.is_file() or path.suffix.lower() not in SNAPSHOT_SUFFIXES:
                continue
            stat = path.stat()
        except OSError:
            continue
        count += 1
        total_bytes += stat.st_size
        if newest_mtime is None or stat.st_mtime > newest_mtime:
            newest_mtime = stat.st_mtime
    if count == 0 or newest_mtime is None:
        return _check("snapshot_age", "FAIL", f"Không có ảnh snapshot nào trong {snapshot_dir}")
    age_h = round((_utcnow().timestamp() - newest_mtime) / 3600.0, 2)
    detail = f"ảnh mới nhất {age_h}h trước (ngưỡng {max_age_hours:g}h), {count} ảnh, {_mb(total_bytes)} MB"
    status = "FAIL" if age_h > max_age_hours else "OK"
    return _check("snapshot_age", status, detail, newest_age_hours=age_h, count=count, total_mb=_mb(total_bytes))


# ---------------------------------------------------------------------------
# 7. Log size
# ---------------------------------------------------------------------------

def check_log_size(root: Path, log_dirs: list[str], max_file_mb: float, max_total_mb: float,
                   warn_file_mb: float) -> dict[str, Any]:
    files: list[tuple[float, Path]] = []
    missing: list[str] = []
    for raw in log_dirs:
        d = Path(raw)
        if not d.is_absolute():
            d = root / d
        if not d.is_dir():
            missing.append(str(raw))
            continue
        for path in d.rglob("*"):
            try:
                if path.is_file():
                    files.append((path.stat().st_size, path))
            except OSError:
                continue
    total = sum(size for size, _ in files)
    largest = max(files, key=lambda x: x[0]) if files else None
    top = sorted(files, key=lambda x: x[0], reverse=True)[:3]
    total_mb_raw = total / (1024.0 * 1024.0)
    largest_mb_raw = (largest[0] / (1024.0 * 1024.0)) if largest is not None else 0.0
    detail = f"tổng {_mb(total)} MB / {len(files)} file"
    if largest is not None:
        detail += f"; lớn nhất {largest[1].name}={_mb(largest[0])} MB"
    if missing:
        detail += f"; thiếu thư mục: {', '.join(missing)}"
    status = "OK"
    if largest_mb_raw > max_file_mb or total_mb_raw > max_total_mb:
        status = "FAIL"
    elif largest_mb_raw > warn_file_mb or total_mb_raw > max_total_mb / 2.0:
        status = "WARN"
    metrics = {
        "total_mb": _mb(total),
        "file_count": len(files),
        "largest_file": largest[1].name if largest else None,
        "largest_mb": _mb(largest[0]) if largest else 0,
        "top_files": [{"name": p.name, "mb": _mb(s)} for s, p in top],
    }
    return _check("log_size", status, detail, **metrics)


# ---------------------------------------------------------------------------
# 8. Disk free
# ---------------------------------------------------------------------------

def check_disk_free(root: Path, min_free_gb: float) -> dict[str, Any]:
    try:
        usage = shutil.disk_usage(str(root))
    except OSError as exc:
        return _check("disk_free", "FAIL", f"Không đọc được dung lượng ổ đĩa: {exc}")
    free_gb = round(usage.free / (1024.0 ** 3), 2)
    total_gb = round(usage.total / (1024.0 ** 3), 2)
    status = "FAIL" if free_gb < min_free_gb else "OK"
    return _check(
        "disk_free",
        status,
        f"còn trống {free_gb} GB / {total_gb} GB (ngưỡng {min_free_gb:g} GB)",
        free_gb=free_gb,
        total_gb=total_gb,
    )


def run_checks(args: argparse.Namespace) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    root = Path(args.root).resolve()
    now = _utcnow()
    checks: list[dict[str, Any]] = []

    def _abs(p: str) -> Path:
        q = Path(p)
        return q if q.is_absolute() else root / q

    checks.append(check_queue(root, _abs(args.queue_probe), args.max_jobs, args.max_failed_jobs))
    dead, pending = check_alpr_offline(_abs(args.offline_queue_dir), args.max_offline_pending)
    checks.extend([dead, pending])
    wl, uns = check_gate_cache(_abs(args.offline_db), args.whitelist_max_age_hours, args.max_gate_unsynced)
    checks.extend([wl, uns])
    checks.append(check_snapshots(_abs(args.snapshot_dir), args.max_snapshot_age_hours))
    log_dirs = args.log_dir if args.log_dir is not None else list(DEFAULT_LOG_DIRS)
    checks.append(check_log_size(root, log_dirs, args.max_log_file_mb, args.max_log_total_mb, args.warn_log_file_mb))
    checks.append(check_disk_free(root, args.min_free_gb))

    counts = {"OK": 0, "WARN": 0, "FAIL": 0}
    for chk in checks:
        counts[chk["status"]] += 1
    ok = counts["FAIL"] == 0 and (not args.strict or counts["WARN"] == 0)
    summary = {
        "ok": ok,
        "strict": bool(args.strict),
        "checked_at": now.isoformat(),
        "root": str(root),
        "counts": counts,
    }
    return checks, summary


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    parser = argparse.ArgumentParser(description="Health check vận hành 24/7 (chỉ đọc) — exit 0/1.")
    parser.add_argument("--root", default=str(REPO_ROOT))
    parser.add_argument("--json", action="store_true", help="In JSON (một dòng) thay vì text")
    parser.add_argument("--strict", action="store_true", help="WARN cũng tính là KHÔNG ĐẠT")
    parser.add_argument("--queue-probe", default=DEFAULT_QUEUE_PROBE)
    parser.add_argument("--offline-queue-dir", default=DEFAULT_QUEUE_DIR)
    parser.add_argument("--offline-db", default=DEFAULT_OFFLINE_DB)
    parser.add_argument("--snapshot-dir", default=DEFAULT_SNAPSHOT_DIR)
    parser.add_argument("--log-dir", action="append", dest="log_dir", default=None)
    parser.add_argument("--max-jobs", type=int, default=100)
    parser.add_argument("--max-failed-jobs", type=int, default=0)
    parser.add_argument("--max-dead-letters", type=int, default=0)
    parser.add_argument("--max-offline-pending", type=int, default=100)
    parser.add_argument("--max-gate-unsynced", type=int, default=100)
    parser.add_argument("--whitelist-max-age-hours", type=float, default=24.0)
    parser.add_argument("--max-snapshot-age-hours", type=float, default=24.0)
    parser.add_argument("--max-log-file-mb", type=float, default=100.0)
    parser.add_argument("--max-log-total-mb", type=float, default=500.0)
    parser.add_argument("--warn-log-file-mb", type=float, default=10.0)
    parser.add_argument("--min-free-gb", type=float, default=2.0)
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: --root không tồn tại: {root}", file=sys.stderr)
        return 1

    checks, summary = run_checks(args)

    if args.json:
        print(json.dumps({"summary": summary, "checks": checks}, ensure_ascii=False))
    else:
        print(f"=== OPS HEALTH CHECK — {summary['checked_at']} — root={root} ===")
        for chk in checks:
            print(f"[{chk['status']:>4}] {chk['id']:<24} {chk['detail']}")
        c = summary["counts"]
        print(f"--- Tổng: OK={c['OK']} WARN={c['WARN']} FAIL={c['FAIL']} (strict={summary['strict']}) ---")
        if summary["ok"]:
            print("KẾT LUẬN: ĐẠT (exit 0)")
        else:
            print("KẾT LUẬN: KHÔNG ĐẠT (exit 1)")
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
