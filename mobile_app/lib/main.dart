import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'core/notifications/fcm_bootstrap.dart';
import 'core/notifications/notification_deep_link_router.dart';
import 'core/notifications/push_notification_client.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/application/auth_controller.dart';
import 'features/auth/presentation/authenticated_home_screen.dart';
import 'features/auth/presentation/welcome_screen.dart';
import 'features/staff_ops/data/offline_auto_sync_service.dart';
import 'features/staff_ops/data/offline_utility_storage.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SharedPreferences? prefs;
  try {
    prefs = await SharedPreferences.getInstance();
  } catch (_) {}

  final container = ProviderContainer(
    overrides: [
      if (prefs != null) sharedPreferencesProvider.overrideWithValue(prefs),
    ],
  );

  await FcmBootstrap.initialize(
    onForegroundMessage: (message) {
      final item = AppNotificationItem(
        id: message.messageId ?? 'fcm_${DateTime.now().millisecondsSinceEpoch}',
        title: message.notification?.title ??
            message.data['title']?.toString() ??
            'Thông báo mới',
        body: message.notification?.body ??
            message.data['body']?.toString() ??
            '',
        type: message.data['type']?.toString() ?? 'general',
        timestamp: message.sentTime ?? DateTime.now(),
        payload: message.data,
      );
      container.read(notificationsListProvider.notifier).receiveNotification(item);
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
    UncontrolledProviderScope(
      container: container,
      child: const BenXeHueApp(),
    ),
  );
}

/// Root widget for the Hue Bus Station hybrid mobile application.
class BenXeHueApp extends ConsumerWidget {
  const BenXeHueApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authState = ref.watch(authControllerProvider);

    Widget home;
    if (authState.isRestoring) {
      home = const _SplashRestoreScreen();
    } else if (authState.session != null) {
      home = AuthenticatedHomeScreen(session: authState.session!);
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
            Icon(Icons.directions_bus_filled, color: AppTheme.vetcGreen, size: 52),
            SizedBox(height: 16),
            CircularProgressIndicator(color: AppTheme.vetcGreen),
            SizedBox(height: 12),
            Text(
              'Đang khôi phục phiên Bến xe Huế...',
              style: TextStyle(color: Color(0xFF475569)),
            ),
          ],
        ),
      ),
    );
  }
}
