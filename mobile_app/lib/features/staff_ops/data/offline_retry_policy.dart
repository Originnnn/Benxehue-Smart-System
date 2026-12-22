import '../../../core/network/api_client.dart';

/// Chính sách retry cho hàng đợi ngoại tuyến: lỗi mạng/5xx/429 retry theo
/// backoff tăng dần; 4xx còn lại dừng tự động retry để không lặp vô hạn.
class OfflineRetryPolicy {
  OfflineRetryPolicy._();

  static const Duration baseDelay = Duration(seconds: 30);
  static const Duration maxDelay = Duration(minutes: 30);

  static bool isRetryable(Object error) {
    if (error is ApiException) return error.isRetryableNetworkError;
    // Lỗi không xác định (IO/mạng/plugin) → thử lại theo backoff.
    return true;
  }

  static int? statusCodeOf(Object error) =>
      error is ApiException ? error.statusCode : null;

  /// 30s, 60s, 120s, 240s, 480s, 960s, 1800s (cap).
  static Duration delayForAttempt(int attempts) {
    final attempt = attempts < 1 ? 1 : attempts;
    final exponent = (attempt - 1).clamp(0, 6);
    final seconds = baseDelay.inSeconds * (1 << exponent);
    if (seconds > maxDelay.inSeconds) return maxDelay;
    return Duration(seconds: seconds);
  }

  static DateTime nextRetryAt(DateTime now, int attempts) =>
      now.add(delayForAttempt(attempts));
}
