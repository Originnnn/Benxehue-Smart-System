import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/security/offline_draft_cipher.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_auto_sync_service.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_retry_policy.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_violation_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_violation_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/utility_recording_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/violation_report_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/widgets/offline_drafts_sheet.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/widgets/violation_offline_drafts_sheet.dart';

const String _utilityKey = 'benxehue_offline_utility_drafts';
const String _violationKey = 'benxehue_offline_violation_drafts';
const String _keyStorageKey = 'benxehue_offline_draft_key_v1';
const String _corruptedCipher = 'enc1:AAAAAAAAAAAAAAAA:BBBBBBBBBBBBBBBBBBBBBBBB';

class _TestClock {
  _TestClock(this._now);
  DateTime _now;
  DateTime now() => _now;
  void advance(Duration duration) => _now = _now.add(duration);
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

AuthSession _staffSession({int id = 1}) => AuthSession(
  user: AuthUser(
    id: id,
    name: 'Nhân viên $id',
    email: 'staff$id@example.com',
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

AuthState _staffState({int id = 1}) => AuthState(
  isRestoring: false,
  isLoading: false,
  session: _staffSession(id: id),
);

OfflineUtilityDraft _utilityDraft({
  String id = 'utility-draft-1',
  String idempotencyKey = 'utility-key-1',
  String kioskCode = 'KS-101',
  int attempts = 0,
  DateTime? nextRetryAt,
  bool retryable = true,
  String syncStatus = 'pending',
  String? errorMessage,
}) => OfflineUtilityDraft(
  id: id,
  idempotencyKey: idempotencyKey,
  contractId: 1,
  kioskCode: kioskCode,
  kioskName: 'Kiosk $kioskCode',
  customerName: 'Khách $kioskCode',
  electricityOldIndex: 100,
  waterOldIndex: 50,
  electricityNewIndex: 120,
  waterNewIndex: 60,
  billingMonth: '2026-12',
  recordedAt: DateTime(2026, 12, 22, 9),
  syncStatus: syncStatus,
  errorMessage: errorMessage,
  attempts: attempts,
  nextRetryAt: nextRetryAt,
  retryable: retryable,
);

OfflineViolationDraft _violationDraft({
  String id = 'violation-draft-1',
  String idempotencyKey = 'violation-key-1',
  double? fineAmount = 500000,
  String catalogTitle = 'Lấn chiếm hành lang bến',
  String description = 'Mô tả vi phạm kiểm thử',
  int attempts = 0,
  DateTime? nextRetryAt,
  bool retryable = true,
  String syncStatus = 'pending',
  String? errorMessage,
}) => OfflineViolationDraft(
  id: id,
  idempotencyKey: idempotencyKey,
  targetType: 'kiosk',
  kioskId: 1,
  kioskLabel: 'Quầy Nước Giải Khát (K-01)',
  violationCatalogId: 1,
  catalogTitle: catalogTitle,
  description: description,
  fineAmount: fineAmount,
  createdAt: DateTime(2026, 12, 22, 9),
  syncStatus: syncStatus,
  errorMessage: errorMessage,
  attempts: attempts,
  nextRetryAt: nextRetryAt,
  retryable: retryable,
);

class _FakeStaffRepository extends Fake implements StaffRepository {
  final List<Object?> utilityErrorQueue = [];
  final List<Object?> violationErrorQueue = [];
  int utilityCalls = 0;
  int violationCalls = 0;
  final List<double?> violationFineAmounts = [];

  @override
  Future<UtilityPreviewBundle> fetchUtilityPreview(String kioskCode) async {
    return const UtilityPreviewBundle(
      kioskId: 10,
      kioskCode: 'KS-101',
      kioskName: 'Kiosk 101',
      floor: 'Tầng 1',
      contractId: 77,
      contractCode: 'HD-2026-077',
      customerName: 'Nguyễn Văn A',
      customerPhone: '0901234567',
      electricityOldIndex: 100,
      waterOldIndex: 50,
      previousBillingMonth: '2026-11',
      electricityRate: 3500,
      waterRate: 12000,
      serviceFee: 50000,
      hasCustomRate: false,
    );
  }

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
    if (utilityErrorQueue.isNotEmpty) {
      final error = utilityErrorQueue.removeAt(0);
      if (error != null) throw error;
    }
    return const UtilityBillSubmissionResult(
      id: 101,
      referenceCode: 'UB-202612-101',
      billingMonth: '2026-12',
      totalAmount: 350000,
      status: 'pending',
      kioskCode: 'KS-101',
      customerName: 'Nguyễn Văn A',
    );
  }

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
    violationFineAmounts.add(fineAmount);
    if (violationErrorQueue.isNotEmpty) {
      final error = violationErrorQueue.removeAt(0);
      if (error != null) throw error;
    }
    return const ViolationSubmissionResult(
      id: 7,
      referenceCode: 'BB-TEST-007',
      title: 'Lấn chiếm hành lang bến',
      fineAmount: 500000,
      evidenceCount: 0,
    );
  }
}

class _MemoryTokenStore implements TokenStore {
  _MemoryTokenStore({this.token});
  String? token;
  String? serverUrl;

