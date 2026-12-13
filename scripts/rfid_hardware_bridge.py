#!/usr/bin/env python3
"""
RFID HARDWARE BRIDGE - BẾN XE HUẾ
==================================
Cầu nối trung gian giữa Đầu đọc RFID UHF (TCP/IP RJ45 hoặc Serial COM)
và Phần mềm Laravel Backend + Module USB Relay kích mở Barie.

Kiến trúc:
- ReaderDriver (abstraction) + S130LDriver (mặc định qua RFID_DRIVER=s130l)
  + PK101USerialDriver (legacy, RFID_DRIVER=pk101u)
- ReaderTransport (abstraction) + TcpTransport (mặc định — S130L bản TCP/IP RJ45)
  / SerialTransport (bản RS232/RS485) — backoff, heartbeat, timeout
- Gửi HTTP POST lên API Laravel: /api/v1/rfid/event (giữ nguyên schema & HMAC)

Giao thức Hopeland S130/S130L (0xAA frame):
    [0xAA][mtype:1B][mid:1B][len:2B big-endian][payload:len][crc16:2B big-endian]
    CRC = CRC-16/BUYPASS (đa thức 0x8005, init 0x0000) tính trên frame[1:] (bỏ byte 0xAA)
    Tag upload (Active Mode): mtype=0x12, mid=0x00
    Payload tag: EPC(var-len, 2B len prefix) | tag_pc(2B) | antenna(1B) | TLV options
    TLV pid=1 -> RSSI (1B, signed dBm)
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import json
import math
import os
import socket
import struct
import sys
import time
from typing import Dict, List, Optional, Tuple
import requests
import serial
import serial.tools.list_ports
from edge_env import load_dotenv as _load_dotenv
from edge_offline_resolver import EdgeOfflineResolver


def _configure_console_encoding() -> None:
    """Ép stdout/stderr sang UTF-8 để không crash trên console Windows cp1258/cp437."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()


@dataclass(frozen=True)
class RfidReadEvent:
    """Sự kiện đọc thẻ chuẩn hóa từ đầu đọc RFID."""

    epc: str
    rssi: Optional[float]
    raw: bytes


class ReaderDriver(ABC):
    """Giao diện chuẩn cho driver giải mã khung dữ liệu đầu đọc RFID."""

    name: str = "base"

    @abstractmethod
    def parse_bytes(self, raw_bytes: bytes) -> List[RfidReadEvent]:
        """Giải mã buffer byte thô thành danh sách RfidReadEvent."""

    def heartbeat_command(self) -> Optional[bytes]:
        """Lệnh heartbeat gửi xuống đầu đọc (None nếu đầu đọc chỉ đẩy thụ động)."""
        return None


class PK101USerialDriver(ReaderDriver):
    """Driver legacy cho đầu đọc PK-101U / RoyalRay (khung 0xA0, không có RSSI)."""

    name = "pk101u"

    def parse_bytes(self, raw_bytes: bytes) -> List[RfidReadEvent]:
        epc = parse_epc_from_raw(raw_bytes)
        if not epc:
            return []
        return [RfidReadEvent(epc=epc, rssi=None, raw=raw_bytes)]


# ---------------------------------------------------------------------------
# Hopeland S130 / S130L - giao thức khung 0xAA + CRC-16/BUYPASS
# ---------------------------------------------------------------------------

HOPELAND_FRAME_HEAD = 0xAA
HOPELAND_MT_CONFIG = 0x01
HOPELAND_MT_TAG_UPLOAD = 0x12
HOPELAND_MID_TAG_UPLOAD = 0x00
HOPELAND_MID_QUERY_READER_INFO = 0x00
HOPELAND_MT_OPERATION = 0x02
HOPELAND_MID_CONFIGURE_POWER = 0x01
HOPELAND_MID_QUERY_POWER = 0x02
HOPELAND_MID_CONFIGURE_RF_BAND = 0x03
HOPELAND_MID_QUERY_RF_BAND = 0x04
HOPELAND_MID_READ_EPC = 0x10
HOPELAND_MID_STOP = 0xFF
HOPELAND_TLV_RSSI = 1
HOPELAND_TLV_TID = 3
HOPELAND_TLV_ANTENNA = 6
HOPELAND_MAX_FRAME_PAYLOAD = 4096

# Bảng vùng tần số Hopeland (theo tài liệu giao thức S-series, đối chiếu thư viện hrp).
# LƯU Ý: KHÔNG có vùng nào trong bảng công khai phủ đúng dải hợp quy Việt Nam
# 918–923 MHz. Nhà cung cấp khẳng định máy giao VN chạy 918,4–923 MHz -> mã vùng
# thực tế phải đọc từ máy (RFID_S130L_RF_REGION) chứ không được đoán.
HOPELAND_RF_REGIONS = {
    0: ("GB1", 920.0, 925.0),
    1: ("GB2", 840.0, 845.0),
    2: ("GB3", 840.0, 845.0),
    3: ("FCC", 902.0, 928.0),
    4: ("ETSI", 866.0, 868.0),
    5: ("JP", 916.8, 920.4),
    6: ("TW", 922.25, 927.75),
    7: ("INA", 923.125, 925.125),
    8: ("RUS", 866.6, 867.4),
}

