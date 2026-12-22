import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/network/api_providers.dart';
import 'package:benxehue_mobile/core/notifications/notification_deep_link_router.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/merchant/presentation/invoice_vat_detail_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/gate_emergency_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/notifications_center_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/parking_session_detail_screen.dart';


/// Phase 4 — FR-P4-03 (Notification Center capability gate + real VETC
/// session_id) and FR-P4-04 (ParkingSessionDetail loading/error/403/timer).
///
/// Payload VETC dưới đây được copy nguyên văn từ payload backend thật do
/// `VetcPushSessionIdPhase4Test::test_vetc_deduction_push_payload_carries_real_session_id`
/// sinh ra (log `p4-notif-parking_backend_*`), không phải session_id bịa.
const Map<String, dynamic> backendVetcDeductionPayload = <String, dynamic>{
  'type': 'vetc_deduction',
  'plate_number': '75B-018.92',
  'amount': '15000',
  'balance': '485000',
  'gate_name': 'Cổng Ra',
  'timestamp': '2026-12-22T18:00:00+07:00',
  'session_id': 1,
};

class _MemoryTokenStore implements TokenStore {
  _MemoryTokenStore({this.token});

  String? token;

  @override
  Future<void> clearToken() async => token = null;

  @override
  Future<String?> readServerUrl() async => null;

  @override
  Future<String?> readToken() async => token;

  @override
  Future<void> writeServerUrl(String url) async {}

  @override
  Future<void> writeToken(String token) async => this.token = token;
}

class _StubHttpAdapter implements HttpClientAdapter {
  _StubHttpAdapter(this.handler);

  final FutureOr<ResponseBody> Function(RequestOptions options) handler;
  final List<RequestOptions> requests = <RequestOptions>[];

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    requests.add(options);
    return await handler(options);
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

ApiClient _stubApiClient(_StubHttpAdapter adapter) {
  final dio = Dio(BaseOptions(baseUrl: 'https://stub.benxehue.test/api'))
    ..httpClientAdapter = adapter;
  return ApiClient(
    tokenStore: _MemoryTokenStore(token: 'stub-token'),
    dio: dio,
  );
}

AuthSession _testSession({
  String role = 'staff',
  bool canAccessStaffOps = true,
  bool canAccessVetcFleet = false,
  bool canAccessMerchant = false,
  bool mustChangePassword = false,
}) {
  return AuthSession(
    user: AuthUser(
      id: 1,
      name: 'Người dùng kiểm thử',
      email: '$role@example.com',
      role: role,
      mustChangePassword: mustChangePassword,
    ),
    capabilities: AuthCapabilities(
      role: role,
      canAccessVetcFleet: canAccessVetcFleet,
      canAccessStaffOps: canAccessStaffOps,
      canAccessMerchant: canAccessMerchant,
      linkedWalletCount: 0,
      hasCustomerProfile: false,
    ),
    linkedWallets: const [],
  );
}

class _InitialAuthController extends AuthController {
  _InitialAuthController(this.initialState);

  final AuthState initialState;

