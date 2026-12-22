import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:dio/dio.dart';

import '../../features/staff_ops/data/offline_utility_storage.dart';
import '../navigation/navigation_badge_provider.dart';
import '../network/api_client.dart';
import '../network/api_providers.dart';
import 'fcm_bootstrap.dart';

/// Mô hình một thông báo hệ thống / đẩy nhận được trên thiết bị
class AppNotificationItem {
  const AppNotificationItem({
    required this.id,
    required this.title,
    required this.body,
    required this.type,
    required this.timestamp,
    this.payload = const {},
    this.isRead = false,
  });

  final String id;
  final String title;
  final String body;
  final String type; // 'vetc', 'merchant', 'ops', 'general'
  final DateTime timestamp;
  final Map<String, dynamic> payload;
  final bool isRead;

  AppNotificationItem copyWith({
    String? id,
    String? title,
    String? body,
    String? type,
    DateTime? timestamp,
    Map<String, dynamic>? payload,
    bool? isRead,
  }) {
    return AppNotificationItem(
      id: id ?? this.id,
      title: title ?? this.title,
      body: body ?? this.body,
      type: type ?? this.type,
      timestamp: timestamp ?? this.timestamp,
      payload: payload ?? this.payload,
      isRead: isRead ?? this.isRead,
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'title': title,
    'body': body,
    'type': type,
    'timestamp': timestamp.toIso8601String(),
    'payload': payload,
    'isRead': isRead,
  };

  factory AppNotificationItem.fromJson(Map<String, dynamic> json) {
    final rawTime = (json['created_at'] ?? json['timestamp'])?.toString();
    final rawPayload = json['meta'] ?? json['payload'];
    final rawRead = json.containsKey('is_read')
        ? json['is_read']
        : json['isRead'];

    return AppNotificationItem(
      id: (json['id'] ?? 'notif_${DateTime.now().millisecondsSinceEpoch}')
          .toString(),
      title: (json['title'] ?? 'Thông báo mới').toString(),
      body: (json['body'] ?? '').toString(),
      type: (json['type'] ?? 'general').toString(),
      timestamp: rawTime != null
          ? DateTime.tryParse(rawTime) ?? DateTime.now()
          : DateTime.now(),
      payload: rawPayload is Map<String, dynamic> ? rawPayload : const {},
      isRead: rawRead == true,
    );
  }
}

/// Một entry trong hàng đợi detach FCM token bền vững.
///
/// Entry được ghi xuống SharedPreferences TRƯỚC khi gọi mạng để không mất
/// token khi logout/401/đổi server lúc offline hoặc app bị kill giữa chừng.
class PendingDeviceTokenDetach {
  const PendingDeviceTokenDetach({
    required this.fcmToken,
    required this.baseUrl,
    required this.attempts,
    required this.nextAttemptAt,
    required this.createdAt,
  });

  final String fcmToken;
  final String baseUrl;
  final int attempts;
  final DateTime nextAttemptAt;
  final DateTime createdAt;

  Map<String, dynamic> toJson() => {
    'fcm_token': fcmToken,
    'base_url': baseUrl,
    'attempts': attempts,
    'next_attempt_at': nextAttemptAt.millisecondsSinceEpoch,
    'created_at': createdAt.millisecondsSinceEpoch,
  };

  factory PendingDeviceTokenDetach.fromJson(Map<String, dynamic> json) {
    final attemptsRaw = json['attempts'];
    DateTime parseTime(dynamic raw) {
      if (raw is num) {
        return DateTime.fromMillisecondsSinceEpoch(raw.toInt(), isUtc: true);
      }
      return DateTime.tryParse(raw?.toString() ?? '') ??
          DateTime.fromMillisecondsSinceEpoch(0, isUtc: true);
    }

    return PendingDeviceTokenDetach(
      fcmToken: (json['fcm_token'] ?? '').toString(),
      baseUrl: (json['base_url'] ?? '').toString(),
      attempts: attemptsRaw is num
          ? attemptsRaw.toInt()
          : int.tryParse(attemptsRaw?.toString() ?? '') ?? 0,
      nextAttemptAt: parseTime(json['next_attempt_at']),
      createdAt: parseTime(json['created_at']),
    );
  }

