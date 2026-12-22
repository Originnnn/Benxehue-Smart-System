import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/utility_recording_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/widgets/offline_drafts_sheet.dart';

class MockStaffRepositorySuccess implements StaffRepository {
  int recordCallCount = 0;

  @override
  dynamic noSuchMethod(Invocation invocation) => null;

  @override
  Future<UtilityBillSubmissionResult> recordUtilityBill({
    required int contractId,
    required double electricityNewIndex,
    required double waterNewIndex,
    String? billingMonth,
    bool isMeterReset = false,
    String? notes,
    XFile? meterPhoto,
    String? idempotencyKey,
  }) async {
    recordCallCount++;
    return const UtilityBillSubmissionResult(
      id: 101,
      referenceCode: 'BILL-TEST-101',
      billingMonth: '2026-11',
      totalAmount: 350000.0,
      status: 'pending',
      kioskCode: 'KS-101',
      customerName: 'Nguyễn Văn A',
    );
  }

  @override
  Future<UtilityPreviewBundle> fetchUtilityPreview(String kioskCode) async {
    return const UtilityPreviewBundle(
      kioskId: 10,
      kioskCode: 'KS-101',
      kioskName: 'Kiosk 101 - Cafe',
      floor: 'Tầng 1',
      contractId: 1,
      contractCode: 'HD-2026-001',
      customerName: 'Nguyễn Văn A',
      customerPhone: '0901234567',
      electricityOldIndex: 100.0,
      waterOldIndex: 50.0,
      previousBillingMonth: '2026-10',
      electricityRate: 3500.0,
      waterRate: 12000.0,
      serviceFee: 50000.0,
      hasCustomRate: false,
    );
  }
}

