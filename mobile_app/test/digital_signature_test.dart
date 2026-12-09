import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/features/staff_ops/staff_ops.dart';

class MockStaffRepository implements StaffRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);

  @override
  Future<ViolationsMetaBundle> fetchViolationsMeta() async {
    return const ViolationsMetaBundle(
      kiosks: [
        KioskMetaItem(
          id: 1,
          code: 'K-01',
          name: 'Quầy Nước Giải Khát',
          floor: 'Tầng 1',
          status: 'active',
          customerName: 'Lê Quốc Bảo',
        ),
      ],
      catalogs: [
        ViolationCatalogItem(
          id: 1,
          code: 'V-01',
          name: 'Lấn chiếm hành lang bến',
          severity: 'medium',
          fineAmount: 500000,
        ),
      ],
    );
  }
}

void main() {
  group('DigitalSignatureController Unit Tests', () {
    test('Initial controller is empty', () {
      final controller = DigitalSignatureController();
      expect(controller.isEmpty, isTrue);
      expect(controller.isNotEmpty, isFalse);
      expect(controller.strokes, isEmpty);
      controller.dispose();
    });

    test('Adding strokes updates points and notEmpty state', () {
      final controller = DigitalSignatureController();

      controller.startStroke(const Offset(10, 10));
      controller.appendPoint(const Offset(20, 25));
      controller.appendPoint(const Offset(35, 40));
      controller.endStroke();

      expect(controller.isEmpty, isFalse);
      expect(controller.isNotEmpty, isTrue);
      expect(controller.strokes.length, 1);
      expect(controller.strokes.first.points.length, 3);

      controller.clear();
      expect(controller.isEmpty, isTrue);
      expect(controller.strokes, isEmpty);
      controller.dispose();
    });

    test('toPngBytes renders valid PNG byte array with PNG magic header', () async {
      final controller = DigitalSignatureController();

      // Empty signature returns null
      final emptyBytes = await controller.toPngBytes();
      expect(emptyBytes, isNull);

      // Add a stroke
      controller.startStroke(const Offset(50, 50));
      controller.appendPoint(const Offset(100, 120));
      controller.appendPoint(const Offset(150, 80));
      controller.endStroke();

      final bytes = await controller.toPngBytes(width: 300, height: 150);
      expect(bytes, isNotNull);
      expect(bytes!.length, greaterThan(50));

      // Check PNG magic numbers: 0x89 0x50 0x4E 0x47 (\x89PNG)
      expect(bytes[0], 0x89);
      expect(bytes[1], 0x50); // 'P'
      expect(bytes[2], 0x4E); // 'N'
      expect(bytes[3], 0x47); // 'G'

      controller.dispose();
    });
  });

  group('DigitalSignatureCard Widget Tests', () {
    testWidgets('Renders empty state with prompt to tap and sign', (tester) async {
      bool tapped = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DigitalSignatureCard(
              title: '4. Chữ ký Người vi phạm',
              signerName: 'Lê Quốc Bảo',
              roleLabel: 'Chủ Kiosk',
              signatureBytes: null,
              onTapSign: () => tapped = true,
            ),
          ),
        ),
      );

      expect(find.text('4. Chữ ký Người vi phạm'), findsOneWidget);
      expect(find.text('Chủ Kiosk: Lê Quốc Bảo'), findsOneWidget);
      expect(find.text('Chờ ký tên'), findsOneWidget);
      expect(find.text('CHẠM ĐỂ MỞ BẢNG KÝ TÊN CẢM ỨNG'), findsOneWidget);

      await tester.tap(find.text('CHẠM ĐỂ MỞ BẢNG KÝ TÊN CẢM ỨNG'));
      expect(tapped, isTrue);
    });

    testWidgets('DigitalSignatureBottomSheet renders and handles stroke clearing', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final testController = DigitalSignatureController();
      addTearDown(testController.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DigitalSignatureBottomSheet(
              signerName: 'Lê Quốc Bảo',
              roleTitle: 'Chủ Kiosk',
              organizationText: 'Kiosk K-01 (Tầng 1)',
              controller: testController,
            ),
          ),
        ),
      );
      await tester.pump();

      expect(find.text('Ký Xác Nhận Biên Bản Điện Tử'), findsOneWidget);
      expect(find.text('Chủ Kiosk: Lê Quốc Bảo'), findsOneWidget);
      expect(find.text('Kiosk K-01 (Tầng 1)'), findsOneWidget);
      expect(find.byType(DigitalSignatureCanvas), findsOneWidget);

      // Verify initial empty state
      expect(testController.isEmpty, isTrue);

      // Add stroke to controller
      testController.startStroke(const Offset(30, 40));
      testController.appendPoint(const Offset(50, 60));
      testController.endStroke();
      await tester.pump();
      expect(testController.isNotEmpty, isTrue);

      // Tap Clear button
      await tester.tap(find.text('Xóa nét ký'));
      await tester.pump();
      expect(testController.isEmpty, isTrue);
    });

    testWidgets('Renders signed state with image preview and re-sign actions', (tester) async {
      // 1x1 transparent PNG byte array
      final mockPngBytes = Uint8List.fromList([
        0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,
        0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
        0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
        0x08, 0x06, 0x00, 0x00, 0x00, 0x1F, 0x15, 0xC4,
        0x89, 0x00, 0x00, 0x00, 0x0A, 0x49, 0x44, 0x41,
        0x54, 0x78, 0x9C, 0x63, 0x00, 0x01, 0x00, 0x00,
        0x05, 0x00, 0x01, 0x0D, 0x0A, 0x2D, 0xB4, 0x00,
        0x00, 0x00, 0x00, 0x49, 0x45, 0x4E, 0x44, 0xAE,
        0x42, 0x60, 0x82,
      ]);

      bool cleared = false;
      bool resigned = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DigitalSignatureCard(
              title: '4. Chữ ký Người vi phạm',
              signerName: 'Lê Quốc Bảo',
              roleLabel: 'Chủ Kiosk',
              signatureBytes: mockPngBytes,
              signedAtText: '14:20 - 27/11/2026',
              onTapSign: () => resigned = true,
              onTapClear: () => cleared = true,
            ),
          ),
        ),
      );

      expect(find.text('Đã ký cảm ứng ✓'), findsOneWidget);
      expect(find.text('Đã ghi nhận: 14:20 - 27/11/2026'), findsOneWidget);
      expect(find.byType(Image), findsOneWidget);
      expect(find.text('Ký lại'), findsOneWidget);
      expect(find.text('Xóa'), findsOneWidget);

      await tester.tap(find.text('Ký lại'));
      expect(resigned, isTrue);

      await tester.tap(find.text('Xóa'));
      expect(cleared, isTrue);
    });
  });

  group('ViolationReportScreen Digital Signature Integration Tests', () {
    testWidgets('Renders digital signature cards for violator and staff officer', (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            staffRepositoryProvider.overrideWithValue(MockStaffRepository()),
          ],
          child: const MaterialApp(
            home: ViolationReportScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Lập Biên Bản Vi Phạm Bến'), findsOneWidget);
      expect(find.text('4. Chữ ký Người vi phạm / Đại diện'), findsOneWidget);
      expect(find.text('5. Cán bộ lập biên bản'), findsOneWidget);
      expect(find.text('CHẠM ĐỂ MỞ BẢNG KÝ TÊN CẢM ỨNG'), findsOneWidget);
      expect(find.textContaining('Cán bộ'), findsWidgets);
      expect(find.textContaining('Trần Văn Hùng'), findsNothing);
    });
  });
}
