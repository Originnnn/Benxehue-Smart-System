#!/usr/bin/env python3
"""
TCP RFID Reader Simulator for testing TcpTransport + PK101USerialDriver
without physical hardware (sample A0/ASCII frames, corrupted frames, disconnect/reconnect).
"""

import argparse
import socket
import threading
import time
from typing import Callable, List, Optional


def build_a0_frame(epc_hex: str) -> bytes:
    epc_bytes = bytes.fromhex(epc_hex)
    length = len(epc_bytes) + 3
    return bytes([0xA0, length, 0x01, 0x89]) + epc_bytes + bytes([0x55])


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
    parser = argparse.ArgumentParser(description="TCP RFID Reader Simulator")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=6000)
    parser.add_argument("--epc", default="E28011606000020428B70001")
    parser.add_argument("--interval", type=float, default=3.0)
    args = parser.parse_args()

    def stream_sample(conn: socket.socket, idx: int) -> None:
        print(f"[SIM] Client #{idx} connected")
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
