#!/usr/bin/env python3
"""Dọn dẹp runtime biên cho vận hành 24/7 (P6-0.6 / FR-P6-06).

Hai phần độc lập, chọn bằng subcommand: cache | logs | all

cache — scripts/gate_offline_cache.db:
  1. Kiểm tra toàn vẹn (PRAGMA integrity_check) trước khi sửa.
  2. Backup bằng sqlite3 backup API vào --backup-dir
     (mặc định logs/backups/edge-runtime), verify integrity của bản backup.
  3. Xoá whitelist cũ: cached_whitelist.last_synced_at rỗng/không parse được
     hoặc cũ hơn --whitelist-max-age-hours (mặc định 24h, khớp
     OFFLINE_WHITELIST_MAX_AGE_SEC). Snapshot quá hạn vốn đã bị resolver từ chối
     (DENY_STALE_WHITELIST) nên xoá không làm giảm khả năng mở offline.
  4. Xoá buffered_events đã synced = 1; TUYỆT ĐỐI giữ row synced = 0
     (còn chờ đồng bộ) và báo count để cảnh báo.
  5. Dọn offline_open_log cũ hơn --open-log-retention-hours (mặc định 24h);
     bảng này chỉ chống mở lặp trong OFFLINE_OPEN_MIN_INTERVAL_SEC (mặc định 30s).
  6. VACUUM + integrity_check lại; in counts trước/sau. --dry-run chỉ đếm,
     không backup, không ghi DB.

logs — file log đã xoay vòng:
  - kiosk_rental/storage/logs/laravel-YYYY-MM-DD.log cũ hơn --log-retention-days
  - bản NSSM rotate *.out.log.* / *.err.log.* cũ hơn retention
  - KHÔNG BAO GIỜ xoá file đang ghi: laravel.log, laravel-<hôm nay>.log,
    *.out.log, *.err.log (kể cả khi mtime cũ bất thường).
  - File lạ không nhận diện được -> giữ nguyên, chỉ báo.

An toàn: idempotent; --dry-run không ghi gì. Exit 0 thành công (kể cả dry-run),
exit 1 nếu lỗi / backup fail / integrity fail.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OFFLINE_DB = "scripts/gate_offline_cache.db"
DEFAULT_BACKUP_DIR = "logs/backups/edge-runtime"
DEFAULT_LOG_DIRS = ("logs/services", "kiosk_rental/storage/logs")

LARAVEL_DAILY_RE = re.compile(r"^laravel-([0-9]{4}-[0-9]{2}-[0-9]{2})[.]log$")
ROTATED_SERVICE_RE = re.compile(r"[.](?:out|err)[.]log(?:[._-]|[0-9])")
ROTATED_OTHER_RE = re.compile(
    r"[.]log(?:[.][0-9]+|[.]gz|[.]zip|[.]old|[.]bak|[.][_-]?[0-9]{4}[-_]?[0-9]{2}[-_]?[0-9]{2}.*)$"
)
ACTIVE_SERVICE_NAMES = (".out.log", ".err.log")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _force_utf8_stdio() -> None:
    """Console Windows có thể là cp1258 -> ép UTF-8 để không UnicodeEncodeError."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _parse_ts(raw: Any) -> datetime | None:
    """Parse ISO-8601 (có/không timezone) -> UTC datetime; lỗi -> None."""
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


def _connect_ro(db_path: Path) -> sqlite3.Connection:
    return sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)