# Dải hợp quy Việt Nam cho thiết bị nhận dạng vô tuyến điện:
# 918–923 MHz, ERP <= 500 mW (mục 39 Phụ lục 2 Thông tư 46/2016/TT-BTTTT,
# sửa đổi bởi Thông tư 18/2018/TT-BTTTT, hợp nhất tại Thông tư 08/2021/TT-BTTTT).
VN_RF_BAND_MHZ = (918.0, 923.0)
VN_MAX_ERP_MW = 500.0
DEFAULT_ANTENNA_GAIN_DBI = 9.0
S130L_HARDWARE_POWER_RANGE_DBM = (7, 30)


def max_conducted_power_dbm(
    antenna_gain_dbi: float = DEFAULT_ANTENNA_GAIN_DBI,
    max_erp_mw: float = VN_MAX_ERP_MW,
) -> int:
    """Công suất phát tối đa tại đầu nối ăng-ten để không vượt ERP cho phép.

    ERP tính theo dBd, EIRP tính theo dBi: dBd = dBi - 2.15.
    Với 500 mW ERP (26.99 dBm ERP) và ăng-ten 9 dBi (6.85 dBd) -> 20 dBm conducted.
    """
    erp_dbm = 10.0 * math.log10(float(max_erp_mw))
    gain_dbd = float(antenna_gain_dbi) - 2.15
    return int(math.floor(erp_dbm - gain_dbd))


def region_covers_vn_band(region: int) -> bool:
    """True nếu dải tần của mã vùng Hopeland phủ trọn 918–923 MHz."""
    entry = HOPELAND_RF_REGIONS.get(int(region))
    if entry is None:
        return False
    _, low, high = entry
    return low <= VN_RF_BAND_MHZ[0] and high >= VN_RF_BAND_MHZ[1]


@dataclass(frozen=True)
class RfProfile:
    """Cấu hình tần số/công suất sẽ áp xuống đầu đọc trước khi đọc thẻ."""

    region: int
    power_dbm: int
    antenna_gain_dbi: float = DEFAULT_ANTENNA_GAIN_DBI
    antennas: int = 1

    @property
    def legal_power_cap_dbm(self) -> int:
        return max_conducted_power_dbm(self.antenna_gain_dbi)

    def validate(self) -> List[str]:
        """Trả về danh sách cảnh báo (rỗng = cấu hình hợp lệ)."""
        warnings: List[str] = []
        low, high = S130L_HARDWARE_POWER_RANGE_DBM
        if not low <= self.power_dbm <= high:
            raise ValueError(
                f"RFID_S130L_POWER_DBM={self.power_dbm} ngoài dải phần cứng {low}–{high} dBm."
            )
        if self.power_dbm > self.legal_power_cap_dbm:
            raise ValueError(
                f"RFID_S130L_POWER_DBM={self.power_dbm} vượt giới hạn pháp lý "
                f"{self.legal_power_cap_dbm} dBm conducted (ERP <= {VN_MAX_ERP_MW:.0f} mW "
                f"với ăng-ten {self.antenna_gain_dbi} dBi)."
            )
        if not region_covers_vn_band(self.region):
            entry = HOPELAND_RF_REGIONS.get(self.region)
            described = f"{entry[0]} {entry[1]}–{entry[2]} MHz" if entry else "không rõ"
            warnings.append(
                f"Mã vùng {self.region} ({described}) KHÔNG phủ dải hợp quy VN "
                f"{VN_RF_BAND_MHZ[0]}–{VN_RF_BAND_MHZ[1]} MHz. Phải xác nhận lại mã vùng "
                f"thực tế của máy với nhà cung cấp trước khi phát sóng."
            )
        return warnings


def build_rf_profile_commands(profile: RfProfile) -> List[Tuple[str, bytes]]:
    """Sinh chuỗi lệnh cấu hình vùng tần số + công suất (gửi ngay sau khi kết nối)."""
    commands: List[Tuple[str, bytes]] = [
        (
            "query_reader_info",
            build_hopeland_frame(HOPELAND_MT_CONFIG, HOPELAND_MID_QUERY_READER_INFO),
        ),
        (
            "query_rf_band",
            build_hopeland_frame(HOPELAND_MT_OPERATION, HOPELAND_MID_QUERY_RF_BAND),
        ),
        (
            "configure_rf_band",
            build_hopeland_frame(
                HOPELAND_MT_OPERATION,
                HOPELAND_MID_CONFIGURE_RF_BAND,
                struct.pack("B", profile.region & 0xFF),
            ),
        ),
    ]
    power_payload = b"".join(
        struct.pack(">BB", antenna, profile.power_dbm)
        for antenna in range(1, max(1, profile.antennas) + 1)
    )
    commands.append(
        (
            "configure_power",
            build_hopeland_frame(
                HOPELAND_MT_OPERATION, HOPELAND_MID_CONFIGURE_POWER, power_payload
            ),
        )
    )
    commands.append(
        (
            "query_power",
            build_hopeland_frame(HOPELAND_MT_OPERATION, HOPELAND_MID_QUERY_POWER),
        )
    )
    return commands


def load_rf_profile(env=None) -> Optional[RfProfile]:
    """Đọc cấu hình RF từ env. Trả None nếu RFID_S130L_CONFIGURE_RF != 1."""
    src = os.environ if env is None else env
    if (src.get("RFID_S130L_CONFIGURE_RF") or "0").strip() != "1":
        return None
    profile = RfProfile(
        region=int((src.get("RFID_S130L_RF_REGION") or "0").strip()),
        power_dbm=int((src.get("RFID_S130L_POWER_DBM") or "20").strip()),
        antenna_gain_dbi=float(
            (src.get("RFID_S130L_ANTENNA_GAIN_DBI") or str(DEFAULT_ANTENNA_GAIN_DBI)).strip()
        ),
        antennas=int((src.get("RFID_S130L_ANTENNAS") or "1").strip() or 1),
    )
    profile.validate()
    return profile


