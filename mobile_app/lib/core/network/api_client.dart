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
  const ApiException(this.message, {this.statusCode, this.code});

  final String message;
  final int? statusCode;
  final String? code;

  /// Lỗi mạng/timeout hoặc 5xx/408/429: có thể thử lại an toàn bằng hàng đợi offline.
  /// Lỗi xác thực (401/403), validation (422) hay 4xx khác thì không được lưu offline.
  bool get isRetryableNetworkError {
    final status = statusCode;
    return status == null ||
        status == 408 ||
        status == 425 ||
        status == 429 ||
        status >= 500;
  }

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
    this.onPasswordChangeRequired,
    this.onBeforeBaseUrlChange,
    this.onServerChanged,
    this._allowedServerHosts,
    this.probeDioFactory,
  }) : _dio =
           dio ??
           Dio(
             BaseOptions(
               baseUrl: baseUrl,
               connectTimeout: const Duration(seconds: 8),
               receiveTimeout: const Duration(seconds: 12),
               headers: const <String, dynamic>{'Accept': 'application/json'},
             ),
           ) {
    // Bật TLS Certificate Pinning nếu cấu hình TLS_CERT_PIN_SHA256 qua --dart-define
    if (dio == null &&
        !kIsWeb &&
        EnvConfig.tlsCertPinSha256.trim().isNotEmpty) {
      _dio.httpClientAdapter = IOHttpClientAdapter(
        validateCertificate: (cert, host, port) {
          if (cert == null) return false;
          return matchesSha256Pin(cert.der, EnvConfig.tlsCertPinSha256);
        },
      );
    }

    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          await _ensureSavedServerUrlLoaded();
          options.baseUrl = _dio.options.baseUrl;
          // skipAuth: request công khai (vd detach FCM tới server cũ) không
          // được mang token phiên hiện tại.
          if (options.extra['skipAuth'] != true) {
            final token = await _tokenStore.readToken();
            if (token != null && token.isNotEmpty) {
              options.headers['Authorization'] = 'Bearer $token';
            }
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final options = error.requestOptions;
          final path = options.path;
          final skipUnauthorized = options.extra['skipUnauthorized'] == true;
          if (error.response?.statusCode == 401 &&
              !skipUnauthorized &&
              !path.contains('/auth/login') &&
              !path.contains('/devices/detach-token')) {
            // Chỉ xoá token + đăng xuất khi 401 thuộc về token đang hiện hành.
            // 401 về muộn của request phiên cũ (token A) không được phá phiên
            // mới (token B) — token compare chống race 401.
            final requestToken = _bearerTokenFrom(
              options.headers['Authorization'],
            );
            String? currentToken;
            try {
              currentToken = await _tokenStore.readToken();
            } catch (_) {
              currentToken = null;
            }
            if (requestToken != null && requestToken == currentToken) {
              await _tokenStore.clearToken();
              onUnauthorized?.call();
            }
          }
          if (error.response?.statusCode == 403) {
            final data = error.response?.data;
            if (data is Map) {
              final rawError = data['error'];
              final code =
                  data['code']?.toString() ??
                  (rawError is Map ? rawError['code']?.toString() : null);
              if (code == 'MUST_CHANGE_PASSWORD') {
                onPasswordChangeRequired?.call();
              }
            }
          }
          handler.next(error);
        },
      ),
    );
  }

  final TokenStore _tokenStore;
  final Dio _dio;
  final void Function()? onUnauthorized;
  final void Function()? onPasswordChangeRequired;
  /// Gọi TRƯỚC khi đổi server (base_url cũ vẫn đang hiệu lực): dùng để lưu
  /// bền vững entry detach FCM cho token đang gắn với server cũ.
  final Future<void> Function(String oldBaseUrl)? onBeforeBaseUrlChange;
  /// Gọi SAU khi đổi server: xoá phiên cục bộ; FCM cũ đã được enqueue.
  final void Function(String oldBaseUrl)? onServerChanged;
  final Set<String>? _allowedServerHosts;

  /// Factory tạo Dio tạm cho thao tác kiểm tra kết nối (không đụng _dio/token).
  final Dio Function(String baseUrl)? probeDioFactory;

  /// Host được phép đổi máy chủ; mặc định lấy theo cấu hình build hiện tại.
  Set<String> get allowedServerHosts =>
      _allowedServerHosts ?? EnvConfig.allowedApiHosts;
  Future<void>? _serverUrlLoadFuture;
  int _baseUrlRevision = 0;

  Future<void> _ensureSavedServerUrlLoaded() {
    return _serverUrlLoadFuture ??= _loadSavedServerUrl();
  }

  Future<void> _loadSavedServerUrl() async {
    final revision = _baseUrlRevision;
    final saved = await _tokenStore.readServerUrl();
    if (revision == _baseUrlRevision && saved != null && saved.isNotEmpty) {
      final normalized = normalizeBaseUrl(saved);
      if (isAllowedBaseUrl(normalized)) {
        _dio.options.baseUrl = normalized;
      } else {
        // URL lưu cũ không còn nằm trong allowlist: không dùng nó và không
        // giữ token có thể đã gắn với host đó.
        await _tokenStore.clearToken();
      }
    }
  }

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

  /// Chuẩn hoá URL API và bỏ dấu / cuối để so sánh host không bị coi là đổi.
  static String normalizeBaseUrl(String raw) {
    var clean = raw.trim();
    if (!clean.endsWith('/api') && !clean.endsWith('/api/')) {
      clean = clean.endsWith('/') ? '${clean}api' : '$clean/api';
    }
    return clean.replaceFirst(RegExp(r'/+$'), '');
  }

  bool isAllowedBaseUrl(String raw, {bool? requireHttps}) {
    final uri = Uri.tryParse(normalizeBaseUrl(raw));
    if (uri == null || uri.host.isEmpty) return false;
    final scheme = uri.scheme.toLowerCase();
    if (scheme != 'http' && scheme != 'https') return false;
    final mustHttps = requireHttps ?? EnvConfig.requireHttps;
    if (mustHttps && scheme != 'https') return false;
    return allowedServerHosts.contains(uri.host.toLowerCase());
  }

  static String? _bearerTokenFrom(Object? header) {
    if (header is! String) return null;
    final value = header.trim();
    if (!value.toLowerCase().startsWith('bearer ')) return null;
    final token = value.substring(7).trim();
    return token.isEmpty ? null : token;
  }

  /// Cập nhật địa chỉ IP / URL máy chủ mới và lưu vào storage
  Future<bool> updateBaseUrl(String newUrl) async {
    final clean = normalizeBaseUrl(newUrl);
    if (!isAllowedBaseUrl(clean)) {
      throw const ApiException('Máy chủ không nằm trong danh sách được phép.');
    }
    final previous = normalizeBaseUrl(_dio.options.baseUrl);
    if (clean == previous) {
      return false;
    }
    // Hàng đợi detach phải được lưu bền vững TRƯỚC khi đổi URL: token FCM
    // thuộc về máy chủ cũ nên phải gửi detach tới đúng base_url cũ.
    if (onBeforeBaseUrlChange != null) {
      try {
        await onBeforeBaseUrlChange!(previous);
      } catch (_) {}
    }
    _baseUrlRevision++;
    _dio.options.baseUrl = clean;
    await _tokenStore.writeServerUrl(clean);
    _baseUrlRevision++;
    _serverUrlLoadFuture = Future<void>.value();
    // Token cũ thuộc về máy chủ cũ: xoá trước khi bất kỳ request nào tới host mới.
    await _tokenStore.clearToken();
    if (onServerChanged != null) {
      onServerChanged!(previous);
    } else {
      onUnauthorized?.call();
    }
    return true;
  }

  /// Khởi tạo URL từ cấu hình đã lưu
  Future<void> initCustomBaseUrl() async {
    await _ensureSavedServerUrlLoaded();
  }

  /// Converts Dio/Laravel errors into a readable [ApiException].
  static ApiException parseError(
    Object error, {
    String fallback = 'Đã xảy ra lỗi kết nối máy chủ.',
  }) {
    if (error is ApiException) {
      return error;
    }

    if (error is DioException) {
      final statusCode = error.response?.statusCode;
      final data = error.response?.data;
      String? code;

      if (data is Map<String, dynamic>) {
        final errorObj = data['error'];
        code = data['code']?.toString();
        if (code == null && errorObj is Map<String, dynamic>) {
          code = errorObj['code']?.toString();
        }
        if (errorObj is Map<String, dynamic> && errorObj['message'] is String) {
          return ApiException(
            errorObj['message'] as String,
            statusCode: statusCode,
            code: code,
          );
        }
        if (data['message'] is String &&
            (data['message'] as String).isNotEmpty) {
          return ApiException(
            data['message'] as String,
            statusCode: statusCode,
            code: code,
          );
        }
      }

      if (error.type == DioExceptionType.connectionTimeout ||
          error.type == DioExceptionType.receiveTimeout) {
        return const ApiException(
          'Kết nối tới máy chủ Laravel bị quá thời gian.',
        );
      }

      if (error.type == DioExceptionType.connectionError) {
        return const ApiException(
          'Không thể kết nối tới máy chủ. Vui lòng kiểm tra mạng và thử lại.',
        );
      }

      return ApiException(fallback, statusCode: statusCode, code: code);
    }

    return ApiException(fallback);
  }

  /// Unwraps standard `{ success: true, data: ... }` JSON payloads.
  static Map<String, dynamic> unwrapDataMap(Response<dynamic> response) {
    final body = response.data;
    if (body is! Map<String, dynamic>) {
      throw const ApiException(
        'Phản hồi từ máy chủ không đúng định dạng JSON.',
      );
    }
    if (body['success'] != true) {
      final err = body['error'];
      final msg = err is Map<String, dynamic> && err['message'] is String
          ? err['message'] as String
          : (body['message'] as String? ?? 'Yêu cầu thất bại.');
      final code =
          body['code']?.toString() ??
          (err is Map<String, dynamic> ? err['code']?.toString() : null);
      throw ApiException(msg, statusCode: response.statusCode, code: code);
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
      throw const ApiException(
        'Phản hồi từ máy chủ không đúng định dạng JSON.',
      );
    }
    if (body['success'] != true) {
      final err = body['error'];
      final msg = err is Map<String, dynamic> && err['message'] is String
          ? err['message'] as String
          : (body['message'] as String? ?? 'Yêu cầu thất bại.');
      final code =
          body['code']?.toString() ??
          (err is Map<String, dynamic> ? err['code']?.toString() : null);
      throw ApiException(msg, statusCode: response.statusCode, code: code);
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
    return _parseSitemapResponse(response);
  }

  /// Kiểm tra một URL bằng Dio tạm, không ghi storage và không gắn token hiện tại.
  Future<SitemapPingResult> pingSitemapAt(String baseUrl) async {
    final normalized = normalizeBaseUrl(baseUrl);
    final probe =
        probeDioFactory?.call(normalized) ??
        Dio(
          BaseOptions(
            baseUrl: normalized,
            connectTimeout: const Duration(seconds: 8),
            receiveTimeout: const Duration(seconds: 12),
            headers: const <String, dynamic>{'Accept': 'application/json'},
          ),
        );
    final response = await probe.get<Map<String, dynamic>>('/sitemap');
    return _parseSitemapResponse(response);
  }

  SitemapPingResult _parseSitemapResponse(Response<dynamic> response) {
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
      message:
          'Kết nối Laravel API thành công ($kiosks kiosk, $zones khu vực).',
    );
  }
}
