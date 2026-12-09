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
        self.emitted_plate: Optional[str] = None
        self.first_anchor_y: float = float(bbox[3])
        self.last_anchor_y: float = float(bbox[3])
        self.pre_read_plate: Optional[str] = None
        self.pre_read_plate_area: float = 0.0
        self.trigger_zone_hits: int = 0

    def record_plate_vote(
        self,
        plate_number: str,
        confidence: float,
        plate_color: str = "yellow",
        sharpness: float = 0.0,
    ) -> None:
        """Ghi nhận một phiếu đọc biển số (có trọng số theo độ nét) cho track hiện tại."""
        if not plate_number or plate_number == "UNKNOWN":
            return
        conf = float(confidence)
        sharp_bonus = 1.0 + min(max(float(sharpness), 0.0), 500.0) / 500.0
        self.plate_votes.append((plate_number, conf, plate_color))
        self.plate_vote_weights.append(conf * sharp_bonus)
        if len(self.plate_votes) > 15:
            self.plate_votes = self.plate_votes[-15:]
            self.plate_vote_weights = self.plate_vote_weights[-15:]

    def get_consensus_plate(
        self,
        min_votes: int = 2,
        allow_char_consensus: bool = False,
    ) -> Optional[Dict]:
        """Trả về biển số đồng thuận nếu đạt đủ số phiếu tối thiểu (ưu tiên trọng số độ nét)."""
        if not self.plate_votes:
            return None

        grouped: Dict[str, Dict] = {}
        for idx, (plate_number, confidence, plate_color) in enumerate(self.plate_votes):
            weight = (
                self.plate_vote_weights[idx]
                if idx < len(self.plate_vote_weights)
                else float(confidence)
            )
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
            if count >= min_votes:
                avg_conf = sum(data["confs"]) / count
                weighted_score = sum(data["weights"])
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
        high_votes = []
        for idx, (p, c, col) in enumerate(self.plate_votes):
            if float(c) >= 0.65 and p:
                w = (
                    float(self.plate_vote_weights[idx])
                    if idx < len(self.plate_vote_weights)
                    else float(c)
                )
                high_votes.append((p, float(c), col, w))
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
        if avg_conf < 0.72:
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
        self.bbox = bbox
        self.class_name = class_name
        self.confidence = confidence
        self.hits += 1
        self.age += 1
        self.time_since_update = 0
        self.last_anchor_y = float(bbox[3])

    def is_retreating(self, frame_height: int, margin_ratio: float = 0.06) -> bool:
        """Tra ve True neu xe di lui ro ret len tren (ra xa cong) qua nguong margin_ratio."""
        if self.hits < 3 or frame_height <= 0:
            return False
        return (self.last_anchor_y - self.first_anchor_y) < -(float(frame_height) * float(margin_ratio))

    def is_advancing(self, frame_height: int, min_forward_ratio: float = 0.025) -> bool:
        """Tra ve True neu xe di chuyen tien xuong huong barie it nhat min_forward_ratio chieu cao khung hinh."""
        if self.hits < 2 or frame_height <= 0:
            return False
        return (self.last_anchor_y - self.first_anchor_y) >= (float(frame_height) * float(min_forward_ratio))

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

        # Xóa các track quá hạn (mất dấu quá max_age frames)
        self.tracks = [t for t in self.tracks if t.time_since_update <= self.max_age]

        # Kiểm tra hành vi bám đuôi (Tailgating) giữa các track đang active
        self._detect_tailgating()

        return [t for t in self.tracks if t.hits >= self.min_hits]

    def _detect_tailgating(self):
        """
        Phát hiện xe bám đuôi: Hai xe cùng làn (độ lệch tâm X nhỏ)
        và khoảng cách theo trục Y (hướng di chuyển vào cổng) quá ngắn.
        """
        active_tracks = [t for t in self.tracks if t.time_since_update == 0]
        for i in range(len(active_tracks)):
            active_tracks[i].is_tailgating = False
            active_tracks[i].tailgating_target_id = None

        for i in range(len(active_tracks)):
            for j in range(i + 1, len(active_tracks)):
                t1, t2 = active_tracks[i], active_tracks[j]
                # t1_center_x, t2_center_x
                t1_cx = (t1.bbox[0] + t1.bbox[2]) / 2.0
                t2_cx = (t2.bbox[0] + t2.bbox[2]) / 2.0

                w1 = t1.bbox[2] - t1.bbox[0]
                w2 = t2.bbox[2] - t2.bbox[0]
                avg_w = (w1 + w2) / 2.0

                # Xe cùng làn nếu tâm X lệch dưới 40% bề rộng xe
                if abs(t1_cx - t2_cx) < (avg_w * 0.40):
                    # Khoảng cách theo trục dọc Y
                    h1 = t1.bbox[3] - t1.bbox[1]
                    h2 = t2.bbox[3] - t2.bbox[1]
                    avg_h = (h1 + h2) / 2.0

                    gap_y = abs((t1.bbox[1] + t1.bbox[3]) / 2.0 - (t2.bbox[1] + t2.bbox[3]) / 2.0)
                    if gap_y < (avg_h * 1.35):
                        # Bám đuôi sát nguy hiểm!
                        t1.is_tailgating = True
                        t1.tailgating_target_id = t2.track_id
                        t2.is_tailgating = True
                        t2.tailgating_target_id = t1.track_id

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