def _connect_rw(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=5, isolation_level=None)
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def _table_names(conn: sqlite3.Connection) -> set[str]:
    return {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _integrity(conn: sqlite3.Connection) -> str:
    row = conn.execute("PRAGMA integrity_check").fetchone()
    return str(row[0]) if row else "unknown"


def _backup_db(db_path: Path, backup_dir: Path, prefix: str, stamp: str) -> Path:
    """Backup nhất quán bằng sqlite3 backup API (an toàn cả khi DB đang WAL)."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = None
    for attempt in range(0, 20):
        suffix = "" if attempt == 0 else f"-{attempt}"
        candidate = backup_dir / f"{prefix}_{stamp}{suffix}.db"
        if not candidate.exists():
            target = candidate
            break
    if target is None:  # pragma: no cover - gần như không xảy ra
        raise RuntimeError("Không tạo được tên backup duy nhất")

    source = sqlite3.connect(str(db_path), timeout=5)
    try:
        dest = sqlite3.connect(str(target), timeout=5)
        try:
            source.backup(dest)
        finally:
            dest.close()
    finally:
        source.close()

    check_conn = _connect_ro(target)
    try:
        check = _integrity(check_conn)
    finally:
        check_conn.close()
    if check != "ok":
        raise RuntimeError(f"Backup integrity_check='{check}' - huỷ, không sửa DB gốc")
    return target


def _cache_counts(conn: sqlite3.Connection, now: datetime, max_age_hours: float,
                  open_retention_hours: float) -> dict[str, Any]:
    tables = _table_names(conn)
    out: dict[str, Any] = {"tables": sorted(tables)}
    whitelist_total = 0
    stale = 0
    fresh = 0
    if "cached_whitelist" in tables:
        whitelist_total = conn.execute("SELECT COUNT(*) FROM cached_whitelist").fetchone()[0]
        for (synced,) in conn.execute("SELECT last_synced_at FROM cached_whitelist"):
            parsed = _parse_ts(synced)
            if parsed is None or (now - parsed) > timedelta(hours=max_age_hours):
                stale += 1
            else:
                fresh += 1
    buffered_synced = buffered_unsynced = 0
    if "buffered_events" in tables:
        for synced, count in conn.execute(
            "SELECT synced, COUNT(*) FROM buffered_events GROUP BY synced"
        ):
            if int(synced or 0) == 1:
                buffered_synced += int(count)
            else:
                buffered_unsynced += int(count)
    open_log_total = open_log_stale = 0
    if "offline_open_log" in tables:
        open_log_total = conn.execute("SELECT COUNT(*) FROM offline_open_log").fetchone()[0]
        cutoff_epoch = now.timestamp() - open_retention_hours * 3600.0
        for (opened_at,) in conn.execute("SELECT last_opened_at FROM offline_open_log"):
            try:
                if float(opened_at) < cutoff_epoch:
                    open_log_stale += 1
            except (TypeError, ValueError):
                open_log_stale += 1

    out.update(
        {
            "whitelist_total": int(whitelist_total),
            "whitelist_stale": stale,
            "whitelist_fresh": fresh,
            "buffered_synced": buffered_synced,
            "buffered_unsynced": buffered_unsynced,
            "open_log_total": open_log_total,
            "open_log_stale": open_log_stale,
        }
    )
    return out


def cleanup_cache(
    db_path: Path,
    backup_dir: Path,
    backup_prefix: str,
    max_age_hours: float,
    open_retention_hours: float,
    dry_run: bool,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = now or _utcnow()
    summary: dict[str, Any] = {
        "component": "cache",
        "db": str(db_path),
        "dry_run": dry_run,
        "existed": db_path.exists(),
    }
    if not db_path.exists():
        summary["skipped"] = "DB không tồn tại - bỏ qua"
        return summary

    size_before = db_path.stat().st_size
    summary["size_before"] = size_before

    conn = _connect_ro(db_path) if dry_run else _connect_rw(db_path)
    try:
        integrity_before = _integrity(conn)
        if integrity_before != "ok":
            raise RuntimeError(f"integrity_check trước = '{integrity_before}' - không sửa")
        before = _cache_counts(conn, now, max_age_hours, open_retention_hours)
        summary["before"] = before
        summary["integrity_before"] = integrity_before

        summary["planned_delete"] = {
            "whitelist_delete": before["whitelist_stale"],
            "buffered_delete": before["buffered_synced"],
            "open_log_delete": before["open_log_stale"],
        }

        if dry_run:
            summary["after"] = before
            summary["integrity_after"] = integrity_before
            summary["size_after"] = size_before
            return summary

        if (before["whitelist_stale"] + before["buffered_synced"] + before["open_log_stale"]) == 0:
            # Không có gì cần xoá -> không tạo backup rác, không VACUUM.
            summary["noop"] = True
            summary["after"] = before
            summary["integrity_after"] = integrity_before
            summary["size_after"] = size_before
            return summary

        backup_path = _backup_db(db_path, backup_dir, backup_prefix, now.strftime("%Y%m%d-%H%M%S"))
        summary["backup"] = str(backup_path)
        summary["backup_size"] = backup_path.stat().st_size

        cutoff_dt = now - timedelta(hours=max_age_hours)
        stale_epcs: list[tuple[str]] = []
        for epc, synced in conn.execute("SELECT epc_code, last_synced_at FROM cached_whitelist"):
            parsed = _parse_ts(synced)
            if parsed is None or parsed < cutoff_dt:
                stale_epcs.append((epc,))

        conn.execute("BEGIN IMMEDIATE")
        try:
            deleted_whitelist = len(stale_epcs)
            if stale_epcs:
                conn.executemany("DELETE FROM cached_whitelist WHERE epc_code = ?", stale_epcs)
            cur = conn.execute("DELETE FROM buffered_events WHERE synced = 1")
            deleted_buffered = cur.rowcount if cur.rowcount and cur.rowcount > 0 else before["buffered_synced"]
            cutoff_epoch = now.timestamp() - open_retention_hours * 3600.0
            conn.execute(
                "DELETE FROM offline_open_log WHERE CAST(last_opened_at AS REAL) < ?",
                (cutoff_epoch,),
            )
            deleted_open = before["open_log_stale"]
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise

        summary["deleted"] = {
            "whitelist": int(deleted_whitelist),
            "buffered_synced": int(deleted_buffered),
            "open_log": int(deleted_open),
        }

        integrity_after = _integrity(conn)
        if integrity_after != "ok":
            raise RuntimeError(f"integrity_check sau = '{integrity_after}'")
        conn.execute("VACUUM")
        integrity_final = _integrity(conn)
        if integrity_final != "ok":
            raise RuntimeError(f"integrity_check sau VACUUM = '{integrity_final}'")

        after = _cache_counts(conn, now, max_age_hours, open_retention_hours)
        summary["after"] = after
        summary["integrity_after"] = integrity_final
    finally:
        conn.close()

    summary["size_after"] = db_path.stat().st_size
    return summary


def _classify_log_file(name: str, today: date) -> tuple[str, date | None]:
    """Trả ('active'|'rotated'|'unknown', ngày trong tên file nếu có)."""
    lower = name.lower()
    if lower == "laravel.log" or lower == f"laravel-{today.isoformat()}.log":
        return "active", None
    match = LARAVEL_DAILY_RE.match(lower)
    if match:
        try:
            file_date = date.fromisoformat(match.group(1))
        except ValueError:
            return "unknown", None
        return ("active" if file_date >= today else "rotated"), file_date
    if lower.endswith(ACTIVE_SERVICE_NAMES):
        return "active", None
    if ROTATED_SERVICE_RE.search(lower) or ROTATED_OTHER_RE.search(lower):
        return "rotated", None
    return "unknown", None


def cleanup_logs(
    root: Path,
    log_dirs: list[str] | tuple[str, ...],
    retention_days: float,
    dry_run: bool,
    now: datetime | None = None,
) -> dict[str, Any]:
    now_utc = now or _utcnow()
    today_local = now_utc.astimezone().date()
    cutoff_epoch = now_utc.timestamp() - retention_days * 86400.0
    summary: dict[str, Any] = {
        "component": "logs",
        "dry_run": dry_run,
        "retention_days": retention_days,
        "dirs": [],
        "files": [],
    }
    totals = {
        "scanned": 0,
        "deleted": 0,
        "deleted_bytes": 0,
        "kept_recent": 0,
        "skipped_active": 0,
        "skipped_unknown": 0,
    }

    for raw_dir in log_dirs:
        dir_path = Path(raw_dir)
        if not dir_path.is_absolute():
            dir_path = root / dir_path
        entry: dict[str, Any] = {"dir": str(dir_path), "existed": dir_path.is_dir()}
        summary["dirs"].append(entry)
        if not dir_path.is_dir():
            continue
        for file_path in sorted(dir_path.iterdir()):
            if not file_path.is_file():
                continue
            totals["scanned"] += 1
            name = file_path.name
            kind, file_date = _classify_log_file(name, today_local)
            if kind == "active":
                totals["skipped_active"] += 1
                continue
            if kind == "unknown":
                totals["skipped_unknown"] += 1
                continue
            stat = file_path.stat()
            date_ok = file_date is None or file_date < today_local
            age_ok = stat.st_mtime < cutoff_epoch
            if not (date_ok and age_ok):
                totals["kept_recent"] += 1
                continue
            summary["files"].append(
                {
                    "path": str(file_path),
                    "bytes": stat.st_size,
                    "action": "would delete" if dry_run else "deleted",
                }
            )
            totals["deleted"] += 1
            totals["deleted_bytes"] += stat.st_size
            if not dry_run:
                file_path.unlink()

    summary["totals"] = totals
    return summary


def _print_human(summary: dict[str, Any]) -> None:
    kind = summary.get("component")
    if kind == "cache":
        print(f"[cleanup_edge_runtime] cache db={summary['db']} dry_run={summary['dry_run']}")
        if not summary.get("existed"):
            print("  -> DB không tồn tại, bỏ qua.")
            return
        b = summary["before"]
        print(
            "  before: whitelist={whitelist_total} (stale={whitelist_stale}, fresh={whitelist_fresh})"
            " buffered synced={buffered_synced} unsynced={buffered_unsynced}"
            " open_log={open_log_total} (stale={open_log_stale})".format(**b)
        )
        if "backup" in summary:
            print(f"  backup: {summary['backup']} ({summary['backup_size']} bytes, integrity=ok)")
        planned = summary.get("planned_delete", {})
        if summary["dry_run"]:
            print(
                "  [DRY-RUN] sẽ xoá: whitelist={whitelist_delete} buffered_synced={buffered_delete}"
                " open_log={open_log_delete}".format(**planned)
            )
        elif summary.get("noop"):
            print("  không có gì cần xoá (no-op) - không backup, không sửa DB.")
        else:
            d = summary.get("deleted", {})
            a = summary["after"]
            print(
                "  deleted: whitelist={} buffered_synced={} open_log={}".format(
                    d.get("whitelist", 0), d.get("buffered_synced", 0), d.get("open_log", 0)
                )
            )
            print(
                "  after:  whitelist={whitelist_total} (stale={whitelist_stale}, fresh={whitelist_fresh})"
                " buffered synced={buffered_synced} unsynced={buffered_unsynced}"
                " open_log={open_log_total} (stale={open_log_stale})".format(**a)
            )
            print(
                f"  integrity={summary.get('integrity_after')} size={summary['size_before']} -> {summary['size_after']} bytes"
            )
            if a["buffered_unsynced"] > 0:
                print(
                    f"  [WARN] còn {a['buffered_unsynced']} buffered_events synced=0 - GIỮ LẠI, cần đồng bộ trước go-live."
                )
    elif kind == "logs":
        print(f"[cleanup_edge_runtime] logs dry_run={summary['dry_run']} retention_days={summary['retention_days']}")
        for d in summary["dirs"]:
            print(f"  dir: {d['dir']} existed={d['existed']}")
        for f in summary["files"]:
            print(f"  {f['action']}: {f['path']} ({f['bytes']} bytes)")
        t = summary["totals"]
        print(
            "  totals: scanned={scanned} deleted={deleted} deleted_bytes={deleted_bytes}"
            " kept_recent={kept_recent} skipped_active={skipped_active} skipped_unknown={skipped_unknown}".format(**t)
        )


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Dọn dẹp runtime biên 24/7: gate_offline_cache.db + log xoay vòng (an toàn, idempotent)."
    )
    parser.add_argument("component", nargs="?", default="all", choices=["cache", "logs", "all"])
    parser.add_argument("--root", default=str(REPO_ROOT), help="Thư mục gốc repo (mặc định: thư mục cha của scripts/)")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ đếm, không sửa/xoá/backup")
    parser.add_argument("--json", action="store_true", help="In JSON tổng hợp thay vì text")
    parser.add_argument("--offline-db", default=DEFAULT_OFFLINE_DB, help="Đường dẫn gate_offline_cache.db (tương đối theo --root)")
    parser.add_argument("--backup-dir", default=DEFAULT_BACKUP_DIR, help="Thư mục backup DB (tương đối theo --root)")
    parser.add_argument("--backup-prefix", default="gate_offline_cache", help="Tiền tố tên file backup")
    parser.add_argument("--whitelist-max-age-hours", type=float, default=24.0)
    parser.add_argument("--open-log-retention-hours", type=float, default=24.0)
    parser.add_argument("--log-retention-days", type=float, default=30.0)
    parser.add_argument("--log-dir", action="append", dest="log_dirs", default=None,
                        help="Thư mục log (lặp lại được); mặc định logs/services + kiosk_rental/storage/logs")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    summaries: list[dict[str, Any]] = []

    def _abs(p: str) -> Path:
        q = Path(p)
        return q if q.is_absolute() else root / q

    try:
        if args.component in ("cache", "all"):
            summaries.append(
                cleanup_cache(
                    db_path=_abs(args.offline_db),
                    backup_dir=_abs(args.backup_dir),
                    backup_prefix=args.backup_prefix,
                    max_age_hours=args.whitelist_max_age_hours,
                    open_retention_hours=args.open_log_retention_hours,
                    dry_run=args.dry_run,
                )
            )
        if args.component in ("logs", "all"):
            log_dirs = args.log_dirs if args.log_dirs is not None else list(DEFAULT_LOG_DIRS)
            summaries.append(
                cleanup_logs(
                    root=root,
                    log_dirs=log_dirs,
                    retention_days=args.log_retention_days,
                    dry_run=args.dry_run,
                )
            )
    except Exception as exc:  # noqa: BLE001 - CLI phải báo lỗi rõ ràng, exit 1
        print(f"[cleanup_edge_runtime] ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        if args.json:
            print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 1

    if args.json:
        print(json.dumps({"ok": True, "dry_run": args.dry_run, "summaries": summaries}, ensure_ascii=False))
    else:
        for summary in summaries:
            _print_human(summary)
        print("[cleanup_edge_runtime] KẾT LUẬN: ĐẠT (exit 0)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
