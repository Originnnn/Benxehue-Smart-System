import 'dart:convert';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

import 'notification_deep_link_router.dart';

@pragma('vm:entry-point')
Future<void> firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  try {
    await Firebase.initializeApp();
  } catch (_) {}
}

/// Khởi tạo Firebase Core, FCM và kênh thông báo cục bộ Android/iOS an toàn.
class FcmBootstrap {
  FcmBootstrap._();

  static const String androidChannelId = 'benxehue_alerts';
  static const String androidChannelName = 'Thông báo Bến xe Huế';
  static const String androidChannelDescription =
      'Cảnh báo ra vào cổng VETC, hóa đơn Kiosk và thông báo điều hành';

  static bool isInitialized = false;
  static String? _latestToken;
  static bool Function()? _shouldHandleMessage;
  static final FlutterLocalNotificationsPlugin _localNotifications =
      FlutterLocalNotificationsPlugin();

  static Future<void> initialize({
    void Function(RemoteMessage message)? onForegroundMessage,
    void Function(RemoteMessage message)? onMessageOpenedApp,
    void Function(String token)? onTokenRefresh,
    bool Function()? shouldHandleMessage,
  }) async {
    if (isInitialized) return;
    _shouldHandleMessage = shouldHandleMessage;

    try {
      await Firebase.initializeApp();
      isInitialized = true;
    } catch (e) {
      debugPrint(
        '[FCM] Bỏ qua khởi tạo Firebase (môi trường test/chưa cấu hình): $e',
      );
      return;
    }

    try {
      FirebaseMessaging.onBackgroundMessage(firebaseMessagingBackgroundHandler);
      await FirebaseMessaging.instance.requestPermission(
        alert: true,
        badge: true,
        sound: true,
      );

      await _initLocalNotifications();

      FirebaseMessaging.onMessage.listen((RemoteMessage message) async {
        if (_shouldHandleMessage != null && !_shouldHandleMessage!()) return;
        await _showForegroundBanner(message);
        onForegroundMessage?.call(message);
      });

      if (onMessageOpenedApp != null) {
        FirebaseMessaging.onMessageOpenedApp.listen(onMessageOpenedApp);
        final initialMessage = await FirebaseMessaging.instance
            .getInitialMessage();
        if (initialMessage != null) {
          onMessageOpenedApp(initialMessage);
        }
      }

      FirebaseMessaging.instance.onRegistered.listen((token) {
        _latestToken = token;
        onTokenRefresh?.call(token);
      });
      await FirebaseMessaging.instance.register();
    } catch (e) {
      debugPrint('[FCM] Lỗi cấu hình listener FCM: $e');
    }
  }

  static Future<void> _initLocalNotifications() async {
    const androidSettings = AndroidInitializationSettings(
      '@mipmap/ic_launcher',
    );
    const darwinSettings = DarwinInitializationSettings();
    const initSettings = InitializationSettings(
      android: androidSettings,
      iOS: darwinSettings,
    );

    await _localNotifications.initialize(
      initSettings,
      onDidReceiveNotificationResponse: (NotificationResponse response) {
        final rawPayload = response.payload;
        if (rawPayload == null || rawPayload.trim().isEmpty) return;
        try {
          final decoded = jsonDecode(rawPayload);
          if (decoded is Map) {
            NotificationDeepLinkRouter.openFromPayload(
              decoded.map((key, value) => MapEntry(key.toString(), value)),
            );
          }
        } catch (e) {
          debugPrint('[FCM] Bỏ qua payload thông báo cục bộ không hợp lệ: $e');
        }
      },
    );

    final androidPlugin = _localNotifications
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >();
    if (androidPlugin != null) {
      await androidPlugin.createNotificationChannel(
        const AndroidNotificationChannel(
          androidChannelId,
          androidChannelName,
          description: androidChannelDescription,
          importance: Importance.high,
        ),
      );
    }
  }

  static Future<void> _showForegroundBanner(RemoteMessage message) async {
    final notification = message.notification;
    final title =
        notification?.title ??
        message.data['title']?.toString() ??
        'Bến xe Huế';
    final body = notification?.body ?? message.data['body']?.toString() ?? '';
    if (body.isEmpty && notification == null) return;

    const details = NotificationDetails(
      android: AndroidNotificationDetails(
        androidChannelId,
        androidChannelName,
        channelDescription: androidChannelDescription,
        importance: Importance.high,
        priority: Priority.high,
      ),
      iOS: DarwinNotificationDetails(),
    );

    await _localNotifications.show(
      DateTime.now().millisecondsSinceEpoch ~/ 1000,
      title,
      body,
      details,
      payload: jsonEncode(message.data),
    );
  }

  static Future<String?> safeGetFcmToken() async {
    if (!isInitialized) return null;
    if (_latestToken != null && _latestToken!.isNotEmpty) {
      return _latestToken;
    }
    try {
      final tokenFuture = FirebaseMessaging.instance.onRegistered.first.timeout(
        const Duration(seconds: 4),
      );
      await FirebaseMessaging.instance.register();
      final token = await tokenFuture;
      _latestToken = token;
      return token;
    } catch (_) {
      return _latestToken;
    }
  }
}
