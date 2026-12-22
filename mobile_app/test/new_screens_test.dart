import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/notifications/push_notification_client.dart';
import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';
import 'package:benxehue_mobile/features/merchant/presentation/invoice_vat_detail_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/notifications_center_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/parking_session_detail_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/data/vetc_repository.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class _StaticWalletVetcRepository extends Fake implements VetcRepository {
  _StaticWalletVetcRepository(this.wallet);

  final VetcWallet wallet;

  @override
  Future<List<VetcWallet>> fetchFleetWallets() async => [wallet];

  @override
  Future<List<VetcVehicle>> fetchFleetVehicles({int? walletId}) async => const [];

  @override
  Future<List<FleetSession>> fetchFleetSessions({
    int? walletId,
    bool activeOnly = false,
  }) async =>
      const [];
}

void main() {
  testWidgets('AuthenticatedHomeScreen BottomNavigationBar switches tabs to Profile and History correctly', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);

    const session = AuthSession(
      user: AuthUser(
        id: 88,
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

    await tester.pumpWidget(
      const ProviderScope(
        child: MaterialApp(
          home: AuthenticatedHomeScreen(session: session),
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 300));

    // Verify Home Tab (0)
    expect(find.text('Bến xe Huế Portal'), findsOneWidget);
    expect(find.text('Trần Văn Hưng'), findsOneWidget);

    // Tap Tab 4 (Cá nhân)
    await tester.tap(find.text('Cá nhân'));
    await tester.pump(const Duration(milliseconds: 300));

    // Verify Profile Tab (4) rendered
    expect(find.text('Hồ Sơ & Cá Nhân'), findsOneWidget);
    expect(find.text('hung.tv@benxehue.vn'), findsOneWidget);
    expect(find.text('UID-#0088'), findsOneWidget);
    expect(find.text('ĐĂNG XUẤT TÀI KHOẢN'), findsOneWidget);

    // Tap Tab 3 (Lịch sử)
    await tester.tap(find.text('Lịch sử'));
    await tester.pump(const Duration(milliseconds: 300));

    // Verify History Tab (3) always renders NotificationsCenterScreen
    expect(find.byType(NotificationsCenterScreen), findsOneWidget);
    expect(find.text('Trung Tâm Thông Báo'), findsOneWidget);

    // Tap Tab 0 (Trang chủ)
    await tester.tap(find.text('Trang chủ'));
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('Bến xe Huế Portal'), findsOneWidget);
  });

  testWidgets('History tab still shows NotificationsCenterScreen when linkedWallets is non-empty', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);

    const wallet = VetcWallet(
      id: 7,
      walletCode: 'VETC_P0_01',
      operatorName: 'Nhà xe P0',
      walletType: 'enterprise',
      billingType: 'prepaid',
      billingCycle: 'monthly',
      isPostpaid: false,
      status: 'active',
      balance: 500000,
      creditLimit: 0,
      usedCredit: 0,
      availableBalance: 500000,
      minThreshold: 0,
      creditPercentage: 0,
      transferSyntax: 'NAP VETC_P0_01',
      vehicleCount: 1,
    );

    const session = AuthSession(
      user: AuthUser(
        id: 91,
        name: 'Nhà xe P0',
        email: 'fleet.p0@benxehue.vn',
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
      linkedWallets: [wallet],
    );

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          vetcRepositoryProvider.overrideWithValue(
            _StaticWalletVetcRepository(wallet),
          ),
        ],
        child: const MaterialApp(
          home: AuthenticatedHomeScreen(session: session),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Lịch sử'));
    await tester.pumpAndSettle();

    expect(find.byType(NotificationsCenterScreen), findsOneWidget);
    expect(find.text('Trung Tâm Thông Báo'), findsOneWidget);
  });

  testWidgets('InvoiceVatDetailScreen renders breakdown and actions', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.light,
        home: const InvoiceVatDetailScreen(
          invoiceNumber: 'HD-2026-03-0891',
          lookupCode: 'EINV-8892-HUE',
          kioskCode: 'Kiosk A12',
          totalAmount: 6966000,
          isPaid: false,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Hóa Đơn Điện Tử VAT'), findsOneWidget);
    expect(find.text('Số HĐ: HD-2026-03-0891'), findsOneWidget);
    expect(find.text('CHỜ THANH TOÁN'), findsOneWidget);
    expect(find.text('CÔNG TY CỔ PHẦN BẾN XE HUẾ'), findsOneWidget);

    final payBtn = find.text('Thanh toán VietQR Ngay');
    await tester.scrollUntilVisible(payBtn, 150.0);
    expect(payBtn, findsOneWidget);

    final pdfBtn = find.text('Tải & Chia sẻ Chứng Từ PDF');
    await tester.scrollUntilVisible(pdfBtn, 150.0);
    expect(pdfBtn, findsOneWidget);

    final hotlineBtn = find.text('Gọi Hotline Kế Toán (0234.3813.226)');
    await tester.scrollUntilVisible(hotlineBtn, 150.0);
    expect(hotlineBtn, findsOneWidget);
  });

  testWidgets('NotificationsCenterScreen renders tabs and real alerts', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);

    final container = ProviderContainer();
    addTearDown(container.dispose);
    container.read(notificationsListProvider.notifier).receiveNotification(
          AppNotificationItem(
            id: 'srv_1',
            title: 'Phương tiện 75B-018.92 qua Cổng Vào',
            body: 'Trừ phí lưu bến thành công qua VETC.',
            type: 'vetc',
            timestamp: DateTime.now().subtract(const Duration(minutes: 5)),
          ),
        );

    await tester.pumpWidget(
      UncontrolledProviderScope(
        container: container,
        child: const MaterialApp(
          home: NotificationsCenterScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Trung Tâm Thông Báo'), findsOneWidget);
    expect(find.text('Tất cả (1)'), findsOneWidget);
    expect(find.text('Giao dịch VETC'), findsOneWidget);
    expect(find.text('Điện Nước & Kiosk'), findsOneWidget);
    expect(find.text('Cảnh báo Vận hành'), findsOneWidget);
    expect(find.textContaining('75B-018.92'), findsOneWidget);
  });

  testWidgets('ParkingSessionDetailScreen renders vehicle, timer and ANPR details', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.light,
        home: const ParkingSessionDetailScreen(
          plateNumber: '75B-018.92',
          lane: 'Làn B3 - Cổng Nam',
          parkingFee: 35000,
          durationMinutes: 165,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Chi Tiết Phiên Đỗ & Ra Vào'), findsOneWidget);
    expect(find.text('75B-018.92'), findsOneWidget);
    expect(find.text('ĐANG LƯU BẾN'), findsOneWidget);
    expect(find.text('THỜI GIAN ĐỖ HIỆN TẠI'), findsOneWidget);
    expect(find.text('Thông Tin Nhận Diện ANPR Cổng Vào'), findsOneWidget);

    final feeText = find.text('35.000 đ');
    await tester.scrollUntilVisible(feeText, 150.0);
    expect(feeText, findsOneWidget);

    final exitBtn = find.text('Xác nhận Xuất Bến & Mở Barie Ra');
    await tester.scrollUntilVisible(exitBtn, 150.0);
    expect(exitBtn, findsOneWidget);
  });

  testWidgets('ParkingSessionDetailScreen shows dispatched slot for fleet session', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);

    final session = FleetSession.fromJson({
      'id': 31,
      'session_uuid': 'S-31',
      'plate_number': '75B-045.45',
      'vehicle_type': 'minibus_16',
      'is_active': true,
      'parking_fee': 0,
      'payment_status': 'unpaid',
      'fusion_status': 'verified',
      'parking_slot_code': 'P-45',
      'parking_zone_name': 'Khu C - Xe 16 chỗ & Minibus',
    });

    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.light,
        home: ParkingSessionDetailScreen(session: session),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Vị trí được điều độ:'), findsOneWidget);
    expect(find.text('P-45 · Khu C - Xe 16 chỗ & Minibus'), findsOneWidget);
  });
}
