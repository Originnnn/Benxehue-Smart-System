import '../../../core/security/offline_draft_cipher.dart';

export '../../../core/security/offline_draft_cipher.dart'
    show OfflineDraftKeyUnavailable, OfflineDraftDecryptException;

/// Lỗi khi đọc hàng đợi nháp ngoại tuyến (decrypt/JSON/khoá).
/// Phân biệt rõ với hàng đợi rỗng hợp lệ để UI không báo "Hàng đợi trống" giả
/// và mọi thao tác ghi phải fail-closed, không ghi đè blob cũ.
class OfflineDraftReadException implements Exception {
  const OfflineDraftReadException(this.message, {this.cause});

  final String message;
  final Object? cause;

  /// True khi nguyên nhân là thiếu khoá ổn định từ secure storage.
  bool get isKeyUnavailable => cause is OfflineDraftKeyUnavailable;

  @override
  String toString() => message;
}
