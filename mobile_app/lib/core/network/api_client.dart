import 'dart:convert';
import 'package:crypto/crypto.dart';
import 'package:dio/dio.dart';
import 'package:dio/io.dart';
import 'package:flutter/foundation.dart';

import '../config/env_config.dart';
import '../storage/token_storage.dart';

/// Result returned by the Stage 0 backend connectivity check (`/api/sitemap`).
class SitemapPingResult {
  const SitemapPingResult({
    required this.success,
    required this.kioskCount,
    required this.zoneCount,
    required this.message,
  });

  final bool success;
  final int kioskCount;
  final int zoneCount;
  final String message;
}

/// Normalized API error with a Vietnamese user-facing message.
class ApiException implements Exception {
  const ApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

/// Shared Dio client configured for Laravel JSON & Sanctum Bearer authentication.
class ApiClient {
  ApiClient({
    required this._tokenStore,
    String baseUrl = EnvConfig.apiBaseUrl,
    Dio? dio,
    this.onUnauthorized,
  }) : _dio = dio ??
            Dio(
              BaseOptions(
                baseUrl: baseUrl,
                connectTimeout: const Duration(seconds: 8),
                receiveTimeout: const Duration(seconds: 12),
                headers: const <String, dynamic>{
                  'Accept': 'application/json',
                },
              ),
            ) {
    // Bật TLS Certificate Pinning nếu cấu hình TLS_CERT_PIN_SHA256 qua --dart-define
    if (dio == null && !kIsWeb && EnvConfig.tlsCertPinSha256.trim().isNotEmpty) {
      _dio.httpClientAdapter = IOHttpClientAdapter(
        validateCertificate: (cert, host, port) {
          if (cert == null) return false;
          if (host == 'localhost' || host == '127.0.0.1' || host == '10.0.2.2') {
            return true;
          }
          return matchesSha256Pin(cert.der, EnvConfig.tlsCertPinSha256);
        },
      );
    }

    // Khôi phục URL máy chủ tùy biến (nếu đã lưu)
    _tokenStore.readServerUrl().then((saved) {
      if (saved != null && saved.isNotEmpty) {
        _dio.options.baseUrl = saved;
      }
    });

    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _tokenStore.readToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          if (error.response?.statusCode == 401) {
            await _tokenStore.clearToken();
            onUnauthorized?.call();
          }
          handler.next(error);
        },
      ),
    );
  }

  final TokenStore _tokenStore;
  final Dio _dio;
  final void Function()? onUnauthorized;

  /// Đối chiếu chứng chỉ X.509 DER với 1 hoặc nhiều mã pin SHA-256 (Hex hoặc Base64, phân tách dấu phẩy).
  static bool matchesSha256Pin(List<int> derBytes, String configuredPins) {
    final pins = configuredPins
        .split(',')
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList();
    if (pins.isEmpty) return true;

    final digest = sha256.convert(derBytes);
    final hexDigest = digest.toString().toLowerCase();
    final b64Digest = base64.encode(digest.bytes);

    for (final rawPin in pins) {
      final normalizedHex = rawPin.replaceAll(':', '').toLowerCase();
      if (normalizedHex == hexDigest || rawPin == b64Digest) {
        return true;
      }
    }
    return false;
  }

  Dio get dio => _dio;

  String get currentBaseUrl => _dio.options.baseUrl;

  /// Cập nhật địa chỉ IP / URL máy chủ mới và lưu vào storage
  Future<void> updateBaseUrl(String newUrl) async {
    var clean = newUrl.trim();
    if (!clean.endsWith('/api') && !clean.endsWith('/api/')) {
      clean = clean.endsWith('/') ? '${clean}api' : '$clean/api';
    }
    _dio.options.baseUrl = clean;
    await _tokenStore.writeServerUrl(clean);
  }

  /// Khởi tạo URL từ cấu hình đã lưu
  Future<void> initCustomBaseUrl() async {
    final saved = await _tokenStore.readServerUrl();
    if (saved != null && saved.isNotEmpty) {
      _dio.options.baseUrl = saved;
    }
  }

  /// Converts Dio/Laravel errors into a readable [ApiException].
  static ApiException parseError(Object error, {String fallback = 'Đã xảy ra lỗi kết nối máy chủ.'}) {
    if (error is ApiException) {
      return error;
    }

    if (error is DioException) {
      final statusCode = error.response?.statusCode;
      final data = error.response?.data;

      if (data is Map<String, dynamic>) {
        final errorObj = data['error'];
        if (errorObj is Map<String, dynamic> && errorObj['message'] is String) {
          return ApiException(errorObj['message'] as String, statusCode: statusCode);
        }
        if (data['message'] is String && (data['message'] as String).isNotEmpty) {
          return ApiException(data['message'] as String, statusCode: statusCode);
        }
      }

      if (error.type == DioExceptionType.connectionTimeout ||
          error.type == DioExceptionType.receiveTimeout) {
        return const ApiException('Kết nối tới máy chủ Laravel bị quá thời gian.');
      }

      if (error.type == DioExceptionType.connectionError) {
        return const ApiException(
          'Không thể kết nối tới máy chủ Laravel. Hãy kiểm tra adb reverse tcp:8000 tcp:8000 hoặc API URL.',
        );
      }

      return ApiException(fallback, statusCode: statusCode);
    }

    return ApiException(fallback);
  }

  /// Unwraps standard `{ success: true, data: ... }` JSON payloads.
  static Map<String, dynamic> unwrapDataMap(Response<dynamic> response) {
    final body = response.data;
    if (body is! Map<String, dynamic>) {
      throw const ApiException('Phản hồi từ máy chủ không đúng định dạng JSON.');
    }
    if (body['success'] != true) {
      final err = body['error'];
      final msg = err is Map<String, dynamic> && err['message'] is String
          ? err['message'] as String
          : (body['message'] as String? ?? 'Yêu cầu thất bại.');
      throw ApiException(msg, statusCode: response.statusCode);
    }
    final data = body['data'];
    if (data is Map<String, dynamic>) {
      return data;
    }
    return const <String, dynamic>{};
  }

  /// Unwraps `{ success: true, data: [...] }` list payloads.
  static List<dynamic> unwrapDataList(Response<dynamic> response) {
    final body = response.data;
    if (body is! Map<String, dynamic>) {
      throw const ApiException('Phản hồi từ máy chủ không đúng định dạng JSON.');
    }
    if (body['success'] != true) {
      final err = body['error'];
      final msg = err is Map<String, dynamic> && err['message'] is String
          ? err['message'] as String
          : (body['message'] as String? ?? 'Yêu cầu thất bại.');
      throw ApiException(msg, statusCode: response.statusCode);
    }
    final data = body['data'];
    if (data is List<dynamic>) {
      return data;
    }
    return const <dynamic>[];
  }

  /// Verifies backend reachability against Laravel's public `/api/sitemap` endpoint.
  Future<SitemapPingResult> pingSitemap() async {
    final response = await _dio.get<Map<String, dynamic>>('/sitemap');
    final body = response.data ?? const <String, dynamic>{};
    final success = body['success'] == true;
    final data = body['data'];

    if (!success || data is! Map<String, dynamic>) {
      return const SitemapPingResult(
        success: false,
        kioskCount: 0,
        zoneCount: 0,
        message: 'Phản hồi API không đúng định dạng mong đợi.',
      );
    }

    final kiosks = data['kiosks'] is List ? (data['kiosks'] as List).length : 0;
    final zones = data['zones'] is List ? (data['zones'] as List).length : 0;

    return SitemapPingResult(
      success: true,
      kioskCount: kiosks,
      zoneCount: zones,
      message: 'Kết nối Laravel API thành công ($kiosks kiosk, $zones khu vực).',
    );
  }
}
