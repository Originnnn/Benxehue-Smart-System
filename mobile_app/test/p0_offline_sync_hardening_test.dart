import 'dart:async';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_auto_sync_service.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_violation_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_violation_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _GatedStaffRepository extends Fake implements StaffRepository {
  int utilityCalls = 0;
  int violationCalls = 0;
  final List<String?> utilityKeys = [];
  final List<String?> violationKeys = [];
  final Completer<void> gate = Completer<void>();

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
    utilityCalls++;
    utilityKeys.add(idempotencyKey);
    await gate.future;
    return const UtilityBillSubmissionResult(
      id: 1,
      referenceCode: 'UB-TEST-1',
      billingMonth: '2026-12',
      totalAmount: 1,
      status: 'pending',
      kioskCode: 'KS-1',
      customerName: 'Test',
    );
  }

  @override
  Future<ViolationSubmissionResult> reportViolation({
    String targetType = 'kiosk',
    int? kioskId,
    String? vehiclePlate,
    String? violatorName,
    required int violationCatalogId,
    required String description,
    String? title,
    double? fineAmount,
    List<XFile> evidenceImages = const [],
    String? idempotencyKey,
  }) async {
    violationCalls++;
    violationKeys.add(idempotencyKey);
    await gate.future;
    return const ViolationSubmissionResult(
      id: 2,
      referenceCode: 'VP-TEST-2',
      title: 'Test',
      fineAmount: 1,
      evidenceCount: 0,
    );
  }
}

OfflineUtilityDraft _utilityDraft({String idempotencyKey = 'utility-key-1'}) {
  return OfflineUtilityDraft(
    id: 'utility-draft-1',
    contractId: 1,
    kioskCode: 'KS-1',
    kioskName: 'Kiosk 1',
    customerName: 'Khách thuê',
    electricityOldIndex: 100,
    waterOldIndex: 50,
    electricityNewIndex: 120,
    waterNewIndex: 60,
    billingMonth: '2026-12',
    recordedAt: DateTime(2026, 12, 17),
    idempotencyKey: idempotencyKey,
  );
}