def rf_profile_from_config(config: Dict) -> Optional[RfProfile]:
    """Dựng RfProfile từ dict cấu hình bridge (đã parse sẵn)."""
    if not config.get("rfid_configure_rf", False):
        return None
    profile = RfProfile(
        region=int(config.get("rfid_rf_region", 0)),
        power_dbm=int(config.get("rfid_power_dbm", 20)),
        antenna_gain_dbi=float(config.get("rfid_antenna_gain_dbi", DEFAULT_ANTENNA_GAIN_DBI)),
        antennas=int(config.get("rfid_s130l_antennas", 1)),
    )
    profile.validate()
    return profile



def crc16_buydata(data: bytes, crc: int = 0x0000) -> int:
    """CRC-16/BUYPASS (poly 0x8005, init 0x0000, không reflect) dùng cho khung Hopeland."""
    for byte in data:
        crc ^= (byte << 8) & 0xFFFF
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x8005) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc & 0xFFFF


def build_hopeland_frame(mtype: int, mid: int, payload: bytes = b"") -> bytes:
    """Đóng gói 1 khung lệnh Hopeland hoàn chỉnh (đã kèm CRC)."""
    body = struct.pack(">BBH", mtype & 0xFF, mid & 0xFF, len(payload)) + payload
    return bytes([HOPELAND_FRAME_HEAD]) + body + struct.pack(">H", crc16_buydata(body))


def _decode_hopeland_tag_payload(payload: bytes) -> Optional[RfidReadEvent]:
    """Giải mã payload tag upload: EPC(var) | tag_pc(2B) | antenna(1B) | TLV options."""
    if len(payload) < 5:
        return None
    epc_len = struct.unpack(">H", payload[0:2])[0]
    if epc_len <= 0 or epc_len % 2 != 0 or len(payload) < 2 + epc_len + 3:
        return None
    epc = payload[2:2 + epc_len].hex().upper()
    cursor = 2 + epc_len + 2 + 1  # bỏ tag_pc (2B) và antenna (1B)

    rssi: Optional[float] = None
    while cursor < len(payload):
        pid = payload[cursor]
        cursor += 1
        if pid == HOPELAND_TLV_RSSI:
            if cursor >= len(payload):
                break
            raw_rssi = payload[cursor]
            cursor += 1
            rssi = float(raw_rssi - 256 if raw_rssi > 127 else raw_rssi)
        elif pid in (HOPELAND_TLV_TID,):
            if cursor + 2 > len(payload):
                break
            size = struct.unpack(">H", payload[cursor:cursor + 2])[0]
            cursor += 2 + size
        elif pid == HOPELAND_TLV_ANTENNA:
            cursor += 1
        else:
            # pid lạ: không biết kích thước -> dừng an toàn thay vì đọc rác
            break

    return RfidReadEvent(epc=epc, rssi=rssi, raw=payload)


class S130LDriver(ReaderDriver):
    """Driver cho đầu đọc Hopeland S130/S130L (UHF, khung 0xAA, có RSSI).

    Hỗ trợ cả Active Mode (đầu đọc tự đẩy khung mtype=0x12) và Answer Mode
    (bridge chủ động gửi lệnh đọc EPC liên tục).
    """

    name = "s130l"

    def __init__(self, active_mode: bool = True, antennas: int = 1):
        self.active_mode = bool(active_mode)
        self.antennas = max(1, min(4, int(antennas)))
        self._buffer = bytearray()

    def parse_bytes(self, raw_bytes: bytes) -> List[RfidReadEvent]:
        """Bóc tách buffer TCP/Serial thành các khung 0xAA hợp lệ (có kiểm tra CRC)."""
        if raw_bytes:
            self._buffer.extend(raw_bytes)

        events: List[RfidReadEvent] = []
        while True:
            start = self._buffer.find(HOPELAND_FRAME_HEAD)
            if start < 0:
                self._buffer.clear()
                break
            if start > 0:
                del self._buffer[:start]
            if len(self._buffer) < 5:
                break

            mtype, mid, payload_len = struct.unpack(">BBH", bytes(self._buffer[1:5]))
            if payload_len > HOPELAND_MAX_FRAME_PAYLOAD:
                del self._buffer[:1]
                continue

            total = 5 + payload_len + 2
            if len(self._buffer) < total:
                break

            frame = bytes(self._buffer[:total])
            del self._buffer[:total]

            expected_crc = struct.unpack(">H", frame[-2:])[0]
            if crc16_buydata(frame[1:-2]) != expected_crc:
                continue  # khung hỏng -> bỏ, không đoán EPC

            if mtype != HOPELAND_MT_TAG_UPLOAD or mid != HOPELAND_MID_TAG_UPLOAD:
                continue  # phản hồi lệnh/heartbeat, không phải sự kiện thẻ

            event = _decode_hopeland_tag_payload(frame[5:-2])
            if event is not None:
                events.append(event)

        return events

    def heartbeat_command(self) -> Optional[bytes]:
        """Lệnh khởi động đọc EPC liên tục (Active Mode) hoặc None nếu đầu đọc tự đẩy."""
        if self.active_mode:
            return None
        return build_hopeland_frame(
            HOPELAND_MT_OPERATION,
            HOPELAND_MID_READ_EPC,
            struct.pack(">BB", self.antennas, 1),
        )

    def start_command(self) -> Optional[bytes]:
        """Lệnh kích hoạt đọc liên tục gửi ngay sau khi kết nối (Answer Mode)."""
        return self.heartbeat_command()

    def stop_command(self) -> bytes:
        """Lệnh dừng đọc (gửi khi shutdown để đầu đọc ngừng phát sóng)."""
        return build_hopeland_frame(HOPELAND_MT_OPERATION, HOPELAND_MID_STOP)


