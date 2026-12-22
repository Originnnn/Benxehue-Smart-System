#!/usr/bin/env python3
"""
TCP RFID Reader Simulator for testing TcpTransport + ReaderDriver
without physical hardware.

Hỗ trợ 2 định dạng khung:
- Hopeland S130/S130L (0xAA + CRC-16/BUYPASS) - mặc định, khớp phần cứng thực tế
- PK-101U / RoyalRay legacy (0xA0) - giữ để test driver cũ
"""

import argparse
import socket
import struct
import sys
import threading
import time
from typing import Callable, List, Optional


def _configure_console_encoding() -> None:
    """Ép console Windows (cp1258) sang UTF-8 để không vỡ tiếng Việt khi in log."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()


def crc16_buydata(data: bytes, crc: int = 0x0000) -> int:
    """CRC-16/BUYPASS (poly 0x8005, init 0x0000) - chuẩn khung Hopeland."""
    for byte in data:
        crc ^= (byte << 8) & 0xFFFF
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x8005) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc & 0xFFFF


def build_hopeland_frame(mtype: int, mid: int, payload: bytes = b"") -> bytes:
    """Đóng gói khung Hopeland: 0xAA | mtype | mid | len(2B BE) | payload | crc16(2B BE)."""
    body = struct.pack(">BBH", mtype & 0xFF, mid & 0xFF, len(payload)) + payload
    return bytes([0xAA]) + body + struct.pack(">H", crc16_buydata(body))


def build_s130l_tag_frame(
    epc_hex: str,
    rssi: Optional[int] = -55,
    antenna: int = 1,
    tag_pc: int = 0x3000,
    tid_hex: Optional[str] = None,
    rssi_pid: int = 0x11,
) -> bytes:
    """Sinh khung tag upload thật của Hopeland S130/S130L (mtype=0x12, mid=0x00).

    Payload: EPC(var-len, 2B len prefix) | tag_pc(2B) | antenna(1B) | TLV options
    Theo Tag_Model.Init6C (Hopeland SDK v4.50):
    - TLV pid=0x11 (mặc định): 1B signed dBm trực tiếp (vd. -55 -> 0xC9)
    - TLV pid=0x01: 1B unsigned Impinj floating-point RSSI (vd. 50 -> -66.94 dBm)
    - TLV pid=0x03: TID (2B len + data)
    """
    epc_bytes = bytes.fromhex(epc_hex)
    payload = struct.pack(">H", len(epc_bytes)) + epc_bytes
    payload += struct.pack(">H", tag_pc)
    payload += bytes([antenna & 0xFF])
    if rssi is not None:
        payload += bytes([rssi_pid & 0xFF, rssi & 0xFF])
    if tid_hex:
        tid_bytes = bytes.fromhex(tid_hex)
        payload += bytes([3]) + struct.pack(">H", len(tid_bytes)) + tid_bytes
    return build_hopeland_frame(0x12, 0x00, payload)


def build_a0_frame(epc_hex: str) -> bytes:
    """Khung legacy PK-101U / RoyalRay (0xA0)."""
    epc_bytes = bytes.fromhex(epc_hex)
    length = len(epc_bytes) + 3
    return bytes([0xA0, length, 0x01, 0x89]) + epc_bytes + bytes([0x55])


# Mã vùng Hopeland mà simulator giả lập (18 = VIE 920–923 MHz, hợp quy VN 918–923 MHz).
SIM_RF_REGION = 18
SIM_POWER_DBM = 20


def build_s130l_command_response(
    frame: bytes,
    region: int = SIM_RF_REGION,
    power_dbm: int = SIM_POWER_DBM,
    antennas: int = 1,
) -> Optional[bytes]:
    """Sinh khung phản hồi cho 1 lệnh Hopeland (mô phỏng đầu đọc thật).

    Trả None nếu lệnh không cần phản hồi (vd. lệnh đọc EPC liên tục).
    """
    if len(frame) < 5 or frame[0] != 0xAA:
        return None
    mtype, mid = frame[1], frame[2]
    payload_len = struct.unpack(">H", frame[3:5])[0]
    payload = frame[5:5 + payload_len]

    if mtype == 0x01 and mid == 0x00:  # query reader information
        info = b"\x01\x02\x03\x04" + b"HOPELAND-S130L-SIM"
        return build_hopeland_frame(0x01, 0x00, info)

    if mtype == 0x02 and mid == 0x04:  # query RF band
        return build_hopeland_frame(0x02, 0x04, bytes([region & 0xFF]))

    if mtype == 0x02 and mid == 0x03:  # configure RF band -> ack 0x00
        return build_hopeland_frame(0x02, 0x03, b"\x00")

    if mtype == 0x02 and mid == 0x02:  # query power
        body = b"".join(
            bytes([ant, power_dbm & 0xFF]) for ant in range(1, max(1, antennas) + 1)
        )
        return build_hopeland_frame(0x02, 0x02, body)

    if mtype == 0x02 and mid == 0x01:  # configure power -> ack 0x00
        return build_hopeland_frame(0x02, 0x01, b"\x00")

    if mtype == 0x02 and mid == 0xFF:  # stop -> ack 0x00
        return build_hopeland_frame(0x02, 0xFF, b"\x00")

    return None


def serve_s130l_commands(
    conn: socket.socket,
    epc_hex: str,
    rssi: int = -55,
    interval: float = 1.0,
    region: int = SIM_RF_REGION,
    power_dbm: int = SIM_POWER_DBM,
) -> None:
    """Vòng lặp mô phỏng: trả lời lệnh cấu hình + tự đẩy khung tag upload định kỳ."""
    conn.settimeout(0.2)
    buffer = bytearray()
    last_tag = 0.0
    while True:
        try:
            chunk = conn.recv(4096)
        except (socket.timeout, TimeoutError):
            chunk = None
        except OSError:
            return
        if chunk == b"":
            return  # peer đã đóng kết nối
        if chunk:
            buffer.extend(chunk)
            while True:
                start = buffer.find(b"\xAA")
                if start < 0 or len(buffer) < start + 5:
                    break
                payload_len = struct.unpack(">H", bytes(buffer[start + 3:start + 5]))[0]
                total = 5 + payload_len + 2
                if len(buffer) < start + total:
                    break
                frame = bytes(buffer[start:start + total])
                del buffer[:start + total]
                response = build_s130l_command_response(frame, region=region, power_dbm=power_dbm)
                if response:
                    try:
                        conn.sendall(response)
                    except OSError:
                        return

        now = time.monotonic()
        if now - last_tag >= interval:
            last_tag = now
            try:
                conn.sendall(build_s130l_tag_frame(epc_hex, rssi=rssi))
            except OSError:
                return



class RfidTcpSimulatorServer:
    """Lightweight threaded TCP server simulating an RFID reader."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 0,
        on_client: Optional[Callable[[socket.socket, int], None]] = None,
    ):
        self.host = host
        self.port = port
        self._on_client = on_client
        self._sock: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.connection_count = 0
        self.received_heartbeats: List[bytes] = []

    def start(self) -> int:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(5)
        self._sock.settimeout(0.2)
        self.port = self._sock.getsockname()[1]

        self._thread = threading.Thread(target=self._serve_loop, daemon=True)
        self._thread.start()
        return self.port

    def _serve_loop(self) -> None:
        while not self._stop_event.is_set() and self._sock is not None:
            try:
                conn, _addr = self._sock.accept()
            except (socket.timeout, TimeoutError):
                continue
            except OSError:
                break

            self.connection_count += 1
            conn_idx = self.connection_count
            try:
                if self._on_client is not None:
                    self._on_client(conn, conn_idx)
            finally:
                try:
                    conn.close()
                except OSError:
                    pass

    def stop(self) -> None:
        self._stop_event.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if self._thread is not None:
            self._thread.join(timeout=2.0)


