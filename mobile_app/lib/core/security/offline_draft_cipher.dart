import 'dart:convert';
import 'dart:math';

import 'package:encrypt/encrypt.dart' as enc;
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Không có khoá mã hoá nháp ổn định trong secure storage (đọc/ghi/parse lỗi).
/// Cipher fail-closed: KHÔNG sinh khoá tạm trong RAM để tránh ghi đè dữ liệu cũ
/// bằng khoá không thể phục hồi ở lần mở app sau.
class OfflineDraftKeyUnavailable implements Exception {
  const OfflineDraftKeyUnavailable(this.message, {this.cause});

  final String message;
  final Object? cause;

  @override
  String toString() => message;
}

/// Ciphertext hỏng / bị sửa / sai định dạng — phân biệt với chuỗi rỗng hợp lệ.
class OfflineDraftDecryptException implements Exception {
  const OfflineDraftDecryptException(this.message, {this.cause});

  final String message;
  final Object? cause;

  @override
  String toString() => message;
}

/// Mã hoá AES-GCM dữ liệu nháp/ảnh offline. Khoá 256-bit nằm trong
/// Android Keystore / iOS Keychain qua flutter_secure_storage, không nằm cùng
/// SharedPreferences hay file ảnh.
class OfflineDraftCipher {
  OfflineDraftCipher._();

  static const String _keyStorageKey = 'benxehue_offline_draft_key_v1';
  static const String _stringPrefix = 'enc1:';
  static const String _bytesPrefix = 'BXHENC1:';
  static const FlutterSecureStorage _secureStorage = FlutterSecureStorage();
  static enc.Key? _key;
  static Future<void>? _initFuture;

  /// Hook test: thay nguồn đọc/ghi khoá (mặc định là flutter_secure_storage).
  @visibleForTesting
  static Future<String?> Function(String key)? debugReadKeyOverride;
  @visibleForTesting
  static Future<void> Function(String key, String value)? debugWriteKeyOverride;

  /// Gọi một lần trong main() trước runApp để nạp/tạo khoá từ secure storage.
  /// Lỗi được lan truyền rõ ràng; lần gọi sau được phép thử lại.
  static Future<void> ensureInitialized() async {
    final existing = _initFuture;
    if (existing != null) return existing;
    final future = _loadOrCreateKey();
    _initFuture = future;
    try {
      await future;
    } catch (_) {
      if (identical(_initFuture, future)) _initFuture = null;
      rethrow;
    }
  }

  static Future<String?> _readStoredKey() {
    final override = debugReadKeyOverride;
    if (override != null) return override(_keyStorageKey);
    return _secureStorage.read(key: _keyStorageKey);
  }

  static Future<void> _writeStoredKey(String value) {
    final override = debugWriteKeyOverride;
    if (override != null) return override(_keyStorageKey, value);
    return _secureStorage.write(key: _keyStorageKey, value: value);
  }

  static Future<void> _loadOrCreateKey() async {
    if (_key != null) return;
    String? stored;
    try {
      stored = await _readStoredKey();
    } catch (e) {
      // Không ghi đè khoá đã có nếu keystore tạm thời không đọc được.
      throw OfflineDraftKeyUnavailable(
        'Không đọc được khoá mã hoá nháp từ secure storage.',
        cause: e,
      );
    }
    if (stored != null && stored.isNotEmpty) {
      try {
        final bytes = base64Decode(stored);
        if (bytes.length != 32) {
          throw const FormatException('Khoá mã hoá nháp phải dài 32 byte.');
        }
        _key = enc.Key(bytes);
        return;
      } catch (e) {
        throw OfflineDraftKeyUnavailable(
          'Khoá mã hoá nháp trong secure storage không hợp lệ.',
          cause: e,
        );
      }
    }

    final random = Random.secure();
    final bytes = Uint8List.fromList(
      List<int>.generate(32, (_) => random.nextInt(256)),
    );
    try {
      await _writeStoredKey(base64Encode(bytes));
    } catch (e) {
      // Không có khoá ổn định → fail-closed, không dùng khoá tạm RAM.
      throw OfflineDraftKeyUnavailable(
        'Không lưu được khoá mã hoá nháp vào secure storage.',
        cause: e,
      );
    }
    _key = enc.Key(bytes);
  }

