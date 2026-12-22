import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path_provider/path_provider.dart';

import '../../../core/security/offline_draft_cipher.dart';

/// Tiện ích sao chép ảnh tạm (từ image_picker cache) sang ApplicationDocumentsDirectory
/// để hệ điều hành không tự dọn mất ảnh trước khi bản nháp offline được đồng bộ.
class OfflineFileHelper {
  OfflineFileHelper._();

  static Future<Directory?> _getDocumentsDirectorySafe() async {
    try {
      return await getApplicationDocumentsDirectory().timeout(
        const Duration(seconds: 1),
      );
    } catch (_) {
      return null;
    }
  }

  static Future<String?> persistToDocuments(
    String? sourcePath, {
    String subfolder = 'offline_evidence',
  }) async {
    if (sourcePath == null || sourcePath.trim().isEmpty || kIsWeb) {
      return sourcePath;
    }

    try {
      final src = File(sourcePath);
      if (!src.existsSync()) {
        return sourcePath;
      }
      // Tệp đã nằm trong thư mục ngoại tuyến do ứng dụng quản lý thì giữ nguyên.
      final parentSegments = src.parent.path
          .replaceAll('\\', '/')
          .split('/')
          .where((e) => e.isNotEmpty)
          .toList();
      if (parentSegments.isNotEmpty &&
          parentSegments.last.startsWith('offline_')) {
        final currentBytes = src.readAsBytesSync();
        if (!OfflineDraftCipher.isEncryptedBytes(currentBytes)) {
          src.writeAsBytesSync(
            OfflineDraftCipher.encryptBytes(currentBytes),
            flush: true,
          );
        }
        return sourcePath;
      }

      final docsDir = await _getDocumentsDirectorySafe();
      if (docsDir == null) return sourcePath;
      final targetDir = Directory(
        '${docsDir.path}${Platform.pathSeparator}$subfolder',
      );
      if (!targetDir.existsSync()) {
        targetDir.createSync(recursive: true);
      }

      // Nếu tệp đã nằm trong thư mục Documents rồi thì không cần copy lại
      if (_isPathInside(src.path, targetDir.path)) {
        return src.path;
      }

      final rawName = src.uri.pathSegments.isNotEmpty
          ? src.uri.pathSegments.last
          : 'img.jpg';
      final safeName = rawName.replaceAll(RegExp(r'[^A-Za-z0-9._-]'), '_');
      final destPath =
          '${targetDir.path}${Platform.pathSeparator}${DateTime.now().microsecondsSinceEpoch}_$safeName';
      File(destPath).writeAsBytesSync(
        OfflineDraftCipher.encryptBytes(src.readAsBytesSync()),
        flush: true,
      );
      return destPath;
    } catch (_) {
      // Fallback an toàn (VD: môi trường headless widget test chưa mock path_provider)
      return sourcePath;
    }
  }

  /// Lưu trực tiếp mảng byte (vd: ảnh chữ ký PNG trong bộ nhớ) xuống thư mục
  /// Documents để không bị mất khi ứng dụng đóng trước lúc đồng bộ.
  static Future<String?> persistBytesToDocuments(
    Uint8List bytes, {
    required String filename,
    String subfolder = 'offline_evidence',
  }) async {
    if (bytes.isEmpty || kIsWeb) return null;

    final safeName = filename.trim().replaceAll(
      RegExp(r'[^A-Za-z0-9._-]'),
      '_',
    );
    if (safeName.isEmpty) return null;

    final destName = '${DateTime.now().microsecondsSinceEpoch}_$safeName';
    final baseDir = await _getDocumentsDirectorySafe() ?? Directory.systemTemp;

    try {
      return _writeBytesSync(
        baseDir,
        subfolder,
        destName,
        OfflineDraftCipher.encryptBytes(bytes),
      );
    } catch (_) {
      try {
        return _writeBytesSync(
          Directory.systemTemp,
          subfolder,
          destName,
          OfflineDraftCipher.encryptBytes(bytes),
        );
      } catch (_) {
        return null;
      }
    }
  }

  static String _writeBytesSync(
    Directory baseDir,
    String subfolder,
    String filename,
    Uint8List bytes,
  ) {
    final targetDir = Directory(
      '${baseDir.path}${Platform.pathSeparator}$subfolder',
    );
    if (!targetDir.existsSync()) {
      targetDir.createSync(recursive: true);
    }
    final destPath = '${targetDir.path}${Platform.pathSeparator}$filename';
    File(destPath).writeAsBytesSync(bytes, flush: true);
    return destPath;
  }

  static Future<void> deletePersistedFile(String? filePath) async {
    if (filePath == null || filePath.trim().isEmpty || kIsWeb) return;
    try {
      final tempRoot = Directory.systemTemp.path;
      if (_isManagedTempPath(filePath, tempRoot)) {
        _deleteIfExistsSync(filePath);
        return;
      }
    } catch (_) {}

    try {
      final docsDir = await _getDocumentsDirectorySafe();
      if (docsDir != null && _isPathInside(filePath, docsDir.path)) {
        _deleteIfExistsSync(filePath);
      }
    } catch (_) {}
  }

  /// Đọc file offline đã mã hoá (hoặc file plaintext legacy) và trả bytes rõ.
  static Uint8List readDecryptedBytes(String filePath) {
    return OfflineDraftCipher.decryptBytes(File(filePath).readAsBytesSync());
  }

  /// Tạo XFile từ file đã mã hoá để gửi multipart mà không ghi bản rõ ra đĩa.
  static XFile? xfileFromStoredPath(String? filePath) {
    if (filePath == null || filePath.trim().isEmpty) return null;
    if (kIsWeb || !File(filePath).existsSync()) return null;
    try {
      final bytes = readDecryptedBytes(filePath);
      final name = filePath.split(Platform.pathSeparator).last;
      return XFile.fromData(bytes, path: filePath, name: name);
    } catch (_) {
      return null;
    }
  }

  static bool _isPathInside(String filePath, String rootPath) {
    final normalizedFile = filePath.replaceAll('\\', '/');
    final normalizedRoot = rootPath
        .replaceAll('\\', '/')
        .replaceAll(RegExp(r'/+$'), '');
    return normalizedFile == normalizedRoot ||
        normalizedFile.startsWith('$normalizedRoot/');
  }

  static bool _isManagedTempPath(String filePath, String tempRoot) {
    if (!_isPathInside(filePath, tempRoot)) return false;
    final normalizedFile = filePath.replaceAll('\\', '/');
    final normalizedRoot = tempRoot
        .replaceAll('\\', '/')
        .replaceAll(RegExp(r'/+$'), '');
    final relative = normalizedFile.substring(normalizedRoot.length + 1);
    return relative.split('/').any((segment) => segment.startsWith('offline_'));
  }

  static void _deleteIfExistsSync(String filePath) {
    final f = File(filePath);
    if (f.existsSync()) {
      f.deleteSync();
    }
  }
}
