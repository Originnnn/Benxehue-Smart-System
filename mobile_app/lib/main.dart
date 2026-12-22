import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'core/notifications/fcm_bootstrap.dart';
import 'core/notifications/notification_deep_link_router.dart';
import 'core/notifications/push_notification_client.dart';
import 'core/security/offline_draft_cipher.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/application/auth_controller.dart';
import 'features/auth/presentation/authenticated_home_screen.dart';
import 'features/auth/presentation/force_password_change_screen.dart';
import 'features/auth/presentation/welcome_screen.dart';
import 'features/staff_ops/data/offline_auto_sync_service.dart';
import 'features/staff_ops/data/offline_utility_storage.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SharedPreferences? prefs;
  try {
    prefs = await SharedPreferences.getInstance();
  } catch (_) {}

  await OfflineDraftCipher.ensureInitialized();

  final container = ProviderContainer(
    overrides: [
      if (prefs != null) sharedPreferencesProvider.overrideWithValue(prefs),
    ],
  );

  await FcmBootstrap.initialize(
    shouldHandleMessage: () =>
        container.read(authControllerProvider).session != null,
    onForegroundMessage: (message) {
      final item = AppNotificationItem(
        id: message.messageId ?? 'fcm_${DateTime.now().millisecondsSinceEpoch}',
        title:
            message.notification?.title ??
            message.data['title']?.toString() ??
            'Thông báo mới',
        body:
            message.notification?.body ??
            message.data['body']?.toString() ??
            '',
        type: message.data['type']?.toString() ?? 'general',
        timestamp: message.sentTime ?? DateTime.now(),
        payload: message.data,
      );
      container
          .read(notificationsListProvider.notifier)
          .receiveNotification(item);
    },
    onMessageOpenedApp: (message) {
      NotificationDeepLinkRouter.openFromPayload(message.data);
    },
    onTokenRefresh: (token) {
      final client = container.read(pushNotificationClientProvider);
      client.saveExternalToken(token);
      client.registerDeviceToken(customToken: token);
    },
  );

  OfflineAutoSyncService(container).start();

  runApp(
    UncontrolledProviderScope(container: container, child: const BenXeHueApp()),
  );
}

/// Root widget for the Hue Bus Station hybrid mobile application.
class BenXeHueApp extends ConsumerStatefulWidget {
  const BenXeHueApp({super.key});

  @override
  ConsumerState<BenXeHueApp> createState() => _BenXeHueAppState();
}

class _BenXeHueAppState extends ConsumerState<BenXeHueApp> {
  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);
    ref.listen<AuthState>(authControllerProvider, (previous, next) {
      if (previous?.session != null && next.session == null) {
        // Logout/401 phải đóng cả các route đã push (deep link, bottom sheet)
        // để dữ liệu phiên cũ không còn hiển thị phía trên màn hình đăng nhập.
        WidgetsBinding.instance.addPostFrameCallback((_) {
          appNavigatorKey.currentState?.popUntil((route) => route.isFirst);
        });
      }
    });

    Widget home;
    if (authState.isRestoring) {
      home = const _SplashRestoreScreen();
    } else if (authState.session != null) {
      final session = authState.session!;
      home = session.user.mustChangePassword
          ? const ForcePasswordChangeScreen()
          : AuthenticatedHomeScreen(session: session);
    } else {
      home = const WelcomeScreen();
    }

    return MaterialApp(
      navigatorKey: appNavigatorKey,
      title: 'Bến xe Huế VETC',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: home,
    );
  }
}

class _SplashRestoreScreen extends StatelessWidget {
  const _SplashRestoreScreen();

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.directions_bus_filled,
              color: AppTheme.brandEmerald,
              size: 52,
            ),
            SizedBox(height: 16),
            CircularProgressIndicator(color: AppTheme.brandEmerald),
            SizedBox(height: 12),
            Text(
              'Đang khôi phục phiên Bến xe Huế...',
              style: TextStyle(color: AppTheme.slate600),
            ),
          ],
        ),
      ),
    );
  }
}
