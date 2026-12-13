
import sys


def _configure_console_encoding() -> None:
    """Force UTF-8 console output so Vietnamese log lines never crash on cp1258."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


_configure_console_encoding()

import urllib.request
import re
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup

def get_all_route_ids():
    url = 'https://benxehue.vn/tuyen-xe'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            soup = BeautifulSoup(resp.read().decode('utf-8', errors='ignore'), 'html.parser')
            route_links = []
            for a in soup.find_all('a', href=True):
                m = re.search(r'/tuyen-xe/(\d+)', a['href'])
                if m:
                    route_links.append(int(m.group(1)))
            return sorted(list(set(route_links)))
    except Exception as e:
        print(f"Error fetching route list: {e}", file=sys.stderr)
        return []

def fetch_single_route(route_id):
    url = f'https://benxehue.vn/tuyen-xe/{route_id}'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            soup = BeautifulSoup(resp.read().decode('utf-8', errors='ignore'), 'html.parser')
            title = soup.title.string.strip() if soup.title else f'Tuyến {route_id}'
            # Clean title
            title = re.sub(r'\s*\|\s*Công ty cổ phần Bến xe Huế.*$', '', title)
            
            # Extract operators
            operators = []
            table = soup.find('table')
            if table:
                for tr in table.find_all('tr')[1:]:
                    cols = [c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])]
                    if len(cols) >= 4:
                        operators.append({
                            'operator_name': cols[0],
                            'phone': cols[1],
                            'departure_times': cols[2],
                            'vehicle_type': cols[3]
                        })

            # Extract vehicles / license plates
            vehicles = []
            container = soup.find(id='plate-list-container')
            if container:
                cards = container.find_all('div', recursive=False)
                for card in cards:
                    card_txt = ' '.join(card.stripped_strings)
                    # Extract plate
                    plate_match = re.search(r'([0-9]{2}[A-Z]-[0-9]{3,5}(?:\.[0-9]{2})?|[0-9]{2}[A-Z][0-9]{4,5}|[0-9]{2}[A-Z]-[0-9]{4})', card_txt)
                    if plate_match:
                        plate = plate_match.group(1).strip()
                        
                        # Match operator
                        matched_op = None
                        matched_phone = None
                        matched_type = None
                        for op in operators:
                            op_short = op['operator_name'].split()[0] if op['operator_name'] else ''
                            if op['operator_name'][:15] in card_txt or (len(op_short) > 3 and op_short in card_txt):
                                matched_op = op['operator_name']
                                matched_phone = op['phone']
                                matched_type = op['vehicle_type']
                                break
                        
                        vehicles.append({
                            'plate_number': plate,
                            'operator_name': matched_op or (operators[0]['operator_name'] if operators else 'Bến xe Huế'),
                            'phone': matched_phone or (operators[0]['phone'] if operators else '0234.3823.898'),
                            'vehicle_type': matched_type or 'coach_29',
                            'route_id': route_id,
                            'route_name': title
                        })
            
            return {
                'route_id': route_id,
                'title': title,
                'operators': operators,
                'vehicles': vehicles
            }
    except Exception as e:
        return {'route_id': route_id, 'error': str(e), 'operators': [], 'vehicles': []}

def main():
    print("=== ĐANG LẤY DANH SÁCH TUYẾN TỪ BENXEHUE.VN ===")
    route_ids = get_all_route_ids()
    print(f"Tìm thấy tổng cộng: {len(route_ids)} tuyến xe.")
    
    results = []
    all_vehicles = []
    all_operators = {}

    print("=== ĐANG CÀO DỮ LIỆU TỪNG TUYẾN (MULTI-THREADED) ===")
    with ThreadPoolExecutor(max_workers=8) as executor:
        future_to_id = {executor.submit(fetch_single_route, rid): rid for rid in route_ids}
        completed = 0
        for future in as_completed(future_to_id):
            completed += 1
            data = future.result()
            results.append(data)
            v_count = len(data.get('vehicles', []))
            op_count = len(data.get('operators', []))
            
            for v in data.get('vehicles', []):
                all_vehicles.append(v)
            for op in data.get('operators', []):
                all_operators[op['operator_name']] = op
                
            print(f"[{completed}/{len(route_ids)}] Tuyến {data['route_id']}: {op_count} nhà xe, {v_count} phương tiện - {data.get('title', '')[:50]}")

    # Deduplicate vehicles by plate_number
    unique_vehicles = {}
    for v in all_vehicles:
        plate = v['plate_number']
        if plate not in unique_vehicles:
            unique_vehicles[plate] = v

    out_dir = os.path.join('kiosk_rental', 'database', 'data')
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, 'benxehue_real_vehicles.json')
    
    summary_data = {
        'total_routes': len(results),
        'total_operators': len(all_operators),
        'total_unique_vehicles': len(unique_vehicles),
        'operators': list(all_operators.values()),
        'vehicles': list(unique_vehicles.values()),
        'routes': results
    }

    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)

    print("\n=== HOÀN TẤT THU THẬP DỮ LIỆU ===")
    print(f"Tổng số Tuyến xe: {len(results)}")
    print(f"Tổng số Đơn vị vận tải / Nhà xe: {len(all_operators)}")
    print(f"Tổng số Phương tiện / Biển số xe thực tế duy nhất: {len(unique_vehicles)}")
    print(f"Tệp lưu trữ: {out_file}")

if __name__ == '__main__':
    main()
