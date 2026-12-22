#!/usr/bin/env python3
"""
RFID ACCEPTANCE CHECK - NGHIỆM THU TẠI CHỖ ĐẦU ĐỌC HOPELAND S130L
====================================================================
Script nghiệm thu bắt buộc trước khi ký nhận hàng (xem PITFALL-EDGE-02).

Nhà cung cấp S130L KHÔNG cung cấp tài liệu giao thức thô và KHÔNG đổi trả,
nên toàn bộ bằng chứng "máy chạy đúng chức năng" phải do bên mua tự thu thập
ngay tại thời điểm nhận hàng.

Quy trình 6 bước (mỗi bước ghi PASS/FAIL + bằng chứng thô):
  1. Ping IP đầu đọc
  2. Mở TCP tới cổng 9090
  3. Hỏi thông tin thiết bị (mtype=0x01, mid=0x00)
  4. Hỏi vùng tần số (mtype=0x02, mid=0x04) -> đối chiếu 918–923 MHz
  5. Hỏi công suất (mtype=0x02, mid=0x02) -> đối chiếu trần ERP 500 mW
  6. Đọc thẻ thật: bắt khung mtype=0x12 + trích EPC & RSSI

Kết quả: in ra màn hình + ghi file JSON/Markdown làm biên bản nghiệm thu.

Cách dùng:
    python scripts/rfid_acceptance_check.py --host 192.168.1.190
    python scripts/rfid_acceptance_check.py --host 192.168.1.190 --seconds 30 --out bien-ban
"""

import argparse
import json
import os
import platform
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import rfid_hardware_bridge as bridge


def _configure_console_encoding() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()


class AcceptanceReport:
    """Thu thập kết quả từng bước nghiệm thu và xuất biên bản."""

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.started_at = datetime.now()
        self.steps = []
        self.raw_frames = []
        self.tags = []

    def add(self, name: str, passed: bool, detail: str, evidence: str = "") -> bool:
        self.steps.append(
            {
                "step": name,
                "passed": bool(passed),
                "detail": detail,
                "evidence": evidence,
            }
        )
        marker = "PASS" if passed else "FAIL"
        print(f"[{marker}] {name}: {detail}")
        if evidence:
            print(f"       Bằng chứng: {evidence}")
        return passed

    @property
    def all_passed(self) -> bool:
        return bool(self.steps) and all(step["passed"] for step in self.steps)

    def to_dict(self) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "started_at": self.started_at.isoformat(timespec="seconds"),
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "hostname": platform.node(),
            "python": platform.python_version(),
            "all_passed": self.all_passed,
            "steps": self.steps,
            "tags": self.tags,
            "raw_frames": self.raw_frames,
        }

    def to_markdown(self) -> str:
        lines = [
            "# BIÊN BẢN NGHIỆM THU ĐẦU ĐỌC RFID HOPELAND S130L",
            "",
            f"- **Thiết bị**: Hopeland S130L (TCP/IP RJ45) — `{self.host}:{self.port}`",
            f"- **Thời điểm**: {self.started_at.strftime('%d/%m/%Y %H:%M:%S')}",
            f"- **Máy nghiệm thu**: `{platform.node()}` — Python {platform.python_version()}",
            f"- **Kết luận**: {'ĐẠT — đủ điều kiện ký nhận' if self.all_passed else 'KHÔNG ĐẠT — từ chối ký nhận'}",
            "",
            "## 1. Kết quả từng bước",
            "",
            "| # | Bước kiểm tra | Kết quả | Chi tiết |",
            "| :-- | :--- | :---: | :--- |",
        ]
        for idx, step in enumerate(self.steps, start=1):
            result = "✅ ĐẠT" if step["passed"] else "❌ KHÔNG ĐẠT"
            detail = step["detail"].replace("|", "\\|")
            lines.append(f"| {idx} | {step['step']} | {result} | {detail} |")

        lines += ["", "## 2. Thẻ đọc được", ""]
        if self.tags:
            lines += ["| # | EPC | RSSI (dBm) | Số lần đọc |", "| :-- | :--- | :---: | :---: |"]
            for idx, tag in enumerate(self.tags, start=1):
                lines.append(
                    f"| {idx} | `{tag['epc']}` | {tag['rssi']} | {tag['count']} |"
                )
        else:
            lines.append("_Không đọc được thẻ nào._")

        lines += [
            "",
            "## 3. Khung dữ liệu thô (bằng chứng giao thức)",
            "",
            "Dùng để đối chiếu khi nhà cung cấp phủ nhận lỗi giao thức.",
            "",
            "```text",
        ]
        lines += self.raw_frames or ["(không có khung nào)"]
        lines += ["```", ""]
        return "\n".join(lines)


