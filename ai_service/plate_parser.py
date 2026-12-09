"""
Vietnamese License Plate Parser and Optical Correction Engine
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""

import re
from typing import Dict, List, Optional, Tuple
import numpy as np


class PlateParser:
    """
    Chuẩn hóa và xử lý hậu kỳ biển số xe Việt Nam:
    1. Xác định bố cục biển (1 dòng - biển dài vs 2 dòng - biển vuông).
    2. Nhận diện màu sắc biển số (Biển vàng xe kinh doanh vận tải vs Biển trắng xe cá nhân).
    3. Áp dụng ma trận sửa lỗi quang học (Optical Character Correction Matrix) dựa trên vị trí ký tự.
    4. Kiểm tra và định dạng lại chuỗi chuẩn theo quy chuẩn Cục CSGT (Thông tư 24/2023/TT-BCA).
    """

    # Danh mục mã tỉnh thành Việt Nam hợp lệ (11 - 99)
    VALID_PROVINCE_CODES = {
        "11", "12", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23",
        "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35",
        "36", "37", "38", "43", "47", "48", "49", "50", "51", "52", "53", "54",
        "55", "56", "57", "58", "59", "60", "61", "62", "63", "64", "65", "66",
        "67", "68", "69", "70", "71", "72", "73", "74", "75", "76", "77", "78",
        "79", "80", "81", "82", "83", "84", "85", "86", "88", "89", "90", "92", "93",
        "94", "95", "97", "98", "99"
    }

    # Ký tự series hợp lệ theo Thông tư 24/2023/TT-BCA (loại bỏ I, O, Q, J, W)
    VALID_SERIES_LETTERS = set("ABCDEFGHKLMNPSTUVXYZ")
    SPECIAL_TWO_LETTER_SERIES = {'LD', 'DA', 'MK', 'NG', 'QT', 'NN', 'CV', 'CD', 'MD', 'KT', 'HC', 'RM'}

    # Ký tự chữ cái hay bị OCR nhầm khi nằm ở vị trí SỐ
    LETTER_TO_DIGIT_MAP = {
        'O': '0', 'D': '0', 'Q': '0', 'C': '0', 'U': '0',
        'I': '1', 'L': '1', 'J': '1',
        'Z': '2',
        'E': '3',
        'A': '4',
        'S': '5', 'F': '5',
        'G': '6',
        'T': '7', 'Y': '7',
        'B': '8',
        'P': '9',
    }

    # Chữ số hay bị OCR nhầm khi nằm ở vị trí CHỮ CÁI SERIES (Ví dụ: 75B -> 758, 75H -> 751)
    DIGIT_TO_LETTER_MAP = {
        '0': 'D',
        '8': 'B',
        '1': 'H',
        '2': 'Z',
        '3': 'E',
        '4': 'A',
        '5': 'S',
        '6': 'G',
        '7': 'T',
        '9': 'P',
    }

    def __init__(self):
        # Regex biển số ô tô chuẩn Việt Nam (chuẩn hóa không dấu phân cách)
        # Ví dụ: 75B01234, 43A12345, 29B99999, 51LD01234
        self.plate_regex_1 = re.compile(r'^([1-9][0-9])([A-Z])([0-9]{4,5})$')
        self.plate_regex_2 = re.compile(r'^([1-9][0-9])([A-Z]{2})([0-9]{4,5})$')

    def _is_valid_series(self, ser: Optional[str]) -> bool:
        """Kiểm tra ký tự series theo Thông tư 24/2023/TT-BCA."""
        if not ser:
            return False
        if len(ser) == 1:
            return ser in self.VALID_SERIES_LETTERS
        if len(ser) == 2:
            return ser in self.SPECIAL_TWO_LETTER_SERIES
        return False

    @staticmethod
    def _has_truncated_dot_number(raw_text: str) -> bool:
        """Phát hiện biển 5 số có dấu chấm bị cắt mất chữ số cuối (VD: 75C-155.9)."""
        return bool(re.search(r'[0-9A-Za-z]{3}\.[0-9A-Za-z](?![0-9A-Za-z])', str(raw_text)))

    def clean_raw_text(self, text: str) -> str:
        """Loại bỏ ký tự đặc biệt, dấu chấm, gạch ngang, khoảng trắng và chuyển chữ hoa"""
        if not text:
            return ""
        cleaned = re.sub(r'[^A-Za-z0-9]', '', text)
        return cleaned.upper()

    def determine_plate_color(self, plate_crop: np.ndarray) -> str:
        """
        Xác định màu sắc biển số từ ảnh cắt (Crop) sử dụng không gian màu HSV:
        - Biển vàng ('yellow'): Dành cho xe kinh doanh vận tải (xe khách, xe buýt, taxi).
        - Biển trắng ('white'): Dành cho xe cá nhân, xe cơ quan.
        - Biển xanh ('blue') / Biển đỏ ('red'): Biển xe công vụ / quân sự.
        """
        if plate_crop is None or plate_crop.size == 0:
            return "yellow"  # Mặc định theo đối tượng xe khách tại Bến xe Huế

        try:
            try:
                import cv2
                hsv = cv2.cvtColor(plate_crop, cv2.COLOR_BGR2HSV)
            except ImportError:
                from ai_service.color_classifier import VehicleColorClassifier
                hsv = VehicleColorClassifier.bgr_to_hsv_numpy(plate_crop)

            h = hsv[:, :, 0]
            s = hsv[:, :, 1]
            v = hsv[:, :, 2]
            total_pixels = plate_crop.shape[0] * plate_crop.shape[1]

            # Mask vùng màu vàng (Hue: 15-38, Saturation > 50, Value > 70)
            yellow_match = (h >= 15) & (h <= 38) & (s >= 50) & (v >= 70)
            yellow_ratio = np.sum(yellow_match) / total_pixels

            # Mask vùng màu xanh lam (Hue: 90-130)
            blue_match = (h >= 90) & (h <= 130) & (s >= 50) & (v >= 70)
            blue_ratio = np.sum(blue_match) / total_pixels

            # Mask vùng màu đỏ (Hue: 0-10 hoặc 170-180)
            red_match = ((h <= 10) | (h >= 170)) & (s >= 60) & (v >= 60)
            red_ratio = np.sum(red_match) / total_pixels

            if yellow_ratio > 0.18:
                return "yellow"
            elif blue_ratio > 0.20:
                return "blue"
            elif red_ratio > 0.20:
                return "red"
            else:
                return "white"
        except Exception:
            return "yellow"

    def correct_optical_errors(self, text: str) -> str:
        """
        Sửa lỗi nhận diện quang học dựa trên vị trí cú pháp của biển số Việt Nam:
        - Vị trí 0, 1: Bắt buộc là SỐ (Mã tỉnh, ví dụ: 75, 43, 29).
        - Vị trí 2: Bắt buộc là CHỮ CÁI (Series, ví dụ: B, A, C, F).
        - Vị trí 3..cuối: Bắt buộc là SỐ (Số thứ tự xe, 4 hoặc 5 số).
        """
        cleaned = self.clean_raw_text(text)
        if len(cleaned) < 7:
            return cleaned

        chars = list(cleaned)

        # 1. Sửa 2 ký tự đầu thành SỐ (Mã tỉnh)
        for i in [0, 1]:
            if i < len(chars) and not chars[i].isdigit():
                chars[i] = self.LETTER_TO_DIGIT_MAP.get(chars[i], chars[i])

        # 2. Sửa ký tự thứ 3 thành CHỮ CÁI (Series xe)
        if len(chars) > 2:
            if chars[2].isdigit():
                chars[2] = self.DIGIT_TO_LETTER_MAP.get(chars[2], chars[2])
            elif chars[2] in ('O', 'Q', 'I'):
                chars[2] = {'O': 'D', 'Q': 'G', 'I': 'L'}[chars[2]]

        # Danh mục series 2 chữ cái đặc biệt (Liên doanh, Ngoại giao, v.v.)
        start_digits_idx = 3
        # Chỉ coi là biển 2 chữ cái nếu 2 ký tự đó thuộc danh mục đặc biệt
        if len(chars) >= 8 and "".join(chars[2:4]) in self.SPECIAL_TWO_LETTER_SERIES:
            start_digits_idx = 4

        # 3. Sửa toàn bộ các ký tự còn lại thành SỐ
        for i in range(start_digits_idx, len(chars)):
            if not chars[i].isdigit():
                chars[i] = self.LETTER_TO_DIGIT_MAP.get(chars[i], chars[i])

        return "".join(chars)

    def parse_robust_plate_token(self, s_raw: str) -> Optional[Tuple[str, str, str, str, str]]:
        """
        Bóc tách biển số thích ứng cao từ 1 chuỗi ký tự đơn:
        Khắc phục lỗi dính viền biên trái (0, 06, 7), dính chữ logo xe (LD, Thaco, Mobihome),
        hoặc OCR nhầm lẫn giữa chữ B <-> số 8, chữ D <-> số 0, chữ F <-> số 5.
        Trả về: (province_code, series, order_number, normalized_plate, display_plate) hoặc None.
        """
        if not s_raw:
            return None

        raw_str = str(s_raw)
        if self._has_truncated_dot_number(raw_str):
            return None

        s = re.sub(r'[^0-9A-Za-z]', '', raw_str).upper()
        if len(s) < 7:
            return None

        # Nếu đã đúng cấu trúc <Mã tỉnh hợp lệ><Chữ cái><4-5 số> mà chữ cái thuộc nhóm cấm (I, O, Q, J, W), từ chối ngay
        if (
            len(s) in (7, 8)
            and s[:2] in self.VALID_PROVINCE_CODES
            and s[2].isalpha()
            and not self._is_valid_series(s[2])
            and s[2:4] not in self.SPECIAL_TWO_LETTER_SERIES
            and s[3:].isdigit()
        ):
            return None

        has_dotted_five = bool(re.search(r'[0-9A-Za-z]{3}\.[0-9A-Za-z]{2}(?![0-9A-Za-z])', raw_str))
        num_lengths = [5] if has_dotted_five else [5, 4]

        # Thử với biển 5 số trước, sau đó là biển 4 số
        for num_len in num_lengths:
            if len(s) < num_len + 3:
                continue
            digits_raw = s[-num_len:]
            prefix_raw = s[:-num_len]

            # 1. Kiểm tra và chuẩn hóa phần số thứ tự
            d_list = [self.LETTER_TO_DIGIT_MAP.get(c, c) for c in digits_raw]
            if not all(c.isdigit() for c in d_list):
                continue
            order_number = ''.join(d_list)

            # 2. Series chữ cái (Hỗ trợ cả series 2 chữ cái đặc biệt như LD, DA, MK... hoặc 1 chữ cái)
            if len(prefix_raw) >= 4 and prefix_raw[-2:] in self.SPECIAL_TWO_LETTER_SERIES:
                ser = prefix_raw[-2:]
                prov_raw = prefix_raw[:-2]
            else:
                ser = prefix_raw[-1]
                if ser.isdigit():
                    ser = self.DIGIT_TO_LETTER_MAP.get(ser, ser)
                if not self._is_valid_series(ser):
                    continue
                prov_raw = prefix_raw[:-1]
            p_list = [self.LETTER_TO_DIGIT_MAP.get(c, c) for c in prov_raw]
            p_clean = ''.join(p_list)

            prov = None
            if len(p_clean) >= 2 and p_clean[-2:] in self.VALID_PROVINCE_CODES:
                prov = p_clean[-2:]
            elif len(p_clean) >= 2 and p_clean[-2] == '0' and p_clean[-1] == '5':
                prov = '15'
            elif len(p_clean) >= 3 and p_clean[-3:] in ['065', '058', '0G5', '0F8']:
                prov = '15'
            elif len(p_clean) == 1 and p_clean == '5':
                prov = '15'
            elif p_clean in self.VALID_PROVINCE_CODES:
                prov = p_clean

            if prov and prov in self.VALID_PROVINCE_CODES and self._is_valid_series(ser):
                formatted_plate = f"{prov}{ser}{order_number}"
                if len(order_number) == 5:
                    num_part = f"{order_number[:3]}.{order_number[3:]}"
                else:
                    num_part = order_number
                display_plate = f"{prov}{ser}-{num_part}"
                return prov, ser, order_number, formatted_plate, display_plate

        return None

    def parse(self, raw_input, plate_crop: Optional[np.ndarray] = None) -> Dict:
        """
        Xử lý toàn diện chuỗi biển số (hỗ trợ cả chuỗi đơn hoặc danh sách các dòng văn bản nhận diện được từ OCR):
        - Kiểm tra ưu tiên bóc tách từng token đơn để triệt tiêu nhiễu logo (VD: 'mobihome', 'LD').
        - Tự động sắp xếp dòng biển vuông 2 dòng (ngay cả khi OCR đọc lộn dòng số trước dòng series).
        - Làm sạch ký tự & sửa lỗi quang học (Optical Correction Matrix).
        - Kiểm tra định dạng hợp lệ qua Regex Cục CSGT.
        - Trích xuất mã tỉnh, series, số thứ tự.
        """
        # Xác định màu sắc biển trước
        plate_color = self.determine_plate_color(plate_crop) if plate_crop is not None else "yellow"

        # 1. ƯU TIÊN KIỂM TRA TỪNG TOKEN ĐƠN ĐỘC LẬP
        # (Nếu 1 token đã chứa trọn vẹn biển số, không cần ghép với các chữ logo như 'LD', 'THACO')
        if isinstance(raw_input, (list, tuple)):
            for item in raw_input:
                s_raw = str(item).strip()
                if ':' in s_raw or '%' in s_raw or len(s_raw) <= 1:
                    continue
                res_tok = self.parse_robust_plate_token(s_raw)
                if res_tok:
                    prov, ser, num, formatted_plate, display_plate = res_tok
                    return {
                        "raw_text": s_raw,
                        "cleaned_text": self.clean_raw_text(s_raw),
                        "normalized_plate": formatted_plate,
                        "display_plate": display_plate,
                        "layout": "1_line",
                        "is_valid": True,
                        "province_code": prov,
                        "series": ser,
                        "order_number": num,
                        "plate_color": plate_color,
                    }

        # 2. Xử lý ghép dòng cho biển vuông 2 dòng
        if isinstance(raw_input, (list, tuple)):
            line1_cand = None
            line2_cand = None
            for item in raw_input:
                s_raw = str(item).strip()
                if ':' in s_raw or '%' in s_raw or len(s_raw) <= 1:
                    continue

                s_item = self.clean_raw_text(s_raw)
                # Dòng 1: Thường có 2 số (mã tỉnh) + 1-2 chữ (series)
                if 3 <= len(s_item) <= 4:
                    if any(c.isalpha() for c in s_item):
                        line1_cand = s_raw
                    elif not line1_cand and s_item[:2] in self.VALID_PROVINCE_CODES:
                        line1_cand = s_raw
                # Dòng 2: Thường là 4 hoặc 5 chữ số thứ tự
                elif (4 <= len(s_item) <= 6) and (s_item.isdigit() or '.' in s_raw):
                    if not line2_cand or len(s_item) > len(self.clean_raw_text(line2_cand)):
                        line2_cand = s_raw

            if line1_cand and line2_cand:
                raw_text = line1_cand + line2_cand
                layout = "2_line"
            else:
                valid_tokens = [
                    str(item).strip()
                    for item in raw_input
                    if ':' not in str(item) and '%' not in str(item) and len(str(item).strip()) > 1
                ]
                dotted_five_tok = next(
                    (tok for tok in valid_tokens if re.search(r'[0-9A-Za-z]{3}\.[0-9A-Za-z]{2}(?![0-9A-Za-z])', tok)),
                    None,
                )
                prefix_tok = next(
                    (tok for tok in valid_tokens if tok != dotted_five_tok and 2 <= len(self.clean_raw_text(tok)) <= 4),
                    None,
                )
                if dotted_five_tok and prefix_tok:
                    if len(self.clean_raw_text(prefix_tok)) < 3:
                        cleaned_incomplete = self.clean_raw_text(prefix_tok + dotted_five_tok)
                        return {
                            "raw_text": prefix_tok + dotted_five_tok,
                            "cleaned_text": cleaned_incomplete,
                            "normalized_plate": cleaned_incomplete,
                            "display_plate": cleaned_incomplete,
                            "layout": "2_line",
                            "is_valid": False,
                            "province_code": None,
                            "series": None,
                            "order_number": None,
                            "plate_color": plate_color,
                        }
                    raw_text = prefix_tok + dotted_five_tok
                    layout = "2_line"
                else:
                    raw_text = "".join(str(item) for item in raw_input)
                    layout = "2_line" if len(raw_input) > 1 else "1_line"
        else:
            raw_text = str(raw_input)
            layout = "2_line" if '\n' in raw_text else "1_line"

        if self._has_truncated_dot_number(raw_text):
            cleaned_trunc = self.clean_raw_text(raw_text)
            return {
                "raw_text": raw_text,
                "cleaned_text": cleaned_trunc,
                "normalized_plate": cleaned_trunc,
                "display_plate": cleaned_trunc,
                "layout": layout,
                "is_valid": False,
                "province_code": None,
                "series": None,
                "order_number": None,
                "plate_color": plate_color,
            }

        # Thử bóc tách biển từ chuỗi ghép
        res_robust = self.parse_robust_plate_token(raw_text)
        if res_robust:
            prov, ser, num, formatted_plate, display_plate = res_robust
            return {
                "raw_text": raw_text,
                "cleaned_text": self.clean_raw_text(raw_text),
                "normalized_plate": formatted_plate,
                "display_plate": display_plate,
                "layout": layout,
                "is_valid": True,
                "province_code": prov,
                "series": ser,
                "order_number": num,
                "plate_color": plate_color,
            }

        cleaned = self.clean_raw_text(raw_text)
        if (
            len(cleaned) in (7, 8)
            and cleaned[:2] in self.VALID_PROVINCE_CODES
            and cleaned[2].isalpha()
            and not self._is_valid_series(cleaned[2])
            and cleaned[2:4] not in self.SPECIAL_TWO_LETTER_SERIES
            and cleaned[3:].isdigit()
        ):
            return {
                "raw_text": raw_text,
                "cleaned_text": cleaned,
                "normalized_plate": cleaned,
                "display_plate": cleaned,
                "layout": layout,
                "is_valid": False,
                "province_code": None,
                "series": None,
                "order_number": None,
                "plate_color": plate_color,
            }

        corrected = self.correct_optical_errors(cleaned)

        # Kiểm tra tính hợp lệ qua Regex tiêu chuẩn
        m1 = self.plate_regex_1.match(corrected)
        m2 = self.plate_regex_2.match(corrected)

        is_valid = False
        province_code = None
        series = None
        order_number = None
        formatted_plate = corrected

        if m1:
            province_code, series, order_number = m1.groups()
            is_valid = (province_code in self.VALID_PROVINCE_CODES) and self._is_valid_series(series)
            formatted_plate = f"{province_code}{series}{order_number}"
        elif m2:
            province_code, series, order_number = m2.groups()
            is_valid = (province_code in self.VALID_PROVINCE_CODES) and self._is_valid_series(series)
            formatted_plate = f"{province_code}{series}{order_number}"
        else:
            search_m = re.search(r'([1-9][0-9])([A-Z]{1,2})([0-9]{4,5})', corrected)
            if not search_m:
                search_m = re.search(r'([1-9][0-9])([A-Z]{1,2})([0-9]{4,5})', cleaned)
            if search_m and search_m.group(1) in self.VALID_PROVINCE_CODES and self._is_valid_series(search_m.group(2)):
                province_code, series, order_number = search_m.groups()
                is_valid = True
                formatted_plate = f"{province_code}{series}{order_number}"

        display_plate = formatted_plate
        if is_valid and order_number:
            if len(order_number) == 5:
                num_part = f"{order_number[:3]}.{order_number[3:]}"
            else:
                num_part = order_number
            display_plate = f"{province_code}{series}-{num_part}"

        return {
            "raw_text": raw_text,
            "cleaned_text": cleaned,
            "normalized_plate": formatted_plate,
            "display_plate": display_plate,
            "layout": layout,
            "is_valid": is_valid,
            "province_code": province_code,
            "series": series,
            "order_number": order_number,
            "plate_color": plate_color,
        }