  PendingDeviceTokenDetach copyWith({int? attempts, DateTime? nextAttemptAt}) {
    return PendingDeviceTokenDetach(
      fcmToken: fcmToken,
      baseUrl: baseUrl,
      attempts: attempts ?? this.attempts,
      nextAttemptAt: nextAttemptAt ?? this.nextAttemptAt,
      createdAt: createdAt,
    );
  }
}

enum _DetachOutcome { delivered, retryable, rejected }

/// Dịch vụ quản lý Device Token và tiếp nhận thông báo đẩy FCM trên Mobile
class PushNotificationClient {
  PushNotificationClient({
    required this.apiClient,
    this.prefs,
    this.externalFcmTokenProvider,
    DateTime Function()? now,
    Duration Function(int attempt)? retryBackoff,
  }) : _now = now ?? DateTime.now,
       _retryBackoff = retryBackoff ?? defaultRetryBackoff;

  final ApiClient apiClient;
  final SharedPreferences? prefs;
  final Future<String?> Function()? externalFcmTokenProvider;
  final DateTime Function() _now;
  final Duration Function(int attempt) _retryBackoff;

  static const String _tokenStorageKey = 'benxehue_fcm_device_token';
  static const String detachQueueStorageKey = 'benxehue_fcm_detach_queue';
  static String? _inMemoryToken;

  final List<PendingDeviceTokenDetach> _memoryDetachQueue = [];
  Timer? _retryTimer;
  Future<void>? _flushFuture;

  /// Backoff mặc định: 30s, 60s, 120s… tối đa 1 giờ.
  static Duration defaultRetryBackoff(int attempt) {
    var seconds = 30;
    for (var i = 1; i < attempt; i++) {
      seconds *= 2;
      if (seconds >= 3600) return const Duration(hours: 1);
    }
    return Duration(seconds: seconds);
  }

  /// Lưu token thật từ FirebaseMessaging (hoặc onTokenRefresh)
  Future<void> saveExternalToken(String token) async {
    if (token.trim().isEmpty) return;
    _inMemoryToken = token.trim();
    if (prefs != null) {
      await prefs!.setString(_tokenStorageKey, _inMemoryToken!);
    }
  }

  /// Lấy FCM Device Token (ưu tiên provider Firebase thật, fallback token cục bộ)
  Future<String> getDeviceToken() async {
    if (externalFcmTokenProvider != null) {
      try {
        final realToken = await externalFcmTokenProvider!();
        if (realToken != null && realToken.trim().isNotEmpty) {
          await saveExternalToken(realToken);
          return realToken.trim();
        }
      } catch (_) {}
    }

    final stored = prefs?.getString(_tokenStorageKey) ?? _inMemoryToken;
    if (stored != null && stored.isNotEmpty) {
      return stored;
    }

    // Sinh token thiết bị duy nhất
    final newToken = 'fcm_device_${DateTime.now().millisecondsSinceEpoch}';
    if (prefs != null) {
      await prefs!.setString(_tokenStorageKey, newToken);
    } else {
      _inMemoryToken = newToken;
    }

    return newToken;
  }

  Future<String?> _resolveKnownDeviceToken() async {
    if (externalFcmTokenProvider != null) {
      try {
        final realToken = await externalFcmTokenProvider!();
        if (realToken != null && realToken.trim().isNotEmpty) {
          await saveExternalToken(realToken);
          return realToken.trim();
        }
      } catch (_) {}
    }
    final stored = prefs?.getString(_tokenStorageKey) ?? _inMemoryToken;
    if (stored != null && stored.trim().isNotEmpty) {
      return stored.trim();
    }
    return null;
  }

