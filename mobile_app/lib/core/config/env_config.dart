import 'package:flutter/foundation.dart';

/// Runtime environment configuration for the Hue Bus Station mobile app.
///
/// Override at build/run time using:
/// `flutter run --dart-define=API_BASE_URL=http://<IP-LAN>:8000/api` (debug)
/// `flutter build apk --release --dart-define=API_BASE_URL=https://api.<domain>/api`
class EnvConfig {
  EnvConfig._();

  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://benxehue.cloud/api',
  );

  static const bool enableDevTools = bool.fromEnvironment(
    'ENABLE_DEV_TOOLS',
    defaultValue: false,
  );

  /// Chỉ debug/profile: release luôn false kể cả khi truyền ENABLE_DEV_TOOLS,
  /// để nhánh demo/simulate bị loại khỏi bản phát hành.
  static const bool showDevTools = !kReleaseMode && enableDevTools;

  /// SHA-256 Base64/Hex certificate pin cho domain production (tùy chọn via --dart-define).
  static const String tlsCertPinSha256 = String.fromEnvironment(
    'TLS_CERT_PIN_SHA256',
    defaultValue: '',
  );

  /// Danh sách host API bổ sung, phân tách bằng dấu phẩy.
  static const String _allowedApiHostsFromDefine = String.fromEnvironment(
    'API_ALLOWED_HOSTS',
    defaultValue: '',
  );

  /// Release/profile bắt buộc HTTPS. Chỉ bản debug mới cho phép HTTP LAN qua
  /// API_BASE_URL/API_ALLOWED_HOSTS cấu hình lúc build; không cần DEV_TOOLS.
  static bool get requireHttps => !kDebugMode;

  /// Allowlist host cho tính năng đổi máy chủ. Chỉ lấy host từ API_BASE_URL và
  /// API_ALLOWED_HOSTS — không nhúng IP LAN hard-code vào bản release.
  static Set<String> get allowedApiHosts {
    final hosts = <String>{};
    final base = Uri.tryParse(apiBaseUrl);
    if (base != null && base.host.isNotEmpty) {
      hosts.add(base.host.toLowerCase());
    }
    for (final raw in _allowedApiHostsFromDefine.split(',')) {
      final host = raw.trim().toLowerCase();
      if (host.isNotEmpty) hosts.add(host);
    }
    return hosts;
  }

  /// Mẫu địa chỉ được sinh từ cấu hình build-time, không có IP hard-code.
  static List<Map<String, String>> get serverPresets {
    final result = <Map<String, String>>[];
    final base = Uri.tryParse(apiBaseUrl);
    if (base != null && base.host.isNotEmpty) {
      result.add({
        'label': 'Máy chủ đã cấu hình (${base.host})',
        'url': apiBaseUrl,
        'desc': 'Endpoint từ API_BASE_URL lúc build',
      });
    }
    final scheme = requireHttps
        ? 'https'
        : (base != null && base.scheme.isNotEmpty ? base.scheme : 'https');
    for (final host in allowedApiHosts) {
      if (base != null && base.host.toLowerCase() == host) continue;
      result.add({
        'label': 'Máy chủ cho phép ($host)',
        'url': '$scheme://$host/api',
        'desc': 'Host từ API_ALLOWED_HOSTS lúc build',
      });
    }
    return result;
  }

  /// Giữ tên cũ cho tương thích; bản release không còn ẩn/hiện preset theo
  /// ENABLE_DEV_TOOLS mà mọi endpoint đều phải thuộc allowlist build-time.
  static List<Map<String, String>> get visibleServerPresets => serverPresets;
}