def create_driver(driver_name: Optional[str] = None) -> ReaderDriver:
    """Khởi tạo ReaderDriver theo biến môi trường RFID_DRIVER (mặc định s130l)."""
    name = (driver_name or os.environ.get("RFID_DRIVER") or "s130l").strip().lower()
    if name in ("", "s130l", "s130", "hopeland", "default"):
        active = (os.environ.get("RFID_S130L_ACTIVE_MODE") or "1").strip() != "0"
        antennas = int((os.environ.get("RFID_S130L_ANTENNAS") or "1").strip() or 1)
        return S130LDriver(active_mode=active, antennas=antennas)
    if name in ("pk101u", "pk101u_serial"):
        return PK101USerialDriver()
    raise ValueError(
        f"Unsupported RFID_DRIVER '{name}'. Supported: s130l, pk101u"
    )


class ReaderTransport(ABC):
    """Giao diện lớp truyền tải vật lý (Serial / TCP)."""

    @abstractmethod
    def connect(self) -> None:
        """Mở kết nối tới đầu đọc."""

    @abstractmethod
    def read_available(self) -> bytes:
        """Đọc dữ liệu đang sẵn có (trả b'' khi timeout/chưa có dữ liệu)."""

    @abstractmethod
    def write(self, data: bytes) -> None:
        """Gửi dữ liệu xuống đầu đọc (heartbeat/command)."""

    @abstractmethod
    def close(self) -> None:
        """Đóng kết nối an toàn."""

    @property
    @abstractmethod
    def is_connected(self) -> bool:
        """Trạng thái kết nối hiện tại."""


class SerialTransport(ReaderTransport):
    """Transport qua cổng COM / USB-RS485 với reconnect backoff."""

    def __init__(
        self,
        port: str,
        baudrate: int = 57600,
        read_timeout: float = 0.1,
        backoff_initial: float = 0.5,
        backoff_max: float = 15.0,
        serial_factory=None,
    ):
        self.port = port
        self.baudrate = baudrate
        self.read_timeout = read_timeout
        self.backoff_initial = backoff_initial
        self.backoff_max = backoff_max
        self._serial_factory = serial_factory or serial.Serial
        self._conn = None

    @property
    def is_connected(self) -> bool:
        return self._conn is not None and bool(getattr(self._conn, "is_open", True))

    def connect(self) -> None:
        self.close()
        self._conn = self._serial_factory(self.port, self.baudrate, timeout=self.read_timeout)

    def read_available(self) -> bytes:
        if not self.is_connected:
            raise ConnectionError("Serial transport is not connected.")
        waiting = getattr(self._conn, "in_waiting", 0)
        if waiting > 0:
            return self._conn.read(waiting)
        return b""

    def write(self, data: bytes) -> None:
        if not self.is_connected:
            raise ConnectionError("Serial transport is not connected.")
        self._conn.write(data)
        flush_fn = getattr(self._conn, "flush", None)
        if callable(flush_fn):
            flush_fn()

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None


class TcpTransport(ReaderTransport):
    """Transport TCP/IP hỗ trợ timeout, heartbeat định kỳ và reconnect backoff."""

    def __init__(
        self,
        host: str,
        port: int,
        connect_timeout: float = 3.0,
        read_timeout: float = 0.2,
        heartbeat_interval: float = 15.0,
        backoff_initial: float = 0.5,
        backoff_max: float = 15.0,
        socket_factory=None,
    ):
        self.host = host
        self.port = int(port)
        self.connect_timeout = float(connect_timeout)
        self.read_timeout = float(read_timeout)
        self.heartbeat_interval = float(heartbeat_interval)
        self.backoff_initial = float(backoff_initial)
        self.backoff_max = float(backoff_max)
        self._socket_factory = socket_factory or socket.create_connection
        self._sock: Optional[socket.socket] = None
        self._last_heartbeat = 0.0
        self._current_backoff = self.backoff_initial

    @property
    def is_connected(self) -> bool:
        return self._sock is not None

    def connect(self) -> None:
        self.close()
        sock = self._socket_factory((self.host, self.port), timeout=self.connect_timeout)
        sock.settimeout(self.read_timeout)
        self._sock = sock
        self._last_heartbeat = time.monotonic()
        self._current_backoff = self.backoff_initial

    def next_backoff_delay(self) -> float:
        delay = self._current_backoff
        self._current_backoff = min(self.backoff_max, max(self.backoff_initial, self._current_backoff * 2.0))
        return delay

    def maybe_send_heartbeat(self, payload: Optional[bytes]) -> bool:
        if not payload or not self.is_connected or self.heartbeat_interval <= 0:
            return False
        now = time.monotonic()
        if (now - self._last_heartbeat) >= self.heartbeat_interval:
            self.write(payload)
            self._last_heartbeat = now
            return True
        return False

    def read_available(self) -> bytes:
        if self._sock is None:
            raise ConnectionError("TCP transport is not connected.")
        try:
            chunk = self._sock.recv(4096)
            if chunk == b"":
                self.close()
                raise ConnectionError("TCP peer closed connection.")
            return chunk
        except (socket.timeout, TimeoutError):
            return b""
        except OSError as exc:
            self.close()
            raise ConnectionError(f"TCP read error: {exc}") from exc

    def write(self, data: bytes) -> None:
        if self._sock is None:
            raise ConnectionError("TCP transport is not connected.")
        try:
            self._sock.sendall(data)
        except OSError as exc:
            self.close()
            raise ConnectionError(f"TCP write error: {exc}") from exc

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None


