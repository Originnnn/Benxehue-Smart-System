"""
Vehicle Multi-Object Tracking & Best-Frame Selector with Tailgating Detection
Author: Vo Van Hung (22IT126 - VKU)
Graduation Thesis: Smart Bus Station Non-Stop Vehicle Identification
"""

from typing import Dict, List, Optional, Tuple
import numpy as np

try:
    from ai_service.plate_parser import PlateParser
except ImportError:
    from plate_parser import PlateParser


class TrackedVehicle:
    """Đại diện cho một phương tiện đang di chuyển qua vùng quét cổng"""

    def __init__(self, track_id: int, bbox: List[int], class_name: str, confidence: float):
        self.track_id = track_id
        self.bbox = bbox  # [x1, y1, x2, y2]
        self.class_name = class_name
        self.confidence = confidence
        self.hits = 1
        self.age = 1
        self.time_since_update = 0

        # Lưu trữ frame và ảnh biển số nét nhất
        self.best_plate_crop: Optional[np.ndarray] = None
        self.best_plate_bbox: Optional[List[int]] = None
        self.best_sharpness: float = -1.0
        self.best_plate_conf: float = 0.0

        # Cảnh báo bám đuôi (Tailgating)
        self.is_tailgating: bool = False
        self.tailgating_target_id: Optional[int] = None

        # Temporal Majority Voting cho biển số qua nhiều frame
        self.plate_votes: List[Tuple[str, float, str]] = []
        self.plate_vote_weights: List[float] = []
        self.plate_vote_sharpnesses: List[float] = []
        # FR-P2-05 (C-09): frame_key của từng phiếu (hash frame hoặc frame_ts) để chống
        # tính trùng cùng một frame nhiều lần. None = phiếu cũ không gắn frame (đếm riêng).
        self.plate_vote_frame_keys: List[Optional[str]] = []
        self.raw_ocr_candidates: List[Tuple[str, float]] = []
        self.emitted_plate: Optional[str] = None
        # Post-emit refinement: sau khi da chot bien & mo barie, van doc them cac frame
        # gan hon trong trigger_zone de nang chat luong hien thi/doi soat. Tuyet doi
        # khong dung cac field nay de phat sinh event thu 2.
        self.post_emit_refine_count: int = 0
        self.post_emit_last_area: float = 0.0
        self.post_emit_last_sharpness: float = 0.0
        self.post_emit_last_frame_seq: int = -1
        self.refined_plate: Optional[str] = None
        self.refined_confidence: float = 0.0
        self.refined_votes: int = 0
        self.refined_sharpness: float = 0.0
        self.first_anchor_y: float = float(bbox[3])
        self.last_anchor_y: float = float(bbox[3])
        # Tiến độ tiến vào barie ổn định: giữ mốc sâu nhất đã đạt (y tăng về phía barie),
        # để xe tiến đủ ngưỡng rồi phanh dừng/dao động nhẹ KHÔNG bị coi là "stationary".
        self.max_anchor_y: float = float(bbox[3])
        self.pre_read_plate: Optional[str] = None
        self.pre_read_plate_area: float = 0.0
        self.has_entered_trigger: bool = False
        self.trigger_zone_hits: int = 0
        # Chi dem cac frame ma bien da du lon/de OCR. Nho vay cac frame o mep xa
        # (bien con nho) khong day track cham nguong UNVERIFIED qua som.
        self.trigger_zone_ocr_hits: int = 0
        self.last_trigger_frame_seq: int = -1
        # Đếm số lần đứng chờ trong trigger_zone (fallback UNVERIFIED cho trực ban).
        self.stationary_wait_hits: int = 0
        self.last_stationary_frame_seq: int = -1
        self.bbox_history: List[List[int]] = [list(bbox)]
        self.step_ious: List[float] = []
        self.last_trigger_snapshot: Optional[Dict] = None
        # Track có từng được ghép với biển số hay không (xe bị che biển => False).
        self.has_plate: bool = False
        # Xe phía trước bị xe sau (không biển) bám sát/chồng mép => cảnh báo an ninh.
        self.has_occluded_tailgater: bool = False
        self.trailing_tailgater_id: Optional[int] = None

    def record_raw_ocr_candidate(self, text: str, confidence: float) -> None:
        """Lưu ứng viên OCR thô khi chưa đạt ngưỡng min_ocr_conf để đính kèm UNVERIFIED."""
        cleaned = (text or "").strip().upper()
        if not cleaned or cleaned in ("UNKNOWN", "UNVERIFIED"):
            return
        self.raw_ocr_candidates.append((cleaned, float(confidence)))
        if len(self.raw_ocr_candidates) > 10:
            self.raw_ocr_candidates = self.raw_ocr_candidates[-10:]

    def record_plate_vote(
        self,
        plate_number: str,
        confidence: float,
        plate_color: str = "yellow",
        sharpness: float = 0.0,
        frame_key: Optional[str] = None,
    ) -> None:
        """Ghi nhận một phiếu đọc biển số (có trọng số theo độ nét) cho track hiện tại.

        frame_key định danh frame đã sinh ra phiếu (FR-P2-05). Cùng frame lặp lại chỉ
        được tính MỘT phiếu trong get_consensus_plate; nhờ vậy một frame lặp lại không
        đủ 2 phiếu để chốt biển/mở barie.
        """
        if not plate_number or plate_number == "UNKNOWN":
            return
        conf = float(confidence)
        sharp_val = max(0.0, float(sharpness))
        sharp_bonus = 1.0 + min(sharp_val, 500.0) / 500.0
        self.plate_votes.append((plate_number, conf, plate_color))
        self.plate_vote_weights.append(conf * sharp_bonus)
        self.plate_vote_sharpnesses.append(sharp_val)
        self.plate_vote_frame_keys.append(None if frame_key is None else str(frame_key))
        if len(self.plate_votes) > 15:
            self.plate_votes = self.plate_votes[-15:]
            self.plate_vote_weights = self.plate_vote_weights[-15:]
            self.plate_vote_sharpnesses = self.plate_vote_sharpnesses[-15:]
            self.plate_vote_frame_keys = self.plate_vote_frame_keys[-15:]

    def add_plate_vote(
        self,
        plate_number: str,
        confidence: float,
        plate_color: str = "yellow",
        sharpness: float = 0.0,
        frame_key: Optional[str] = None,
    ) -> None:
        """Bí danh của record_plate_vote theo tên gọi trong FR-P2-05."""
        self.record_plate_vote(
            plate_number,
            confidence,
            plate_color,
            sharpness=sharpness,
            frame_key=frame_key,
        )

    def _select_active_votes(
        self,
        use_sharpness_filter: bool = False,
        sharp_filter_ratio: float = 0.55,
        sharp_filter_min_frames: int = 3,
    ) -> List[Tuple[str, float, str, float, Optional[str]]]:
        """Chuẩn hóa danh sách phiếu, tùy chọn lọc adaptive các frame nhòe trước khi bầu.

        Trả về tuple (plate_number, confidence, plate_color, weight, frame_key).
        """
        entries: List[Tuple[str, float, str, float, float, Optional[str]]] = []
        for idx, (plate_number, confidence, plate_color) in enumerate(self.plate_votes):
            conf = float(confidence)
            sharp = (
                float(self.plate_vote_sharpnesses[idx])
                if idx < len(self.plate_vote_sharpnesses)
                else 0.0
            )
            weight = (
                float(self.plate_vote_weights[idx])
                if idx < len(self.plate_vote_weights)
                else conf
            )
            frame_key = (
                self.plate_vote_frame_keys[idx]
                if idx < len(self.plate_vote_frame_keys)
                else None
            )
            entries.append((plate_number, conf, plate_color, weight, sharp, frame_key))

        if not use_sharpness_filter or not entries:
            return [(p, c, col, w, fk) for p, c, col, w, _s, fk in entries]

        max_sharp = max(s for _, _, _, _, s, _ in entries)
        if max_sharp <= 0.0:
            return [(p, c, col, w, fk) for p, c, col, w, _s, fk in entries]

        threshold = max_sharp * max(0.05, min(float(sharp_filter_ratio), 0.95))
        sharp_subset = [item for item in entries if item[4] >= threshold]
        if len(sharp_subset) < max(1, int(sharp_filter_min_frames)):
            # Khi track chưa có đủ frame nét hơn ngưỡng, giữ toàn bộ phiếu nhưng tăng trọng số frame nét hơn.
            return [
                (p, c, col, w * (1.0 + s / max(1.0, max_sharp)), fk)
                for p, c, col, w, s, fk in entries
            ]

        return [
            (p, c, col, w * (1.0 + s / max(1.0, max_sharp)), fk)
            for p, c, col, w, s, fk in sharp_subset
        ]

    @staticmethod
    def _dedupe_votes_by_frame(
        active_votes: List[Tuple[str, float, str, float, Optional[str]]],
    ) -> List[Tuple[str, float, str, float, Optional[str]]]:
        """FR-P2-05: mỗi frame_key chỉ được tính MỘT phiếu (giữ phiếu conf cao nhất).

        Phiếu cũ không gắn frame_key (None) vẫn đếm riêng để tương thích cuộc gọi cũ;
        pipeline luôn truyền frame_key nên không có đường lọt dedup.
        """
        deduped: List[Tuple[str, float, str, float, Optional[str]]] = []
        seen_index: Dict[str, int] = {}
        for vote in active_votes:
            frame_key = vote[4]
            if frame_key is None:
                deduped.append(vote)
                continue
            if frame_key in seen_index:
                idx = seen_index[frame_key]
                if float(vote[1]) > float(deduped[idx][1]):
                    deduped[idx] = vote
                continue
            seen_index[frame_key] = len(deduped)
            deduped.append(vote)
        return deduped

    def get_best_candidate_plate(
        self,
        use_sharpness_filter: bool = False,
        sharp_filter_ratio: float = 0.55,
        sharp_filter_min_frames: int = 3,
    ) -> Optional[Dict]:
        """Trả về ứng viên biển số tốt nhất ngay cả khi không đủ đồng thuận phiếu."""
        active_votes = self._select_active_votes(
            use_sharpness_filter=use_sharpness_filter,
            sharp_filter_ratio=sharp_filter_ratio,
            sharp_filter_min_frames=sharp_filter_min_frames,
        )
        if active_votes:
            grouped: Dict[str, Dict] = {}
            for plate_number, confidence, plate_color, weight, _frame_key in active_votes:
                entry = grouped.setdefault(
                    plate_number,
                    {"confs": [], "weights": [], "colors": {}},
                )
                entry["confs"].append(confidence)
                entry["weights"].append(weight)
                entry["colors"][plate_color] = entry["colors"].get(plate_color, 0) + 1

            best_entry = max(
                grouped.items(),
                key=lambda kv: (
                    sum(kv[1]["weights"]),
                    len(kv[1]["confs"]),
                    max(kv[1]["confs"]),
                ),
            )
            plate_num, data = best_entry
            best_color = max(data["colors"].items(), key=lambda item: item[1])[0]
            return {
                "plate_number": plate_num,
                "confidence": round(float(max(data["confs"])), 3),
                "plate_color": best_color,
                "votes": len(data["confs"]),
            }

        if self.raw_ocr_candidates:
            best_raw, best_raw_conf = max(self.raw_ocr_candidates, key=lambda item: item[1])
            return {
                "plate_number": best_raw,
                "confidence": round(float(best_raw_conf), 3),
                "plate_color": "white",
                "votes": 1,
            }
        return None

    def get_consensus_plate(
        self,
        min_votes: int = 2,
        allow_char_consensus: bool = False,
        use_sharpness_filter: bool = False,
        sharp_filter_ratio: float = 0.55,
        sharp_filter_min_frames: int = 3,
        min_avg_conf: float = 0.78,
        min_weighted_score: Optional[float] = None,
    ) -> Optional[Dict]:
        """Trả về biển số đồng thuận nếu đạt đủ số phiếu + SÀN TIN CẬY (FR-P2-05).

        - Mỗi frame_key chỉ tính 1 phiếu (cùng frame lặp lại không đủ 2 phiếu).
        - avg_conf >= min_avg_conf (mặc định 0.78) và
          weighted_score >= min_weighted_score (mặc định min_votes * min_avg_conf).
        - Char-consensus trong trigger zone cũng giữ sàn min_avg_conf và chỉ đếm
          frame khác nhau.
        """
        if not self.plate_votes:
            return None

        active_votes = self._select_active_votes(
            use_sharpness_filter=use_sharpness_filter,
            sharp_filter_ratio=sharp_filter_ratio,
            sharp_filter_min_frames=sharp_filter_min_frames,
        )
        active_votes = self._dedupe_votes_by_frame(active_votes)
        avg_floor = float(min_avg_conf)
        weighted_floor = (
            float(min_weighted_score)
            if min_weighted_score is not None
            else float(min_votes) * avg_floor
        )

        grouped: Dict[str, Dict] = {}
        for plate_number, confidence, plate_color, weight, _frame_key in active_votes:
            entry = grouped.setdefault(
                plate_number,
                {"confs": [], "weights": [], "colors": {}},
            )
            entry["confs"].append(confidence)
            entry["weights"].append(weight)
            entry["colors"][plate_color] = entry["colors"].get(plate_color, 0) + 1

        candidates = []
        for plate_number, data in grouped.items():
            count = len(data["confs"])
            if count < min_votes:
                continue
            avg_conf = sum(data["confs"]) / count
            weighted_score = sum(data["weights"])
            # Sàn tin cậy: 2 phiếu 0.41/0.42 (dù khác frame) KHÔNG đủ chốt biển/mở barie.
            if avg_conf < avg_floor or weighted_score < weighted_floor:
                continue
            best_color = max(data["colors"].items(), key=lambda item: item[1])[0]
            candidates.append((count, weighted_score, avg_conf, plate_number, best_color))

        if candidates:
            candidates.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
            count, _w, avg_conf, best_plate, best_color = candidates[0]
            return {
                "plate_number": best_plate,
                "confidence": round(float(avg_conf), 3),
                "plate_color": best_color,
                "votes": count,
            }

        # Dự phòng đồng thuận cấp ký tự chỉ kích hoạt trong Trigger Zone với các phiếu đủ tin cậy
        if not allow_char_consensus:
            return None

        min_char_votes = max(3, min_votes + 1)
        high_votes = [
            (p, float(c), col, float(w))
            for p, c, col, w, _frame_key in active_votes
            if float(c) >= 0.65 and p
        ]
        if len(high_votes) < min_char_votes:
            return None

        by_len: Dict[int, List[Tuple[str, float, str, float]]] = {}
        for p_num, conf, p_col, weight in high_votes:
            by_len.setdefault(len(p_num), []).append((p_num, conf, p_col, weight))

        eligible_groups = [grp for grp in by_len.values() if len(grp) >= min_char_votes]
        if not eligible_groups:
            return None

        eligible_groups.sort(key=lambda grp: (len(grp), sum(item[3] for item in grp)), reverse=True)
        group_votes = eligible_groups[0]
        target_len = len(group_votes[0][0])

        assembled_chars: List[str] = []
        for pos in range(target_len):
            char_stats: Dict[str, Dict[str, float]] = {}
            total_pos_score = 0.0
            for p_num, _conf, _, weight in group_votes:
                ch = p_num[pos]
                entry = char_stats.setdefault(ch, {"score": 0.0, "count": 0.0})
                entry["score"] += weight
                entry["count"] += 1.0
                total_pos_score += weight

            best_ch, best_stat = max(
                char_stats.items(),
                key=lambda item: (item[1]["score"], item[1]["count"]),
            )
            if best_stat["count"] < 2 and (best_stat["score"] / max(1e-6, total_pos_score)) < 0.55:
                return None
            assembled_chars.append(best_ch)

        assembled = "".join(assembled_chars)
        avg_conf = sum(item[1] for item in group_votes) / float(len(group_votes))
        if avg_conf < avg_floor:
            return None
        if sum(item[3] for item in group_votes) < weighted_floor:
            return None

        parsed = PlateParser().parse([assembled])
        if not parsed.get("is_valid") or parsed.get("normalized_plate") != assembled:
            return None

        colors: Dict[str, int] = {}
        for _, _, p_col, _ in group_votes:
            colors[p_col] = colors.get(p_col, 0) + 1
        best_color = max(colors.items(), key=lambda item: item[1])[0]
        return {
            "plate_number": assembled,
            "confidence": round(float(avg_conf), 3),
            "plate_color": best_color,
            "votes": len(group_votes),
        }

    def update(self, bbox: List[int], class_name: str, confidence: float):
        step_iou = VehicleTracker.compute_iou(self.bbox, bbox)
        self.step_ious.append(step_iou)
        if len(self.step_ious) > 20:
            self.step_ious = self.step_ious[-20:]
        self.bbox_history.append(list(bbox))
        if len(self.bbox_history) > 20:
            self.bbox_history = self.bbox_history[-20:]

        self.bbox = bbox
        self.class_name = class_name
        self.confidence = confidence
        self.hits += 1
        self.age += 1
        self.time_since_update = 0
        self.last_anchor_y = float(bbox[3])
        self.max_anchor_y = max(float(self.max_anchor_y), float(bbox[3]))

    def is_bbox_stable(self, min_hits: int = 3, min_mean_iou: float = 0.35) -> bool:
        """Kiểm tra track có đủ số frame và quỹ đạo bbox liên tục ổn định hay không."""
        if self.hits < min_hits or len(self.step_ious) < max(1, min_hits - 1):
            return False
        mean_iou = sum(self.step_ious) / float(len(self.step_ious))
        if mean_iou < min_mean_iou:
            return False
        if len(self.bbox_history) >= 2:
            b1, b2 = self.bbox_history[-2], self.bbox_history[-1]
            a1 = max(1.0, float((b1[2] - b1[0]) * (b1[3] - b1[1])))
            a2 = max(1.0, float((b2[2] - b2[0]) * (b2[3] - b2[1])))
            if max(a1, a2) / min(a1, a2) > 3.5:
                return False
        return True

    def is_retreating(self, frame_height: int, margin_ratio: float = 0.06) -> bool:
        """True nếu xe đã lùi rõ so với mốc tiến sâu nhất (max_anchor_y) của track.

        FR-P2-09 (C-14): KHÔNG so với first_anchor_y nữa — xe 400→600→520 đã tiến rồi
        lùi vẫn phải bị coi là retreating (last 520 < max 600 - margin), tránh mở barie
        cho xe đang lùi ra khỏi vùng kích hoạt.
        """
        if self.hits < 3 or frame_height <= 0:
            return False
        return (self.max_anchor_y - self.last_anchor_y) > (float(frame_height) * float(margin_ratio))

    def is_advancing(self, frame_height: int, min_forward_ratio: float = 0.025) -> bool:
        """True nếu xe đã tiến về phía barie đủ ngưỡng (dùng mốc sâu nhất max_anchor_y).

        Dùng max_anchor_y thay vì last_anchor_y để xe đã tiến đủ rồi phanh dừng/dao động
        bbox nhẹ tại barie vẫn được coi là đã tiến (không rơi oan vào "stationary").
        """
        if self.hits < 2 or frame_height <= 0:
            return False
        return (self.max_anchor_y - self.first_anchor_y) >= (float(frame_height) * float(min_forward_ratio))

    def evaluate_and_update_plate(self, plate_crop: np.ndarray, plate_bbox: List[int], plate_conf: float):
        """
        Đánh giá độ sắc nét của ảnh biển số bằng phương sai toán tử vi phân Laplace (Laplacian Variance).
        Giữ lại ảnh có độ nét và độ tương phản cao nhất trong chuỗi frames.
        """
        if plate_crop is None or plate_crop.size == 0:
            return

        sharpness = self.calculate_sharpness(plate_crop)

        # Trọng số kết hợp: 70% độ nét quang học + 30% độ tự tin của YOLO
        combined_score = sharpness * 0.7 + (plate_conf * 100.0) * 0.3

        if combined_score > self.best_sharpness:
            self.best_sharpness = combined_score
            self.best_plate_crop = plate_crop.copy()
            self.best_plate_bbox = plate_bbox
            self.best_plate_conf = plate_conf

    @staticmethod
    def calculate_sharpness(crop: np.ndarray, canonical_size: Tuple[int, int] = (160, 64)) -> float:
        """Đo độ sắc nét bất biến kích thước: Resize về kích thước chuẩn rồi tính phương sai ma trận Laplace."""
        if crop is None or getattr(crop, "size", 0) == 0:
            return 0.0
        try:
            import cv2
            if len(crop.shape) == 3:
                gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            else:
                gray = crop
            h, w = gray.shape[:2]
            target_w, target_h = canonical_size
            if (w, h) != (target_w, target_h) and w > 0 and h > 0:
                interp = cv2.INTER_AREA if (w > target_w or h > target_h) else cv2.INTER_LINEAR
                gray = cv2.resize(gray, (target_w, target_h), interpolation=interp)
            return float(cv2.Laplacian(gray, cv2.CV_64F).var())
        except Exception:
            # Fallback đơn giản tính chênh lệch gradient
            diff = np.diff(crop.astype(float), axis=0)
            return float(np.var(diff))


