import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/navigation/navigation_badge_provider.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/notifications_center_screen.dart';

void main() {
  group('NavigationBadgeState & Notifier Unit Tests', () {
    test('Initial state has expected defaults', () {
      final container = ProviderContainer();
      addTearDown(container.dispose);

      final state = container.read(navigationBadgeProvider);
      expect(state.merchantPendingCount, 0);
      expect(state.staffOpsPendingCount, 0);
      expect(state.unreadNotificationsCount, 0);
      expect(state.totalPending, 0);
    });

    test('Updating badge counts modifies state reactively', () {
      final container = ProviderContainer();
      addTearDown(container.dispose);

      final notifier = container.read(navigationBadgeProvider.notifier);

      notifier.updateMerchantPending(4);
      notifier.updateStaffOpsPending(2);
      notifier.updateUnreadNotifications(5);

      var state = container.read(navigationBadgeProvider);
      expect(state.merchantPendingCount, 4);
      expect(state.staffOpsPendingCount, 2);
      expect(state.unreadNotificationsCount, 5);
      expect(state.totalPending, 11);

      // Decrement one notification
      notifier.markNotificationAsRead();
      state = container.read(navigationBadgeProvider);
      expect(state.unreadNotificationsCount, 4);
      expect(state.totalPending, 10);

      // Clear all notifications
      notifier.clearAllNotifications();
      state = container.read(navigationBadgeProvider);
      expect(state.unreadNotificationsCount, 0);
      expect(state.totalPending, 6);

      // Negative values clamped to 0
      notifier.updateMerchantPending(-5);
      state = container.read(navigationBadgeProvider);
      expect(state.merchantPendingCount, 0);
    });

    test('reset clears merchant, staff ops and unread badges together', () {
      final container = ProviderContainer();
      addTearDown(container.dispose);
      final notifier = container.read(navigationBadgeProvider.notifier);
      notifier.updateMerchantPending(4);
      notifier.updateStaffOpsPending(2);
      notifier.updateUnreadNotifications(5);
      expect(container.read(navigationBadgeProvider).totalPending, 11);

      notifier.reset();
      final state = container.read(navigationBadgeProvider);
      expect(state.merchantPendingCount, 0);
      expect(state.staffOpsPendingCount, 0);
      expect(state.unreadNotificationsCount, 0);
      expect(state.totalPending, 0);
    });
  });

  group('AuthenticatedHomeScreen Navigation Badges Widget Tests', () {
    const testSession = AuthSession(
      user: AuthUser(
        id: 99,
        name: 'Trần Văn Hưng',
        email: 'hung.tv@benxehue.vn',
        role: 'staff',
      ),
      capabilities: AuthCapabilities(
        role: 'staff',
        canAccessVetcFleet: true,
        canAccessStaffOps: true,
        canAccessMerchant: true,
        linkedWalletCount: 0,
        hasCustomerProfile: false,
      ),
      linkedWallets: [],
    );

    testWidgets(
      'Renders badges on Kiosk, Staff Ops and History tabs when counts are positive',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final container = ProviderContainer(
          overrides: [
            navigationBadgeProvider.overrideWith(() {
              final notifier = NavigationBadgeNotifier();
              return notifier;
            }),
          ],
        );
        addTearDown(container.dispose);

        // Set positive counts
        container
            .read(navigationBadgeProvider.notifier)
            .updateMerchantPending(5);
        container
            .read(navigationBadgeProvider.notifier)
            .updateStaffOpsPending(2);
        container
            .read(navigationBadgeProvider.notifier)
            .updateUnreadNotifications(7);

        await tester.pumpWidget(
          UncontrolledProviderScope(
            container: container,
            child: const MaterialApp(
              home: AuthenticatedHomeScreen(session: testSession),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 300));

        // Verify Badges are displayed
        expect(find.byType(Badge), findsWidgets);
        expect(find.text('5'), findsOneWidget); // Merchant badge
        expect(find.text('2'), findsOneWidget); // Staff Ops badge
        expect(
          find.text('7'),
          findsWidgets,
        ); // History tab badge + AppBar notification bell badge

        // When counts are 0, badges hide labels
        container
            .read(navigationBadgeProvider.notifier)
            .updateMerchantPending(0);
        container
            .read(navigationBadgeProvider.notifier)
            .updateStaffOpsPending(0);
        container
            .read(navigationBadgeProvider.notifier)
            .clearAllNotifications();
        await tester.pump(const Duration(milliseconds: 300));

        expect(find.text('5'), findsNothing);
        expect(find.text('2'), findsNothing);
        expect(find.text('7'), findsNothing);
      },
    );
  });

  group('NotificationsCenterScreen Badge Integration Tests', () {
    testWidgets('Tapping Read All clears badge count to 0', (tester) async {
      final container = ProviderContainer();
      addTearDown(container.dispose);

      container
          .read(navigationBadgeProvider.notifier)
          .updateUnreadNotifications(3);

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const MaterialApp(home: NotificationsCenterScreen()),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Đọc tất cả'), findsOneWidget);
      await tester.tap(find.text('Đọc tất cả'));
      await tester.pump(const Duration(milliseconds: 300));

      expect(
        container.read(navigationBadgeProvider).unreadNotificationsCount,
        0,
      );
    });
  });
}
