"""Regression tests cho P6-0.6 ops runtime: cleanup_edge_runtime.py + ops_health_check.py.

Chạy: python -m unittest scripts.test_ops_runtime -v
Không cần DB Laravel: health check gọi queue probe stub trong fixture root.
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CLEANUP = REPO_ROOT / "scripts" / "cleanup_edge_runtime.py"
HEALTH = REPO_ROOT / "scripts" / "ops_health_check.py"

CACHE_SCHEMA = """
CREATE TABLE cached_whitelist (
    epc_code TEXT PRIMARY KEY,
    plate_number TEXT,
    vehicle_type TEXT,
    is_active INTEGER DEFAULT 1,
    last_synced_at TEXT
);
CREATE TABLE buffered_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_uuid TEXT UNIQUE,
    gate_type TEXT,
    detected_plate TEXT,
    epc_code TEXT,
    device_code TEXT,
    event_time TEXT,
    offline_decision TEXT,
    synced INTEGER DEFAULT 0,
    created_at TEXT,
    retry_count INTEGER DEFAULT 0,
    next_retry_at TEXT,
    last_error TEXT
);
CREATE TABLE offline_open_log (
    epc_code TEXT PRIMARY KEY,
    plate_number TEXT,
    gate_type TEXT,
    event_uuid TEXT,
    last_opened_at REAL NOT NULL,
    created_at TEXT
);
"""

ALPR_SCHEMA = """
CREATE TABLE offline_camera_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payload_json TEXT,
    created_at TEXT
);
CREATE TABLE offline_camera_events_dead_letter (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payload_json TEXT,
    created_at TEXT,
    http_status INTEGER,
    error_preview TEXT,
    reason TEXT,
    failed_at TEXT
);
"""


def run_cli(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


def parse_json_stdout(proc: subprocess.CompletedProcess) -> dict:
    lines = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()]
    if not lines:
        raise AssertionError(f"Không có stdout JSON. stderr={proc.stderr!r}")
    return json.loads(lines[-1])


def make_cache_db(db_path: Path, *, whitelist_age_hours: list[float | None] | None = None,
                  synced: int = 0, unsynced: int = 0, old_open_log: int = 0,
                  recent_open_log: int = 0) -> None:
    """Tạo gate_offline_cache.db với số dòng theo yêu cầu (không dùng PII thật)."""
    now = datetime.now(timezone.utc)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(CACHE_SCHEMA)
        if whitelist_age_hours is None:
            whitelist_age_hours = [1.0]
        for idx, age in enumerate(whitelist_age_hours):
            synced_at = None if age is None else (now - timedelta(hours=age)).isoformat()
            conn.execute(
                "INSERT INTO cached_whitelist (epc_code, plate_number, vehicle_type, is_active, last_synced_at)"
                " VALUES (?, ?, ?, 1, ?)",
                (f"EPC_TEST_{idx}", f"TESTPLATE{idx}", "coach_29", synced_at),
            )
        for idx in range(synced):
            conn.execute(
                "INSERT INTO buffered_events (event_uuid, gate_type, detected_plate, offline_decision, synced, created_at)"
                " VALUES (?, 'in', 'TESTPLATE', 'ALLOW_ENTRY', 1, ?)",
                (f"SYNCED-{idx}", now.isoformat()),
            )
        for idx in range(unsynced):
            conn.execute(
                "INSERT INTO buffered_events (event_uuid, gate_type, detected_plate, offline_decision, synced, created_at)"
                " VALUES (?, 'in', 'TESTPLATE', 'ALLOW_ENTRY', 0, ?)",
                (f"UNSYNCED-{idx}", now.isoformat()),
            )
        for idx in range(old_open_log):
            conn.execute(
                "INSERT INTO offline_open_log (epc_code, plate_number, gate_type, last_opened_at, created_at)"
                " VALUES (?, 'TESTPLATE', 'in', ?, ?)",
                (f"OPEN-OLD-{idx}", now.timestamp() - 48 * 3600, now.isoformat()),
            )
        for idx in range(recent_open_log):
            conn.execute(
                "INSERT INTO offline_open_log (epc_code, plate_number, gate_type, last_opened_at, created_at)"
                " VALUES (?, 'TESTPLATE', 'in', ?, ?)",
                (f"OPEN-NEW-{idx}", now.timestamp() - 60, now.isoformat()),
            )
        conn.commit()
    finally:
        conn.close()


def touch_old(path: Path, days: float) -> None:
    epoch = time.time() - days * 86400.0
    os.utime(path, (epoch, epoch))


# ===========================================================================
# cleanup_edge_runtime.py — cache
# ===========================================================================

class CacheCleanupTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "scripts").mkdir(parents=True)
        self.db = self.root / "scripts" / "gate_offline_cache.db"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _seed(self) -> None:
        make_cache_db(
            self.db,
            whitelist_age_hours=[48.0, 30.0, None, 1.0],  # 3 stale + 1 fresh
            synced=2,
            unsynced=1,
            old_open_log=1,
            recent_open_log=1,
        )

    def test_dry_run_does_not_modify_or_backup(self) -> None:
        self._seed()
        proc = run_cli(CLEANUP, "cache", "--root", str(self.root), "--dry-run", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = parse_json_stdout(proc)
        summary = payload["summaries"][0]
        self.assertEqual(summary["planned_delete"], {"whitelist_delete": 3, "buffered_delete": 2, "open_log_delete": 1})
        self.assertEqual(self.db.exists(), True)
        conn = sqlite3.connect(self.db)
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM cached_whitelist").fetchone()[0], 4)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM buffered_events").fetchone()[0], 3)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM offline_open_log").fetchone()[0], 2)
        finally:
            conn.close()
        self.assertFalse((self.root / "logs" / "backups" / "edge-runtime").exists())

    def test_prune_backs_up_then_deletes_stale_and_keeps_fresh_and_unsynced(self) -> None:
        self._seed()
        proc = run_cli(CLEANUP, "cache", "--root", str(self.root), "--json",
                       "--backup-dir", "logs/backups/edge-runtime")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = parse_json_stdout(proc)
        summary = payload["summaries"][0]
        self.assertEqual(summary["deleted"], {"whitelist": 3, "buffered_synced": 2, "open_log": 1})
        self.assertEqual(summary["integrity_after"], "ok")
        after = summary["after"]
        self.assertEqual(after["whitelist_total"], 1)
        self.assertEqual(after["whitelist_fresh"], 1)
        self.assertEqual(after["buffered_synced"], 0)
        self.assertEqual(after["buffered_unsynced"], 1)
        self.assertEqual(after["open_log_total"], 1)

        conn = sqlite3.connect(self.db)
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM cached_whitelist").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM buffered_events WHERE synced = 0").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM buffered_events WHERE synced = 1").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM offline_open_log").fetchone()[0], 1)
        finally:
            conn.close()

        backups = list((self.root / "logs" / "backups" / "edge-runtime").glob("gate_offline_cache_*.db"))
        self.assertEqual(len(backups), 1)
        bconn = sqlite3.connect(backups[0])
        try:
            self.assertEqual(bconn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(bconn.execute("SELECT COUNT(*) FROM cached_whitelist").fetchone()[0], 4)
            self.assertEqual(bconn.execute("SELECT COUNT(*) FROM buffered_events").fetchone()[0], 3)
        finally:
            bconn.close()

    def test_second_run_is_noop_without_extra_backup(self) -> None:
        self._seed()
        first = run_cli(CLEANUP, "cache", "--root", str(self.root), "--json")
        self.assertEqual(first.returncode, 0, first.stderr)
        second = run_cli(CLEANUP, "cache", "--root", str(self.root), "--json")
        self.assertEqual(second.returncode, 0, second.stderr)
        summary = parse_json_stdout(second)["summaries"][0]
        self.assertTrue(summary.get("noop"))
        backups = list((self.root / "logs" / "backups" / "edge-runtime").glob("*.db"))
        self.assertEqual(len(backups), 1)

    def test_missing_db_is_skipped_ok(self) -> None:
        proc = run_cli(CLEANUP, "cache", "--root", str(self.root), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        summary = parse_json_stdout(proc)["summaries"][0]
        self.assertFalse(summary["existed"])

    def test_corrupt_db_exits_1_without_touching_it(self) -> None:
        self.db.write_bytes(b"this is not a sqlite database")
        proc = run_cli(CLEANUP, "cache", "--root", str(self.root))
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.db.read_bytes(), b"this is not a sqlite database")


# ===========================================================================
# cleanup_edge_runtime.py — logs
# ===========================================================================

class LogCleanupTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.storage_logs = self.root / "kiosk_rental" / "storage" / "logs"
        self.service_logs = self.root / "logs" / "services"
        self.storage_logs.mkdir(parents=True)
        self.service_logs.mkdir(parents=True)
        self.today = datetime.now().astimezone().date()
        self.old_day = self.today - timedelta(days=60)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write(self, path: Path, old_days: float | None = None) -> Path:
        path.write_bytes(b"log-line\n")
        if old_days is not None:
            touch_old(path, old_days)
        return path

    def test_deletes_only_old_rotated_logs_and_never_active_files(self) -> None:
        old_laravel = self._write(self.storage_logs / f"laravel-{self.old_day.isoformat()}.log", 60)
        active_laravel = self._write(self.storage_logs / "laravel.log", 60)
        active_today = self._write(self.storage_logs / f"laravel-{self.today.isoformat()}.log", 60)
        rotated_numbered = self._write(self.storage_logs / "laravel.log.1", 60)
        unknown = self._write(self.storage_logs / "custom.log", 60)

        active_out = self._write(self.service_logs / "BXH_Web.out.log", 60)
        active_err = self._write(self.service_logs / "BXH_Web.err.log", 60)
        rotated_out = self._write(self.service_logs / f"BXH_Web.out.log.{self.old_day.strftime('%Y%m%d')}-000000", 60)
        rotated_recent = self._write(self.service_logs / "BXH_Web.err.log.20990101-000000", 1)
        rotated_gz = self._write(self.service_logs / "BXH_Web.out.log.gz", 60)

        dry = run_cli(CLEANUP, "logs", "--root", str(self.root), "--dry-run", "--json")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        dry_totals = parse_json_stdout(dry)["summaries"][0]["totals"]
        self.assertEqual(dry_totals["deleted"], 4)
        for p in (old_laravel, rotated_numbered, rotated_out, rotated_gz):
            self.assertTrue(p.exists(), f"dry-run không được xoá {p}")

        proc = run_cli(CLEANUP, "logs", "--root", str(self.root), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        totals = parse_json_stdout(proc)["summaries"][0]["totals"]
        self.assertEqual(totals["deleted"], 4)
        self.assertEqual(totals["skipped_active"], 4)
        self.assertEqual(totals["skipped_unknown"], 1)
        self.assertEqual(totals["kept_recent"], 1)

        for p in (old_laravel, rotated_numbered, rotated_out, rotated_gz):
            self.assertFalse(p.exists(), f"phải xoá {p}")
        for p in (active_laravel, active_today, unknown, active_out, active_err, rotated_recent):
            self.assertTrue(p.exists(), f"phải giữ {p}")

    def test_idempotent_second_run_deletes_zero(self) -> None:
        self._write(self.storage_logs / f"laravel-{self.old_day.isoformat()}.log", 60)
        self.assertEqual(run_cli(CLEANUP, "logs", "--root", str(self.root), "--json").returncode, 0)
        second = run_cli(CLEANUP, "logs", "--root", str(self.root), "--json")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(parse_json_stdout(second)["summaries"][0]["totals"]["deleted"], 0)


# ===========================================================================
# ops_health_check.py — fixture root
# ===========================================================================

def make_health_root(tmp: Path, *, jobs: int = 0, failed: int = 0, dead: int = 0,
                     pending: int = 0, whitelist_age_hours: list[float | None] | None = None,
                     unsynced: int = 0, snapshot_age_hours: float = 0.0,
                     snapshot_count: int = 1, log_bytes: int = 1024) -> Path:
    root = tmp
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "ai_service" / "data" / "offline_queue").mkdir(parents=True, exist_ok=True)
    (root / "kiosk_rental" / "public" / "snapshots").mkdir(parents=True, exist_ok=True)
    (root / "kiosk_rental" / "storage" / "logs").mkdir(parents=True, exist_ok=True)
    (root / "logs" / "services").mkdir(parents=True, exist_ok=True)

    probe = root / "scripts" / "ops_queue_probe.php"
    probe.write_text(
        "<?php\n"
        f"echo json_encode(['queue_connection' => 'database', 'jobs' => {jobs}, 'jobs_reserved' => 0,"
        f" 'jobs_oldest_created_at' => null, 'failed_jobs' => {failed}, 'failed_latest_at' => null]), PHP_EOL;\n",
        encoding="utf-8",
    )

    db = root / "scripts" / "gate_offline_cache.db"
    if whitelist_age_hours is None:
        whitelist_age_hours = [1.0]
    make_cache_db(db, whitelist_age_hours=whitelist_age_hours, unsynced=unsynced)

    queue_db = root / "ai_service" / "data" / "offline_queue" / "edge_offline_alpr_cam_in_01.db"
    qconn = sqlite3.connect(queue_db)
    try:
        qconn.executescript(ALPR_SCHEMA)
        for _ in range(pending):
            qconn.execute("INSERT INTO offline_camera_events (payload_json, created_at) VALUES ('{}', '2026-12-22T00:00:00Z')")
        for _ in range(dead):
            qconn.execute(
                "INSERT INTO offline_camera_events_dead_letter (payload_json, created_at, reason, failed_at)"
                " VALUES ('{}', '2026-12-22T00:00:00Z', 'test', '2026-12-22T00:00:00Z')"
            )
        qconn.commit()
    finally:
        qconn.close()

    snap_dir = root / "kiosk_rental" / "public" / "snapshots"
    now = time.time()
    for idx in range(snapshot_count):
        snap = snap_dir / f"frame_{idx}.jpg"
        snap.write_bytes(b"jpeg-bytes")
        snap_epoch = now - snapshot_age_hours * 3600.0
        os.utime(snap, (snap_epoch, snap_epoch))

    (root / "kiosk_rental" / "storage" / "logs" / "laravel.log").write_bytes(b"x" * log_bytes)
    return root


class HealthCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        make_health_root(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(self, *args: str) -> tuple[int, dict]:
        proc = run_cli(HEALTH, "--root", str(self.root), "--json", *args)
        payload = parse_json_stdout(proc)
        return proc.returncode, payload

    def _by_id(self, payload: dict) -> dict[str, dict]:
        return {c["id"]: c for c in payload["checks"]}

    def test_healthy_fixture_exits_0_all_ok(self) -> None:
        code, payload = self._run()
        self.assertEqual(code, 0)
        self.assertTrue(payload["summary"]["ok"])
        self.assertEqual(payload["summary"]["counts"], {"OK": 8, "WARN": 0, "FAIL": 0})

    def test_stale_whitelist_fails(self) -> None:
        db = self.root / "scripts" / "gate_offline_cache.db"
        db.unlink()
        make_cache_db(db, whitelist_age_hours=[48.0])
        code, payload = self._run()
        self.assertEqual(code, 1)
        self.assertEqual(self._by_id(payload)["gate_offline_whitelist"]["status"], "FAIL")

    def test_empty_whitelist_is_warn_and_strict_turns_exit_1(self) -> None:
        db = self.root / "scripts" / "gate_offline_cache.db"
        db.unlink()
        make_cache_db(db, whitelist_age_hours=[])
        code, payload = self._run()
        self.assertEqual(code, 0)
        self.assertEqual(self._by_id(payload)["gate_offline_whitelist"]["status"], "WARN")
        strict_code, _ = self._run("--strict")
        self.assertEqual(strict_code, 1)

    def test_dead_letters_fail(self) -> None:
        shutil_rm_tree(self.root)
        make_health_root(self.root, dead=2, pending=3)
        code, payload = self._run()
        self.assertEqual(code, 1)
        checks = self._by_id(payload)
        self.assertEqual(checks["alpr_dead_letters"]["status"], "FAIL")
        self.assertEqual(checks["alpr_offline_queue"]["status"], "WARN")
        self.assertEqual(checks["alpr_dead_letters"]["metrics"]["dead_letters"], 2)

    def test_stale_snapshot_fails(self) -> None:
        snap_dir = self.root / "kiosk_rental" / "public" / "snapshots"
        now = time.time() - 30 * 3600.0
        for f in snap_dir.glob("*.jpg"):
            os.utime(f, (now, now))
        code, payload = self._run()
        self.assertEqual(code, 1)
        self.assertEqual(self._by_id(payload)["snapshot_age"]["status"], "FAIL")

    def test_missing_snapshot_dir_fails(self) -> None:
        shutil_rm_tree(self.root / "kiosk_rental" / "public" / "snapshots")
        code, payload = self._run()
        self.assertEqual(code, 1)
        self.assertEqual(self._by_id(payload)["snapshot_age"]["status"], "FAIL")

    def test_failed_jobs_fail_and_pending_jobs_warn(self) -> None:
        shutil_rm_tree(self.root)
        make_health_root(self.root, failed=1)
        code, payload = self._run()
        self.assertEqual(code, 1)
        self.assertEqual(self._by_id(payload)["queue"]["status"], "FAIL")

        shutil_rm_tree(self.root)
        make_health_root(self.root, jobs=5)
        code2, payload2 = self._run()
        self.assertEqual(code2, 0)
        self.assertEqual(self._by_id(payload2)["queue"]["status"], "WARN")

    def test_oversized_log_fails_and_warn_threshold_warns(self) -> None:
        code, payload = self._run("--max-log-file-mb", "0.0005")
        self.assertEqual(code, 1)
        self.assertEqual(self._by_id(payload)["log_size"]["status"], "FAIL")
        code2, payload2 = self._run("--warn-log-file-mb", "0.0005")
        self.assertEqual(code2, 0)
        self.assertEqual(self._by_id(payload2)["log_size"]["status"], "WARN")

    def test_unsynced_gate_events_warn(self) -> None:
        db = self.root / "scripts" / "gate_offline_cache.db"
        db.unlink()
        make_cache_db(db, whitelist_age_hours=[1.0], unsynced=3)
        code, payload = self._run()
        self.assertEqual(code, 0)
        self.assertEqual(self._by_id(payload)["gate_offline_unsynced"]["status"], "WARN")
        code2, _ = self._run("--strict")
        self.assertEqual(code2, 1)

    def test_nonexistent_root_exits_1(self) -> None:
        proc = run_cli(HEALTH, "--root", str(self.root / "does-not-exist"), "--json")
        self.assertEqual(proc.returncode, 1)


def shutil_rm_tree(path: Path) -> None:
    import shutil
    if path.exists():
        shutil.rmtree(path)


if __name__ == "__main__":
    unittest.main()