  @override
  AuthState build() => initialState;
}

Map<String, dynamic> _sessionJson({
  required int id,
  required String plate,
  required bool isActive,
  int durationMinutes = 30,
  double parkingFee = 15000,
}) {
  return <String, dynamic>{
    'id': id,
    'session_uuid': 'sess-$id',
    'plate_number': plate,
    'vehicle_type': 'coach_29',
    'operator_name': 'FUTA Bus Lines',
    'is_active': isActive,
    'entry_time': '2026-12-22T16:00:00+07:00',
    'entry_time_formatted': '16:00 22/12/2026',
    'exit_time': isActive ? null : '2026-12-22T18:30:00+07:00',
    'exit_time_formatted': isActive ? null : '18:30 22/12/2026',
    'duration_minutes': durationMinutes,
    'parking_fee': parkingFee,
    'payment_status': isActive ? 'pending' : 'paid',
    'fusion_status': 'verified',
    'parking_slot_code': 'P-45',
    'parking_zone_name': 'Khu C',
  };
}

Map<String, dynamic> _notificationsBody(List<Map<String, dynamic>> items) {
  return <String, dynamic>{
    'success': true,
    'data': <String, dynamic>{
      'unread_count': items.where((i) => i['is_read'] != true).length,
      'items': items,
    },
  };
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('FR-P4-03 Notification Center capability gate', () {
    testWidgets('fleet session tapping a merchant payload is blocked', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final adapter = _StubHttpAdapter((options) {
        if (options.method == 'GET' && options.path == '/v1/notifications') {
          return _jsonResponse(
            _notificationsBody([
              <String, dynamic>{
                'id': 'n-merchant-p4',
                'title': 'Hóa đơn điện nước Kỳ 2026-11',
                'body': 'Hóa đơn Kiosk KS-888 đã được phát hành.',
                'type': 'utility_bill_issued',
                'is_read': false,
                'created_at': '2026-12-22T18:00:00+07:00',
                'meta': <String, dynamic>{
                  'type': 'utility_bill_issued',
                  'kiosk_code': 'KS-888',
                  'billing_month': '2026-11',
                  'total_amount': '1500000',
                  'reference_code': 'UB-2026-11-888',
                  'bill_id': '55',
                  'timestamp': '2026-12-22T18:00:00+07:00',
                },
              },
            ]),
          );
        }
        return _jsonResponse(<String, dynamic>{
          'success': true,
          'data': <String, dynamic>{},
        });
      });

      final container = ProviderContainer(
        overrides: [
          apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
          authControllerProvider.overrideWith(
            () => _InitialAuthController(
              AuthState(
                isRestoring: false,
                session: _testSession(
                  role: 'fleet',
                  canAccessStaffOps: false,
                  canAccessVetcFleet: true,
                ),
              ),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            theme: AppTheme.light,
            home: const NotificationsCenterScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Hóa đơn điện nước Kỳ 2026-11'), findsOneWidget);

      await tester.tap(find.text('Hóa đơn điện nước Kỳ 2026-11'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 250));

      expect(find.text('Bạn không có quyền mở thông báo này.'), findsOneWidget);
      expect(find.byType(InvoiceVatDetailScreen), findsNothing);
      expect(find.text('Trung Tâm Thông Báo'), findsOneWidget);
      expect(
        adapter.requests.any((r) => r.path.contains('/merchant/')),
        isFalse,
      );
    });

    testWidgets('staff session tapping a staff payload opens GateEmergency', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final adapter = _StubHttpAdapter((options) {
        if (options.method == 'GET' && options.path == '/v1/notifications') {
          return _jsonResponse(
            _notificationsBody([
              <String, dynamic>{
                'id': 'n-rfid-p4',
                'title': 'Cảnh báo tráo thẻ RFID',
                'body': 'Biển số 75B-099.99 không khớp thẻ RFID.',
                'type': 'rfid_mismatch',
                'is_read': false,
                'created_at': '2026-12-22T18:00:00+07:00',
                'meta': <String, dynamic>{
                  'type': 'rfid_mismatch',
                  'plate_number': '75B-099.99',
                  'rfid_card': 'RFID-X',
                  'gate_name': 'Cổng Vào',
                  'severity': 'danger',
                },
              },
            ]),
          );
        }
        if (options.method == 'GET' &&
            options.path == '/v1/staff/gate-monitor/live') {
          return _jsonResponse(<String, dynamic>{
            'server_time': '2026-12-22T18:00:00+07:00',
            'lane_in': <String, dynamic>{},
            'lane_out': <String, dynamic>{},
            'recent_history': <dynamic>[],
            'stats': <String, dynamic>{},
            'hardware': <String, dynamic>{},
          });
        }
        return _jsonResponse(<String, dynamic>{
          'success': true,
          'data': <String, dynamic>{},
        });
      });

      final container = ProviderContainer(
        overrides: [
          apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
          authControllerProvider.overrideWith(
            () => _InitialAuthController(
              AuthState(
                isRestoring: false,
                session: _testSession(role: 'staff'),
              ),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            theme: AppTheme.light,
            home: const NotificationsCenterScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Cảnh báo tráo thẻ RFID'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 400));
      await tester.pumpAndSettle();

      expect(find.byType(GateEmergencyScreen), findsOneWidget);

      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
    });

    testWidgets(
      'backend VETC deduction payload opens ParkingSessionDetail with real session_id',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        expect(backendVetcDeductionPayload['session_id'], isA<int>());
        expect(backendVetcDeductionPayload['session_id'], greaterThan(0));
        const sessionId = 1;

        final adapter = _StubHttpAdapter((options) {
          if (options.method == 'GET' && options.path == '/v1/notifications') {
            return _jsonResponse(
              _notificationsBody([
                <String, dynamic>{
                  'id': 'n-vetc-p4',
                  'title': '🚘 [VETC Bến xe Huế] Trừ cước qua Cổng Ra',
                  'body':
                      'Xe 75B-018.92 đã qua Cổng Ra. Đã trừ 15.000 đ từ ví VETC.',
                  'type': 'vetc_deduction',
                  'is_read': false,
                  'created_at': '2026-12-22T18:00:00+07:00',
                  // API /v1/notifications trải payload thành `meta`.
                  'meta': <String, dynamic>{
                    ...backendVetcDeductionPayload,
                    'title': '🚘 [VETC Bến xe Huế] Trừ cước qua Cổng Ra',
                    'body':
                        'Xe 75B-018.92 đã qua Cổng Ra. Đã trừ 15.000 đ từ ví VETC.',
                  },
                },
              ]),
            );
          }
          if (options.method == 'GET' &&
              options.path == '/v1/fleet/sessions/$sessionId') {
            return _jsonResponse(<String, dynamic>{
              'success': true,
              'data': _sessionJson(
                id: sessionId,
                plate: '75B-018.92',
                isActive: true,
                durationMinutes: 45,
              ),
            });
          }
          return _jsonResponse(<String, dynamic>{
            'success': true,
            'data': <String, dynamic>{},
          });
        });

        final container = ProviderContainer(
          overrides: [
            apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
            authControllerProvider.overrideWith(
              () => _InitialAuthController(
                AuthState(
                  isRestoring: false,
                  session: _testSession(
                    role: 'fleet',
                    canAccessStaffOps: false,
                    canAccessVetcFleet: true,
                  ),
                ),
              ),
            ),
          ],
        );
        addTearDown(container.dispose);

        await tester.pumpWidget(
          UncontrolledProviderScope(
            container: container,
            child: MaterialApp(
              theme: AppTheme.light,
              home: const NotificationsCenterScreen(),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await tester.tap(find.text('🚘 [VETC Bến xe Huế] Trừ cước qua Cổng Ra'));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 400));
        await tester.pumpAndSettle();

        expect(find.byType(ParkingSessionDetailScreen), findsOneWidget);
        final screen = tester.widget<ParkingSessionDetailScreen>(
          find.byType(ParkingSessionDetailScreen),
        );
        expect(screen.sessionId, sessionId);
        expect(screen.plateNumber, '75B-018.92');

        expect(find.text('ĐANG LƯU BẾN'), findsOneWidget);
        expect(find.text('75B-018.92'), findsWidgets);
        expect(find.text('00:45:00'), findsOneWidget);
        expect(
          adapter.requests.any(
            (r) => r.path == '/v1/fleet/sessions/$sessionId',
          ),
          isTrue,
        );

        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
      },
    );

    test('vetc_deduction payload without session_id never invents a session', () {
      final target = NotificationDeepLinkRouter.resolveTargetScreen(<String, dynamic>{
        'type': 'vetc_deduction',
        'plate_number': '75B-018.92',
      });
      expect(target, isA<NotificationsCenterScreen>());
    });

    test('capability gate blocks merchant payload for fleet and allows it for merchant', () {
      final fleet = _testSession(
        role: 'fleet',
        canAccessStaffOps: false,
        canAccessVetcFleet: true,
      );
      final merchant = _testSession(
        role: 'customer',
        canAccessStaffOps: false,
        canAccessMerchant: true,
      );
      const payload = <String, dynamic>{
        'type': 'utility_bill_issued',
        'bill_id': '55',
      };
      expect(NotificationDeepLinkRouter.isPayloadAllowed(payload, fleet), isFalse);
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed(payload, merchant),
        isTrue,
      );
    });
  });

  group('FR-P4-04 ParkingSessionDetail truthful states', () {
    testWidgets(
      'initial load renders loading, not the fake active/zero state',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final completer = Completer<ResponseBody>();
        final adapter = _StubHttpAdapter((_) => completer.future);

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
            ],
            child: MaterialApp(
              theme: AppTheme.light,
              home: const ParkingSessionDetailScreen(sessionId: 777),
            ),
          ),
        );
        await tester.pump();

        expect(find.text('Đang tải chi tiết phiên đỗ...'), findsOneWidget);
        expect(find.text('ĐANG LƯU BẾN'), findsNothing);
        expect(find.text('ĐÃ XUẤT BẾN'), findsNothing);
        expect(find.text('00:00:00'), findsNothing);
        expect(find.text('THỜI GIAN ĐỖ HIỆN TẠI'), findsNothing);
        expect(find.text('TỔNG CƯỚC TẠM TÍNH:'), findsNothing);
        expect(find.textContaining('0 đ'), findsNothing);

        completer.complete(
          _jsonResponse(<String, dynamic>{
            'success': true,
            'data': _sessionJson(
              id: 777,
              plate: '75B-777.77',
              isActive: true,
              durationMinutes: 15,
              parkingFee: 12000,
            ),
          }),
        );
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 300));

        expect(find.text('75B-777.77'), findsOneWidget);
        expect(find.text('ĐANG LƯU BẾN'), findsOneWidget);
        expect(find.text('00:15:00'), findsOneWidget);

        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
      },
    );

    testWidgets(
      '403 shows a dedicated forbidden state without default parking data and pops back',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final adapter = _StubHttpAdapter((_) {
          return _jsonResponse(<String, dynamic>{
            'success': false,
            'message': 'Bạn không có quyền xem phiên đỗ này.',
            'error': <String, dynamic>{
              'code': 'FORBIDDEN',
              'message': 'Bạn không có quyền xem phiên đỗ này.',
            },
          }, statusCode: 403);
        });

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
            ],
            child: MaterialApp(
              theme: AppTheme.light,
              home: Builder(
                builder: (context) => Scaffold(
                  body: Center(
                    child: TextButton(
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) =>
                              const ParkingSessionDetailScreen(sessionId: 888),
                        ),
                      ),
                      child: const Text('Mở chi tiết'),
                    ),
                  ),
                ),
              ),
            ),
          ),
        );
        await tester.tap(find.text('Mở chi tiết'));
        await tester.pumpAndSettle();

        expect(find.textContaining('Không có quyền xem phiên'), findsOneWidget);
        expect(find.text('Quay lại'), findsOneWidget);
        expect(find.text('ĐANG LƯU BẾN'), findsNothing);
        expect(find.text('ĐÃ XUẤT BẾN'), findsNothing);
        expect(find.text('THỜI GIAN ĐỖ HIỆN TẠI'), findsNothing);
        expect(find.text('TỔNG CƯỚC TẠM TÍNH:'), findsNothing);
        expect(find.textContaining('0 đ'), findsNothing);

        await tester.tap(find.text('Quay lại'));
        await tester.pumpAndSettle();
        expect(find.text('Mở chi tiết'), findsOneWidget);
        expect(find.byType(ParkingSessionDetailScreen), findsNothing);
      },
    );

    testWidgets(
      'network error shows error with retry, then recovers after retry',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        var calls = 0;
        final retryCompleter = Completer<ResponseBody>();
        final adapter = _StubHttpAdapter((_) {
          calls++;
          if (calls == 1) {
            return _jsonResponse(<String, dynamic>{
              'success': false,
              'message': 'Máy chủ bận, vui lòng thử lại sau.',
            }, statusCode: 503);
          }
          return retryCompleter.future;
        });

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
            ],
            child: MaterialApp(
              theme: AppTheme.light,
              home: const ParkingSessionDetailScreen(sessionId: 999),
            ),
          ),
        );
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 50));
        await tester.pumpAndSettle();

        expect(find.text('Không tải được chi tiết phiên đỗ'), findsOneWidget);
        expect(find.textContaining('Máy chủ bận'), findsOneWidget);
        expect(find.text('Thử lại'), findsOneWidget);
        expect(find.text('ĐANG LƯU BẾN'), findsNothing);
        expect(find.text('00:00:00'), findsNothing);
        expect(calls, 1);

        await tester.tap(find.text('Thử lại'));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 50));
        expect(find.text('Đang tải chi tiết phiên đỗ...'), findsOneWidget);
        expect(calls, 2);

        retryCompleter.complete(
          _jsonResponse(<String, dynamic>{
            'success': true,
            'data': _sessionJson(
              id: 999,
              plate: '75B-999.99',
              isActive: true,
              durationMinutes: 20,
            ),
          }),
        );
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 300));

        expect(find.text('75B-999.99'), findsOneWidget);
        expect(find.text('00:20:00'), findsOneWidget);
        expect(find.text('ĐANG LƯU BẾN'), findsOneWidget);

        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
      },
    );

    testWidgets(
      'refresh stops the timer when the session becomes inactive and restarts it when active again',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        var calls = 0;
        final adapter = _StubHttpAdapter((_) {
          calls++;
          if (calls == 1) {
            return _jsonResponse(<String, dynamic>{
              'success': true,
              'data': _sessionJson(
                id: 501,
                plate: '75B-222.22',
                isActive: false,
                durationMinutes: 150,
                parkingFee: 25000,
              ),
            });
          }
          return _jsonResponse(<String, dynamic>{
            'success': true,
            'data': _sessionJson(
              id: 501,
              plate: '75B-333.33',
              isActive: true,
              durationMinutes: 150,
              parkingFee: 25000,
            ),
          });
        });

        final initial = FleetSession.fromJson(
          _sessionJson(
            id: 501,
            plate: '75B-111.11',
            isActive: true,
            durationMinutes: 10,
            parkingFee: 10000,
          ),
        );

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              apiClientProvider.overrideWithValue(_stubApiClient(adapter)),
            ],
            child: MaterialApp(
              theme: AppTheme.light,
              home: ParkingSessionDetailScreen(session: initial),
            ),
          ),
        );
        await tester.pump();

        expect(find.text('75B-111.11'), findsOneWidget);
        expect(find.text('00:10:00'), findsOneWidget);
        expect(find.text('ĐANG LƯU BẾN'), findsOneWidget);

        await tester.pump(const Duration(seconds: 3));
        expect(find.text('00:10:03'), findsOneWidget);

        await tester.tap(find.byTooltip('Làm mới'));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 300));

        expect(find.text('75B-222.22'), findsOneWidget);
        expect(find.text('ĐÃ XUẤT BẾN'), findsOneWidget);
        expect(find.text('02:30:00'), findsOneWidget);

        await tester.pump(const Duration(seconds: 5));
        expect(find.text('02:30:00'), findsOneWidget);
        expect(calls, 1);

        await tester.tap(find.byTooltip('Làm mới'));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 300));

        expect(find.text('75B-333.33'), findsOneWidget);
        expect(find.text('ĐANG LƯU BẾN'), findsOneWidget);
        expect(find.text('02:30:00'), findsOneWidget);

        await tester.pump(const Duration(seconds: 2));
        expect(find.text('02:30:02'), findsOneWidget);
        expect(calls, 2);

        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
      },
    );
  });
}
