#!/usr/bin/env python3
"""Unit tests cho scripts/review_alpr_dead_letters.py (P1 / D6).

CLI đối soát ALPR dead-letter chỉ được ĐỌC: không sửa DB, không xoá bản ghi,
không tự động POST/replay sự kiện và không mở kết nối mạng.
"""

import contextlib
import csv
import io
import json
import os
import socket
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import review_alpr_dead_letters as review


DEAD_LETTER_DDL = """
CREATE TABLE offline_camera_events_dead_letter (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payload_json TEXT NOT NULL,
    created_at TEXT,
    http_status INTEGER,
    error_preview TEXT,
    reason TEXT NOT NULL,
    failed_at TEXT NOT NULL
)
"""


def _row(
    event_uuid="evt-1",
    plate="75B12345",
    event_time="2026-12-19T10:00:00",
    gate_type="in",
    snapshot_path="snapshots/2026/12/19/a.jpg",
    failed_at="2026-12-19T10:05:00",
    http_status=400,
    reason="expired_ttl",
    created_at="2026-12-19T10:00:00",
    error_preview="preview",
    camera_code=None,
):
    payload = {
        "event_uuid": event_uuid,
        "detected_plate": plate,
        "event_time": event_time,
        "gate_type": gate_type,
        "snapshot_path": snapshot_path,
    }
    if camera_code is not None:
        payload["camera_code"] = camera_code
    return {
        "payload_json": json.dumps(payload, ensure_ascii=False),
        "created_at": created_at,
        "http_status": http_status,
        "error_preview": error_preview,
        "reason": reason,
        "failed_at": failed_at,
    }


def _create_db(tmpdir, filename, rows=None, with_dead_letter_table=True):
    db_path = Path(tmpdir) / filename
    conn = sqlite3.connect(db_path)
    try:
        if with_dead_letter_table:
            conn.execute(DEAD_LETTER_DDL)
            for row in rows or []:
                conn.execute(
                    "INSERT INTO offline_camera_events_dead_letter "
                    "(payload_json, created_at, http_status, error_preview, reason, failed_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        row["payload_json"],
                        row["created_at"],
                        row["http_status"],
                        row["error_preview"],
                        row["reason"],
                        row["failed_at"],
                    ),
                )
        else:
            conn.execute(
                "CREATE TABLE offline_camera_events ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, payload_json TEXT NOT NULL, created_at TEXT NOT NULL)"
            )
        conn.commit()
    finally:
        conn.close()
    return db_path


def _run_main(argv):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        rc = review.main(argv)
    return rc, stdout.getvalue(), stderr.getvalue()


