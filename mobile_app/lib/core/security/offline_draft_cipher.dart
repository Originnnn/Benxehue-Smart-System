import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:encrypt/encrypt.dart' as enc;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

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

  /// Gọi một lần trong main() trước runApp để nạp/tạo khoá từ secure storage.
  static Future<void> ensureInitialized() {
    return _initFuture ??= _loadOrCreateKey();
  }

  static Future<void> _loadOrCreateKey() async {
    if (_key != null) return;
    var canPersistKey = true;
    try {
      final stored = await _secureStorage.read(key: _keyStorageKey);
      if (stored != null && stored.isNotEmpty) {
        final bytes = base64Decode(stored);
        if (bytes.length == 32) {
          _key = enc.Key(bytes);
          return;
        }
      }
    } catch (_) {
      // Không ghi đè khoá đã có nếu keystore tạm thời không đọc được.
      canPersistKey = false;
    }

    final random = Random.secure();
    final bytes = Uint8List.fromList(
      List<int>.generate(32, (_) => random.nextInt(256)),
    );
    _key = enc.Key(bytes);
    if (canPersistKey) {
      try {
        await _secureStorage.write(
          key: _keyStorageKey,
          value: base64Encode(bytes),
        );
      } catch (_) {
        // Trong test/headless: vẫn dùng khoá trong bộ nhớ, không ghi plaintext.
      }
    }
  }

  static enc.Key _currentKey() {
    final current = _key;
    if (current != null) return current;
    // Fallback chỉ dùng khi main() chưa kịp khởi tạo (widget test).
    final random = Random.secure();
    final fallback = enc.Key(
      Uint8List.fromList(List<int>.generate(32, (_) => random.nextInt(256))),
    );
    _key = fallback;
    return fallback;
  }

  static enc.Encrypter _encrypter() =>
      enc.Encrypter(enc.AES(_currentKey(), mode: enc.AESMode.gcm));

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
    if (parts.length != 2) return '';
    final iv = enc.IV.fromBase64(parts[0]);
    return _encrypter().decrypt64(parts[1], iv: iv);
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
    if (parts.length != 2) return Uint8List(0);
    final iv = enc.IV.fromBase64(parts[0]);
    final decrypted = _encrypter().decryptBytes(
      enc.Encrypted.fromBase64(parts[1]),
      iv: iv,
    );
    return Uint8List.fromList(decrypted);
  }
}