class MockStaffRepositoryFailure implements StaffRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => null;

  @override
  Future<UtilityBillSubmissionResult> recordUtilityBill({
    required int contractId,
    required double electricityNewIndex,
    required double waterNewIndex,
    String? billingMonth,
    bool isMeterReset = false,
    String? notes,
    XFile? meterPhoto,
    String? idempotencyKey,
  }) async {
    throw Exception('Mất kết nối mạng SocketException');
  }

  @override
  Future<UtilityPreviewBundle> fetchUtilityPreview(String kioskCode) async {
    throw Exception('Không tìm thấy kiosk');
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('OfflineUtilityDraft Domain Model Tests', () {
    test('JSON serialization & deserialization preserves all fields', () {
      final draft = OfflineUtilityDraft(
        id: 'draft-1',
        contractId: 10,
        kioskCode: 'KS-101',
        kioskName: 'Kiosk Nước Mía 101',
        customerName: 'Trần Thị B',
        electricityOldIndex: 100.0,
        waterOldIndex: 50.0,
        electricityNewIndex: 150.5,
        waterNewIndex: 85.0,
        billingMonth: '2026-11',
        isMeterReset: false,
        notes: 'Đồng hồ nước hơi mờ',
        photoPath: '/path/to/meter.jpg',
        recordedAt: DateTime.parse('2026-11-28T09:00:00Z'),
        syncStatus: 'pending',
      );

      final json = draft.toJson();
      final recovered = OfflineUtilityDraft.fromJson(json);

      expect(recovered.id, 'draft-1');
      expect(recovered.kioskCode, 'KS-101');
      expect(recovered.electricityNewIndex, 150.5);
      expect(recovered.waterNewIndex, 85.0);
      expect(recovered.notes, 'Đồng hồ nước hơi mờ');
      expect(recovered.syncStatus, 'pending');
    });

    test('copyWith updates specified fields correctly', () {
      final draft = OfflineUtilityDraft(
        id: 'draft-2',
        contractId: 20,
        kioskCode: 'KS-202',
        kioskName: 'Kiosk Bánh Mì',
        customerName: 'Lê Văn C',
        electricityOldIndex: 100.0,
        waterOldIndex: 50.0,
        electricityNewIndex: 200.0,
        waterNewIndex: 100.0,
        recordedAt: DateTime.parse('2026-11-28T09:00:00Z'),
      );

      final updated = draft.copyWith(
        syncStatus: 'failed',
        errorMessage: 'Connection timeout',
      );

      expect(updated.id, 'draft-2');
      expect(updated.kioskCode, 'KS-202');
      expect(updated.syncStatus, 'failed');
      expect(updated.errorMessage, 'Connection timeout');
    });
  });

  group('OfflineUtilityStorage Unit Tests', () {
    late SharedPreferences prefs;
    late OfflineUtilityStorage storage;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      prefs = await SharedPreferences.getInstance();
      storage = OfflineUtilityStorage(prefs);
    });

    test(
      'saveDraft, getDrafts, deleteDraft & clearAll work correctly',
      () async {
        expect(storage.getDrafts(), isEmpty);

        final d1 = OfflineUtilityDraft(
          id: 'd1',
          contractId: 1,
          kioskCode: 'KS-1',
          kioskName: 'Kiosk 1',
          customerName: 'User 1',
          electricityOldIndex: 50,
          waterOldIndex: 20,
          electricityNewIndex: 100,
          waterNewIndex: 50,
          recordedAt: DateTime.parse('2026-11-28T08:00:00Z'),
        );
        final d2 = OfflineUtilityDraft(
          id: 'd2',
          contractId: 2,
          kioskCode: 'KS-2',
          kioskName: 'Kiosk 2',
          customerName: 'User 2',
          electricityOldIndex: 80,
          waterOldIndex: 30,
          electricityNewIndex: 200,
          waterNewIndex: 60,
          recordedAt: DateTime.parse('2026-11-28T08:30:00Z'),
        );

        await storage.saveDraft(d1);
        await storage.saveDraft(d2);

        final drafts = storage.getDrafts();
        expect(drafts.length, 2);
        expect(drafts[0].id, 'd2'); // newest inserted first

        await storage.deleteDraft('d1');
        expect(storage.getDrafts().length, 1);
        expect(storage.getDrafts().first.id, 'd2');

        await storage.clearAll();
        expect(storage.getDrafts(), isEmpty);
      },
    );

    test(
      'syncAllPending successfully synchronizes drafts and purges them from queue',
      () async {
        final mockRepo = MockStaffRepositorySuccess();
        final draft = OfflineUtilityDraft(
          id: 'sync-d1',
          contractId: 1,
          kioskCode: 'KS-101',
          kioskName: 'Kiosk 101',
          customerName: 'Nguyễn Văn A',
          electricityOldIndex: 100.0,
          waterOldIndex: 50.0,
          electricityNewIndex: 150.0,
          waterNewIndex: 75.0,
          billingMonth: '2026-11',
          recordedAt: DateTime.parse('2026-11-28T09:00:00Z'),
        );

        await storage.saveDraft(draft);
        expect(storage.getDrafts().length, 1);

        final result = await storage.syncAllPending(mockRepo);
        expect(result.totalAttempted, 1);
        expect(result.successCount, 1);
        expect(result.failureCount, 0);
        expect(result.isAllSuccess, isTrue);
        expect(mockRepo.recordCallCount, 1);

        // Đã được xóa khỏi danh sách sau khi đồng bộ thành công
        expect(storage.getDrafts(), isEmpty);
      },
    );

    test(
      'syncAllPending handles errors and marks draft as failed with errorMessage',
      () async {
        final mockRepo = MockStaffRepositoryFailure();
        final draft = OfflineUtilityDraft(
          id: 'fail-d1',
          contractId: 1,
          kioskCode: 'KS-FAIL',
          kioskName: 'Kiosk Lỗi',
          customerName: 'Test Lỗi',
          electricityOldIndex: 50,
          waterOldIndex: 20,
          electricityNewIndex: 100,
          waterNewIndex: 50,
          recordedAt: DateTime.parse('2026-11-28T09:00:00Z'),
        );

        await storage.saveDraft(draft);
        final result = await storage.syncAllPending(mockRepo);

        expect(result.totalAttempted, 1);
        expect(result.successCount, 0);
        expect(result.failureCount, 1);
        expect(result.hasFailures, isTrue);

        final stored = storage.getDrafts();
        expect(stored.length, 1);
        expect(stored.first.syncStatus, 'failed');
        expect(
          stored.first.errorMessage,
          contains('Mất kết nối mạng SocketException'),
        );
      },
    );
  });

  group('Offline Utility UI Widget Tests', () {
    testWidgets('OfflineDraftsSheet displays drafts and allows sync', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.0;
      addTearDown(tester.view.resetPhysicalSize);

      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final storage = OfflineUtilityStorage(prefs);

      final sampleDraft = OfflineUtilityDraft(
        id: 'ui-d1',
        contractId: 1,
        kioskCode: 'KS-99',
        kioskName: 'Kiosk Trà Sữa',
        customerName: 'Hoàng Văn D',
        electricityOldIndex: 80.0,
        waterOldIndex: 30.0,
        electricityNewIndex: 120.0,
        waterNewIndex: 45.0,
        recordedAt: DateTime.parse('2026-11-28T09:00:00Z'),
      );
      await storage.saveDraft(sampleDraft);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(
              MockStaffRepositorySuccess(),
            ),
          ],
          child: const MaterialApp(home: Scaffold(body: OfflineDraftsSheet())),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Hàng Đợi Ngoại Tuyến'), findsOneWidget);
      expect(find.text('KS-99'), findsOneWidget);
      expect(find.text('Hoàng Văn D'), findsOneWidget);
      expect(find.textContaining('Điện: 120.0 kWh'), findsOneWidget);
      expect(find.textContaining('Nước: 45.0 m³'), findsOneWidget);

      // Nhấn Đồng bộ tất cả
      final syncBtn = find.textContaining('ĐỒNG BỘ TẤT CẢ');
      expect(syncBtn, findsOneWidget);
      await tester.tap(syncBtn);
      await tester.pumpAndSettle();

      // Sau khi đồng bộ thành công, danh sách trở về trống
      expect(find.text('Hàng đợi trống'), findsOneWidget);
    });

    testWidgets(
      'UtilityRecordingScreen displays offline banner and allows saving draft',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.0;
        addTearDown(tester.view.resetPhysicalSize);

        SharedPreferences.setMockInitialValues({});
        final prefs = await SharedPreferences.getInstance();
        final storage = OfflineUtilityStorage(prefs);

        await storage.saveDraft(
          OfflineUtilityDraft(
            id: 'banner-d1',
            contractId: 1,
            kioskCode: 'KS-12',
            kioskName: 'Kiosk 12',
            customerName: 'Khách 12',
            electricityOldIndex: 50.0,
            waterOldIndex: 10.0,
            electricityNewIndex: 88.0,
            waterNewIndex: 22.0,
            recordedAt: DateTime.parse('2026-11-28T09:00:00Z'),
          ),
        );

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              sharedPreferencesProvider.overrideWithValue(prefs),
              staffRepositoryProvider.overrideWithValue(
                MockStaffRepositorySuccess(),
              ),
            ],
            child: const MaterialApp(home: UtilityRecordingScreen()),
          ),
        );

        await tester.pumpAndSettle();

        // Banner thông báo ngoại tuyến xuất hiện
        expect(
          find.textContaining('Có 1 bản ghi ngoại tuyến chờ đồng bộ'),
          findsOneWidget,
        );

        // Tra cứu và bấm nút lưu ngoại tuyến
        await tester.enterText(find.byType(TextField).first, 'KS-101');
        await tester.tap(find.text('Tra cứu'));
        await tester.pumpAndSettle();

        // Nhập số điện và số nước mới
        final textFields = find.byType(TextField);
        await tester.enterText(textFields.at(1), '125.0');
        await tester.enterText(textFields.at(2), '60.0');
        await tester.pumpAndSettle();

        // Cuộn để nhìn thấy nút Lưu Bản Nháp Ngoại Tuyến
        await tester.drag(find.byType(ListView), const Offset(0, -300));
        await tester.pumpAndSettle();

        final saveOfflineBtn = find.text('LƯU BẢN NHÁP NGOẠI TUYẾN');
        expect(saveOfflineBtn, findsOneWidget);
        await tester.tap(saveOfflineBtn);
        await tester.pumpAndSettle();

        // SnackBar hiển thị thành công
        expect(
          find.textContaining('Đã lưu bản nháp ngoại tuyến cho KS-101'),
          findsOneWidget,
        );
      },
    );
  });
}
