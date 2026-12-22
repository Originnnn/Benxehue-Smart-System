import 'offline_draft_errors.dart';

/// Trạng thái hàng đợi ngoại tuyến: danh sách nháp + lỗi đọc (nếu có).
/// [readError] khác null nghĩa là KHÔNG thể kết luận hàng đợi rỗng.
class OfflineQueueState<T> {
  const OfflineQueueState({this.drafts = const [], this.readError});

  final List<T> drafts;
  final OfflineDraftReadException? readError;

  bool get hasReadError => readError != null;
}