def load_bridge_config(env=None):
    """Đọc cấu hình RFID & Relay từ biến môi trường (giữ nguyên mặc định cũ nếu chưa đặt)."""
    src = os.environ if env is None else env
    raw_gate = (src.get("RFID_GATE_TYPE") or "in").strip().lower()
    gate_type = raw_gate if raw_gate in ("in", "out") else "in"
    default_reader = "RFID_OUT_01" if gate_type == "out" else "RFID_IN_01"
    default_relay_port = (src.get("RELAY_OUT_PORT") or "COM14") if gate_type == "out" else (src.get("RELAY_IN_PORT") or "COM13")

    return {
        "laravel_api_url": (src.get("LARAVEL_RFID_API_URL") or "http://127.0.0.1:8000/api/v1/rfid/event").strip(),
        "gate_type": gate_type,
        "reader_code": (src.get("RFID_READER_CODE") or default_reader).strip(),
        "gate_api_key": (src.get("GATE_DEVICE_API_KEY") or "").strip(),
        "rfid_driver": (src.get("RFID_DRIVER") or "s130l").strip().lower(),
        # S130L bản đang dùng là biến thể TCP/IP (RJ45) -> mặc định tcp.
        # Đặt RFID_TRANSPORT=serial nếu chuyển sang bản RS232/RS485.
        "rfid_transport": (src.get("RFID_TRANSPORT") or "tcp").strip().lower(),
        "rfid_com_port": (src.get("RFID_COM_PORT") or "COM3").strip(),
        "rfid_baudrate": int((src.get("RFID_BAUDRATE") or "57600").strip()),
        "rfid_tcp_host": (src.get("RFID_TCP_HOST") or "127.0.0.1").strip(),
        "rfid_tcp_port": int((src.get("RFID_TCP_PORT") or "9090").strip()),
        "rfid_connect_timeout": float((src.get("RFID_CONNECT_TIMEOUT") or "3.0").strip()),
        "rfid_read_timeout": float((src.get("RFID_READ_TIMEOUT") or "0.2").strip()),
        "rfid_heartbeat_interval": float((src.get("RFID_HEARTBEAT_INTERVAL") or "15.0").strip()),
        "rfid_backoff_initial": float((src.get("RFID_BACKOFF_INITIAL") or "0.5").strip()),
        "rfid_backoff_max": float((src.get("RFID_BACKOFF_MAX") or "15.0").strip()),
        # Cấu hình vùng tần số/công suất hợp quy VN (mặc định TẮT — bật sau khi
        # đã xác nhận mã vùng thực tế của máy với nhà cung cấp).
        "rfid_configure_rf": (src.get("RFID_S130L_CONFIGURE_RF") or "0").strip() == "1",
        "rfid_rf_region": int((src.get("RFID_S130L_RF_REGION") or "0").strip()),
        "rfid_power_dbm": int((src.get("RFID_S130L_POWER_DBM") or "20").strip()),
        "rfid_antenna_gain_dbi": float(
            (src.get("RFID_S130L_ANTENNA_GAIN_DBI") or str(DEFAULT_ANTENNA_GAIN_DBI)).strip()
        ),
        "rfid_s130l_antennas": int((src.get("RFID_S130L_ANTENNAS") or "1").strip() or 1),
        "relay_com_port": (src.get("RELAY_COM_PORT") or default_relay_port).strip(),
        "relay_baudrate": int((src.get("RELAY_BAUDRATE") or "9600").strip()),
        "relay_http_url": (
            src.get("RFID_RELAY_HTTP_URL")
            or (src.get("GATE_BARRIER_OUT_URL") if gate_type == "out" else src.get("GATE_BARRIER_IN_URL"))
            or "http://127.0.0.1:8787/barrier"
        ).strip(),
        "relay_token": (src.get("GATE_BARRIER_RELAY_TOKEN") or "").strip(),
        "offline_allow_exit": (src.get("RFID_OFFLINE_ALLOW_EXIT") or "0").strip() == "1",
        "direct_relay_fallback": (src.get("RFID_DIRECT_RELAY_FALLBACK") or "0").strip() == "1",
    }