  /// Đăng ký FCM Device Token lên máy chủ trung tâm Bến xe Huế
  Future<bool> registerDeviceToken({String? customToken}) async {
    // Thử gửi lại các entry detach cũ (best-effort) trước khi đăng ký token mới.
    try {
      await flushDetachQueue();
    } catch (_) {}
    try {
      String? token = customToken?.trim();
      if (token == null || token.isEmpty) {
        if (externalFcmTokenProvider != null) {
          String? realToken;
          try {
            realToken = await externalFcmTokenProvider!();
          } catch (_) {
            return false;
          }
          token = realToken?.trim();
          if (token == null || token.isEmpty) {
            return false;
          }
          await saveExternalToken(token);
        } else {
          token = (await getDeviceToken()).trim();
          if (token.isEmpty) return false;
        }
      }

      final response = await apiClient.dio.post<Map<String, dynamic>>(
        '/v1/devices/register-token',
        data: {
          'fcm_token': token,
          'platform': defaultTargetPlatform == TargetPlatform.iOS
              ? 'ios'
              : 'android',
          'device_name': 'BenXeHue Client (${defaultTargetPlatform.name})',
        },
      );

      if (response.statusCode == 200) {
        // Token vừa được đăng ký lại trên server hiện tại: entry detach cũ
        // cùng token + base_url trở nên lỗi thời (nếu giữ, timer retry sẽ tự
        // gỡ token vừa đăng ký sau logout → login lại).
        await _dropPendingDetachFor(
          fcmToken: token,
          baseUrl: apiClient.currentBaseUrl,
        );
      }
      return response.statusCode == 200;
    } catch (_) {
      // Bỏ qua lỗi mạng khi đăng ký token nền để không chặn luồng đăng nhập
      return false;
    }
  }

  /// Danh sách entry detach còn tồn (đọc từ SharedPreferences).
  List<PendingDeviceTokenDetach> get pendingDetachEntries =>
      List<PendingDeviceTokenDetach>.unmodifiable(_readDetachQueue());