OfflineViolationDraft _violationDraft({
  String idempotencyKey = 'violation-key-1',
}) {
  return OfflineViolationDraft(
    id: 'violation-draft-1',
    targetType: 'kiosk',
    violationCatalogId: 1,
    catalogTitle: 'Vi phạm thử nghiệm',
    description: 'Mô tả vi phạm',
    fineAmount: 500000,
    createdAt: DateTime(2026, 12, 17),
    idempotencyKey: idempotencyKey,
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('P0 - offline idempotency and single-flight', () {
    late SharedPreferences prefs;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      prefs = await SharedPreferences.getInstance();
    });

    test(
      'utility sync passes persisted key and shares an in-flight run',
      () async {
        final storage = OfflineUtilityStorage(prefs);
        await storage.saveDraft(_utilityDraft());
        final repo = _GatedStaffRepository();

        final first = storage.syncAllPending(repo);
        final second = storage.syncAllPending(repo);
        await Future<void>.delayed(Duration.zero);
        expect(repo.utilityCalls, 1);

        repo.gate.complete();
        final results = await Future.wait([first, second]);
        expect(results.every((r) => r.successCount == 1), isTrue);
        expect(repo.utilityKeys, ['utility-key-1']);
        expect(storage.getDrafts(), isEmpty);
      },
    );

    test(
      'violation sync passes persisted key and shares an in-flight run',
      () async {
        final storage = OfflineViolationStorage(prefs);
        await storage.saveDraft(_violationDraft());
        final repo = _GatedStaffRepository();

        final first = storage.syncAllPending(repo);
        final second = storage.syncAllPending(repo);
        await Future<void>.delayed(Duration.zero);
        expect(repo.violationCalls, 1);

        repo.gate.complete();
        final results = await Future.wait([first, second]);
        expect(results.every((r) => r.successCount == 1), isTrue);
        expect(repo.violationKeys, ['violation-key-1']);
        expect(storage.getDrafts(), isEmpty);
      },
    );

    test(
      'legacy drafts without an idempotency key still derive a stable key',
      () {
        final utility = OfflineUtilityDraft.fromJson({
          'id': 'legacy-utility',
          'contract_id': 1,
          'kiosk_code': 'KS-1',
          'kiosk_name': 'Kiosk 1',
          'customer_name': 'Khách thuê',
          'electricity_new_index': 1,
          'water_new_index': 1,
          'recorded_at': '2026-12-17T00:00:00.000Z',
        });
        final violation = OfflineViolationDraft.fromJson({
          'id': 'legacy-violation',
          'target_type': 'kiosk',
          'violation_catalog_id': 1,
          'catalog_title': 'Vi phạm',
          'description': 'Mô tả',
          'fine_amount': 1,
          'created_at': '2026-12-17T00:00:00.000Z',
        });

        expect(utility.idempotencyKey, isNotEmpty);
        expect(violation.idempotencyKey, isNotEmpty);
      },
    );

    test(
      'ApiException classifies only network/retryable server errors as offline-safe',
      () {
        expect(const ApiException('offline').isRetryableNetworkError, isTrue);
        expect(
          const ApiException(
            'timeout',
            statusCode: 408,
          ).isRetryableNetworkError,
          isTrue,
        );
        expect(
          const ApiException('server', statusCode: 503).isRetryableNetworkError,
          isTrue,
        );
        expect(
          const ApiException(
            'validation',
            statusCode: 422,
          ).isRetryableNetworkError,
          isFalse,
        );
        expect(
          const ApiException('auth', statusCode: 401).isRetryableNetworkError,
          isFalse,
        );
      },
    );
  });

  group('P0 - auto-sync startup and auth listener', () {
    test(
      'start syncs a pending draft once a staff session becomes available',
      () async {
        SharedPreferences.setMockInitialValues({});
        final prefs = await SharedPreferences.getInstance();
        final storage = OfflineUtilityStorage(prefs, ownerUserId: 1);
        await storage.saveDraft(_utilityDraft(idempotencyKey: 'auto-key-1'));

        final repo = _GatedStaffRepository()..gate.complete();
        final controller = _MutableAuthController(
          const AuthState(isRestoring: false, isLoading: false),
        );
        final container = ProviderContainer(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(repo),
            authControllerProvider.overrideWith(() => controller),
          ],
        );
        final service = OfflineAutoSyncService(container);
        addTearDown(() {
          service.dispose();
          container.dispose();
        });

        service.start();
        controller.setSession(_staffSession());
        for (var i = 0; i < 100 && storage.getDrafts().isNotEmpty; i++) {
          await Future<void>.delayed(const Duration(milliseconds: 10));
        }
        await Future<void>.delayed(const Duration(milliseconds: 20));

        expect(repo.utilityCalls, 1);
        expect(repo.utilityKeys, ['auto-key-1']);
        expect(storage.getDrafts(), isEmpty);
      },
    );
  });
}

class _MutableAuthController extends AuthController {
  _MutableAuthController(this.initialState);

  final AuthState initialState;

  @override
  AuthState build() => initialState;

  void setSession(AuthSession? session) {
    state = AuthState(isRestoring: false, isLoading: false, session: session);
  }
}

AuthSession _staffSession() {
  return AuthSession(
    user: const AuthUser(
      id: 1,
      name: 'Nhân viên kiểm thử',
      email: 'staff@example.com',
      role: 'staff',
    ),
    capabilities: const AuthCapabilities(
      role: 'staff',
      canAccessVetcFleet: false,
      canAccessStaffOps: true,
      canAccessMerchant: false,
      linkedWalletCount: 0,
      hasCustomerProfile: false,
    ),
    linkedWallets: const [],
  );
}