def create_transport(config: Optional[Dict] = None) -> ReaderTransport:
    """Khởi tạo transport Serial hoặc TCP theo cấu hình (mặc định TCP cho S130L)."""
    cfg = config or _CFG
    mode = (cfg.get("rfid_transport") or "tcp").strip().lower()
    if mode == "tcp":
        return TcpTransport(
            host=cfg["rfid_tcp_host"],
            port=cfg["rfid_tcp_port"],
            connect_timeout=cfg.get("rfid_connect_timeout", 3.0),
            read_timeout=cfg.get("rfid_read_timeout", 0.2),
            heartbeat_interval=cfg.get("rfid_heartbeat_interval", 15.0),
            backoff_initial=cfg.get("rfid_backoff_initial", 0.5),
            backoff_max=cfg.get("rfid_backoff_max", 15.0),
        )
    if mode == "serial":
        return SerialTransport(
            port=cfg["rfid_com_port"],
            baudrate=cfg["rfid_baudrate"],
            read_timeout=cfg.get("rfid_read_timeout", 0.1),
            backoff_initial=cfg.get("rfid_backoff_initial", 0.5),
            backoff_max=cfg.get("rfid_backoff_max", 15.0),
        )
    raise ValueError(f"Unsupported RFID_TRANSPORT '{mode}'. Supported: serial, tcp")


_CFG = load_bridge_config()

# CẤU HÌNH HỆ THỐNG (giữ tương thích ngược cho caller/test cũ)
LARAVEL_API_URL = _CFG["laravel_api_url"]
GATE_TYPE = _CFG["gate_type"]
READER_CODE = _CFG["reader_code"]
GATE_API_KEY = _CFG["gate_api_key"]
RFID_COM_PORT = _CFG["rfid_com_port"]
RFID_BAUDRATE = _CFG["rfid_baudrate"]
RELAY_COM_PORT = _CFG["relay_com_port"]
RELAY_BAUDRATE = _CFG["relay_baudrate"]

# Lệnh bật/tắt Relay USB (LCUS-1 tiêu chuẩn)
RELAY_CMD_ON = b"\xA0\x01\x01\xA2"
RELAY_CMD_OFF = b"\xA0\x01\x00\xA1"


def auto_detect_relay_port():
    """Tự động tìm cổng COM của Relay chip CH340 hoặc USB-Serial."""
    ports = serial.tools.list_ports.comports()
    for p in ports:
        desc = (p.description or "").upper()
        hwid = (p.hwid or "").upper()
        if "CH340" in desc or "CH340" in hwid or "USB-SERIAL" in desc or "USB SERIAL" in desc:
            return p.device
    return None


def trigger_barrier_relay(port_name=None, settle_sec=0.05):
    """Kích mở Barie trực tiếp qua đúng cổng COM chỉ định (không nhảy chéo sang cổng làn đối diện)."""
    target_port = (port_name or RELAY_COM_PORT or "").strip()
    if not target_port:
        print("[RELAY ERROR] Chưa cấu hình cổng COM Relay.")
        return False
    try:
        print(f"[RELAY] Đang kích mở Barie qua cổng {target_port}...")
        with serial.Serial(target_port, RELAY_BAUDRATE, timeout=1) as ser_relay:
            ser_relay.write(RELAY_CMD_ON)
            ser_relay.flush()
            time.sleep(0.5)
            ser_relay.write(RELAY_CMD_OFF)
            ser_relay.flush()
            if settle_sec > 0:
                time.sleep(settle_sec)
        print("[RELAY] -> ĐÃ MỞ BARIE THÀNH CÔNG (Cần tự nâng 90 độ)!")
        return True
    except Exception as e:
        print(f"[RELAY ERROR] Không thể kích Relay trên {target_port}: {e}")
        return False


def trigger_via_http_relay(
    gate_type,
    reason,
    *,
    relay_url=None,
    relay_token=None,
    timeout=3.0,
    http_post=None,
):
    """Gửi lệnh mở barie qua HTTP Relay Bridge (1 chủ sở hữu cổng COM)."""
    url = (relay_url or _CFG["relay_http_url"]).strip()
    token = _CFG["relay_token"] if relay_token is None else relay_token.strip()
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = {"gate_type": gate_type, "action": "open", "reason": reason}
    post_fn = http_post or requests.post

    try:
        resp = post_fn(url, json=payload, headers=headers, timeout=timeout)
        body = resp.json() if resp.content else {}
        if resp.status_code == 200 and body.get("ack") is True:
            return True, str(body.get("port") or "http_relay")
        return False, f"HTTP {resp.status_code}: {body.get('error', '')}"
    except Exception as exc:
        return False, str(exc)