  static enc.Key _currentKey() {
    final current = _key;
    if (current != null) return current;
    throw const OfflineDraftKeyUnavailable(
      'Chưa có khoá mã hoá nháp ổn định. Hãy gọi OfflineDraftCipher.ensureInitialized() trước.',
    );
  }

  static enc.Encrypter _encrypter() =>
      enc.Encrypter(enc.AES(_currentKey(), mode: enc.AESMode.gcm));

  /// Reset trạng thái tĩnh cho test (mô phỏng tiến trình mới / keystore lỗi).
  @visibleForTesting
  static void debugResetForTest() {
    _key = null;
    _initFuture = null;
    debugReadKeyOverride = null;
    debugWriteKeyOverride = null;
  }

  static bool isEncryptedString(String value) =>
      value.startsWith(_stringPrefix);

  static bool isEncryptedBytes(Uint8List value) {
    try {
      return utf8.decode(value, allowMalformed: true).startsWith(_bytesPrefix);
    } catch (_) {
      return false;
    }
  }

  static String encryptString(String plaintext) {
    final iv = enc.IV.fromSecureRandom(12);
    final encrypted = _encrypter().encrypt(plaintext, iv: iv);
    return '$_stringPrefix${base64Encode(iv.bytes)}:${encrypted.base64}';
  }

  static String decryptString(String stored) {
    if (!isEncryptedString(stored)) {
      return stored; // dữ liệu legacy dạng plaintext
    }
    final parts = stored.substring(_stringPrefix.length).split(':');
    if (parts.length != 2 || parts[0].isEmpty || parts[1].isEmpty) {
      throw const OfflineDraftDecryptException(
        'Dữ liệu nháp mã hoá không đúng định dạng.',
      );
    }
    try {
      final iv = enc.IV.fromBase64(parts[0]);
      return _encrypter().decrypt64(parts[1], iv: iv);
    } on OfflineDraftKeyUnavailable {
      rethrow;
    } catch (e) {
      throw OfflineDraftDecryptException(
        'Không giải mã được dữ liệu nháp (có thể bị hỏng hoặc sai khoá).',
        cause: e,
      );
    }
  }

  static Uint8List encryptBytes(List<int> plainBytes) {
    final iv = enc.IV.fromSecureRandom(12);
    final encrypted = _encrypter().encryptBytes(plainBytes, iv: iv);
    return Uint8List.fromList(
      utf8.encode('$_bytesPrefix${base64Encode(iv.bytes)}:${encrypted.base64}'),
    );
  }

  static Uint8List decryptBytes(Uint8List storedBytes) {
    final text = utf8.decode(storedBytes, allowMalformed: true);
    if (!text.startsWith(_bytesPrefix)) return storedBytes; // file legacy
    final parts = text.substring(_bytesPrefix.length).split(':');
    if (parts.length != 2 || parts[0].isEmpty || parts[1].isEmpty) {
      throw const OfflineDraftDecryptException(
        'Tệp nháp mã hoá không đúng định dạng.',
      );
    }
    try {
      final iv = enc.IV.fromBase64(parts[0]);
      final decrypted = _encrypter().decryptBytes(
        enc.Encrypted.fromBase64(parts[1]),
        iv: iv,
      );
      return Uint8List.fromList(decrypted);
    } on OfflineDraftKeyUnavailable {
      rethrow;
    } catch (e) {
      throw OfflineDraftDecryptException(
        'Không giải mã được tệp nháp (có thể bị hỏng hoặc sai khoá).',
        cause: e,
      );
    }
  }
}
