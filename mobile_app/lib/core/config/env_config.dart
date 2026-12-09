import 'package:flutter/foundation.dart';

/// Runtime environment configuration for the Hue Bus Station mobile app.
///
/// Override at build/run time using:
/// `flutter run --dart-define=API_BASE_URL=http://192.168.1.62:8000/api`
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

  /// SHA-256 Base64/Hex certificate pin cho domain production (tùy chọn via --dart-define).
  static const String tlsCertPinSha256 = String.fromEnvironment(
    'TLS_CERT_PIN_SHA256',
    defaultValue: '',
  );

  static const List<Map<String, String>> serverPresets = [
    {
      'label': 'Cloud Server Bến xe Huế (Chính thức)',
      'url': 'https://benxehue.cloud/api',
      'desc': 'Máy chủ Đám mây 24/7 - Hoạt động độc lập trên 4G/Wi-Fi',
    },
    {
      'label': 'Wi-Fi LAN (Phòng Lab)',
      'url': 'http://192.168.1.62:8000/api',
      'desc': 'Chạy không dây khi PC & Điện thoại cùng bắt Wi-Fi',
    },
    {
      'label': 'USB Cáp ADB Reverse',
      'url': 'http://127.0.0.1:8000/api',
      'desc': 'Cắm cáp và chạy adb reverse tcp:8000 tcp:8000',
    },
    {
      'label': 'USB RNDIS Tethering',
      'url': 'http://10.253.232.175:8000/api',
      'desc': 'Chia sẻ mạng qua cáp USB',
    },
    {
      'label': 'Android Emulator',
      'url': 'http://10.0.2.2:8000/api',
      'desc': 'Dành cho máy ảo Android Studio',
    },
  ];

  /// Ẩn toàn bộ preset LAN/ADB/Emulator khỏi bản phát hành Production khi `!enableDevTools`.
  static List<Map<String, String>> get visibleServerPresets {
    if (enableDevTools || kDebugMode) {
      return serverPresets;
    }
    return serverPresets
        .where((p) => (p['url'] ?? '').startsWith('https://'))
        .toList();
  }
}