def handle_rfid_scan(
    epc_code,
    *,
    rssi: Optional[float] = None,
    config=None,
    offline_resolver=None,
    http_post=None,
    relay_trigger=None,
    stats: Optional[Dict[str, int]] = None,
):
    """Xử lý 1 lượt quét EPC: online chỉ để Laravel điều khiển barie; offline tuân thủ fail-safe."""
    cfg = config or _CFG
    gate_type = cfg["gate_type"]
    reader_code = cfg["reader_code"]
    post_fn = http_post or requests.post

    if rssi is None and stats is not None:
        stats["no_rssi_events"] = stats.get("no_rssi_events", 0) + 1
        print(f"[RFID TELEMETRY] Sự kiện không có RSSI (tổng={stats['no_rssi_events']})")

    payload = {
        "reader_code": reader_code,
        "gate_type": gate_type,
        "epc_code": epc_code,
        "antenna_id": 1,
        "rssi": rssi,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    raw_body = json.dumps(payload)
    req_headers = (
        offline_resolver._auth_headers(device_code=reader_code, raw_body=raw_body)
        if offline_resolver is not None
        else {"Content-Type": "application/json", "Accept": "application/json"}
    )

    try:
        resp = post_fn(
            cfg["laravel_api_url"],
            data=raw_body,
            headers=req_headers,
            timeout=2.0,
        )
        if resp.status_code >= 500:
            raise requests.exceptions.HTTPError(f"Server error HTTP {resp.status_code}")

        try:
            res_json = resp.json() if resp.content else {}
        except ValueError:
            res_json = {}

        if resp.status_code not in (200, 201):
            msg = res_json.get("message") or f"HTTP {resp.status_code}"
            print(f"-> [API ERROR HTTP {resp.status_code}] Không gửi được sự kiện RFID: {msg}")
            return {
                "mode": "online_error",
                "status_code": resp.status_code,
                "barrier_triggered_locally": False,
            }

        data = res_json.get("data", {}) if isinstance(res_json, dict) else {}
        plate = data.get("plate_number", "UNKNOWN") if isinstance(data, dict) else "UNKNOWN"
        print(f"-> Laravel API phản hồi [HTTP {resp.status_code}] ({res_json.get('action', '')}): {res_json.get('message', '')}")
        if plate != "UNKNOWN":
            print(f"-> Biển số [{plate}] — quyền mở barie do Laravel GateBarrierService quyết định.")
        else:
            print(f"-> CẢNH BÁO: Thẻ {epc_code} chưa được gán cho xe nào trong hệ thống!")

        return {
            "mode": "online",
            "status_code": resp.status_code,
            "plate_number": plate,
            "barrier_triggered_locally": False,
        }
    except requests.exceptions.RequestException as api_err:
        print(f"-> [MẤT MẠNG / LỖI SERVER] Kích hoạt cơ chế ngoại tuyến (Offline Edge Resolver): {api_err}")
        if gate_type == "out" and not cfg.get("offline_allow_exit", False):
            print("-> [OFFLINE EXIT HOLD] Không tự mở làn RA khi mất mạng — chờ trực ban xử lý thủ công.")
            return {
                "mode": "offline_exit_hold",
                "barrier_triggered_locally": False,
            }

        if offline_resolver is None:
            return {"mode": "offline_deny", "barrier_triggered_locally": False}

        offline_res = offline_resolver.resolve_offline(
            epc_code=epc_code,
            gate_type=gate_type,
            device_code=reader_code,
        )
        print(f"-> {offline_res.get('message')}")
        if offline_res.get("action") == "OPEN_BARRIER":
            reason = f"Offline RFID whitelist ({epc_code})"
            if relay_trigger is not None:
                ok, detail = relay_trigger(gate_type, reason)
            else:
                ok, detail = trigger_via_http_relay(
                    gate_type,
                    reason,
                    relay_url=cfg.get("relay_http_url"),
                    relay_token=cfg.get("relay_token"),
                )
                if not ok and cfg.get("direct_relay_fallback", False):
                    ok = trigger_barrier_relay(cfg.get("relay_com_port"))
                    detail = cfg.get("relay_com_port") if ok else detail
            return {
                "mode": "offline_open",
                "barrier_triggered_locally": bool(ok),
                "detail": detail,
            }

        return {
            "mode": "offline_deny",
            "barrier_triggered_locally": False,
        }


def parse_epc_from_raw(raw_bytes):
    """
    Trích xuất mã EPC từ gói tin nhị phân của đầu đọc PK-101U / RoyalRay.
    Định dạng gói tin: [Header: A0] [Length] [Address] [Command] [Data/EPC] [Checksum]
    """
    hex_str = raw_bytes.hex().upper()
    # Nếu gói tin dạng text đơn giản kết thúc bằng newline:
    text_data = raw_bytes.decode("ascii", errors="ignore").strip()
    if text_data.startswith("E2") and len(text_data) >= 16:
        return text_data

    # Nếu là gói tin chuẩn giao thức RoyalRay/Pegasus:
    if len(raw_bytes) >= 12 and raw_bytes[0] == 0xA0:
        # Trích xuất phần dữ liệu EPC (thường bắt đầu từ byte thứ 4 hoặc 5)
        epc_bytes = raw_bytes[4:-1]
        return epc_bytes.hex().upper()

    # Dự phòng: tìm chuỗi hex bắt đầu bằng tiền tố E2 (chuẩn EPC Gen 2)
    idx = hex_str.find("E2")
    if idx != -1 and len(hex_str) >= idx + 24:
        return hex_str[idx:idx + 24]

    return None


def apply_rf_profile(transport, config=None, env=None) -> bool:
    """Áp cấu hình vùng tần số + công suất xuống đầu đọc (nếu được bật).

    Trả True nếu đã gửi lệnh cấu hình, False nếu bỏ qua (RFID_S130L_CONFIGURE_RF != 1).
    Không bao giờ raise: lỗi cấu hình RF chỉ cảnh báo, không được làm sập bridge.
    """
    try:
        profile = rf_profile_from_config(config) if config is not None else load_rf_profile(env)
    except ValueError as exc:
        print(f"[RF CONFIG ERROR] {exc}")
        print("[RF CONFIG] Bỏ qua cấu hình RF — đầu đọc giữ nguyên thiết lập hiện tại.")
        return False

    if profile is None:
        return False

    print("-" * 65)
    print("[RF CONFIG] Áp cấu hình tần số/công suất hợp quy Việt Nam:")
    print(f"  • Vùng tần số     : {profile.region} ({HOPELAND_RF_REGIONS.get(profile.region, ('?', 0, 0))[0]})")
    print(f"  • Công suất       : {profile.power_dbm} dBm conducted")
    print(f"  • Ăng-ten         : {profile.antennas} cổng, gain {profile.antenna_gain_dbi} dBi")
    print(f"  • Trần pháp lý    : {profile.legal_power_cap_dbm} dBm (ERP <= {VN_MAX_ERP_MW:.0f} mW)")
    for warning in profile.validate():
        print(f"  [WARN] {warning}")

    for name, frame in build_rf_profile_commands(profile):
        try:
            transport.write(frame)
            print(f"  -> {name}: {frame.hex().upper()}")
        except Exception as exc:
            print(f"  [WARN] Không gửi được lệnh {name}: {exc}")
            return False
    print("-" * 65)
    return True


def main():
    dotenv_source = _load_dotenv()
    cfg = load_bridge_config()
    driver = create_driver(cfg["rfid_driver"])
    transport = create_transport(cfg)
    stats: Dict[str, int] = {"no_rssi_events": 0}

    print("=" * 65)
    print("  HỆ THỐNG KIỂM SOÁT CỔNG BẾN XE HUẾ - RFID BRIDGE")
    print("=" * 65)
    print(f"• Cấu hình .env: {dotenv_source or 'không tìm thấy (chỉ dùng biến môi trường)'}")
    print(f"• API Backend : {cfg['laravel_api_url']}")
    print(f"• Làn kiểm soát: {cfg['gate_type'].upper()} | Mã đầu đọc: {cfg['reader_code']}")
    print(f"• Driver / Trans: {driver.name} / {cfg['rfid_transport']}")
    if cfg["rfid_transport"] == "tcp":
        print(f"• TCP Endpoint : {cfg['rfid_tcp_host']}:{cfg['rfid_tcp_port']}")
    else:
        print(f"• Cổng RFID    : {cfg['rfid_com_port']} ({cfg['rfid_baudrate']} bps)")
    print(f"• Cổng Relay   : {cfg['relay_com_port']}")
    print(f"• Gate API Key : {'đã cấu hình' if cfg['gate_api_key'] else 'TRỐNG -> backend sẽ trả 401'}")
    print("-" * 65)

    try:
        transport.connect()
        print("[SUCCESS] Đã kết nối thành công đầu đọc RFID!")
    except Exception as e:
        print(f"[ERROR] Không thể kết nối đầu đọc RFID: {e}")
        return

    start_cmd = getattr(driver, "start_command", None)
    if callable(start_cmd):
        cmd = start_cmd()
        if cmd:
            try:
                transport.write(cmd)
                print(f"[INIT] Đã gửi lệnh khởi động đọc EPC ({cmd.hex().upper()}).")
            except Exception as e:
                print(f"[WARN] Không gửi được lệnh khởi động đọc: {e}")

    apply_rf_profile(transport, cfg)

    print("\n[READY] Đang chờ xe chạy qua quét thẻ... (Bấm Ctrl+C để dừng)\n")

    last_scan_time: Dict[str, float] = {}
    offline_resolver = EdgeOfflineResolver()
    server_base = cfg["laravel_api_url"].split("/api/v1/")[0]
    ok, msg = offline_resolver.update_whitelist_from_server(server_base)
    print(f"[OFFLINE CACHE] {msg}")
    offline_resolver.start_background_sync(
        server_base_url=server_base,
        sync_interval=30.0,
        whitelist_interval=900.0,
    )

    backoff_delay = cfg["rfid_backoff_initial"]

    while True:
        try:
            if not transport.is_connected:
                transport.connect()
                backoff_delay = cfg["rfid_backoff_initial"]
                print("[RECONNECT] Đã khôi phục kết nối đầu đọc RFID.")
                start_cmd = getattr(driver, "start_command", None)
                if callable(start_cmd):
                    cmd = start_cmd()
                    if cmd:
                        transport.write(cmd)
                # Đầu đọc có thể bị reset cấu hình RF khi mất nguồn -> áp lại.
                apply_rf_profile(transport, cfg)

            if isinstance(transport, TcpTransport):
                transport.maybe_send_heartbeat(driver.heartbeat_command())

            raw_data = transport.read_available()
            if raw_data:
                for ev in driver.parse_bytes(raw_data):
                    now = time.time()
                    if ev.epc in last_scan_time and (now - last_scan_time[ev.epc]) < 5:
                        continue
                    last_scan_time[ev.epc] = now

                    print(f"[{time.strftime('%H:%M:%S')}] [RFID SCAN] Bắt được tem chip EPC: {ev.epc} (rssi={ev.rssi})")
                    handle_rfid_scan(
                        ev.epc,
                        rssi=ev.rssi,
                        config=cfg,
                        offline_resolver=offline_resolver,
                        stats=stats,
                    )

            time.sleep(0.05)

        except KeyboardInterrupt:
            print("\n[STOP] Đã dừng chương trình lắng nghe RFID.")
            break
        except Exception as e:
            print(f"[RECONNECT WAIT {backoff_delay:.1f}s] Mất kết nối đầu đọc: {e}")
            transport.close()
            time.sleep(backoff_delay)
            backoff_delay = min(cfg["rfid_backoff_max"], backoff_delay * 2.0)

    offline_resolver.stop_background_sync()
    stop_cmd = getattr(driver, "stop_command", None)
    if callable(stop_cmd) and transport.is_connected:
        try:
            transport.write(stop_cmd())
        except Exception:
            pass
    transport.close()


if __name__ == "__main__":
    main()
