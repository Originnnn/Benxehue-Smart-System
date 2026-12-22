import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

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

/// Dịch vụ quản lý Device Token và tiếp nhận thông báo đẩy FCM trên Mobile
class PushNotificationClient {
  PushNotificationClient({
    required this.apiClient,
    this.prefs,
    this.externalFcmTokenProvider,
  });

  final ApiClient apiClient;
  final SharedPreferences? prefs;
  final Future<String?> Function()? externalFcmTokenProvider;

  static const String _tokenStorageKey = 'benxehue_fcm_device_token';
  static String? _inMemoryToken;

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

  /// Đăng ký FCM Device Token lên máy chủ trung tâm Bến xe Huế
  Future<bool> registerDeviceToken({String? customToken}) async {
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

      return response.statusCode == 200;
    } catch (_) {
      // Bỏ qua lỗi mạng khi đăng ký token nền để không chặn luồng đăng nhập
      return false;
    }
  }

  /// Gỡ token thiết bị khỏi backend khi đăng xuất hoặc phiên hết hạn.
  /// Chỉ dùng token thật đã biết; không sinh token giả trong trường hợp này.
  Future<bool> unregisterDeviceToken() async {
    try {
      String? token;
      if (externalFcmTokenProvider != null) {
        try {
          final realToken = await externalFcmTokenProvider!();
          if (realToken != null && realToken.trim().isNotEmpty) {
            token = realToken.trim();
            await saveExternalToken(token);
          }
        } catch (_) {}
      }
      token ??= prefs?.getString(_tokenStorageKey) ?? _inMemoryToken;
      if (token == null || token.trim().isEmpty) return false;

      final response = await apiClient.dio.post<Map<String, dynamic>>(
        '/v1/devices/detach-token',
        data: {'fcm_token': token.trim()},
      );
      return response.statusCode == 200 && response.data?['success'] == true;
    } catch (_) {
      return false;
    }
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

final pushNotificationClientProvider = Provider<PushNotificationClient>((ref) {
  final apiClient = ref.watch(apiClientProvider);
  SharedPreferences? prefs;
  try {
    prefs = ref.watch(sharedPreferencesProvider);
  } catch (_) {
    prefs = null;
  }
  return PushNotificationClient(
    apiClient: apiClient,
    prefs: prefs,
    externalFcmTokenProvider: FcmBootstrap.safeGetFcmToken,
  );
});
