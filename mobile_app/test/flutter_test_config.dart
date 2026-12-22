import 'dart:async';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/security/offline_draft_cipher.dart';

/// Khởi tạo khoá mã hoá nháp ổn định cho toàn bộ test suite (môi trường test
/// không có Android Keystore/iOS Keychain thật). Cipher fail-closed nên mọi
/// test dùng OfflineUtilityStorage/OfflineViolationStorage cần khoá này.
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  TestWidgetsFlutterBinding.ensureInitialized();
  FlutterSecureStorage.setMockInitialValues({});
  await OfflineDraftCipher.ensureInitialized();
  await testMain();
}
