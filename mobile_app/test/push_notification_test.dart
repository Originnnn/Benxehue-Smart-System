import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/network/api_providers.dart';
import 'package:benxehue_mobile/core/notifications/push_notification_client.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/notifications_center_screen.dart';

class FakeTokenStore implements TokenStore {
  String? token;
  String? url;

  @override
  Future<void> clearToken() async => token = null;

  @override
  Future<String?> readServerUrl() async => url;

  @override
  Future<String?> readToken() async => token;

  @override
  Future<void> writeServerUrl(String url) async => this.url = url;

  @override
  Future<void> writeToken(String token) async => this.token = token;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('PushNotificationClient Unit Tests', () {
    test('getDeviceToken generates unique token and persists it', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final client = PushNotificationClient(
        apiClient: ApiClient(tokenStore: FakeTokenStore()),
        prefs: prefs,
      );

      final token1 = await client.getDeviceToken();
      expect(token1, startsWith('fcm_device_'));

      // Lần gọi thứ 2 phải trả về cùng token đã lưu
      final token2 = await client.getDeviceToken();
      expect(token2, equals(token1));
    });
  });

  group('NotificationsListNotifier Unit Tests', () {
    test('initial state starts empty until synchronized from API', () {
      final container = ProviderContainer();
      addTearDown(container.dispose);

      final notifier = container.read(notificationsListProvider.notifier);
      expect(notifier.unreadCount, 0);
      expect(container.read(notificationsListProvider), isEmpty);
    });

    test('receiveNotification appends new item and increments unread count', () {
      final container = ProviderContainer();
      addTearDown(container.dispose);

      final notifier = container.read(notificationsListProvider.notifier);
      final initialUnread = notifier.unreadCount;

      final newNotif = AppNotificationItem(
        id: 'test_push_1',
        title: 'Trừ cước VETC test',
        body: 'Xe 75B-123.45 đã trừ 15.000đ',
        type: 'vetc',
        timestamp: DateTime.now(),
        isRead: false,
      );

      notifier.receiveNotification(newNotif);

      final updatedList = container.read(notificationsListProvider);
      expect(updatedList.first.id, 'test_push_1');
      expect(notifier.unreadCount, initialUnread + 1);
    });

    test('markAsRead and markAllAsRead correctly update read state', () async {
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(FakeTokenStore()),
          apiClientProvider.overrideWithValue(ApiClient(tokenStore: FakeTokenStore())),
        ],
      );
      addTearDown(container.dispose);

      final notifier = container.read(notificationsListProvider.notifier);
      notifier.receiveNotification(
        AppNotificationItem(
          id: 'test_push_2',
          title: 'Biến động ví',
          body: 'Nạp VietQR thành công',
          type: 'vetc',
          timestamp: DateTime.now(),
          isRead: false,
        ),
      );
      expect(notifier.unreadCount, 1);

      await notifier.markAllAsRead();
      expect(notifier.unreadCount, 0);

      final list = container.read(notificationsListProvider);
      expect(list.every((n) => n.isRead), isTrue);
    });
  });

  group('NotificationsCenterScreen Widget Tests', () {
    testWidgets('Renders notification tabs and handles read-all interaction', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.0;
      addTearDown(tester.view.resetPhysicalSize);

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: NotificationsCenterScreen(),
          ),
        ),
      );

      await tester.pumpAndSettle();

      // Kiểm tra tiêu đề và các tabs
      expect(find.text('Trung Tâm Thông Báo'), findsOneWidget);
      expect(find.textContaining('Tất cả'), findsOneWidget);
      expect(find.text('Giao dịch VETC'), findsOneWidget);
      expect(find.text('Điện Nước & Kiosk'), findsOneWidget);
      expect(find.text('Cảnh báo Vận hành'), findsOneWidget);

      // Chuyển tab sang Giao dịch VETC
      await tester.tap(find.text('Giao dịch VETC'));
      await tester.pumpAndSettle();

      // Nhấn Đọc tất cả
      final readAllBtn = find.text('Đọc tất cả');
      expect(readAllBtn, findsOneWidget);
      await tester.tap(readAllBtn);
      await tester.pumpAndSettle();

      // SnackBar hiển thị xác nhận
      expect(find.text('Đã đánh dấu đọc tất cả thông báo.'), findsOneWidget);
    });
  });
}
