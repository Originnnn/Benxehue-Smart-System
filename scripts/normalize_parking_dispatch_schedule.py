#!/usr/bin/env python3
"""Chuẩn hoá 'sơ đồ chờ tài xuất bến bxpn.xlsx' thành JSON lịch điều độ.

Chạy từ gốc repo:
  python scripts/normalize_parking_dispatch_schedule.py <file.xlsx>
Kết quả: kiosk_rental/database/data/parking_slot_schedules.json
- Bỏ các dòng lỗi giờ / dòng chỉ có số TT (ghi rõ trong 'excluded').
- Giữ nhóm ô theo tên sheet; một dòng nhóm áp dụng cho một ô trống trong nhóm.
- Không tự sửa dữ liệu nguồn; mọi lỗi được báo lại để nghiệp vụ xử lý.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'kiosk_rental' / 'database' / 'data' / 'parking_slot_schedules.json'

RANGE_RE = re.compile(r'^\s*(\d{1,2})\s*h\s*(\d{0,2})\s*-\s*(\d{1,2})\s*h\s*(\d{0,2})\s*$')
DEPART_RE = re.compile(r'^\s*(\d{1,2})\s*h\s*(\d{0,2})\s*$')


def hhmm(hour: str, minute: str) -> tuple[int, int]:
    h, m = int(hour), int(minute or 0)
    if h > 24 or m > 59 or (h == 24 and m > 0):
        raise ValueError(f'{hour}h{minute}')
    return h, m


def fmt(h: int, m: int) -> str:
    return f'{h:02d}:{m:02d}'


def map_vehicle_type(label: str) -> str | None:
    s = (label or '').strip().lower()
    if not s:
        return None
    if '5-7' in s:
        return 'car'
    nums = [int(x) for x in re.findall(r'\d+', s)]
    if not nums:
        return None
    n = max(nums)
    if n <= 16:
        return 'minibus_16'
    if n <= 29:
        return 'coach_29'
    if n <= 45:
        return 'bus_45'
    return None


def main() -> int:
    if len(sys.argv) < 2:
        print('Usage: python scripts/normalize_parking_dispatch_schedule.py <file.xlsx>')
        return 1
    src = Path(sys.argv[1])
    wb = load_workbook(src, data_only=True, read_only=False)
    schedules: list[dict] = []
    excluded: list[dict] = []
    seq = 0
    for ws in wb.worksheets:
        if not re.fullmatch(r'[0-9-]+', ws.title):
            continue
        nums = [int(x) for x in ws.title.split('-')]
        for row in ws.iter_rows(min_row=2):
            tt = row[0].value
            if tt in (None, ''):
                continue
            vals = [c.value for c in row[:7]]
            if all(v in (None, '') for v in vals[1:]):
                excluded.append({'sheet': ws.title, 'row': row[0].row, 'reason': 'blank_index_row', 'tt': tt})
                continue
            time_text = str(vals[1] or '').strip()
            xe = str(vals[2] or '').strip()
            loai = str(vals[3] or '').strip()
            tuyen = str(vals[4] or '').strip()
            xb = str(vals[5] or '').strip()
            note = str(vals[6] or '').strip()
            all_day = window_start = window_end = False or None
            overnight = False
            valid = True
            reason = None
            if time_text == '24/7':
                all_day = True
            else:
                m = RANGE_RE.match(time_text)
                if not m:
                    valid = False
                    reason = 'unparsable_time_range'
                else:
                    h1, m1, h2, m2 = m.groups()
                    try:
                        h1, m1 = hhmm(h1, m1)
                        h2, m2 = hhmm(h2, m2)
                    except ValueError:
                        valid = False
                        reason = 'hour_or_minute_out_of_range'
                    else:
                        s, e = h1 * 60 + m1, h2 * 60 + m2
                        window_start, window_end = fmt(h1, m1), fmt(h2, m2)
                        if s == e:
                            all_day = True  # '5h-5h' = phủ trọn ngày
                        elif e < s:
                            overnight = True
            departure_time = None
            departure_label = None
            if xb:
                md = DEPART_RE.match(xb)
                if md:
                    try:
                        dh, dm = hhmm(md.group(1), md.group(2))
                        departure_time = fmt(dh, dm)
                    except ValueError:
                        departure_label = xb
                else:
                    departure_label = xb
            if not valid:
                excluded.append({'sheet': ws.title, 'row': row[0].row, 'reason': reason,
                                 'time_text': time_text, 'operator': xe or None})
                continue
            seq += 1
            schedules.append({
                'slot_numbers': nums,
                'slot_group': ws.title if len(nums) > 1 else None,
                'slot_number': nums[0] if len(nums) == 1 else None,
                'operator_name': xe or None,
                'route': tuyen or None,
                'seat_label': loai or None,
                'vehicle_type': map_vehicle_type(loai),
                'window_start': window_start,
                'window_end': window_end,
                'is_overnight': overnight,
                'is_all_day': all_day,
                'departure_time': departure_time,
                'departure_label': departure_label,
                'raw_departure_text': xb or None,
                'status_label': note or None,
                'time_text': time_text,
                'source_file': 'so_do_cho_tai_xuat_ben_bxpn.xlsx',
                'source_sheet': ws.title,
                'source_row': row[0].row,
                'sort_order': seq,
            })
    payload = {
        'source_file': 'so_do_cho_tai_xuat_ben_bxpn.xlsx',
        'source_sha256': hashlib.sha256(src.read_bytes()).hexdigest(),
        'generated_at': '2026-12-20',
        'source_row_count': len(schedules) + len(excluded),
        'valid_count': len(schedules),
        'excluded_count': len(excluded),
        'excluded': excluded,
        'schedules': schedules,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'Wrote {OUT} — valid={len(schedules)} excluded={len(excluded)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())