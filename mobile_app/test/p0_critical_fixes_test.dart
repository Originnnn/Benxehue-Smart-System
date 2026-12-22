import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:benxehue_mobile/core/navigation/navigation_badge_provider.dart';
import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/network/api_providers.dart';
import 'package:benxehue_mobile/core/notifications/notification_deep_link_router.dart';
import 'package:benxehue_mobile/core/notifications/push_notification_client.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';
import 'package:benxehue_mobile/features/merchant/presentation/invoice_vat_detail_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_auto_sync_service.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_file_helper.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_violation_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_violation_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/gate_emergency_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/utility_recording_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/violation_report_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/widgets/digital_signature_pad.dart';
import 'package:benxehue_mobile/features/vetc_portal/data/vetc_repository.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/notifications_center_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/parking_session_detail_screen.dart';

class _MemoryTokenStore implements TokenStore {
  _MemoryTokenStore({this.token, this.serverUrl});

  String? token;
  String? serverUrl;
  int readServerUrlCalls = 0;
  int clearTokenCalls = 0;

  @override
  Future<void> clearToken() async {
    clearTokenCalls++;
    token = null;
  }

  @override
  Future<String?> readServerUrl() async {
    readServerUrlCalls++;
    return serverUrl;
  }

  @override
  Future<String?> readToken() async => token;

  @override
  Future<void> writeServerUrl(String url) async => serverUrl = url;

  @override
  Future<void> writeToken(String token) async => this.token = token;
}

class _StubHttpAdapter implements HttpClientAdapter {
  _StubHttpAdapter(this.handler);

  final ResponseBody Function(RequestOptions options) handler;
  int calls = 0;
  RequestOptions? lastOptions;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    calls++;
    lastOptions = options;
    return handler(options);
  }

  @override
  void close({bool force = false}) {}
}

ResponseBody _jsonResponse(Map<String, dynamic> body, {int statusCode = 200}) {
  return ResponseBody.fromString(
    jsonEncode(body),
    statusCode,
    headers: {
      Headers.contentTypeHeader: [Headers.jsonContentType],
    },
  );
}

ApiClient _stubApiClient(
  _StubHttpAdapter adapter, {
  _MemoryTokenStore? tokenStore,
}) {
  final dio = Dio(BaseOptions(baseUrl: 'https://stub.benxehue.test/api'))
    ..httpClientAdapter = adapter;
  return ApiClient(
    tokenStore: tokenStore ?? _MemoryTokenStore(token: 'stub-token'),
    dio: dio,
  );
}

class _InitialAuthController extends AuthController {
  _InitialAuthController(this.initialState);

  final AuthState initialState;

  @override
  AuthState build() => initialState;
}

class _RecordingStaffRepository extends Fake implements StaffRepository {
  int previewCalls = 0;
  int recordCalls = 0;
  String? lastPreviewCode;
  int? lastContractId;

  @override
  Future<UtilityPreviewBundle> fetchUtilityPreview(String kioskCode) async {
    previewCalls++;
    lastPreviewCode = kioskCode;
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
      previousBillingMonth: '2026-10',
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
    recordCalls++;
    lastContractId = contractId;
    return const UtilityBillSubmissionResult(
      id: 101,
      referenceCode: 'UB-202611-101',
      billingMonth: '2026-11',
      totalAmount: 350000,
      status: 'pending',
      kioskCode: 'KS-101',
      customerName: 'Nguyễn Văn A',
    );
  }
}

class _OfflinePreviewStaffRepository extends Fake implements StaffRepository {
  @override
  Future<UtilityPreviewBundle> fetchUtilityPreview(String kioskCode) async {
    throw const ApiException('Mất kết nối máy chủ khi tra cứu Kiosk');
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
    throw const ApiException('Mất kết nối máy chủ');
  }
}

class _ViolationOfflineStaffRepository extends Fake implements StaffRepository {
  int reportCalls = 0;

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
    reportCalls++;
    throw const ApiException('Mất kết nối máy chủ');
  }
}

class _CountingVetcRepository extends Fake implements VetcRepository {
  int fetchWalletsCalls = 0;

