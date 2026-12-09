import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:path_provider/path_provider.dart';

/// Tiện ích sao chép ảnh tạm (từ image_picker cache) sang ApplicationDocumentsDirectory
/// để hệ điều hành không tự dọn mất ảnh trước khi bản nháp offline được đồng bộ.
class OfflineFileHelper {
  OfflineFileHelper._();

  static Future<String?> persistToDocuments(
    String? sourcePath, {
    String subfolder = 'offline_evidence',
  }) async {
    if (sourcePath == null || sourcePath.trim().isEmpty || kIsWeb) {
      return sourcePath;
    }

    try {
      final src = File(sourcePath);
      if (!await src.exists()) {
        return sourcePath;
      }

      final docsDir = await getApplicationDocumentsDirectory();
      final targetDir = Directory('${docsDir.path}${Platform.pathSeparator}$subfolder');
      if (!await targetDir.exists()) {
        await targetDir.create(recursive: true);
      }

      // Nếu tệp đã nằm trong thư mục Documents rồi thì không cần copy lại
      if (src.path.startsWith(targetDir.path)) {
        return src.path;
      }

      final rawName = src.uri.pathSegments.isNotEmpty ? src.uri.pathSegments.last : 'img.jpg';
      final safeName = rawName.replaceAll(RegExp(r'[^A-Za-z0-9._-]'), '_');
      final destPath =
          '${targetDir.path}${Platform.pathSeparator}${DateTime.now().microsecondsSinceEpoch}_$safeName';
      final copied = await src.copy(destPath);
      return copied.path;
    } catch (_) {
      // Fallback an toàn (VD: môi trường headless widget test chưa mock path_provider)
      return sourcePath;
    }
  }

  static Future<void> deletePersistedFile(String? filePath) async {
    if (filePath == null || filePath.trim().isEmpty || kIsWeb) return;
    try {
      final docsDir = await getApplicationDocumentsDirectory();
      if (!filePath.startsWith(docsDir.path)) return;
      final f = File(filePath);
      if (await f.exists()) {
        await f.delete();
      }
    } catch (_) {}
  }
}