def _cli_main() -> None:
    parser = argparse.ArgumentParser(description="TCP RFID Reader Simulator (Hopeland S130L / PK-101U)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9090)
    parser.add_argument("--epc", default="E28011606000020428B70001")
    parser.add_argument("--interval", type=float, default=3.0)
    parser.add_argument("--rssi", type=int, default=-55, help="RSSI dBm gắn vào TLV pid=1")
    parser.add_argument(
        "--protocol",
        choices=["s130l", "pk101u"],
        default="s130l",
        help="Định dạng khung phát ra (mặc định s130l = 0xAA + CRC16)",
    )
    parser.add_argument(
        "--region",
        type=int,
        default=SIM_RF_REGION,
        help="Mã vùng RF giả lập trả về cho lệnh query_rf_band (mặc định 18 = VIE 920–923 MHz)",
    )
    parser.add_argument(
        "--power",
        type=int,
        default=SIM_POWER_DBM,
        help="Công suất dBm giả lập trả về cho lệnh query_power (mặc định 20)",
    )
    args = parser.parse_args()

    def stream_sample(conn: socket.socket, idx: int) -> None:
        print(f"[SIM] Client #{idx} connected (protocol={args.protocol})")
        if args.protocol == "s130l":
            serve_s130l_commands(
                conn,
                args.epc,
                rssi=args.rssi,
                interval=args.interval,
                region=args.region,
                power_dbm=args.power,
            )
            return
        while True:
            try:
                conn.sendall(build_a0_frame(args.epc))
                time.sleep(args.interval)
            except OSError:
                break

    srv = RfidTcpSimulatorServer(host=args.host, port=args.port, on_client=stream_sample)
    bound_port = srv.start()
    print(f"[SIM] RFID TCP Simulator listening on {args.host}:{bound_port}")
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        srv.stop()


if __name__ == "__main__":
    _cli_main()