  List<PendingDeviceTokenDetach> _readDetachQueue() {
    final raw = prefs?.getString(detachQueueStorageKey);
    if (raw == null || raw.isEmpty) {
      return List<PendingDeviceTokenDetach>.of(_memoryDetachQueue);
    }
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) return const [];
      final result = <PendingDeviceTokenDetach>[];
      for (final item in decoded) {
        if (item is Map) {
          final entry = PendingDeviceTokenDetach.fromJson(
            item.map((key, value) => MapEntry(key.toString(), value)),
          );
          if (entry.fcmToken.isNotEmpty && entry.baseUrl.isNotEmpty) {
            result.add(entry);
          }
        }
      }
      return result;
    } catch (_) {
      return const [];
    }
  }

  Future<void> _writeDetachQueue(List<PendingDeviceTokenDetach> entries) async {
    _memoryDetachQueue
      ..clear()
      ..addAll(entries);
    if (prefs != null) {
      if (entries.isEmpty) {
        await prefs!.remove(detachQueueStorageKey);
      } else {
        await prefs!.setString(
          detachQueueStorageKey,
          jsonEncode(entries.map((entry) => entry.toJson()).toList()),
        );
      }
    }
    _scheduleRetry();
  }

  /// Bỏ entry detach cũ cùng token + base_url khi token vừa được đăng ký lại:
  /// tránh timer retry tự gỡ token mới đăng ký sau khi logout → login lại.
  Future<void> _dropPendingDetachFor({
    required String fcmToken,
    required String baseUrl,
  }) async {
    final normalizedBase = ApiClient.normalizeBaseUrl(baseUrl);
    final entries = _readDetachQueue();
    final before = entries.length;
    entries.removeWhere(
      (entry) =>
          entry.fcmToken == fcmToken && entry.baseUrl == normalizedBase,
    );
    if (entries.length != before) {
      await _writeDetachQueue(entries);
    }
  }

  /// Lưu một entry detach bền vững (chưa gọi mạng).
  ///
  /// Trả về entry vừa lưu, hoặc `null` nếu chưa có FCM token thật để detach.
  Future<PendingDeviceTokenDetach?> enqueueDetach({
    String? baseUrl,
    String? fcmToken,
  }) async {
    final token = (fcmToken ?? await _resolveKnownDeviceToken())?.trim();
    if (token == null || token.isEmpty) return null;
    final normalizedBase = ApiClient.normalizeBaseUrl(
      baseUrl ?? apiClient.currentBaseUrl,
    );
    if (normalizedBase.isEmpty) return null;
    final now = _now();
    final entries = _readDetachQueue();
    final index = entries.indexWhere(
      (entry) => entry.fcmToken == token && entry.baseUrl == normalizedBase,
    );
    late PendingDeviceTokenDetach entry;
    if (index >= 0) {
      // Cùng token + cùng server: gộp entry và cho phép thử lại ngay.
      entry = entries[index].copyWith(nextAttemptAt: now);
      entries[index] = entry;
    } else {
      entry = PendingDeviceTokenDetach(
        fcmToken: token,
        baseUrl: normalizedBase,
        attempts: 0,
        nextAttemptAt: now,
        createdAt: now,
      );
      entries.add(entry);
    }
    await _writeDetachQueue(entries);
    return entry;
  }

  /// Gửi các entry đang tới hạn (hoặc toàn bộ khi [force]) theo backoff.
  ///
  /// Thành công → xoá entry. Lỗi mạng/5xx/429 → tăng attempts + lùi
  /// `next_attempt_at`. 4xx không retryable → loại entry (server vẫn tự hết
  /// hạn token theo TTL). Không bao giờ ném lỗi ra ngoài.
  Future<void> flushDetachQueue({bool force = false}) async {
    final inFlight = _flushFuture;
    if (inFlight != null) {
      await inFlight;
      return;
    }
    final future = _flushDetachQueueInternal(force: force);
    _flushFuture = future;
    try {
      await future;
    } finally {
      if (identical(_flushFuture, future)) _flushFuture = null;
    }
  }

  Future<void> _flushDetachQueueInternal({required bool force}) async {
    final snapshot = List<PendingDeviceTokenDetach>.of(_readDetachQueue());
    if (snapshot.isEmpty) {
      _scheduleRetry();
      return;
    }
    final now = _now();
    for (final candidate in snapshot) {
      if (!force && candidate.nextAttemptAt.isAfter(now)) continue;
      final outcome = await _postDetach(candidate);
      final entries = _readDetachQueue();
      final index = entries.indexWhere(
        (entry) =>
            entry.fcmToken == candidate.fcmToken &&
            entry.baseUrl == candidate.baseUrl,
      );
      if (index < 0) continue;
      if (outcome == _DetachOutcome.delivered ||
          outcome == _DetachOutcome.rejected) {
        entries.removeAt(index);
        await _writeDetachQueue(entries);
      } else {
        final attempts = entries[index].attempts + 1;
        entries[index] = entries[index].copyWith(
          attempts: attempts,
          nextAttemptAt: _now().add(_retryBackoff(attempts)),
        );
        await _writeDetachQueue(entries);
      }
    }
    _scheduleRetry();
  }

  Future<_DetachOutcome> _postDetach(PendingDeviceTokenDetach entry) async {
    try {
      final response = await apiClient.dio.post<Map<String, dynamic>>(
        '${entry.baseUrl}/v1/devices/detach-token',
        data: {'fcm_token': entry.fcmToken},
        options: Options(
          extra: const {'skipAuth': true, 'skipUnauthorized': true},
        ),
      );
      final body = response.data;
      if (response.statusCode == 200 && body?['success'] == true) {
        return _DetachOutcome.delivered;
      }
      return _DetachOutcome.retryable;
    } on DioException catch (error) {
      final status = error.response?.statusCode;
      if (status == null ||
          status == 408 ||
          status == 425 ||
          status == 429 ||
          status >= 500) {
        return _DetachOutcome.retryable;
      }
      // 4xx khác (400/401/403/404/422…): không retry vô hạn. Server vẫn tự
      // hết hạn token theo TTL để bảo đảm không gửi push vĩnh viễn.
      return _DetachOutcome.rejected;
    } catch (_) {
      return _DetachOutcome.retryable;
    }
  }

  void _scheduleRetry() {
    _retryTimer?.cancel();
    _retryTimer = null;
    final entries = _readDetachQueue();
    if (entries.isEmpty) return;
    DateTime? earliest;
    for (final entry in entries) {
      if (earliest == null || entry.nextAttemptAt.isBefore(earliest)) {
        earliest = entry.nextAttemptAt;
      }
    }
    if (earliest == null) return;
    var delay = earliest.difference(_now());
    if (delay.isNegative) delay = Duration.zero;
    _retryTimer = Timer(delay, () {
      _retryTimer = null;
      flushDetachQueue();
    });
  }

  /// Gỡ token thiết bị khỏi backend khi đăng xuất hoặc phiên hết hạn.
  /// Chỉ dùng token thật đã biết; không sinh token giả trong trường hợp này.
  /// Trả về `true` nếu detach thành công ngay; `false` nếu đã xếp hàng chờ.
  Future<bool> unregisterDeviceToken({String? baseUrl}) async {
    final entry = await enqueueDetach(baseUrl: baseUrl);
    if (entry == null) return false;
    await flushDetachQueue(force: true);
    final stillPending = _readDetachQueue().any(
      (item) =>
          item.fcmToken == entry.fcmToken && item.baseUrl == entry.baseUrl,
    );
    return !stillPending;
  }

  /// Huỷ timer thử lại (dùng khi provider bị dispose).
  void dispose() {
    _retryTimer?.cancel();
    _retryTimer = null;
  }
}