class VehicleTracker:
    """
    Quản lý danh sách phương tiện qua cổng:
    1. Cấp phát track_id liên tục.
    2. Ghép cặp đối tượng giữa các frame liên tiếp bằng chỉ số IoU và khoảng cách tâm.
    3. Phát hiện hành vi xe bám đuôi sát (Tailgating).
    """

    def __init__(self, iou_threshold: float = 0.35, max_age: int = 15, min_hits: int = 2):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.min_hits = min_hits
        self.next_track_id = 1
        self.tracks: List[TrackedVehicle] = []
        self.last_expired_tracks: List[TrackedVehicle] = []

    def update(
        self,
        detected_matches: List[Dict],
        all_vehicles: Optional[List[Dict]] = None,
    ) -> List[TrackedVehicle]:
        """
        Cập nhật trạng thái tracking từ danh sách matches [vehicle, plate] và cả các xe chưa đọc được biển
        để phát hiện bám đuôi (tailgating) chính xác ngay cả khi xe sau bị che khuất biển số.
        """
        # Tăng tuổi thọ của tất cả track hiện có
        for t in self.tracks:
            t.time_since_update += 1

        unmatched_detections = list(range(len(detected_matches)))
        unmatched_tracks = list(range(len(self.tracks)))

        # Ghép cặp bằng Ma trận IoU
        if self.tracks and detected_matches:
            iou_matrix = np.zeros((len(self.tracks), len(detected_matches)))
            for t_idx, track in enumerate(self.tracks):
                for d_idx, match in enumerate(detected_matches):
                    v_bbox = match["vehicle"]["bbox"]
                    iou_matrix[t_idx, d_idx] = self.compute_iou(track.bbox, v_bbox)

            matched_t = set()
            matched_d = set()
            pairs = []
            for t_idx in range(len(self.tracks)):
                for d_idx in range(len(detected_matches)):
                    if iou_matrix[t_idx, d_idx] >= self.iou_threshold:
                        pairs.append((iou_matrix[t_idx, d_idx], t_idx, d_idx))

            pairs.sort(reverse=True, key=lambda x: x[0])

            for _, t_idx, d_idx in pairs:
                if t_idx not in matched_t and d_idx not in matched_d:
                    matched_t.add(t_idx)
                    matched_d.add(d_idx)
                    match = detected_matches[d_idx]
                    track = self.tracks[t_idx]
                    track.update(
                        bbox=match["vehicle"]["bbox"],
                        class_name=match["vehicle"]["class_name"],
                        confidence=match["vehicle"]["confidence"]
                    )
                    track.has_plate = True
                    track.evaluate_and_update_plate(
                        plate_crop=match["plate"]["crop"],
                        plate_bbox=match["plate"]["bbox"],
                        plate_conf=match["plate"]["confidence"]
                    )

            unmatched_tracks = [t for t in range(len(self.tracks)) if t not in matched_t]
            unmatched_detections = [d for d in range(len(detected_matches)) if d not in matched_d]

        # Tạo mới track cho các phát hiện có biển chưa khớp
        for d_idx in unmatched_detections:
            match = detected_matches[d_idx]
            new_track = TrackedVehicle(
                track_id=self.next_track_id,
                bbox=match["vehicle"]["bbox"],
                class_name=match["vehicle"]["class_name"],
                confidence=match["vehicle"]["confidence"]
            )
            self.next_track_id += 1
            new_track.has_plate = True
            new_track.evaluate_and_update_plate(
                plate_crop=match["plate"]["crop"],
                plate_bbox=match["plate"]["bbox"],
                plate_conf=match["plate"]["confidence"]
            )
            self.tracks.append(new_track)

        # Theo dõi thêm các phương tiện chưa bắt được biển để không bỏ sót xe bám đuôi bị che biển
        if all_vehicles:
            for veh in all_vehicles:
                v_bbox = veh.get("bbox")
                if not v_bbox:
                    continue
                already_active = any(
                    t.time_since_update == 0 and self.compute_iou(t.bbox, v_bbox) >= min(0.25, self.iou_threshold)
                    for t in self.tracks
                )
                if already_active:
                    continue

                best_t = None
                best_iou = 0.0
                for t in self.tracks:
                    if t.time_since_update > 0:
                        iou = self.compute_iou(t.bbox, v_bbox)
                        if iou >= min(0.25, self.iou_threshold) and iou > best_iou:
                            best_iou = iou
                            best_t = t

                if best_t is not None:
                    best_t.update(
                        bbox=v_bbox,
                        class_name=veh.get("class_name", best_t.class_name),
                        confidence=float(veh.get("confidence", 0.5)),
                    )
                else:
                    self.tracks.append(
                        TrackedVehicle(
                            track_id=self.next_track_id,
                            bbox=v_bbox,
                            class_name=veh.get("class_name", "car"),
                            confidence=float(veh.get("confidence", 0.5)),
                        )
                    )
                    self.next_track_id += 1

        # Tách riêng các track vừa hết hạn để pipeline có thể phát UNVERIFIED nếu track đủ ổn định trong trigger_zone
        self.last_expired_tracks = [t for t in self.tracks if t.time_since_update > self.max_age]
        self.tracks = [t for t in self.tracks if t.time_since_update <= self.max_age]

        # Kiểm tra hành vi bám đuôi (Tailgating) giữa các track đang active
        self._detect_tailgating()

        return [t for t in self.tracks if t.hits >= self.min_hits]

    def _detect_tailgating(self):
        """
        Phát hiện xe bám đuôi THEO ĐÚNG CHIỀU DI CHUYỂN CỦA CAMERA CỔNG.

        Hệ tọa độ camera cổng: trục y tăng dần về phía barie, nên xe PHÍA TRƯỚC (lead)
        có bbox[3] LỚN HƠN; xe phía sau (trailing) có bbox[3] nhỏ hơn. Mặc định chỉ gắn
        cờ cho xe sau để 2 xe xếp hàng bình thường không làm xe đầu bị Laravel khóa
        HOLD_SECURITY_ALERT. Ngoại lệ: nếu xe sau KHÔNG đọc được biển (bị che) và dính
        sát/chồng mép xe trước thì đánh dấu cả xe trước (has_occluded_tailgater) để
        không lọt trạm.
        """
        active_tracks = [t for t in self.tracks if t.time_since_update == 0]
        for track in active_tracks:
            track.is_tailgating = False
            track.tailgating_target_id = None
            track.has_occluded_tailgater = False
            track.trailing_tailgater_id = None

        for i in range(len(active_tracks)):
            for j in range(i + 1, len(active_tracks)):
                t1, t2 = active_tracks[i], active_tracks[j]
                t1_cx = (t1.bbox[0] + t1.bbox[2]) / 2.0
                t2_cx = (t2.bbox[0] + t2.bbox[2]) / 2.0
                w1 = t1.bbox[2] - t1.bbox[0]
                w2 = t2.bbox[2] - t2.bbox[0]
                avg_w = (w1 + w2) / 2.0

                # Xe cùng làn nếu tâm X lệch dưới 40% bề rộng xe
                if abs(t1_cx - t2_cx) >= (avg_w * 0.40):
                    continue

                h1 = t1.bbox[3] - t1.bbox[1]
                h2 = t2.bbox[3] - t2.bbox[1]
                avg_h = max(1.0, (h1 + h2) / 2.0)
                gap_y = abs((t1.bbox[1] + t1.bbox[3]) / 2.0 - (t2.bbox[1] + t2.bbox[3]) / 2.0)
                if gap_y >= (avg_h * 1.35):
                    continue

                # y lớn hơn = gần barie hơn = xe phía trước.
                if float(t1.bbox[3]) >= float(t2.bbox[3]):
                    lead, trailing = t1, t2
                else:
                    lead, trailing = t2, t1

                # Mặc định: chỉ xe phía sau bị gắn cờ bám đuôi.
                trailing.is_tailgating = True
                trailing.tailgating_target_id = lead.track_id

                # Xe sau bị che biển + dính sát/chồng mép => cảnh báo an ninh cho xe trước.
                if trailing.has_plate:
                    continue
                contact_margin = 0.15 * avg_h
                edge_contact = float(trailing.bbox[3]) >= (float(lead.bbox[1]) - contact_margin)
                overlap = self.compute_iou(lead.bbox, trailing.bbox) >= 0.05
                if edge_contact or overlap:
                    lead.has_occluded_tailgater = True
                    lead.trailing_tailgater_id = trailing.track_id
                    lead.is_tailgating = True
                    lead.tailgating_target_id = trailing.track_id

    @staticmethod
    def compute_iou(boxA: List[int], boxB: List[int]) -> float:
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])

        interArea = max(0, xB - xA) * max(0, yB - yA)
        boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
        boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

        iou = interArea / float(boxAArea + boxBArea - interArea + 1e-6)
        return float(iou)