def step_ping(report: AcceptanceReport, host: str) -> bool:
    """Bước 1: ping IP đầu đọc (chỉ kiểm tra reachability lớp 3)."""
    param = "-n" if os.name == "nt" else "-c"
    try:
        proc = subprocess.run(
            ["ping", param, "2", "-w", "2000", host],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return report.add("Ping IP đầu đọc", False, f"Không chạy được lệnh ping: {exc}")

    if proc.returncode == 0:
        return report.add("Ping IP đầu đọc", True, f"{host} phản hồi ICMP")
    return report.add(
        "Ping IP đầu đọc",
        False,
        f"{host} KHÔNG phản hồi ping — kiểm tra dây mạng, IP, hoặc máy chặn ICMP",
    )


def step_tcp_connect(report: AcceptanceReport, host: str, port: int, timeout: float) -> bool:
    """Bước 2: mở TCP tới cổng dịch vụ của đầu đọc."""
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
    except OSError as exc:
        return report.add(
            "Mở TCP tới đầu đọc",
            False,
            f"Không kết nối được {host}:{port} — {exc}",
        )
    sock.close()
    return report.add("Mở TCP tới đầu đọc", True, f"Kết nối {host}:{port} thành công")


def _query(transport, frame: bytes, wait: float = 1.0) -> bytes:
    """Gửi 1 khung lệnh và gom phản hồi trong tối đa `wait` giây.

    Dùng deadline tuyệt đối: đầu đọc có thể stream khung tag upload liên tục,
    nên không được gia hạn vô hạn theo từng chunk nhận được.
    """
    transport.write(frame)
    deadline = time.monotonic() + wait
    chunks = bytearray()
    while time.monotonic() < deadline:
        try:
            chunk = transport.read_available()
        except ConnectionError:
            break
        if chunk:
            chunks.extend(chunk)
        else:
            time.sleep(0.02)
    return bytes(chunks)


def _extract_response_payload(raw: bytes, mtype: int, mid: int):
    """Tách payload của khung phản hồi khớp (mtype, mid) trong buffer thô."""
    cursor = 0
    while True:
        start = raw.find(bytes([bridge.HOPELAND_FRAME_HEAD]), cursor)
        if start < 0 or len(raw) < start + 7:
            return None
        if len(raw) < start + 5:
            return None
        r_mtype, r_mid, payload_len = int(raw[start + 1]), int(raw[start + 2]), int.from_bytes(
            raw[start + 3:start + 5], "big"
        )
        total = 5 + payload_len + 2
        if len(raw) < start + total:
            return None
        frame = raw[start:start + total]
        if bridge.crc16_buydata(frame[1:-2]) != int.from_bytes(frame[-2:], "big"):
            cursor = start + 1
            continue
        if r_mtype == mtype and r_mid == mid:
            return frame[5:-2]
        cursor = start + total


def step_reader_info(report: AcceptanceReport, transport) -> bool:
    """Bước 3: hỏi thông tin thiết bị — xác nhận đúng là đầu đọc Hopeland."""
    frame = bridge.build_hopeland_frame(
        bridge.HOPELAND_MT_CONFIG, bridge.HOPELAND_MID_QUERY_READER_INFO
    )
    raw = _query(transport, frame)
    report.raw_frames.append(f"[reader_info] TX {frame.hex().upper()} | RX {raw.hex().upper() or '(rỗng)'}")

    payload = _extract_response_payload(raw, bridge.HOPELAND_MT_CONFIG, bridge.HOPELAND_MID_QUERY_READER_INFO)
    if payload is None:
        return report.add(
            "Hỏi thông tin thiết bị",
            False,
            "Không nhận được phản hồi hợp lệ (CRC sai hoặc không phản hồi)",
            raw.hex().upper() or "(rỗng)",
        )
    return report.add(
        "Hỏi thông tin thiết bị",
        True,
        f"Nhận {len(payload)} byte thông tin thiết bị",
        payload.hex().upper(),
    )


def step_rf_band(report: AcceptanceReport, transport) -> bool:
    """Bước 4: đọc vùng tần số hiện tại và đối chiếu dải hợp quy VN."""
    frame = bridge.build_hopeland_frame(
        bridge.HOPELAND_MT_OPERATION, bridge.HOPELAND_MID_QUERY_RF_BAND
    )
    raw = _query(transport, frame)
    report.raw_frames.append(f"[query_rf_band] TX {frame.hex().upper()} | RX {raw.hex().upper() or '(rỗng)'}")

    payload = _extract_response_payload(raw, bridge.HOPELAND_MT_OPERATION, bridge.HOPELAND_MID_QUERY_RF_BAND)
    if not payload:
        return report.add(
            "Đọc vùng tần số",
            False,
            "Không đọc được mã vùng — phải hỏi nhà cung cấp cách kiểm tra",
            raw.hex().upper() or "(rỗng)",
        )

    region = payload[0]
    entry = bridge.HOPELAND_RF_REGIONS.get(region)
    described = f"{entry[0]} {entry[1]}–{entry[2]} MHz" if entry else "không rõ trong bảng công khai"
    covers = bridge.region_covers_vn_band(region)
    low, high = bridge.VN_RF_BAND_MHZ

    if covers:
        return report.add(
            "Đọc vùng tần số",
            True,
            f"Mã vùng {region} ({described}) nằm trong dải hợp quy VN {low}–{high} MHz",
            f"region={region}",
        )

    # Với máy firmware chỉ có mã vùng 3 (FCC 902–928 MHz), kiểm tra thêm tần số làm việc (02 06):
    # hợp quy nếu đã khoá Specified (mode=0) vào kênh 32..40 (918.75–922.75 MHz).
    if region == 3:
        wf_frame = bridge.build_hopeland_frame(
            bridge.HOPELAND_MT_OPERATION, bridge.HOPELAND_MID_QUERY_WORK_FREQ
        )
        wf_raw = _query(transport, wf_frame)
        report.raw_frames.append(
            f"[query_work_freq] TX {wf_frame.hex().upper()} | RX {wf_raw.hex().upper() or '(rỗng)'}"
        )
        wf_payload = _extract_response_payload(
            wf_raw, bridge.HOPELAND_MT_OPERATION, bridge.HOPELAND_MID_QUERY_WORK_FREQ
        )
        if wf_payload and len(wf_payload) >= 4:
            mode = wf_payload[0]
            ch_count = int.from_bytes(wf_payload[1:3], "big")
            channels = list(wf_payload[3:3 + ch_count])
            freqs = [bridge.fcc_channel_to_mhz(ch) for ch in channels]
            if mode == 0 and channels and all(bridge.is_vn_compliant_fcc_channel(ch) for ch in channels):
                freq_str = ", ".join(f"{f} MHz (ch {ch})" for ch, f in zip(channels, freqs))
                return report.add(
                    "Đọc vùng tần số",
                    True,
                    f"Mã vùng 3 (FCC) đã khoá kênh Specified trong dải VN {low}–{high} MHz: {freq_str}",
                    f"region=3, mode=Specified, channels={channels}",
                )
            mode_label = "Specified" if mode == 0 else "Auto"
            return report.add(
                "Đọc vùng tần số",
                False,
                f"Mã vùng 3 (FCC 902–928 MHz) đang chạy {mode_label} (kênh {channels} = {freqs} MHz), "
                f"CHƯA khoá trong dải VN {low}–{high} MHz — hãy khoá kênh Specified 32..40 (vd. 36 = 920.75 MHz)",
                f"region=3, mode={mode_label}, channels={channels}",
            )

    return report.add(
        "Đọc vùng tần số",
        False,
        f"Mã vùng {region} ({described}) KHÔNG nằm trong dải hợp quy VN {low}–{high} MHz "
        f"— hãy chuyển sang mã {bridge.HOPELAND_RF_REGION_VIE} (VIE 920–923 MHz)",
        f"region={region}",
    )


def step_power(report: AcceptanceReport, transport, antenna_gain_dbi: float) -> bool:
    """Bước 5: đọc công suất phát và đối chiếu trần ERP 500 mW."""
    frame = bridge.build_hopeland_frame(
        bridge.HOPELAND_MT_OPERATION, bridge.HOPELAND_MID_QUERY_POWER
    )
    raw = _query(transport, frame)
    report.raw_frames.append(f"[query_power] TX {frame.hex().upper()} | RX {raw.hex().upper() or '(rỗng)'}")

    payload = _extract_response_payload(raw, bridge.HOPELAND_MT_OPERATION, bridge.HOPELAND_MID_QUERY_POWER)
    if not payload:
        return report.add(
            "Đọc công suất phát",
            False,
            "Không đọc được công suất — phải kiểm tra thủ công bằng demo software",
            raw.hex().upper() or "(rỗng)",
        )

    # Payload dạng (antenna, power) lặp lại cho từng cổng ăng-ten.
    readings = []
    for idx in range(0, len(payload) - 1, 2):
        readings.append((payload[idx], payload[idx + 1]))
    if not readings:
        return report.add("Đọc công suất phát", False, f"Payload không hợp lệ: {payload.hex().upper()}")

    cap = bridge.max_conducted_power_dbm(antenna_gain_dbi)
    over = [f"ant{ant}={pwr}dBm" for ant, pwr in readings if pwr > cap]
    described = ", ".join(f"ant{ant}={pwr} dBm" for ant, pwr in readings)

    if over:
        return report.add(
            "Đọc công suất phát",
            False,
            f"{described} VƯỢT trần pháp lý {cap} dBm conducted (ERP ≤ 500 mW, "
            f"ăng-ten {antenna_gain_dbi} dBi) — phải hạ công suất trước khi vận hành",
            described,
        )
    return report.add(
        "Đọc công suất phát",
        True,
        f"{described} — nằm trong trần pháp lý {cap} dBm conducted",
        described,
    )


def step_read_tags(report: AcceptanceReport, transport, driver, seconds: float) -> bool:
    """Bước 6: đọc thẻ thật, trích EPC + RSSI, lưu khung thô."""
    print(f"\n[..] Đang đọc thẻ trong {seconds:.0f} giây — hãy đưa tem lại gần ăng-ten...\n")
    start_cmd = getattr(driver, "start_command", None)
    if callable(start_cmd):
        cmd = start_cmd()
        if cmd:
            report.raw_frames.append(f"[read_epc_start] TX {cmd.hex().upper()}")
            transport.write(cmd)

    seen = {}
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            chunk = transport.read_available()
        except ConnectionError as exc:
            report.add("Đọc thẻ thật", False, f"Mất kết nối khi đang đọc: {exc}")
            return False
        if not chunk:
            time.sleep(0.02)
            continue

        report.raw_frames.append(f"[tag_upload] RX {chunk.hex().upper()}")
        for event in driver.parse_bytes(chunk):
            entry = seen.setdefault(event.epc, {"epc": event.epc, "rssi": event.rssi, "count": 0})
            entry["count"] += 1
            if event.rssi is not None:
                entry["rssi"] = event.rssi
            print(f"  [TAG] EPC={event.epc} rssi={event.rssi}")

    report.tags = sorted(seen.values(), key=lambda item: -item["count"])
    if not report.tags:
        return report.add(
            "Đọc thẻ thật",
            False,
            f"Không đọc được thẻ nào trong {seconds:.0f}s — kiểm tra tem, khoảng cách, ăng-ten",
        )

    with_rssi = [tag for tag in report.tags if tag["rssi"] is not None]
    if not with_rssi:
        return report.add(
            "Đọc thẻ thật",
            False,
            f"Đọc được {len(report.tags)} thẻ nhưng KHÔNG có RSSI — "
            f"không dùng được cho thuật toán lọc nhiễu xuyên làn",
        )

    rssi_values = ", ".join(f"{tag['rssi']} dBm" for tag in with_rssi)
    return report.add(
        "Đọc thẻ thật",
        True,
        f"Đọc được {len(report.tags)} thẻ, {len(with_rssi)} thẻ có RSSI ({rssi_values})",
        f"{len(report.raw_frames)} khung thô đã lưu",
    )


def main() -> int:
    bridge._load_dotenv()
    parser = argparse.ArgumentParser(
        description="Nghiệm thu tại chỗ đầu đọc RFID Hopeland S130L (TCP/IP)."
    )
    parser.add_argument("--host", default=os.environ.get("RFID_TCP_HOST", "192.168.1.116"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("RFID_TCP_PORT", "9090")))
    parser.add_argument("--seconds", type=float, default=20.0, help="Thời gian đọc thẻ (giây)")
    parser.add_argument("--timeout", type=float, default=3.0, help="Timeout kết nối TCP")
    parser.add_argument(
        "--antenna-gain",
        type=float,
        default=float(os.environ.get("RFID_S130L_ANTENNA_GAIN_DBI", "9")),
        help="Gain ăng-ten (dBi) để tính trần công suất hợp pháp",
    )
    parser.add_argument("--out", default="", help="Tiền tố file biên bản (mặc định: rfid_acceptance_<timestamp>)")
    parser.add_argument("--skip-ping", action="store_true", help="Bỏ qua bước ping (máy chặn ICMP)")
    args = parser.parse_args()

    report = AcceptanceReport(args.host, args.port)

    print("=" * 70)
    print("  NGHIỆM THU TẠI CHỖ — ĐẦU ĐỌC RFID HOPELAND S130L (TCP/IP)")
    print("=" * 70)
    print(f"• Thiết bị     : {args.host}:{args.port}")
    print(f"• Ăng-ten      : {args.antenna_gain} dBi -> trần {bridge.max_conducted_power_dbm(args.antenna_gain)} dBm conducted")
    print(f"• Dải hợp quy  : {bridge.VN_RF_BAND_MHZ[0]}–{bridge.VN_RF_BAND_MHZ[1]} MHz, ERP ≤ {bridge.VN_MAX_ERP_MW:.0f} mW")
    print("-" * 70)

    if not args.skip_ping:
        step_ping(report, args.host)

    if not step_tcp_connect(report, args.host, args.port, args.timeout):
        return _finish(report, args)

    transport = bridge.TcpTransport(
        args.host, args.port, connect_timeout=args.timeout, read_timeout=0.2
    )
    # Answer Mode gửi lệnh 0x02/0x10 kích đọc EPC liên tục (đầu đọc TCP Server mặc định không tự đọc).
    driver = bridge.S130LDriver(active_mode=False)
    try:
        transport.connect()
        step_reader_info(report, transport)
        step_rf_band(report, transport)
        step_power(report, transport, args.antenna_gain)
        step_read_tags(report, transport, driver, args.seconds)
    except Exception as exc:  # noqa: BLE001 - nghiệm thu phải ghi lại mọi lỗi
        report.add("Kết nối & giao tiếp", False, f"Lỗi không mong đợi: {exc}")
    finally:
        stop_cmd = getattr(driver, "stop_command", None)
        if callable(stop_cmd) and transport.is_connected:
            try:
                transport.write(stop_cmd())
            except Exception:
                pass
        transport.close()

    return _finish(report, args)


def _finish(report: AcceptanceReport, args) -> int:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    prefix = args.out or f"rfid_acceptance_{stamp}"
    out_dir = Path(args.out).parent if args.out and Path(args.out).parent.name else Path.cwd()
    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_dir / Path(prefix).name

    json_path = base.with_suffix(".json")
    md_path = base.with_suffix(".md")
    json_path.write_text(
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    md_path.write_text(report.to_markdown(), encoding="utf-8")

    print("\n" + "=" * 70)
    if report.all_passed:
        print("  KẾT LUẬN: ĐẠT — đủ điều kiện ký nhận hàng")
    else:
        failed = [step["step"] for step in report.steps if not step["passed"]]
        print(f"  KẾT LUẬN: KHÔNG ĐẠT — {len(failed)} bước thất bại: {', '.join(failed)}")
        print("  -> Không ký nhận; gửi biên bản này cho nhà cung cấp kèm yêu cầu khắc phục.")
    print("=" * 70)
    print(f"• Biên bản JSON: {json_path}")
    print(f"• Biên bản MD  : {md_path}")
    return 0 if report.all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