/// Notifier quản lý danh sách thông báo và số lượng chưa đọc
class NotificationsListNotifier extends Notifier<List<AppNotificationItem>> {
  int _sessionGeneration = 0;

  @override
  List<AppNotificationItem> build() {
    return const [];
  }

  int get unreadCount => state.where((n) => !n.isRead).length;

  /// Đồng bộ danh sách thông báo thật từ máy chủ /v1/notifications
  Future<void> fetchNotifications() async {
    final generation = _sessionGeneration;
    try {
      final apiClient = ref.read(apiClientProvider);
      final response = await apiClient.dio.get<Map<String, dynamic>>(
        '/v1/notifications',
      );
      final data = ApiClient.unwrapDataMap(response);
      final rawItems = data['items'] as List? ?? const [];
      final parsed = rawItems
          .whereType<Map<String, dynamic>>()
          .map(AppNotificationItem.fromJson)
          .toList();
      if (generation != _sessionGeneration) return;
      state = parsed;
      final serverUnread = (data['unread_count'] as num?)?.toInt();
      if (serverUnread != null) {
        try {
          ref
              .read(navigationBadgeProvider.notifier)
              .updateUnreadNotifications(serverUnread);
        } catch (_) {}
      } else {
        _syncBadge();
      }
    } catch (_) {
      // Giữ trạng thái an toàn khi chưa đăng nhập hoặc mất kết nối
    }
  }

  /// Tiếp nhận một thông báo mới và tự động nhảy badge
  void receiveNotification(AppNotificationItem item) {
    state = [item, ...state];
    _syncBadge();
  }

  /// Đánh dấu một thông báo đã đọc
  Future<void> markAsRead(String id) async {
    state = state.map((n) {
      if (n.id == id) {
        return n.copyWith(isRead: true);
      }
      return n;
    }).toList();
    _syncBadge();
    try {
      await ref
          .read(apiClientProvider)
          .dio
          .post<Map<String, dynamic>>('/v1/notifications/$id/read');
    } catch (_) {}
  }

  /// Đánh dấu tất cả thông báo đã đọc
  Future<void> markAllAsRead() async {
    state = state.map((n) => n.copyWith(isRead: true)).toList();
    _syncBadge();
    try {
      await ref
          .read(apiClientProvider)
          .dio
          .post<Map<String, dynamic>>('/v1/notifications/read-all');
    } catch (_) {}
  }

  void clearLocal() {
    _sessionGeneration++;
    state = const [];
    _syncBadge();
  }

  void _syncBadge() {
    try {
      ref
          .read(navigationBadgeProvider.notifier)
          .updateUnreadNotifications(unreadCount);
    } catch (_) {}
  }
}

final notificationsListProvider =
    NotifierProvider<NotificationsListNotifier, List<AppNotificationItem>>(
      NotificationsListNotifier.new,
    );

final Provider<PushNotificationClient> pushNotificationClientProvider =
    Provider<PushNotificationClient>((ref) {
  final apiClient = ref.watch(apiClientProvider);
  SharedPreferences? prefs;
  try {
    prefs = ref.watch(sharedPreferencesProvider);
  } catch (_) {
    prefs = null;
  }
  final client = PushNotificationClient(
    apiClient: apiClient,
    prefs: prefs,
    externalFcmTokenProvider: FcmBootstrap.safeGetFcmToken,
  );
  ref.onDispose(client.dispose);
  return client;
});