class ReviewAlprDeadLettersTest(unittest.TestCase):
    def test_collect_dead_letters_decodes_payload_and_returns_required_columns(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = _create_db(
                tmpdir,
                "edge_offline_alpr_cam_in_01.db",
                [
                    _row(
                        event_uuid="evt-1",
                        plate="75B12345",
                        event_time="2026-12-19T10:00:00",
                        gate_type="in",
                        snapshot_path="snapshots/2026/12/19/a.jpg",
                        failed_at="2026-12-19T10:05:00",
                        http_status=400,
                        reason="expired_ttl",
                    ),
                    _row(
                        event_uuid="evt-2",
                        plate="75B67890",
                        event_time="2026-12-19T10:06:00",
                        gate_type="out",
                        snapshot_path="snapshots/2026/12/19/b.jpg",
                        failed_at="2026-12-19T10:07:00",
                        http_status=422,
                        reason="http_4xx",
                        camera_code="CAM_IN_01",
                    ),
                ],
            )

            rows = review.collect_dead_letters([str(db_path)])

            self.assertEqual(len(rows), 2)
            self.assertEqual(list(rows[0].keys()), review.COLUMNS)
            self.assertEqual(set(rows[0].keys()), set(review.COLUMNS))

            first = rows[0]
            self.assertEqual(first["camera_code"], "cam_in_01")
            self.assertEqual(first["failed_at"], "2026-12-19T10:05:00")
            self.assertEqual(first["reason"], "expired_ttl")
            self.assertEqual(first["http_status"], 400)
            self.assertEqual(first["event_uuid"], "evt-1")
            self.assertEqual(first["detected_plate"], "75B12345")
            self.assertEqual(first["event_time"], "2026-12-19T10:00:00")
            self.assertEqual(first["gate_type"], "in")
            self.assertEqual(first["snapshot_path"], "snapshots/2026/12/19/a.jpg")

            second = rows[1]
            self.assertEqual(second["camera_code"], "CAM_IN_01")
            self.assertEqual(second["reason"], "http_4xx")
            self.assertEqual(second["http_status"], 422)

            # reason='expired_ttl' được giữ đúng cho đúng bản ghi.
            expired = [row for row in rows if row["reason"] == "expired_ttl"]
            self.assertEqual([row["event_uuid"] for row in expired], ["evt-1"])

    def test_collect_dead_letters_tolerates_malformed_payload(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = _create_db(tmpdir, "edge_offline_alpr_cam_in_01.db")
            conn = sqlite3.connect(db_path)
            try:
                conn.execute(
                    "INSERT INTO offline_camera_events_dead_letter "
                    "(payload_json, created_at, http_status, error_preview, reason, failed_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    ("not-json{{{", "2026-12-19T10:00:00", None, "", "expired_ttl", "2026-12-19T10:05:00"),
                )
                conn.commit()
            finally:
                conn.close()

            rows = review.collect_dead_letters([str(db_path)])

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["camera_code"], "cam_in_01")
            self.assertEqual(rows[0]["reason"], "expired_ttl")
            self.assertIsNone(rows[0]["http_status"])
            self.assertIsNone(rows[0]["event_uuid"])
            self.assertIsNone(rows[0]["detected_plate"])
            self.assertIsNone(rows[0]["snapshot_path"])

    def test_collect_dead_letters_skips_missing_table_and_corrupt_db_with_warning(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            good = _create_db(tmpdir, "edge_offline_alpr_cam_in_01.db", [_row(event_uuid="evt-good")])
            no_table = _create_db(tmpdir, "edge_offline_alpr_cam_out_01.db", with_dead_letter_table=False)
            broken = Path(tmpdir) / "edge_offline_alpr_broken.db"
            broken.write_bytes(b"this is not a sqlite database")

            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                rows = review.collect_dead_letters([str(good), str(no_table), str(broken)])

            self.assertEqual([row["event_uuid"] for row in rows], ["evt-good"])
            err = stderr.getvalue()
            self.assertIn("edge_offline_alpr_cam_out_01.db", err)
            self.assertIn("offline_camera_events_dead_letter", err)
            self.assertIn("edge_offline_alpr_broken.db", err)

    def test_collect_dead_letters_reads_idle_wal_db_without_creating_sidecars(self):
        """Pipeline thực tế dùng WAL: DB đã đóng phải đọc được mà không sinh -wal/-shm mới."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = Path(tmpdir) / "edge_offline_alpr_cam_in_01.db"
            conn = sqlite3.connect(db_path)
            try:
                conn.execute("PRAGMA journal_mode=WAL;")
                conn.execute(DEAD_LETTER_DDL)
                row = _row(event_uuid="evt-wal-idle", failed_at="2026-12-19T10:05:00")
                conn.execute(
                    "INSERT INTO offline_camera_events_dead_letter "
                    "(payload_json, created_at, http_status, error_preview, reason, failed_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (row["payload_json"], row["created_at"], row["http_status"], row["error_preview"], row["reason"], row["failed_at"]),
                )
                conn.commit()
            finally:
                conn.close()

            self.assertEqual(sorted(path.name for path in Path(tmpdir).iterdir()), [db_path.name])

            rows = review.collect_dead_letters([str(db_path)])

            self.assertEqual([row["event_uuid"] for row in rows], ["evt-wal-idle"])
            self.assertEqual(
                sorted(path.name for path in Path(tmpdir).iterdir()),
                [db_path.name],
                "Đọc DB WAL đã đóng không được tạo -wal/-shm mới",
            )

    def test_collect_dead_letters_reads_uncheckpointed_wal_rows_while_writer_open(self):
        """Khi camera service đang mở DB, phải thấy cả bản ghi mới nhất trong -wal và không tạo thêm file."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = Path(tmpdir) / "edge_offline_alpr_cam_in_01.db"
            writer = sqlite3.connect(db_path)
            try:
                writer.execute("PRAGMA journal_mode=WAL;")
                writer.execute(DEAD_LETTER_DDL)
                for row in (
                    _row(event_uuid="evt-wal-old", failed_at="2026-12-19T10:05:00"),
                    _row(event_uuid="evt-wal-live", failed_at="2026-12-19T10:06:00"),
                ):
                    writer.execute(
                        "INSERT INTO offline_camera_events_dead_letter "
                        "(payload_json, created_at, http_status, error_preview, reason, failed_at) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (row["payload_json"], row["created_at"], row["http_status"], row["error_preview"], row["reason"], row["failed_at"]),
                    )
                writer.commit()

                before = sorted(path.name for path in Path(tmpdir).iterdir())
                self.assertIn("edge_offline_alpr_cam_in_01.db-wal", before)

                rows = review.collect_dead_letters([str(db_path)])

                self.assertEqual([row["event_uuid"] for row in rows], ["evt-wal-old", "evt-wal-live"])
                self.assertEqual(
                    sorted(path.name for path in Path(tmpdir).iterdir()),
                    before,
                    "Đọc DB WAL đang mở không được tạo thêm sidecar",
                )
                remaining = writer.execute("SELECT COUNT(*) FROM offline_camera_events_dead_letter").fetchone()[0]
                self.assertEqual(remaining, 2, "CLI không được xoá bản ghi khỏi dead-letter")
            finally:
                writer.close()

    def test_collect_dead_letters_filters_by_camera_and_since(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_in = _create_db(
                tmpdir,
                "edge_offline_alpr_cam_in_01.db",
                [
                    _row(event_uuid="in-old", failed_at="2026-12-19T09:00:00"),
                    _row(event_uuid="in-new", failed_at="2026-12-19T11:00:00"),
                ],
            )
            db_out = _create_db(
                tmpdir,
                "edge_offline_alpr_cam_out_01.db",
                [
                    _row(event_uuid="out-1", plate="75B99999", failed_at="2026-12-19T10:30:00", gate_type="out"),
                ],
            )

            by_camera = review.collect_dead_letters([str(db_in), str(db_out)], camera="CAM_OUT_01")
            self.assertEqual([row["event_uuid"] for row in by_camera], ["out-1"])
            self.assertEqual(by_camera[0]["camera_code"], "cam_out_01")

            since_naive = review.collect_dead_letters([str(db_in), str(db_out)], since=datetime(2026, 12, 19, 10, 0))
            self.assertEqual([row["event_uuid"] for row in since_naive], ["out-1", "in-new"])

            # --since có timezone: so sánh theo cùng múi giờ địa phương của máy.
            since_aware = review.collect_dead_letters(
                [str(db_in), str(db_out)],
                since=datetime(2026, 12, 19, 10, 0).astimezone(),
            )
            self.assertEqual([row["event_uuid"] for row in since_aware], ["out-1", "in-new"])

            both = review.collect_dead_letters(
                [str(db_in), str(db_out)],
                camera="cam_in_01",
                since=datetime(2026, 12, 19, 10, 0),
            )
            self.assertEqual([row["event_uuid"] for row in both], ["in-new"])

    def test_main_json_output_is_read_only_and_never_opens_network(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = _create_db(
                tmpdir,
                "edge_offline_alpr_cam_in_01.db",
                [_row(event_uuid="evt-json", event_time="2026-12-19T10:00:00", failed_at="2026-12-19T10:05:00")],
            )
            # DB khác không đúng mẫu edge_offline_alpr_*.db phải bị bỏ qua.
            _create_db(tmpdir, "unrelated_queue.db", [_row(event_uuid="evt-unrelated")])
            # File phụ của SQLite (nếu có) không phải DB cần đọc.
            (Path(tmpdir) / "edge_offline_alpr_cam_in_01.db-wal").write_bytes(b"")

            before_bytes = db_path.read_bytes()
            before_listing = sorted(path.name for path in Path(tmpdir).iterdir())

            stdout = io.StringIO()
            stderr = io.StringIO()
            with patch.object(socket.socket, "connect", side_effect=AssertionError("CLI không được mở kết nối mạng")), \
                 patch.object(socket, "create_connection", side_effect=AssertionError("CLI không được mở kết nối mạng")), \
                 contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                rc = review.main(["--dir", tmpdir, "--format", "json"])

            self.assertEqual(rc, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual([row["event_uuid"] for row in payload], ["evt-json"])
            self.assertEqual(set(payload[0].keys()), set(review.COLUMNS))
            self.assertEqual(payload[0]["detected_plate"], "75B12345")
            self.assertEqual(payload[0]["http_status"], 400)
            self.assertEqual(payload[0]["snapshot_path"], "snapshots/2026/12/19/a.jpg")

            self.assertEqual(db_path.read_bytes(), before_bytes, "CLI không được sửa nội dung DB dead-letter")
            self.assertEqual(sorted(path.name for path in Path(tmpdir).iterdir()), before_listing)

    def test_main_csv_output_has_header_and_rows(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            _create_db(
                tmpdir,
                "edge_offline_alpr_cam_in_01.db",
                [
                    _row(event_uuid="evt-1", plate="75B11111", failed_at="2026-12-19T10:05:00", reason="expired_ttl", http_status=400),
                    _row(event_uuid="evt-2", plate="75B22222", failed_at="2026-12-19T10:06:00", reason="http_4xx", http_status=422),
                ],
            )

            rc, stdout, _stderr = _run_main(["--dir", tmpdir, "--format", "csv"])

            self.assertEqual(rc, 0)
            lines = stdout.splitlines()
            self.assertEqual(lines[0], ",".join(review.COLUMNS))
            parsed = list(csv.DictReader(io.StringIO(stdout)))
            self.assertEqual(len(parsed), 2)
            self.assertEqual([row["event_uuid"] for row in parsed], ["evt-1", "evt-2"])
            self.assertEqual(parsed[0]["reason"], "expired_ttl")
            self.assertEqual(parsed[0]["http_status"], "400")
            self.assertEqual(parsed[0]["detected_plate"], "75B11111")
            self.assertEqual(parsed[1]["reason"], "http_4xx")

    def test_main_empty_directory_outputs_valid_empty_result(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            rc, stdout, stderr = _run_main(["--dir", tmpdir, "--format", "json"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(stdout), [])
            self.assertIn("edge_offline_alpr_*.db", stderr)

            rc, stdout, _stderr = _run_main(["--dir", tmpdir, "--format", "csv"])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout.splitlines(), [",".join(review.COLUMNS)])

            missing_dir = os.path.join(tmpdir, "khong_ton_tai")
            rc, stdout, stderr = _run_main(["--dir", missing_dir, "--format", "json"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(stdout), [])
            self.assertIn(missing_dir, stderr)

    def test_main_out_writes_json_and_csv_files(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            _create_db(
                tmpdir,
                "edge_offline_alpr_cam_in_01.db",
                [_row(event_uuid="evt-out", plate="75B33333", failed_at="2026-12-19T10:05:00")],
            )
            out_json = os.path.join(tmpdir, "reports", "dead_letters.json")
            out_csv = os.path.join(tmpdir, "reports", "dead_letters.csv")

            rc, stdout, _stderr = _run_main(["--dir", tmpdir, "--format", "json", "--out", out_json])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout, "")
            data = json.loads(Path(out_json).read_text(encoding="utf-8"))
            self.assertEqual([row["event_uuid"] for row in data], ["evt-out"])
            self.assertEqual(data[0]["detected_plate"], "75B33333")

            rc, stdout, _stderr = _run_main(["--dir", tmpdir, "--format", "csv", "--out", out_csv])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout, "")
            csv_text = Path(out_csv).read_text(encoding="utf-8")
            self.assertEqual(csv_text.splitlines()[0], ",".join(review.COLUMNS))
            self.assertIn("evt-out", csv_text)
            self.assertIn("75B33333", csv_text)

    def test_main_camera_and_since_filters(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            _create_db(
                tmpdir,
                "edge_offline_alpr_cam_in_01.db",
                [
                    _row(event_uuid="in-old", failed_at="2026-12-19T09:00:00"),
                    _row(event_uuid="in-new", failed_at="2026-12-19T11:00:00"),
                ],
            )
            _create_db(
                tmpdir,
                "edge_offline_alpr_cam_out_01.db",
                [_row(event_uuid="out-1", failed_at="2026-12-19T10:30:00", gate_type="out")],
            )

            rc, stdout, _stderr = _run_main(["--dir", tmpdir, "--camera", "CAM_OUT_01", "--format", "json"])
            self.assertEqual(rc, 0)
            self.assertEqual([row["event_uuid"] for row in json.loads(stdout)], ["out-1"])

            rc, stdout, _stderr = _run_main(["--dir", tmpdir, "--since", "2026-12-19T10:00:00", "--format", "json"])
            self.assertEqual(rc, 0)
            self.assertEqual([row["event_uuid"] for row in json.loads(stdout)], ["out-1", "in-new"])

    def test_main_rejects_invalid_since(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as ctx:
                review.main(["--dir", ".", "--since", "not-a-date"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("--since", stderr.getvalue())

    def test_main_skips_db_without_dead_letter_table_with_warning(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            _create_db(tmpdir, "edge_offline_alpr_cam_in_01.db", [_row(event_uuid="evt-good")])
            _create_db(tmpdir, "edge_offline_alpr_cam_out_01.db", with_dead_letter_table=False)

            rc, stdout, stderr = _run_main(["--dir", tmpdir, "--format", "json"])

            self.assertEqual(rc, 0)
            self.assertEqual([row["event_uuid"] for row in json.loads(stdout)], ["evt-good"])
            self.assertIn("edge_offline_alpr_cam_out_01.db", stderr)
            self.assertIn("offline_camera_events_dead_letter", stderr)


if __name__ == "__main__":
    unittest.main()
