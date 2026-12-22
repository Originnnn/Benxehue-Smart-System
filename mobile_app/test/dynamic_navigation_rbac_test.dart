import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';

void main() {
  group('Dynamic Navigation RBAC Widget Tests', () {
    testWidgets('Customer role sees Kiosk tab, but hides Staff Ops tab', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      const customerSession = AuthSession(
        user: AuthUser(
          id: 1,
          name: 'Nguyễn Văn An (Tiểu thương)',
          email: 'customer@huebus.com',
          role: 'customer',
        ),
        capabilities: AuthCapabilities(
          role: 'customer',
          canAccessVetcFleet: false,
          canAccessStaffOps: false,
          canAccessMerchant: true,
          linkedWalletCount: 0,
          hasCustomerProfile: true,
        ),
        linkedWallets: [],
      );

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: AuthenticatedHomeScreen(session: customerSession),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));

      final bottomNavBar = tester.widget<BottomNavigationBar>(find.byType(BottomNavigationBar));
      expect(bottomNavBar.items.length, 4);

      expect(find.text('Trang chủ'), findsOneWidget);
      expect(find.text('Kiosk'), findsOneWidget);
      expect(find.text('Lịch sử'), findsOneWidget);
      expect(find.text('Cá nhân'), findsOneWidget);

      // Tab 'Vận hành' tuyệt đối không xuất hiện
      expect(find.text('Vận hành'), findsNothing);
    });

    testWidgets('Staff role sees Staff Ops tab, but hides Kiosk tab', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      const staffSession = AuthSession(
        user: AuthUser(
          id: 2,
          name: 'Cán bộ Điều độ Bến',
          email: 'staff@huebus.com',
          role: 'staff',
        ),
        capabilities: AuthCapabilities(
          role: 'staff',
          canAccessVetcFleet: true,
          canAccessStaffOps: true,
          canAccessMerchant: false,
          linkedWalletCount: 0,
          hasCustomerProfile: false,
        ),
        linkedWallets: [],
      );

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: AuthenticatedHomeScreen(session: staffSession),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));

      final bottomNavBar = tester.widget<BottomNavigationBar>(find.byType(BottomNavigationBar));
      expect(bottomNavBar.items.length, 4);

      expect(find.text('Trang chủ'), findsOneWidget);
      expect(find.text('Vận hành'), findsOneWidget);
      expect(find.text('Lịch sử'), findsOneWidget);
      expect(find.text('Cá nhân'), findsOneWidget);

      // Tab 'Kiosk' tuyệt đối không xuất hiện
      expect(find.text('Kiosk'), findsNothing);
    });

    testWidgets('Fleet role hides both Kiosk and Staff Ops tabs', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      const fleetSession = AuthSession(
        user: AuthUser(
          id: 3,
          name: 'Công ty Vận tải Phương Trang',
          email: 'fleet@huebus.com',
          role: 'fleet',
        ),
        capabilities: AuthCapabilities(
          role: 'fleet',
          canAccessVetcFleet: true,
          canAccessStaffOps: false,
          canAccessMerchant: false,
          linkedWalletCount: 2,
          hasCustomerProfile: false,
        ),
        linkedWallets: [],
      );

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: AuthenticatedHomeScreen(session: fleetSession),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));

      final bottomNavBar = tester.widget<BottomNavigationBar>(find.byType(BottomNavigationBar));
      expect(bottomNavBar.items.length, 3);

      expect(find.text('Trang chủ'), findsOneWidget);
      expect(find.text('Lịch sử'), findsOneWidget);
      expect(find.text('Cá nhân'), findsOneWidget);

      // Cả 2 tab nội bộ đều không hiển thị
      expect(find.text('Kiosk'), findsNothing);
      expect(find.text('Vận hành'), findsNothing);
    });

    testWidgets('Admin role sees all 5 tabs', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      const adminSession = AuthSession(
        user: AuthUser(
          id: 4,
          name: 'Administrator',
          email: 'admin@huebus.com',
          role: 'admin',
        ),
        capabilities: AuthCapabilities(
          role: 'admin',
          canAccessVetcFleet: true,
          canAccessStaffOps: true,
          canAccessMerchant: true,
          linkedWalletCount: 1,
          hasCustomerProfile: false,
        ),
        linkedWallets: [],
      );

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: AuthenticatedHomeScreen(session: adminSession),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));

      final bottomNavBar = tester.widget<BottomNavigationBar>(find.byType(BottomNavigationBar));
      expect(bottomNavBar.items.length, 5);

      expect(find.text('Trang chủ'), findsOneWidget);
      expect(find.text('Kiosk'), findsOneWidget);
      expect(find.text('Vận hành'), findsOneWidget);
      expect(find.text('Lịch sử'), findsOneWidget);
      expect(find.text('Cá nhân'), findsOneWidget);
    });
  });
}