  @override
  Future<List<VetcWallet>> fetchFleetWallets() async {
    fetchWalletsCalls++;
    return const [];
  }

  @override
  Future<List<VetcVehicle>> fetchFleetVehicles({int? walletId}) async =>
      const [];

  @override
  Future<List<FleetSession>> fetchFleetSessions({
    int? walletId,
    bool activeOnly = false,
  }) async => const [];
}

class _CaptureViolationStaffRepository extends Fake implements StaffRepository {
  List<String> evidenceImageNames = const [];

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
    evidenceImageNames = evidenceImages.map((e) => e.path).toList();
    return const ViolationSubmissionResult(
      id: 7,
      referenceCode: 'BB-TEST-007',
      title: 'Lấn chiếm hành lang bến',
      fineAmount: 500000,
      evidenceCount: 2,
    );
  }
}

const _testSessionFleet = AuthSession(
  user: AuthUser(
    id: 1,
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
  linkedWallets: [],
);

const _testSessionStaff = AuthSession(
  user: AuthUser(
    id: 2,
    name: 'Cán bộ P0',
    email: 'staff.p0@benxehue.vn',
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

const _testSessionCustomer = AuthSession(
  user: AuthUser(
    id: 3,
    name: 'Tiểu thương P0',
    email: 'customer.p0@benxehue.vn',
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

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('P0 - API Client 401 & lazy baseUrl', () {
    test(
      '401 on /auth/login does not clear token or invoke onUnauthorized',
      () async {
        final tokenStore = _MemoryTokenStore(token: 'still-valid');
        var unauthorizedCalls = 0;
        final adapter = _StubHttpAdapter(
          (_) => _jsonResponse({
            'message': 'Sai thông tin đăng nhập',
          }, statusCode: 401),
        );
        final dio = Dio(BaseOptions(baseUrl: 'https://stub.benxehue.test/api'))
          ..httpClientAdapter = adapter;
        final client = ApiClient(
          tokenStore: tokenStore,
          dio: dio,
          onUnauthorized: () => unauthorizedCalls++,
        );

        await expectLater(
          client.dio.post<Map<String, dynamic>>('/v1/auth/login'),
          throwsA(isA<DioException>()),
        );

        expect(tokenStore.token, 'still-valid');
        expect(tokenStore.clearTokenCalls, 0);
        expect(unauthorizedCalls, 0);
      },
    );

    test(
      '401 on non-login endpoint clears token and invokes onUnauthorized',
      () async {
        final tokenStore = _MemoryTokenStore(token: 'expired');
        var unauthorizedCalls = 0;
        final adapter = _StubHttpAdapter(
          (_) => _jsonResponse({'message': 'Unauthenticated'}, statusCode: 401),
        );
        final dio = Dio(BaseOptions(baseUrl: 'https://stub.benxehue.test/api'))
          ..httpClientAdapter = adapter;
        final client = ApiClient(
          tokenStore: tokenStore,
          dio: dio,
          onUnauthorized: () => unauthorizedCalls++,
        );

        await expectLater(
          client.dio.get<Map<String, dynamic>>('/v1/notifications'),
          throwsA(isA<DioException>()),
        );

        expect(tokenStore.token, isNull);
        expect(tokenStore.clearTokenCalls, 1);
        expect(unauthorizedCalls, 1);
      },
    );

    test(
      'persisted server URL is loaded lazily exactly once and used by first request',
      () async {
        final tokenStore = _MemoryTokenStore(
          token: 'token',
          serverUrl: 'https://saved.benxehue.test/api',
        );
        final adapter = _StubHttpAdapter(
          (_) => _jsonResponse({'success': true, 'data': const {}}),
        );
        final dio = Dio(
          BaseOptions(baseUrl: 'https://default.benxehue.test/api'),
        )..httpClientAdapter = adapter;
        final client = ApiClient(
          tokenStore: tokenStore,
          dio: dio,
          allowedServerHosts: const {
            'default.benxehue.test',
            'saved.benxehue.test',
          },
        );

        expect(tokenStore.readServerUrlCalls, 0);
        expect(client.currentBaseUrl, 'https://default.benxehue.test/api');

        await client.dio.get<Map<String, dynamic>>('/v1/sitemap');
        expect(tokenStore.readServerUrlCalls, 1);
        expect(adapter.lastOptions?.baseUrl, 'https://saved.benxehue.test/api');
        expect(client.currentBaseUrl, 'https://saved.benxehue.test/api');

        await client.dio.get<Map<String, dynamic>>('/v1/sitemap');
        expect(tokenStore.readServerUrlCalls, 1);
        await client.initCustomBaseUrl();
        expect(tokenStore.readServerUrlCalls, 1);
      },
    );

    test(
      'apiClientProvider 401 resets AuthController, notifications and badges',
      () async {
        final tokenStore = _MemoryTokenStore(token: 'expired-token');
        final container = ProviderContainer(
          overrides: [
            tokenStoreProvider.overrideWithValue(tokenStore),
            authControllerProvider.overrideWith(
              () => _InitialAuthController(
                const AuthState(
                  isRestoring: false,
                  isLoading: false,
                  session: _testSessionFleet,
                ),
              ),
            ),
          ],
        );
        addTearDown(container.dispose);

        final notifier = container.read(notificationsListProvider.notifier);
        notifier.receiveNotification(
          AppNotificationItem(
            id: 'n1',
            title: 'Thông báo chưa đọc',
            body: 'Nội dung',
            type: 'vetc',
            timestamp: DateTime.now(),
          ),
        );
        expect(
          container.read(navigationBadgeProvider).unreadNotificationsCount,
          1,
        );

        final client = container.read(apiClientProvider);
        client.dio.httpClientAdapter = _StubHttpAdapter(
          (_) => _jsonResponse({'message': 'Unauthenticated'}, statusCode: 401),
        );

        await expectLater(
          client.dio.get<Map<String, dynamic>>('/v1/notifications'),
          throwsA(isA<DioException>()),
        );

        final authState = container.read(authControllerProvider);
        expect(authState.session, isNull);
        expect(authState.isRestoring, isFalse);
        expect(authState.isLoading, isFalse);
        expect(
          authState.errorMessage,
          'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
        );
        expect(container.read(notificationsListProvider), isEmpty);
        expect(
          container.read(navigationBadgeProvider).unreadNotificationsCount,
          0,
        );
        expect(tokenStore.token, isNull);
        expect(tokenStore.clearTokenCalls, 1);
      },
    );
  });

  group('P0 - Home RBAC VETC visibility', () {
    testWidgets(
      'customer never sees VETC quick lookup or AppBar QR scan button',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        await tester.pumpWidget(
          const ProviderScope(
            child: MaterialApp(
              home: AuthenticatedHomeScreen(session: _testSessionCustomer),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 400));

        expect(find.text('Tra cứu nhanh Thẻ / Phương tiện khác'), findsNothing);
        expect(find.byTooltip('Quét QR máy ảnh'), findsNothing);
      },
    );

    testWidgets('staff Home init does not fetch all fleet wallets', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final vetcRepo = _CountingVetcRepository();
      await tester.pumpWidget(
        ProviderScope(
          overrides: [vetcRepositoryProvider.overrideWithValue(vetcRepo)],
          child: const MaterialApp(
            home: AuthenticatedHomeScreen(session: _testSessionStaff),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 500));

      expect(vetcRepo.fetchWalletsCalls, 0);
      expect(find.text('Tra cứu nhanh Thẻ / Phương tiện khác'), findsOneWidget);
      expect(find.byTooltip('Quét QR máy ảnh'), findsOneWidget);
    });
  });

  group('P0 - Notifications center filtering & badge integrity', () {
    List<Map<String, dynamic>> buildNotificationItems() {
      final now = DateTime.now().toIso8601String();
      return [
        {
          'id': 'n_vetc',
          'title': 'VETC deduction alert',
          'body': 'Đã trừ cước VETC',
          'type': 'vetc_deduction',
          'is_read': false,
          'created_at': now,
          'meta': const <String, dynamic>{},
        },
        {
          'id': 'n_utility',
          'title': 'Utility bill issued alert',
          'body': 'Hóa đơn điện nước mới',
          'type': 'utility_bill_issued',
          'is_read': false,
          'created_at': now,
          'meta': const <String, dynamic>{},
        },
        {
          'id': 'n_rent',
          'title': 'Rent paid alert',
          'body': 'Đã thanh toán tiền thuê',
          'type': 'rent_paid',
          'is_read': false,
          'created_at': now,
          'meta': const <String, dynamic>{},
        },
        {
          'id': 'n_rfid',
          'title': 'RFID mismatch alert',
          'body': 'Lệch thẻ RFID',
          'type': 'rfid_mismatch',
          'is_read': false,
          'created_at': now,
          'meta': const <String, dynamic>{},
        },
        {
          'id': 'n_unknown',
          'title': 'Unknown category alert',
          'body': 'Loại thông báo mới',
          'type': 'weird_custom_type',
          'is_read': false,
          'created_at': now,
          'meta': const <String, dynamic>{},
        },
      ];
    }

    _StubHttpAdapter notificationsAdapter() {
      return _StubHttpAdapter((options) {
        if (options.method == 'GET' && options.path == '/v1/notifications') {
          return _jsonResponse({
            'success': true,
            'data': {'unread_count': 5, 'items': buildNotificationItems()},
          });
        }
        return _jsonResponse({'success': true, 'data': const {}});
      });
    }

    testWidgets('tapping unread notification decrements badge exactly once', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final adapter = notificationsAdapter();
      final container = ProviderContainer(
        overrides: [
          apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
        ],
      );
      addTearDown(container.dispose);

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const MaterialApp(home: NotificationsCenterScreen()),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        container.read(navigationBadgeProvider).unreadNotificationsCount,
        5,
      );

      await tester.tap(find.text('VETC deduction alert'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(
        container.read(navigationBadgeProvider).unreadNotificationsCount,
        4,
      );
      expect(container.read(notificationsListProvider).first.isRead, isTrue);
    });

    testWidgets(
      'category tabs filter VETC, utility/kiosk and ops/unknown types',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final adapter = notificationsAdapter();
        final container = ProviderContainer(
          overrides: [
            apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
          ],
        );
        addTearDown(container.dispose);

        await tester.pumpWidget(
          UncontrolledProviderScope(
            container: container,
            child: const MaterialApp(home: NotificationsCenterScreen()),
          ),
        );
        await tester.pumpAndSettle();

        await tester.tap(find.text('Giao dịch VETC'));
        await tester.pumpAndSettle();
        expect(find.text('VETC deduction alert'), findsOneWidget);
        expect(find.text('Utility bill issued alert'), findsNothing);
        expect(find.text('RFID mismatch alert'), findsNothing);

        await tester.ensureVisible(find.text('Điện Nước & Kiosk'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Điện Nước & Kiosk'));
        await tester.pumpAndSettle();
        expect(find.text('Utility bill issued alert'), findsOneWidget);
        expect(find.text('Rent paid alert'), findsOneWidget);
        expect(find.text('VETC deduction alert'), findsNothing);

        await tester.ensureVisible(find.text('Cảnh báo Vận hành'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Cảnh báo Vận hành'));
        await tester.pumpAndSettle();
        expect(find.text('RFID mismatch alert'), findsOneWidget);
        expect(find.text('Unknown category alert'), findsOneWidget);
        expect(find.text('VETC deduction alert'), findsNothing);
      },
    );
  });

  group('P0 - Deep link & push token hardening', () {
    test('deep link router supports new backend notification types', () {
      final bill = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'utility_bill_issued',
        'bill_id': '55',
      });
      expect(bill, isA<InvoiceVatDetailScreen>());
      expect((bill as InvoiceVatDetailScreen).invoiceType, 'utility');
      expect(bill.invoiceId, 55);

      final vetc = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'vetc_deduction',
        'session_id': '88',
        'plate_number': '75B-018.92',
      });
      expect(vetc, isA<ParkingSessionDetailScreen>());
      expect((vetc as ParkingSessionDetailScreen).sessionId, 88);

      final mismatch = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'rfid_mismatch',
      });
      expect(mismatch, isA<GateEmergencyScreen>());
    });

    test(
      'registerDeviceToken returns false instead of posting fake token when Firebase token is null',
      () async {
        final adapter = _StubHttpAdapter(
          (_) => _jsonResponse({'success': true, 'data': const {}}),
        );
        final client = PushNotificationClient(
          apiClient: _stubApiClient(adapter),
          externalFcmTokenProvider: () async => null,
        );

        final result = await client.registerDeviceToken();

        expect(result, isFalse);
        expect(adapter.calls, 0);
      },
    );

    test('registerDeviceToken still registers custom/real token', () async {
      final adapter = _StubHttpAdapter(
        (_) => _jsonResponse({'success': true, 'data': const {}}),
      );
      final client = PushNotificationClient(
        apiClient: _stubApiClient(adapter),
        externalFcmTokenProvider: () async => 'fcm_real_token_abc',
      );

      final result = await client.registerDeviceToken();

      expect(result, isTrue);
      expect(adapter.calls, 1);
      expect(
        (adapter.lastOptions?.data as Map<String, dynamic>)['fcm_token'],
        'fcm_real_token_abc',
      );
    });
  });

  group('P0 - Offline auto-sync auth guard', () {
    Future<SharedPreferences> prefsWithPendingUtilityDraft({
      int? ownerUserId,
    }) async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final storage = OfflineUtilityStorage(prefs, ownerUserId: ownerUserId);
      await storage.saveDraft(
        OfflineUtilityDraft(
          id: 'guard-d1',
          contractId: 1,
          kioskCode: 'KS-GUARD',
          kioskName: 'Kiosk Guard',
          customerName: 'Khách Guard',
          electricityOldIndex: 10,
          waterOldIndex: 5,
          electricityNewIndex: 20,
          waterNewIndex: 10,
          recordedAt: DateTime(2026, 12, 1),
        ),
      );
      return prefs;
    }

    test('does not sync when logged out', () async {
      final prefs = await prefsWithPendingUtilityDraft();
      final repo = _RecordingStaffRepository();
      final container = ProviderContainer(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(prefs),
          staffRepositoryProvider.overrideWithValue(repo),
          authControllerProvider.overrideWith(
            () => _InitialAuthController(
              const AuthState(isRestoring: false, isLoading: false),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      await OfflineAutoSyncService(container).syncNow();

      expect(repo.recordCalls, 0);
      expect(OfflineUtilityStorage(prefs).getDrafts().length, 1);
    });

    test(
      'does not sync when logged in as customer without staff capabilities',
      () async {
        final prefs = await prefsWithPendingUtilityDraft();
        final repo = _RecordingStaffRepository();
        final container = ProviderContainer(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(repo),
            authControllerProvider.overrideWith(
              () => _InitialAuthController(
                const AuthState(
                  isRestoring: false,
                  isLoading: false,
                  session: _testSessionCustomer,
                ),
              ),
            ),
          ],
        );
        addTearDown(container.dispose);

        await OfflineAutoSyncService(container).syncNow();

        expect(repo.recordCalls, 0);
        expect(OfflineUtilityStorage(prefs).getDrafts().length, 1);
      },
    );

    test(
      'syncs pending staff draft when staff capabilities are present',
      () async {
        final prefs = await prefsWithPendingUtilityDraft(ownerUserId: 2);
        final repo = _RecordingStaffRepository();
        final container = ProviderContainer(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            staffRepositoryProvider.overrideWithValue(repo),
            authControllerProvider.overrideWith(
              () => _InitialAuthController(
                const AuthState(
                  isRestoring: false,
                  isLoading: false,
                  session: _testSessionStaff,
                ),
              ),
            ),
          ],
        );
        addTearDown(container.dispose);

        await OfflineAutoSyncService(container).syncNow();

        expect(repo.recordCalls, 1);
        expect(
          OfflineUtilityStorage(prefs, ownerUserId: 2).getDrafts(),
          isEmpty,
        );
      },
    );
  });

  group('P0 - Utility offline draft integrity', () {
    test(
      'syncAllPending resolves contractId via utility preview for field drafts',
      () async {
        final storage = OfflineUtilityStorage(null);
        final draft = OfflineUtilityDraft(
          id: 'field-draft-${DateTime.now().microsecondsSinceEpoch}',
          contractId: 0,
          kioskCode: 'KS-101',
          kioskName: 'Kiosk KS-101',
          customerName: 'Chưa xác định',
          electricityOldIndex: 0,
          waterOldIndex: 0,
          electricityNewIndex: 150,
          waterNewIndex: 75,
          recordedAt: DateTime(2026, 12, 1),
        );
        await storage.saveDraft(draft);
        final repo = _RecordingStaffRepository();

        final result = await storage.syncAllPending(repo);

        expect(result.successCount, 1);
        expect(repo.previewCalls, 1);
        expect(repo.lastPreviewCode, 'KS-101');
        expect(repo.lastContractId, 77);
        expect(storage.getDrafts(), isEmpty);
      },
    );

    testWidgets(
      '_populateFromDraft preserves readings, reset flag, notes and photo',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        SharedPreferences.setMockInitialValues({});
        final prefs = await SharedPreferences.getInstance();
        final photoFile = File(
          '${Directory.systemTemp.path}${Platform.pathSeparator}'
          'meter_evidence_${DateTime.now().microsecondsSinceEpoch}.png',
        );
        photoFile.writeAsBytesSync(const [
          0x89,
          0x50,
          0x4E,
          0x47,
          0x0D,
          0x0A,
          0x1A,
          0x0A,
          0x00,
          0x00,
          0x00,
          0x0D,
          0x49,
          0x48,
          0x44,
          0x52,
          0x00,
          0x00,
          0x00,
          0x01,
          0x00,
          0x00,
          0x00,
          0x01,
          0x08,
          0x06,
          0x00,
          0x00,
          0x00,
          0x1F,
          0x15,
          0xC4,
          0x89,
          0x00,
          0x00,
          0x00,
          0x0A,
          0x49,
          0x44,
          0x41,
          0x54,
          0x78,
          0x9C,
          0x63,
          0x00,
          0x01,
          0x00,
          0x00,
          0x05,
          0x00,
          0x01,
          0x0D,
          0x0A,
          0x2D,
          0xB4,
          0x00,
          0x00,
          0x00,
          0x00,
          0x49,
          0x45,
          0x4E,
          0x44,
          0xAE,
          0x42,
          0x60,
          0x82,
        ]);
        addTearDown(() {
          try {
            if (photoFile.existsSync()) {
              photoFile.deleteSync();
            }
          } catch (_) {
            // Image decoder may still hold the temp file briefly in test env.
          }
        });
        final storage = OfflineUtilityStorage(prefs);
        await tester.runAsync(() async {
          await storage.saveDraft(
            OfflineUtilityDraft(
              id: 'populate-d1',
              contractId: 1,
              kioskCode: 'KS-101',
              kioskName: 'Kiosk 101',
              customerName: 'Nguyễn Văn A',
              electricityOldIndex: 100,
              waterOldIndex: 50,
              electricityNewIndex: 150.5,
              waterNewIndex: 75.0,
              isMeterReset: true,
              notes: 'Ghi chú từ bản nháp',
              photoPath: photoFile.path,
              recordedAt: DateTime(2026, 12, 1),
            ),
          );
        });
        final repo = _RecordingStaffRepository();

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              sharedPreferencesProvider.overrideWithValue(prefs),
              staffRepositoryProvider.overrideWithValue(repo),
            ],
            child: const MaterialApp(home: UtilityRecordingScreen()),
          ),
        );
        await tester.pumpAndSettle();

        await tester.tap(find.byTooltip('Hàng đợi ngoại tuyến (1)'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Nạp vào biểu mẫu'));
        await tester.pump();
        await tester.runAsync(() async {
          await Future<void>.delayed(const Duration(milliseconds: 200));
        });
        await tester.pump(const Duration(milliseconds: 200));

        final fields = tester
            .widgetList<TextField>(find.byType(TextField))
            .toList();
        expect(fields[0].controller?.text, 'KS-101');
        expect(fields[1].controller?.text, '150.5');
        expect(fields[2].controller?.text, '75.0');
        expect(fields[3].controller?.text, 'Ghi chú từ bản nháp');
        expect(
          find.byWidgetPredicate((w) => w is Switch && w.value == true),
          findsOneWidget,
        );
        expect(
          find.textContaining(photoFile.uri.pathSegments.last),
          findsOneWidget,
        );
      },
    );

    testWidgets(
      'offline fallback card saves draft with contractId 0 when preview fails',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        SharedPreferences.setMockInitialValues({});
        final prefs = await SharedPreferences.getInstance();

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              sharedPreferencesProvider.overrideWithValue(prefs),
              staffRepositoryProvider.overrideWithValue(
                _OfflinePreviewStaffRepository(),
              ),
            ],
            child: const MaterialApp(home: UtilityRecordingScreen()),
          ),
        );
        await tester.pumpAndSettle();

        await tester.enterText(find.byType(TextField).first, 'KS-OFFLINE');
        await tester.tap(find.text('Tra cứu'));
        await tester.pumpAndSettle();

        expect(find.text('Chế độ ghi nhận ngoại tuyến'), findsOneWidget);
        await tester.enterText(
          find.byKey(const ValueKey('offline_elec_new_index_field')),
          '321.5',
        );
        await tester.enterText(
          find.byKey(const ValueKey('offline_water_new_index_field')),
          '87.0',
        );
        await tester.tap(
          find.byKey(const ValueKey('offline_meter_reset_switch')),
        );
        await tester.enterText(
          find.byKey(const ValueKey('offline_notes_field')),
          'Ghi nhận tại thực địa',
        );
        await tester.pump();

        final saveBtn = find.text('LƯU BẢN NHÁP NGOẠI TUYẾN');
        await tester.scrollUntilVisible(
          saveBtn,
          150.0,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(saveBtn);
        await tester.pumpAndSettle();

        final drafts = OfflineUtilityStorage(prefs).getDrafts();
        expect(drafts.length, 1);
        expect(drafts.first.contractId, 0);
        expect(drafts.first.kioskCode, 'KS-OFFLINE');
        expect(drafts.first.electricityNewIndex, 321.5);
        expect(drafts.first.waterNewIndex, 87.0);
        expect(drafts.first.isMeterReset, isTrue);
        expect(drafts.first.notes, 'Ghi nhận tại thực địa');
      },
    );
  });

  group('P0 - Violation offline signature integrity', () {
    test(
      'OfflineViolationDraft serializes and copyWith preserves signature paths',
      () {
        final draft = OfflineViolationDraft(
          id: 'vio-sig-1',
          targetType: 'kiosk',
          kioskId: 1,
          violationCatalogId: 1,
          catalogTitle: 'Vi phạm',
          description: 'Mô tả',
          fineAmount: 500000,
          violatorSignaturePath: '/docs/violator.png',
          staffSignaturePath: '/docs/staff.png',
          createdAt: DateTime(2026, 12, 1),
        );

        final recovered = OfflineViolationDraft.fromJson(draft.toJson());
        expect(recovered.violatorSignaturePath, '/docs/violator.png');
        expect(recovered.staffSignaturePath, '/docs/staff.png');

        final updated = draft.copyWith(syncStatus: 'failed');
        expect(updated.violatorSignaturePath, '/docs/violator.png');
        expect(updated.staffSignaturePath, '/docs/staff.png');
      },
    );

    test(
      'OfflineViolationStorage syncs persisted signatures as evidence',
      () async {
        final tempDir = await Directory(
          '${Directory.systemTemp.path}${Platform.pathSeparator}offline_violations'
          '${Platform.pathSeparator}test_${DateTime.now().microsecondsSinceEpoch}',
        ).create(recursive: true);
        addTearDown(() async {
          if (await tempDir.exists()) {
            await tempDir.delete(recursive: true);
          }
        });
        final violatorFile = File(
          '${tempDir.path}${Platform.pathSeparator}violator_sig.png',
        );
        final staffFile = File(
          '${tempDir.path}${Platform.pathSeparator}staff_sig.png',
        );
        final bytes = Uint8List.fromList([0x89, 0x50, 0x4E, 0x47]);
        await violatorFile.writeAsBytes(bytes);
        await staffFile.writeAsBytes(bytes);

        final storage = OfflineViolationStorage(null);
        final draft = OfflineViolationDraft(
          id: 'vio-sync-${DateTime.now().microsecondsSinceEpoch}',
          targetType: 'kiosk',
          kioskId: 1,
          violationCatalogId: 1,
          catalogTitle: 'Vi phạm',
          description: 'Mô tả',
          fineAmount: 500000,
          violatorSignaturePath: violatorFile.path,
          staffSignaturePath: staffFile.path,
          createdAt: DateTime(2026, 12, 1),
        );
        await storage.saveDraft(draft);
        final repo = _CaptureViolationStaffRepository();

        final result = await storage.syncAllPending(repo);

        expect(result.successCount, 1);
        expect(repo.evidenceImageNames.length, 2);
        expect(
          repo.evidenceImageNames.any((p) => p.contains('violator_sig.png')),
          isTrue,
        );
        expect(
          repo.evidenceImageNames.any((p) => p.contains('staff_sig.png')),
          isTrue,
        );
      },
    );

    testWidgets(
      'ViolationReportScreen offline catch persists both signatures',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        SharedPreferences.setMockInitialValues({});
        final prefs = await SharedPreferences.getInstance();
        final repo = _ViolationOfflineStaffRepository();

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              sharedPreferencesProvider.overrideWithValue(prefs),
              staffRepositoryProvider.overrideWithValue(repo),
              authControllerProvider.overrideWith(
                () => _InitialAuthController(
                  const AuthState(
                    isRestoring: false,
                    isLoading: false,
                    session: _testSessionStaff,
                  ),
                ),
              ),
            ],
            child: const MaterialApp(home: ViolationReportScreen()),
          ),
        );
        await tester.pumpAndSettle();

        // Enter required description.
        await tester.enterText(
          find.byType(TextField).at(1),
          'Vi phạm tại hiện trường',
        );
        await tester.pump();

        // Sign as violator.
        final signCta = find.text('CHẠM ĐỂ MỞ BẢNG KÝ TÊN CẢM ỨNG');
        await tester.scrollUntilVisible(
          signCta.first,
          150.0,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(signCta.first);
        await tester.pumpAndSettle();
        var canvas = find.byType(DigitalSignatureCanvas);
        await tester.dragFrom(tester.getCenter(canvas), const Offset(60, 25));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Xác Nhận Chữ Ký'));
        await tester.pump();
        await tester.runAsync(() async {
          await Future<void>.delayed(const Duration(milliseconds: 200));
        });
        await tester.pumpAndSettle();

        // Sign as staff officer.
        final staffSignCta = find.textContaining('Chạm để ký tay xác thực');
        await tester.scrollUntilVisible(
          staffSignCta,
          150.0,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(staffSignCta);
        await tester.pumpAndSettle();
        canvas = find.byType(DigitalSignatureCanvas);
        await tester.dragFrom(tester.getCenter(canvas), const Offset(-60, 25));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Xác Nhận Chữ Ký'));
        await tester.pump();
        await tester.runAsync(() async {
          await Future<void>.delayed(const Duration(milliseconds: 200));
        });
        await tester.pumpAndSettle();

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
        for (var i = 0; i < 4; i++) {
          await tester.pump(const Duration(milliseconds: 1100));
        }

        expect(repo.reportCalls, 1);
        final storage = OfflineViolationStorage(prefs, ownerUserId: 2);
        final drafts = storage.getDrafts();
        expect(drafts.length, 1);
        final draft = drafts.first;
        expect(draft.violatorSignaturePath, isNotNull);
        expect(draft.staffSignaturePath, isNotNull);
        expect(File(draft.violatorSignaturePath!).existsSync(), isTrue);
        expect(File(draft.staffSignaturePath!).existsSync(), isTrue);

        addTearDown(() async {
          await storage.deleteDraft(draft.id);
          await OfflineFileHelper.deletePersistedFile(
            draft.violatorSignaturePath,
          );
          await OfflineFileHelper.deletePersistedFile(draft.staffSignaturePath);
        });
      },
    );
  });
}
