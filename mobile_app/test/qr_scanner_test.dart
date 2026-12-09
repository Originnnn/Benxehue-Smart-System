import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/scanner/qr_scanner_screen.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/staff_ops.dart';

void main() {
  group('QrCodeParser Unit Tests', () {
    test('parseKioskCode correctly extracts kiosk code from multiple QR formats', () {
      // Direct raw code
      expect(QrCodeParser.parseKioskCode('K-01'), 'K-01');
      expect(QrCodeParser.parseKioskCode('ks-102'), 'KS-102');

      // Prefix formats
      expect(QrCodeParser.parseKioskCode('KIOSK:K-05'), 'K-05');
      expect(QrCodeParser.parseKioskCode('METER:KS-204'), 'KS-204');
      expect(QrCodeParser.parseKioskCode('QR_METER_K-99'), 'K-99');

      // URL formats
      expect(QrCodeParser.parseKioskCode('https://benxehue.vn/kiosks/K-08'), 'K-08');
      expect(QrCodeParser.parseKioskCode('https://benxehue.vn/kiosk/KS-301'), 'KS-301');

      // Edge cases
      expect(QrCodeParser.parseKioskCode(''), '');
      expect(QrCodeParser.parseKioskCode('   '), '');
    });

    test('parseVehicleOrTicket correctly extracts vehicle plate or ticket id', () {
      // Direct plate
      expect(QrCodeParser.parseVehicleOrTicket('75B-018.92'), '75B-018.92');
      expect(QrCodeParser.parseVehicleOrTicket('43b-091.22'), '43B-091.22');

      // Prefix formats
      expect(QrCodeParser.parseVehicleOrTicket('VEHICLE:75B-018.92'), '75B-018.92');
      expect(QrCodeParser.parseVehicleOrTicket('VETC:FUTA_HUE_01'), 'FUTA_HUE_01');
      expect(QrCodeParser.parseVehicleOrTicket('RFID:E2801191AABB'), 'E2801191AABB');
      expect(QrCodeParser.parseVehicleOrTicket('TICKET:TK-2026-0042'), 'TK-2026-0042');

      // Edge cases
      expect(QrCodeParser.parseVehicleOrTicket(''), '');
    });
  });

  group('QrScannerScreen Widget Tests', () {
    testWidgets('Renders scanner UI elements and manual input button', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      await tester.pumpWidget(
        const MaterialApp(
          home: QrScannerScreen(
            title: 'Quét Mã Đồng Hồ Kiosk',
            instruction: 'Căn chỉnh mã QR vào giữa khung vuông',
          ),
        ),
      );
      await tester.pump();

      expect(find.text('Quét Mã Đồng Hồ Kiosk'), findsOneWidget);
      expect(find.text('Căn chỉnh mã QR vào giữa khung vuông'), findsOneWidget);
      expect(find.byTooltip('Đổi Camera'), findsOneWidget);
      expect(find.byTooltip('Bật/Tắt Đèn Flash'), findsOneWidget);
      expect(find.text('Nhập mã bằng bàn phím'), findsOneWidget);

      // Open manual input dialog
      await tester.tap(find.text('Nhập mã bằng bàn phím'));
      await tester.pumpAndSettle();

      expect(find.text('Nhập Mã Thủ Công'), findsOneWidget);
      expect(find.byType(TextField), findsOneWidget);
      expect(find.text('Xác nhận'), findsOneWidget);

      // Enter code and confirm
      await tester.enterText(find.byType(TextField), 'KS-101');
      await tester.tap(find.text('Xác nhận'));
      await tester.pumpAndSettle();

      expect(find.text('Nhập Mã Thủ Công'), findsNothing);
    });
  });

  group('UtilityRecordingScreen QR Scanner Integration Tests', () {
    testWidgets('Renders QR scan action in AppBar and search field', (tester) async {
      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: UtilityRecordingScreen(),
          ),
        ),
      );
      await tester.pump();

      expect(find.byTooltip('Quét QR đồng hồ'), findsOneWidget);
      expect(find.byTooltip('Quét mã QR'), findsOneWidget);
    });
  });

  group('AuthenticatedHomeScreen QR Scanner Integration Tests', () {
    const testSession = AuthSession(
      user: AuthUser(
        id: 77,
        name: 'Trần Văn Hưng',
        email: 'hung.tv@benxehue.vn',
        role: 'staff',
      ),
      capabilities: AuthCapabilities(
        role: 'staff',
        canAccessVetcFleet: false,
        canAccessStaffOps: false,
        canAccessMerchant: false,
        linkedWalletCount: 0,
        hasCustomerProfile: false,
      ),
      linkedWallets: [],
    );

    testWidgets('Renders QR scanner buttons on home AppBar and quick lookup field', (tester) async {
      tester.view.physicalSize = const Size(1080, 3600);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: AuthenticatedHomeScreen(session: testSession),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));

      // Verify QR button on AppBar
      expect(find.byTooltip('Quét QR máy ảnh'), findsOneWidget);

      // Verify quick lookup field with QR scanner button
      expect(find.byTooltip('Quét mã QR vé / thẻ xe'), findsOneWidget);
    });
  });
}