  @override
  Future<void> clearToken() async => token = null;

  @override
  Future<String?> readServerUrl() async => serverUrl;

  @override
  Future<String?> readToken() async => token;

  @override
  Future<void> writeServerUrl(String url) async => serverUrl = url;

  @override
  Future<void> writeToken(String value) async => token = value;
}

class _StubHttpAdapter implements HttpClientAdapter {
  _StubHttpAdapter(this.handler);
  final ResponseBody Function(RequestOptions options) handler;
  RequestOptions? lastOptions;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    lastOptions = options;
    return handler(options);
  }

  @override
  void close({bool force = false}) {}
}

ResponseBody _jsonResponse(Map<String, dynamic> body) => ResponseBody.fromString(
  jsonEncode(body),
  200,
  headers: {
    Headers.contentTypeHeader: [Headers.jsonContentType],
  },
);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late SharedPreferences prefs;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    prefs = await SharedPreferences.getInstance();
    OfflineDraftCipher.debugResetForTest();
    FlutterSecureStorage.setMockInitialValues({});
    await OfflineDraftCipher.ensureInitialized();
  });

  tearDown(() {
    OfflineDraftCipher.debugResetForTest();
    FlutterSecureStorage.setMockInitialValues({});
  });

  group('P4-0.2 / C-19 — cipher fail-closed khi thiếu khoá ổn định', () {
    test('keystore đọc lỗi → OfflineDraftKeyUnavailable, không sinh khoá RAM, không ghi khoá', () async {
      OfflineDraftCipher.debugResetForTest();
      var writes = 0;
      OfflineDraftCipher.debugReadKeyOverride = (key) async =>
          throw Exception('keystore unavailable');
      OfflineDraftCipher.debugWriteKeyOverride = (key, value) async {
        writes++;
      };

      await expectLater(
        OfflineDraftCipher.ensureInitialized(),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );
      expect(writes, 0);
      expect(
        () => OfflineDraftCipher.encryptString('secret'),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );
      expect(
        () => OfflineDraftCipher.decryptString(_corruptedCipher),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );
      OfflineDraftCipher.debugReadKeyOverride = null;
      OfflineDraftCipher.debugWriteKeyOverride = null;
    });

    test('ensureInitialized thử lại được sau lỗi keystore tạm thời và không ghi đè khoá cũ', () async {
      OfflineDraftCipher.debugResetForTest();
      final storedBefore = await FlutterSecureStorage().read(
        key: _keyStorageKey,
      );
      expect(storedBefore, isNotNull);
      var failRead = true;
      var writes = 0;
      OfflineDraftCipher.debugReadKeyOverride = (key) async {
        if (failRead) throw Exception('temporary keystore error');
        return storedBefore;
      };
      OfflineDraftCipher.debugWriteKeyOverride = (key, value) async {
        writes++;
      };

      await expectLater(
        OfflineDraftCipher.ensureInitialized(),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );
      failRead = false;
      await OfflineDraftCipher.ensureInitialized();
      expect(writes, 0, reason: 'không được ghi đè khoá đã có');
      final encrypted = OfflineDraftCipher.encryptString('hello');
      expect(OfflineDraftCipher.decryptString(encrypted), 'hello');
      OfflineDraftCipher.debugReadKeyOverride = null;
      OfflineDraftCipher.debugWriteKeyOverride = null;
    });

    test('không có khoá ổn định → encrypt/decrypt đều ném lỗi thay vì tạo khoá tạm', () {
      OfflineDraftCipher.debugResetForTest();
      expect(
        () => OfflineDraftCipher.encryptString('x'),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );
      expect(
        () => OfflineDraftCipher.decryptString('enc1:AAAA:BBBB'),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );
    });

    test('ciphertext bị sửa hoặc định dạng hỏng → OfflineDraftDecryptException, không trả rỗng', () {
      final encrypted = OfflineDraftCipher.encryptString('{"a":1}');
      expect(encrypted.startsWith('enc1:'), isTrue);
      final parts = encrypted.substring(5).split(':');
      final tampered =
          'enc1:${parts[0]}:${parts[1].substring(0, parts[1].length - 4)}AAAA';
      expect(
        () => OfflineDraftCipher.decryptString(tampered),
        throwsA(isA<OfflineDraftDecryptException>()),
      );
      expect(
        () => OfflineDraftCipher.decryptString('enc1:khong-co-hai-phan'),
        throwsA(isA<OfflineDraftDecryptException>()),
      );
    });

    test('legacy plaintext không mã hoá vẫn đọc nguyên trạng (tương thích)', () {
      expect(OfflineDraftCipher.decryptString('plain-legacy'), 'plain-legacy');
    });
  });

  group('P4-0.2 / C-19 — storage phân biệt rỗng hợp lệ vs decrypt lỗi, không ghi đè blob', () {
    test('hàng đợi rỗng thật trả [] (không phải lỗi)', () {
      expect(OfflineUtilityStorage(prefs).getDrafts(), isEmpty);
      expect(OfflineViolationStorage(prefs).getDrafts(), isEmpty);
    });

    test('utility ciphertext hỏng → getDrafts/save/delete/sync đều fail-closed, blob giữ nguyên', () async {
      await prefs.setString(_utilityKey, _corruptedCipher);
      final storage = OfflineUtilityStorage(prefs);
      expect(
        () => storage.getDrafts(),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        storage.saveDraft(_utilityDraft()),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        storage.deleteDraft('utility-draft-1'),
        throwsA(isA<OfflineDraftReadException>()),
      );
      final repo = _FakeStaffRepository();
      await expectLater(
        storage.syncAllPending(repo),
        throwsA(isA<OfflineDraftReadException>()),
      );
      expect(repo.utilityCalls, 0);
      expect(prefs.getString(_utilityKey), _corruptedCipher);
    });

    test('violation ciphertext hỏng → fail-closed, blob giữ nguyên', () async {
      await prefs.setString(_violationKey, _corruptedCipher);
      final storage = OfflineViolationStorage(prefs);
      expect(
        () => storage.getDrafts(),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        storage.saveDraft(_violationDraft()),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        storage.deleteDraft('violation-draft-1'),
        throwsA(isA<OfflineDraftReadException>()),
      );
      final repo = _FakeStaffRepository();
      await expectLater(
        storage.syncAllPending(repo),
        throwsA(isA<OfflineDraftReadException>()),
      );
      expect(repo.violationCalls, 0);
      expect(prefs.getString(_violationKey), _corruptedCipher);
    });

    test('legacy plaintext JSON hỏng không bị coi là rỗng và không bị ghi đè', () async {
      await prefs.setString(_utilityKey, 'khong-phai-json');
      final storage = OfflineUtilityStorage(prefs);
      expect(
        () => storage.getDrafts(),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        storage.saveDraft(_utilityDraft()),
        throwsA(isA<OfflineDraftReadException>()),
      );
      expect(prefs.getString(_utilityKey), 'khong-phai-json');
    });

    test('keystore lỗi không ghi đè blob đã có; hồi phục đọc lại đúng dữ liệu cũ', () async {
      final storage = OfflineUtilityStorage(prefs);
      await storage.saveDraft(_utilityDraft(id: 'keep-me'));
      final blob = prefs.getString(_utilityKey)!;
      expect(blob.startsWith('enc1:'), isTrue);

      OfflineDraftCipher.debugResetForTest();
      var writes = 0;
      OfflineDraftCipher.debugReadKeyOverride = (key) async =>
          throw Exception('keystore down');
      OfflineDraftCipher.debugWriteKeyOverride = (key, value) async {
        writes++;
      };
      await expectLater(
        OfflineDraftCipher.ensureInitialized(),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );

      final brokenStorage = OfflineUtilityStorage(prefs);
      expect(
        () => brokenStorage.getDrafts(),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        brokenStorage.saveDraft(_utilityDraft(id: 'new-draft')),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        brokenStorage.deleteDraft('keep-me'),
        throwsA(isA<OfflineDraftReadException>()),
      );
      await expectLater(
        brokenStorage.syncAllPending(_FakeStaffRepository()),
        throwsA(isA<OfflineDraftReadException>()),
      );
      expect(writes, 0);
      expect(prefs.getString(_utilityKey), blob);

      OfflineDraftCipher.debugReadKeyOverride = null;
      OfflineDraftCipher.debugWriteKeyOverride = null;
      await OfflineDraftCipher.ensureInitialized();
      expect(brokenStorage.getDrafts().single.id, 'keep-me');
    });

    test('queue notifier phơi readError và reload phục hồi sau khi blob được sửa', () async {
      await prefs.setString(_utilityKey, _corruptedCipher);
      final container = ProviderContainer(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          authControllerProvider.overrideWith(
            () => _MutableAuthController(
              const AuthState(isRestoring: false, isLoading: false),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      final initial = container.read(offlineUtilityQueueProvider);
      expect(initial.hasReadError, isTrue);
      expect(initial.drafts, isEmpty);
      expect(initial.readError!.message, isNotEmpty);

      final draft = _utilityDraft(id: 'recovered', kioskCode: 'KS-RETRY');
      await prefs.setString(
        _utilityKey,
        OfflineDraftCipher.encryptString(jsonEncode([draft.toJson()])),
      );
      await container.read(offlineUtilityQueueProvider.notifier).reload();
      final recovered = container.read(offlineUtilityQueueProvider);
      expect(recovered.hasReadError, isFalse);
      expect(recovered.drafts.single.id, 'recovered');
      expect(
        container.read(offlineUtilityProvider).single.kioskCode,
        'KS-RETRY',
      );
    });

    test('nút Thử lại (reload) tự khởi tạo lại khoá sau lỗi keystore tạm thời', () async {
      final storage = OfflineUtilityStorage(prefs);
      await storage.saveDraft(_utilityDraft(id: 'key-recover'));
      final blob = prefs.getString(_utilityKey);

      OfflineDraftCipher.debugResetForTest();
      OfflineDraftCipher.debugReadKeyOverride = (key) async =>
          throw Exception('keystore down');
      await expectLater(
        OfflineDraftCipher.ensureInitialized(),
        throwsA(isA<OfflineDraftKeyUnavailable>()),
      );

      final container = ProviderContainer(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          authControllerProvider.overrideWith(
            () => _MutableAuthController(
              const AuthState(isRestoring: false, isLoading: false),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      expect(container.read(offlineUtilityQueueProvider).hasReadError, isTrue);
      expect(
        container.read(offlineUtilityQueueProvider).readError!.isKeyUnavailable,
        isTrue,
      );

      // keystore hồi phục → Thử lại phải tự ensureInitialized rồi đọc được
      OfflineDraftCipher.debugReadKeyOverride = null;
      await container.read(offlineUtilityQueueProvider.notifier).reload();
      final state = container.read(offlineUtilityQueueProvider);
      expect(state.hasReadError, isFalse);
      expect(state.drafts.single.id, 'key-recover');
      expect(prefs.getString(_utilityKey), blob);
    });
  });

  group('P4-0.5 — fine_amount nullable, không gửi 0.0 giả', () {
    test('fineAmount null → toJson bỏ fine_amount; legacy 0.0 đọc thành null', () {
      final json = _violationDraft(fineAmount: null).toJson();
      expect(json.containsKey('fine_amount'), isFalse);
      expect(OfflineViolationDraft.fromJson(json).fineAmount, isNull);

      final legacyZero = Map<String, dynamic>.from(json)
        ..['fine_amount'] = 0.0;
      expect(OfflineViolationDraft.fromJson(legacyZero).fineAmount, isNull);
      final legacyIntZero = Map<String, dynamic>.from(json)
        ..['fine_amount'] = 0;
      expect(OfflineViolationDraft.fromJson(legacyIntZero).fineAmount, isNull);

      final withAmount = _violationDraft(fineAmount: 500000);
      expect(withAmount.toJson()['fine_amount'], 500000);
      expect(
        OfflineViolationDraft.fromJson(withAmount.toJson()).fineAmount,
        500000,
      );
    });

    test('nullable fineAmount roundtrip qua storage mã hoá', () async {
      final storage = OfflineViolationStorage(prefs);
      await storage.saveDraft(_violationDraft(id: 'no-fine', fineAmount: null));
      await storage.saveDraft(_violationDraft(id: 'has-fine', fineAmount: 250000));
      final loaded = storage.getDrafts();
      expect(
        loaded.firstWhere((d) => d.id == 'no-fine').fineAmount,
        isNull,
      );
      expect(
        loaded.firstWhere((d) => d.id == 'has-fine').fineAmount,
        250000,
      );
    });

    test('sync truyền đúng fineAmount nullable cho từng draft', () async {
      final storage = OfflineViolationStorage(prefs);
      await storage.saveDraft(_violationDraft(id: 'catalog-only', fineAmount: null));
      await storage.saveDraft(
        _violationDraft(
          id: 'explicit',
          fineAmount: 500000,
          idempotencyKey: 'violation-key-2',
        ),
      );
      final repo = _FakeStaffRepository();
      final result = await storage.syncAllPending(repo);
      expect(result.successCount, 2);
      expect(repo.violationFineAmounts, [500000, null]);
      expect(storage.getDrafts(), isEmpty);
    });

    test('StaffRepository.reportViolation bỏ fine_amount khi null/0 và gửi khi có giá trị', () async {
      final adapter = _StubHttpAdapter(
        (_) => _jsonResponse({
          'success': true,
          'data': {
            'id': 7,
            'reference_code': 'BB-TEST-007',
            'title': 'Lấn chiếm hành lang bến',
            'fine_amount': 500000,
            'evidence_count': 0,
          },
        }),
      );
      final dio = Dio(BaseOptions(baseUrl: 'https://stub.benxehue.test/api'))
        ..httpClientAdapter = adapter;
      final client = ApiClient(
        tokenStore: _MemoryTokenStore(token: 'test-token'),
        dio: dio,
      );
      final repo = StaffRepository(client);

      await repo.reportViolation(
        violationCatalogId: 1,
        description: 'Mô tả',
        fineAmount: null,
      );
      var form = adapter.lastOptions!.data as FormData;
      var fields = {for (final f in form.fields) f.key: f.value};
      expect(fields.containsKey('fine_amount'), isFalse);

      await repo.reportViolation(
        violationCatalogId: 1,
        description: 'Mô tả',
        fineAmount: 0,
      );
      form = adapter.lastOptions!.data as FormData;
      fields = {for (final f in form.fields) f.key: f.value};
      expect(fields.containsKey('fine_amount'), isFalse);

      await repo.reportViolation(
        violationCatalogId: 1,
        description: 'Mô tả',
        fineAmount: 500000,
      );
      form = adapter.lastOptions!.data as FormData;
      fields = {for (final f in form.fields) f.key: f.value};
      expect(double.parse(fields['fine_amount']!), 500000);
    });
  });

  group('P4-0.6 — backoff retryable, 4xx dừng, attempts/nextRetryAt', () {
    test('5xx retryable: giữ draft, attempts tăng, chờ backoff rồi mới thử lại', () async {
      var now = DateTime(2026, 12, 22, 10);
      final storage = OfflineUtilityStorage(prefs, now: () => now);
      await storage.saveDraft(_utilityDraft());
      final repo = _FakeStaffRepository()
        ..utilityErrorQueue.addAll([
          const ApiException('Máy chủ lỗi 503', statusCode: 503),
          const ApiException('Máy chủ lỗi 503', statusCode: 503),
          null,
        ]);

      final first = await storage.syncAllPending(repo);
      expect(first.failureCount, 1);
      var draft = storage.getDrafts().single;
      expect(draft.syncStatus, 'failed');
      expect(draft.retryable, isTrue);
      expect(draft.attempts, 1);
      expect(draft.nextRetryAt, now.add(const Duration(seconds: 30)));
      expect(draft.lastStatusCode, 503);
      expect(draft.errorMessage, contains('503'));

      final skipped = await storage.syncAllPending(repo);
      expect(skipped.totalAttempted, 0);
      expect(repo.utilityCalls, 1);

      now = now.add(const Duration(seconds: 31));
      final second = await storage.syncAllPending(repo);
      expect(second.failureCount, 1);
      draft = storage.getDrafts().single;
      expect(draft.attempts, 2);
      expect(draft.nextRetryAt, now.add(const Duration(seconds: 60)));
      expect(repo.utilityCalls, 2);

      now = now.add(const Duration(seconds: 61));
      final third = await storage.syncAllPending(repo);
      expect(third.successCount, 1);
      expect(repo.utilityCalls, 3);
      expect(storage.getDrafts(), isEmpty);
    });

    test('4xx (422) non-retryable: dừng tự động retry, giữ draft + error, force mới thử lại', () async {
      var now = DateTime(2026, 12, 22, 10);
      final storage = OfflineViolationStorage(prefs, now: () => now);
      await storage.saveDraft(_violationDraft(fineAmount: null));
      final repo = _FakeStaffRepository()
        ..violationErrorQueue.addAll([
          const ApiException('Dữ liệu không hợp lệ', statusCode: 422),
          null,
        ]);

      final first = await storage.syncAllPending(repo);
      expect(first.failureCount, 1);
      final failed = storage.getDrafts().single;
      expect(failed.syncStatus, 'failed');
      expect(failed.retryable, isFalse);
      expect(failed.nextRetryAt, isNull);
      expect(failed.attempts, 1);
      expect(failed.lastStatusCode, 422);
      expect(failed.errorMessage, contains('không hợp lệ'));
      expect(failed.fineAmount, isNull);

      now = now.add(const Duration(hours: 2));
      final skipped = await storage.syncAllPending(repo);
      expect(skipped.totalAttempted, 0);
      expect(repo.violationCalls, 1);

      final forced = await storage.syncAllPending(repo, force: true);
      expect(forced.successCount, 1);
      expect(repo.violationCalls, 2);
      expect(storage.getDrafts(), isEmpty);
    });

    test('retryable policy: chỉ network/5xx/429 là retryable', () {
      expect(
        OfflineRetryPolicy.isRetryable(const ApiException('offline')),
        isTrue,
      );
      expect(
        OfflineRetryPolicy.isRetryable(
          const ApiException('server', statusCode: 503),
        ),
        isTrue,
      );
      expect(
        OfflineRetryPolicy.isRetryable(
          const ApiException('throttle', statusCode: 429),
        ),
        isTrue,
      );
      expect(
        OfflineRetryPolicy.isRetryable(
          const ApiException('validation', statusCode: 422),
        ),
        isFalse,
      );
      expect(
        OfflineRetryPolicy.isRetryable(
          const ApiException('forbidden', statusCode: 403),
        ),
        isFalse,
      );
    });
  });

  group('P4-0.6 — auto-sync: trigger khi lưu draft + periodic + không spam', () {
    test('lưu draft xong tự sync ngay', () async {
      final repo = _FakeStaffRepository();
      final container = ProviderContainer(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          staffRepositoryProvider.overrideWithValue(repo),
          authControllerProvider.overrideWith(
            () => _MutableAuthController(_staffState(id: 1)),
          ),
        ],
      );
      final service = OfflineAutoSyncService(
        container,
        periodicInterval: const Duration(minutes: 10),
      );
      addTearDown(() {
        service.dispose();
        container.dispose();
      });

      service.start();
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(repo.utilityCalls, 0);

      await container
          .read(offlineUtilityQueueProvider.notifier)
          .saveDraft(_utilityDraft());
      for (var i = 0; i < 100 && repo.utilityCalls == 0; i++) {
        await Future<void>.delayed(const Duration(milliseconds: 10));
      }
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(repo.utilityCalls, 1);
      expect(OfflineUtilityStorage(prefs, ownerUserId: 1).getDrafts(), isEmpty);
    });

    test('periodic timer chỉ sync khi nextRetryAt đã đến hạn', () async {
      final clock = _TestClock(DateTime(2026, 12, 22, 10));
      final storage = OfflineUtilityStorage(
        prefs,
        ownerUserId: 1,
        now: clock.now,
      );
      await storage.saveDraft(
        _utilityDraft(
          attempts: 1,
          retryable: true,
          syncStatus: 'failed',
          errorMessage: '503',
          nextRetryAt: clock.now().add(const Duration(seconds: 30)),
        ),
      );
      final repo = _FakeStaffRepository();
      final container = ProviderContainer(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          staffRepositoryProvider.overrideWithValue(repo),
          authControllerProvider.overrideWith(
            () => _MutableAuthController(_staffState(id: 1)),
          ),
          offlineUtilityStorageProvider.overrideWithValue(storage),
        ],
      );
      final service = OfflineAutoSyncService(
        container,
        periodicInterval: const Duration(milliseconds: 25),
      );
      addTearDown(() {
        service.dispose();
        container.dispose();
      });

      service.start();
      await Future<void>.delayed(const Duration(milliseconds: 90));
      expect(repo.utilityCalls, 0, reason: 'chưa đến nextRetryAt');

      clock.advance(const Duration(seconds: 31));
      for (var i = 0; i < 200 && repo.utilityCalls == 0; i++) {
        await Future<void>.delayed(const Duration(milliseconds: 10));
      }
      await Future<void>.delayed(const Duration(milliseconds: 30));
      expect(repo.utilityCalls, 1);
      expect(storage.getDrafts(), isEmpty);
    });

    test('connectivity/manual sync lặp lại không spam mạng khi backoff chưa hết', () async {
      final clock = _TestClock(DateTime(2026, 12, 22, 10));
      final storage = OfflineUtilityStorage(
        prefs,
        ownerUserId: 1,
        now: clock.now,
      );
      await storage.saveDraft(_utilityDraft());
      final repo = _FakeStaffRepository()
        ..utilityErrorQueue.add(
          const ApiException('Máy chủ lỗi 503', statusCode: 503),
        );
      final container = ProviderContainer(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          staffRepositoryProvider.overrideWithValue(repo),
          authControllerProvider.overrideWith(
            () => _MutableAuthController(_staffState(id: 1)),
          ),
          offlineUtilityStorageProvider.overrideWithValue(storage),
        ],
      );
      final service = OfflineAutoSyncService(
        container,
        periodicInterval: const Duration(hours: 1),
      );
      addTearDown(() {
        service.dispose();
        container.dispose();
      });

      service.start();
      for (var i = 0; i < 100 && repo.utilityCalls == 0; i++) {
        await Future<void>.delayed(const Duration(milliseconds: 10));
      }
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(repo.utilityCalls, 1);
      expect(storage.getDrafts().single.attempts, 1);

      for (var i = 0; i < 3; i++) {
        await service.syncNow();
      }
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(repo.utilityCalls, 1);

      clock.advance(const Duration(seconds: 31));
      await service.syncNow();
      expect(repo.utilityCalls, 2);
      expect(storage.getDrafts(), isEmpty);
    });
  });

  group('P4-0.6 / P4-0.2 — UI lỗi đọc hàng đợi + retry + quản lý draft vi phạm', () {
    testWidgets('OfflineDraftsSheet báo lỗi đọc hàng đợi (không phải Hàng đợi trống) và retry được', (
      tester,
    ) async {
      await prefs.setString(_utilityKey, _corruptedCipher);
      await tester.pumpWidget(
        ProviderScope(
          overrides: [sharedPreferencesProvider.overrideWithValue(prefs)],
          child: const MaterialApp(home: Scaffold(body: OfflineDraftsSheet())),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Hàng đợi trống'), findsNothing);
      expect(find.text('Không đọc được hàng đợi ngoại tuyến'), findsOneWidget);
      expect(find.text('Thử lại'), findsOneWidget);

      final draft = _utilityDraft(id: 'recovered', kioskCode: 'KS-RETRY');
      await prefs.setString(
        _utilityKey,
        OfflineDraftCipher.encryptString(jsonEncode([draft.toJson()])),
      );
      await tester.tap(find.text('Thử lại'));
      await tester.pumpAndSettle();
      expect(find.text('KS-RETRY'), findsOneWidget);
      expect(find.text('Không đọc được hàng đợi ngoại tuyến'), findsNothing);
    });

    testWidgets('UtilityRecordingScreen hiện banner lỗi đọc hàng đợi + Thử lại', (
      tester,
    ) async {
      await prefs.setString(_utilityKey, _corruptedCipher);
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(_FakeStaffRepository()),
          ],
          child: const MaterialApp(home: UtilityRecordingScreen()),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Không đọc được hàng đợi ngoại tuyến'),
        findsWidgets,
      );
      expect(find.text('Thử lại'), findsOneWidget);
      expect(find.textContaining('chờ đồng bộ'), findsNothing);

      final draft = _utilityDraft(kioskCode: 'KS-RETRY');
      await prefs.setString(
        _utilityKey,
        OfflineDraftCipher.encryptString(jsonEncode([draft.toJson()])),
      );
      await tester.tap(find.text('Thử lại'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Có 1 bản ghi ngoại tuyến chờ đồng bộ'),
        findsOneWidget,
      );
    });

    testWidgets('UtilityRecordingScreen sửa draft: cập nhật đúng bản nháp, không nhân đôi', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 3000);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final storage = OfflineUtilityStorage(prefs);
      await storage.saveDraft(_utilityDraft(id: 'u-edit', kioskCode: 'KS-101'));
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(_FakeStaffRepository()),
          ],
          child: const MaterialApp(home: UtilityRecordingScreen()),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Xem'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Nạp vào biểu mẫu'));
      await tester.pumpAndSettle();

      final elecField = find.byWidgetPredicate(
        (w) => w is TextField && w.controller?.text == '120.0',
      );
      expect(elecField, findsOneWidget);
      await tester.enterText(elecField, '130.0');
      await tester.pump();

      final saveBtn = find.text('LƯU BẢN NHÁP NGOẠI TUYẾN');
      await tester.scrollUntilVisible(
        saveBtn,
        250.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.ensureVisible(saveBtn);
      await tester.pumpAndSettle();
      await tester.tap(saveBtn);
      await tester.pumpAndSettle();

      final drafts = storage.getDrafts();
      expect(drafts.length, 1, reason: 'sửa không được tạo bản nháp trùng');
      expect(drafts.single.id, 'u-edit');
      expect(drafts.single.electricityNewIndex, 130.0);
    });

    testWidgets('ViolationReportScreen hiện lỗi đọc hàng đợi biên bản + Thử lại', (
      tester,
    ) async {
      const ownerKey = '${_violationKey}_u2';
      await prefs.setString(ownerKey, _corruptedCipher);
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(_FakeStaffRepository()),
            authControllerProvider.overrideWith(
              () => _MutableAuthController(_staffState(id: 2)),
            ),
          ],
          child: const MaterialApp(home: ViolationReportScreen()),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Không đọc được hàng đợi biên bản vi phạm'),
        findsWidgets,
      );
      expect(find.text('Thử lại'), findsOneWidget);

      final draft = _violationDraft(id: 'recovered-vio');
      await prefs.setString(
        ownerKey,
        OfflineDraftCipher.encryptString(jsonEncode([draft.toJson()])),
      );
      await tester.tap(find.text('Thử lại'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Có 1 biên bản lưu nháp ngoại tuyến chờ đồng bộ'),
        findsOneWidget,
      );
      expect(find.text('Xem'), findsOneWidget);
    });

    testWidgets('ViolationReportScreen: ô tiền trống khi lưu ngoại tuyến → fineAmount null', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 3000);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final repo = _FakeStaffRepository()
        ..violationErrorQueue.add(
          const ApiException('Mất kết nối máy chủ'),
        );
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(repo),
            authControllerProvider.overrideWith(
              () => _MutableAuthController(_staffState(id: 2)),
            ),
          ],
          child: const MaterialApp(home: ViolationReportScreen()),
        ),
      );
      await tester.pumpAndSettle();

      // index 0 = ô tiền phạt (mặc định theo catalog), index 1 = mô tả
      await tester.enterText(find.byType(TextField).at(0), '');
      await tester.enterText(
        find.byType(TextField).at(1),
        'Vi phạm tại hiện trường',
      );
      await tester.pump();

      final submitBtn = find.text('BAN HÀNH BIÊN BẢN ĐIỆN TỬ');
      await tester.scrollUntilVisible(
        submitBtn,
        250.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.ensureVisible(submitBtn);
      await tester.pumpAndSettle();
      await tester.tap(submitBtn);
      await tester.pump();
      for (var i = 0; i < 6; i++) {
        await tester.pump(const Duration(milliseconds: 300));
      }

      expect(repo.violationCalls, 1);
      expect(repo.violationFineAmounts.single, isNull);
      final drafts = OfflineViolationStorage(
        prefs,
        ownerUserId: 2,
      ).getDrafts();
      expect(drafts.length, 1);
      expect(drafts.single.fineAmount, isNull);
      expect(drafts.single.description, 'Vi phạm tại hiện trường');
      expect(drafts.single.toJson().containsKey('fine_amount'), isFalse);
    });

    testWidgets('ViolationOfflineDraftsSheet xem/sửa/xoá draft, hiện lỗi + attempts, không mất draft khác', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.0;
      addTearDown(tester.view.reset);

      final storage = OfflineViolationStorage(prefs);
      await storage.saveDraft(
        _violationDraft(
          id: 'v-pending',
          fineAmount: null,
          catalogTitle: 'Đỗ xe sai quy định',
          description: 'Mô tả đang chờ',
          idempotencyKey: 'key-pending',
        ),
      );
      await storage.saveDraft(
        _violationDraft(
          id: 'v-failed',
          fineAmount: 500000,
          catalogTitle: 'Lấn chiếm hành lang',
          description: 'Mô tả lỗi',
          idempotencyKey: 'key-failed',
          syncStatus: 'failed',
          attempts: 2,
          errorMessage: 'Máy chủ lỗi 503',
        ),
      );

      OfflineViolationDraft? selected;
      await tester.pumpWidget(
        ProviderScope(
          overrides: [sharedPreferencesProvider.overrideWithValue(prefs)],
          child: MaterialApp(
            home: Builder(
              builder: (context) => Scaffold(
                body: Center(
                  child: ElevatedButton(
                    onPressed: () => ViolationOfflineDraftsSheet.show(
                      context,
                      onSelectDraft: (draft) => selected = draft,
                    ),
                    child: const Text('MỞ HÀNG ĐỢI VIPHẠM'),
                  ),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('MỞ HÀNG ĐỢI VIPHẠM'));
      await tester.pumpAndSettle();

      expect(find.text('Lấn chiếm hành lang'), findsOneWidget);
      expect(find.text('Đỗ xe sai quy định'), findsOneWidget);
      expect(find.textContaining('Theo danh mục'), findsOneWidget);
      expect(find.textContaining('500.000'), findsOneWidget);
      expect(find.textContaining('Máy chủ lỗi 503'), findsOneWidget);
      expect(find.textContaining('Đã thử 2 lần'), findsOneWidget);

      // Sửa draft lỗi: callback nhận đúng draft (list mới nhất trước)
      await tester.tap(find.text('Sửa').first);
      await tester.pumpAndSettle();
      expect(selected, isNotNull);
      expect(selected!.id, 'v-failed');

      // Mở lại và xoá draft đang chờ; draft còn lại phải nguyên vẹn
      await tester.tap(find.text('MỞ HÀNG ĐỢI VIPHẠM'));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Xóa bản nháp').last);
      await tester.pumpAndSettle();
      expect(find.text('Xác nhận xóa bản nháp'), findsOneWidget);
      await tester.tap(find.widgetWithText(ElevatedButton, 'Xóa'));
      await tester.pumpAndSettle();
      expect(
        storage.getDrafts().map((d) => d.id).toList(),
        ['v-failed'],
      );
      expect(find.text('Lấn chiếm hành lang'), findsOneWidget);
      expect(find.text('Đỗ xe sai quy định'), findsNothing);
    });

    testWidgets('ViolationReportScreen sửa draft: nạp đúng dữ liệu và không nhân đôi draft', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 3000);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final storage = OfflineViolationStorage(prefs, ownerUserId: 2);
      await storage.saveDraft(
        _violationDraft(
          id: 'v-edit',
          fineAmount: null,
          description: 'Mô tả cũ',
          idempotencyKey: 'key-edit',
        ),
      );
      final repo = _FakeStaffRepository()
        ..violationErrorQueue.add(
          const ApiException('Mất kết nối máy chủ'),
        );
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(repo),
            authControllerProvider.overrideWith(
              () => _MutableAuthController(_staffState(id: 2)),
            ),
          ],
          child: const MaterialApp(home: ViolationReportScreen()),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Xem'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Sửa'));
      await tester.pumpAndSettle();

      final descriptionField = find.byType(TextField).at(1);
      expect(
        tester.widget<TextField>(descriptionField).controller!.text,
        'Mô tả cũ',
      );
      expect(
        tester.widget<TextField>(find.byType(TextField).at(0)).controller!.text,
        isEmpty,
      );

      await tester.enterText(descriptionField, 'Mô tả đã sửa');
      await tester.pump();
      final submitBtn = find.text('BAN HÀNH BIÊN BẢN ĐIỆN TỬ');
      await tester.scrollUntilVisible(
        submitBtn,
        250.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.ensureVisible(submitBtn);
      await tester.pumpAndSettle();
      await tester.tap(submitBtn);
      await tester.pump();
      for (var i = 0; i < 6; i++) {
        await tester.pump(const Duration(milliseconds: 300));
      }

      final drafts = storage.getDrafts();
      expect(drafts.length, 1, reason: 'sửa không được tạo bản nháp trùng');
      expect(drafts.single.id, 'v-edit');
      expect(drafts.single.description, 'Mô tả đã sửa');
      expect(drafts.single.fineAmount, isNull);
      expect(drafts.single.retryable, isTrue);
      expect(drafts.single.attempts, 0);
    });
  });
}
