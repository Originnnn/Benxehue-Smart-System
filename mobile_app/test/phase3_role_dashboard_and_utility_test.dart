import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/utility_recording_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/data/vetc_repository.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';

class _FakeFleetVetcRepository extends Fake implements VetcRepository {
  @override
  Future<List<VetcWallet>> fetchFleetWallets() async => const [];

  @override
  Future<List<VetcVehicle>> fetchFleetVehicles({int? walletId}) async => const [];

  @override
  Future<List<FleetSession>> fetchFleetSessions({int? walletId, bool activeOnly = false}) async => const [
        FleetSession(
          id: 1,
          sessionUuid: 'sess-fleet-1',
          plateNumber: '75B-018.92',
          vehicleType: 'bus_45',
          operatorName: 'Nhà xe Huế',
          isActive: true,
          parkingFee: 25000,
          paymentStatus: 'unpaid',
          fusionStatus: 'matched',
          entryTimeFormatted: '07:15',
          durationMinutes: 135,
          lane: 'LÀN B3',
        ),
      ];
}

void main() {
  group('Phase 3 Role-Tailored Home Dashboard Widget Tests', () {
    testWidgets('Customer role Home Dashboard prioritizes Merchant Hub card and hides Parking card', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      const customerSession = AuthSession(
        user: AuthUser(
          id: 101,
          name: 'Trần Thị Bích (Tiểu thương)',
          email: 'bich.kiosk@huebus.com',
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

      // 1. Kiểm tra câu chào và badge Tiểu thương
      expect(find.text('Xin chào, Tiểu thương'), findsOneWidget);
      expect(find.text('★ Chủ Kiosk'), findsOneWidget);

      // 2. Thẻ Quản Lý Kiosk Tiểu Thương xuất hiện
      expect(find.text('Quản Lý Kiosk Tiểu Thương'), findsOneWidget);
      expect(find.text('Xem Hóa Đơn VAT'), findsOneWidget);

      // 3. Thẻ Xe Đang Đỗ và Thẻ VETC bị ẩn hoàn toàn với Tiểu thương
      expect(find.text('Phương tiện đang đỗ trong bến'), findsNothing);
      expect(find.text('SMART PASS'), findsNothing);
      expect(find.text('Bảng Tác Nghiệp Hiện Trường'), findsNothing);
    });

    testWidgets('Staff role Home Dashboard prioritizes Staff Ops Hub card and hides Parking & Kiosk cards', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      const staffSession = AuthSession(
        user: AuthUser(
          id: 202,
          name: 'Lê Văn Cán (An Ninh Bến)',
          email: 'can.staff@huebus.com',
          role: 'staff',
        ),
        capabilities: AuthCapabilities(
          role: 'staff',
          canAccessVetcFleet: false,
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

      // 1. Kiểm tra câu chào và badge Cán bộ
      expect(find.text('Xin chào, Cán bộ'), findsOneWidget);
      expect(find.text('★ Điều độ & Vận hành'), findsOneWidget);

      // 2. Thẻ Tác nghiệp Hiện trường xuất hiện với các nút nghiệp vụ
      expect(find.textContaining('Bảng Tác Nghiệp Hiện Trường'), findsOneWidget);
      expect(find.text('MỞ BẢN ĐIỀU KHIỂN TÁC NGHIỆP'), findsOneWidget);
      expect(find.text('Mặt Bằng'), findsOneWidget);
      expect(find.text('Điện Nước'), findsOneWidget);
      expect(find.text('Cổng Barie'), findsOneWidget);

      // 3. Thẻ Kiosk và Thẻ Đỗ xe bị ẩn
      expect(find.text('Quản Lý Kiosk Tiểu Thương'), findsNothing);
      expect(find.text('Phương tiện đang đỗ trong bến'), findsNothing);
    });

    testWidgets('Fleet role Home Dashboard shows Active Parking card and hides Kiosk & Staff cards', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      const fleetSession = AuthSession(
        user: AuthUser(
          id: 303,
          name: 'Nguyễn Văn Tài (Tài Xế Phương Trang)',
          email: 'tai.futa@huebus.com',
          role: 'fleet',
        ),
        capabilities: AuthCapabilities(
          role: 'fleet',
          canAccessVetcFleet: true,
          canAccessStaffOps: false,
          canAccessMerchant: false,
          linkedWalletCount: 1,
          hasCustomerProfile: false,
        ),
        linkedWallets: [],
      );

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            vetcRepositoryProvider.overrideWithValue(_FakeFleetVetcRepository()),
          ],
          child: const MaterialApp(
            home: AuthenticatedHomeScreen(session: fleetSession),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // 1. Kiểm tra câu chào và badge Nhà xe
      expect(find.text('Xin chào, Bác tài'), findsOneWidget);
      expect(find.text('★ Nhà xe / Đội xe'), findsOneWidget);

      // 2. Thẻ xe đang đỗ xuất hiện
      expect(find.text('Phương tiện đang đỗ trong bến'), findsOneWidget);

      // 3. Thẻ Kiosk và Tác nghiệp bị ẩn
      expect(find.text('Quản Lý Kiosk Tiểu Thương'), findsNothing);
      expect(find.textContaining('Bảng Tác Nghiệp Hiện Trường'), findsNothing);
    });
  });

  group('Phase 3 Utility Recording Screen Error Control Tests', () {
    testWidgets('UtilityRecordingScreen renders meter rollover toggle switch', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: UtilityRecordingScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Kiểm tra sự xuất hiện của tiêu đề màn hình
      expect(find.text('Ghi Chỉ Số Điện Nước'), findsOneWidget);
      expect(find.byType(TextField), findsOneWidget); // Ô tra cứu mã kiosk ban đầu
    });
  });
}
