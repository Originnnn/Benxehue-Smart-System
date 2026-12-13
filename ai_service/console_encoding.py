"""
UTF-8 Console Bootstrap for Windows (cp1258 / cp1252 / cp437).

Windows console mặc định dùng code page cp1258 (Việt Nam) hoặc cp1252, không thể
mã hoá đầy đủ dấu tiếng Việt (ví dụ 'ã', 'ế', 'ạ'). Mọi lệnh `print()` chứa tiếng
Việt sẽ ném `UnicodeEncodeError` và làm sập tiến trình/log.

Module này ép `sys.stdout` / `sys.stderr` sang UTF-8 với `errors="replace"` để
log luôn in được, không bao giờ làm chết pipeline ALPR hay test suite.

Cách dùng: import module này TRƯỚC khi in bất kỳ nội dung tiếng Việt nào.

    from console_encoding import configure_console_encoding
    configure_console_encoding()
"""

import sys
from typing import Any


def configure_console_encoding() -> None:
    """Ép stdout/stderr sang UTF-8 (idempotent, an toàn khi stream bị redirect)."""
    for stream in (sys.stdout, sys.stderr):
        _reconfigure_stream(stream)


def _reconfigure_stream(stream: Any) -> None:
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is None:
        return
    try:
        reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        # Stream đã bị đóng hoặc không hỗ trợ đổi encoding (ví dụ bị wrap bởi pytest).
        pass


configure_console_encoding()
