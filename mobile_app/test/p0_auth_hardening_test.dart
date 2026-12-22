import 'dart:convert';
import 'dart:typed_data';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/network/api_providers.dart';
import 'package:benxehue_mobile/core/network/server_settings_sheet.dart';
import 'package:benxehue_mobile/core/notifications/push_notification_client.dart';
import 'package:benxehue_mobile/core/notifications/notification_deep_link_router.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/data/auth_repository.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/main.dart';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

class _MemoryTokenStore implements TokenStore {
  _MemoryTokenStore({this.token, this.serverUrl});

  String? token;
  String? serverUrl;
  int clearTokenCalls = 0;
  int readServerUrlCalls = 0;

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

ResponseBody _jsonResponse(Map<String, dynamic> body, {int statusCode = 200}) {
  return ResponseBody.fromString(
    jsonEncode(body),
    statusCode,
    headers: {
      Headers.contentTypeHeader: [Headers.jsonContentType],
    },
  );
}

Dio _dioWith(String baseUrl, HttpClientAdapter adapter) {
  return Dio(BaseOptions(baseUrl: baseUrl))..httpClientAdapter = adapter;
}

void main() {
  group('P0 - server URL hardening', () {
    test('validateServerUrl rejects host outside allowlist', () {
      final error = ServerSettingsSheet.validateServerUrl(
        'https://evil.example/api',
        requireHttps: true,
        allowedHosts: const {'benxehue.cloud'},
      );
      expect(error, isNotNull);
      expect(error, contains('danh sách'));
      expect(
        ServerSettingsSheet.validateServerUrl(
          'https://benxehue.cloud/api',
          requireHttps: true,
          allowedHosts: const {'benxehue.cloud'},
        ),
        isNull,
      );
    });

    test(
      'updateBaseUrl rejects a non-allowlisted host without mutating state',
      () async {
        final store = _MemoryTokenStore(
          token: 'secret',
          serverUrl: 'https://old.example/api',
        );
        var unauthorizedCalls = 0;
        final client = ApiClient(
          tokenStore: store,
          dio: _dioWith(
            'https://old.example/api',
            _StubHttpAdapter((_) => _jsonResponse({})),
          ),
          allowedServerHosts: const {'old.example', 'new.example'},
          onUnauthorized: () => unauthorizedCalls++,
        );

        await expectLater(
          client.updateBaseUrl('https://evil.example/api'),
          throwsA(isA<ApiException>()),
        );
        expect(client.currentBaseUrl, 'https://old.example/api');
        expect(store.token, 'secret');
        expect(store.serverUrl, 'https://old.example/api');
        expect(unauthorizedCalls, 0);
      },
    );

    test(
      'updateBaseUrl clears the token and signals re-login when the host changes',
      () async {
        final store = _MemoryTokenStore(
          token: 'secret',
          serverUrl: 'https://old.example/api',
        );
        var unauthorizedCalls = 0;
        final client = ApiClient(
          tokenStore: store,
          dio: _dioWith(
            'https://old.example/api',
            _StubHttpAdapter((_) => _jsonResponse({})),
          ),
          allowedServerHosts: const {'old.example', 'new.example'},
          onUnauthorized: () => unauthorizedCalls++,
        );

        final changed = await client.updateBaseUrl('https://new.example/api');
        expect(changed, isTrue);
        expect(client.currentBaseUrl, 'https://new.example/api');
        expect(store.token, isNull);
        expect(store.serverUrl, 'https://new.example/api');
        expect(unauthorizedCalls, 1);
      },
    );

    test(
      'updateBaseUrl with equivalent URL keeps the current session',
      () async {
        final store = _MemoryTokenStore(token: 'secret');
        var unauthorizedCalls = 0;
        final client = ApiClient(
          tokenStore: store,
          dio: _dioWith(
            'https://same.example/api',
            _StubHttpAdapter((_) => _jsonResponse({})),
          ),
          allowedServerHosts: const {'same.example'},
          onUnauthorized: () => unauthorizedCalls++,
        );

        final changed = await client.updateBaseUrl('https://same.example/api/');
        expect(changed, isFalse);
        expect(store.token, 'secret');
        expect(unauthorizedCalls, 0);
      },
    );

    test(
      'initCustomBaseUrl ignores an allowlist-invalid saved URL and clears its token',
      () async {
        final store = _MemoryTokenStore(
          token: 'saved-token',
          serverUrl: 'https://evil.example/api',
        );
        final client = ApiClient(
          tokenStore: store,
          dio: _dioWith(
            'https://trusted.example/api',
            _StubHttpAdapter((_) => _jsonResponse({})),
          ),
          allowedServerHosts: const {'trusted.example'},
        );

        await client.initCustomBaseUrl();
        expect(client.currentBaseUrl, 'https://trusted.example/api');
        expect(store.token, isNull);
        expect(store.readServerUrlCalls, 1);
      },
    );

    test(
      'pingSitemapAt probes without saving URL, clearing token or sending authorization',
      () async {
        final store = _MemoryTokenStore(token: 'secret-token');
        final probeAdapter = _StubHttpAdapter(
          (_) => _jsonResponse({
            'success': true,
            'data': {
              'kiosks': [{}, {}],
              'zones': [{}],
            },
          }),
        );
        final client = ApiClient(
          tokenStore: store,
          dio: _dioWith(
            'https://trusted.example/api',
            _StubHttpAdapter((_) => _jsonResponse({})),
          ),
          allowedServerHosts: const {'trusted.example'},
          probeDioFactory: (baseUrl) => _dioWith(baseUrl, probeAdapter),
        );

        final result = await client.pingSitemapAt(
          'https://trusted.example/api',
        );
        expect(result.success, isTrue);
        expect(result.kioskCount, 2);
        expect(client.currentBaseUrl, 'https://trusted.example/api');
        expect(store.serverUrl, isNull);
        expect(store.token, 'secret-token');
        expect(probeAdapter.lastOptions?.headers['Authorization'], isNull);
        expect(store.readServerUrlCalls, 0);
      },
    );

    testWidgets(
      'ServerSettingsSheet test button never persists or changes the active URL',
      (tester) async {
        final store = _MemoryTokenStore(token: 'secret-token');
        final probeAdapter = _StubHttpAdapter(
          (_) => _jsonResponse({
            'success': true,
            'data': {'kiosks': [], 'zones': []},
          }),
        );
        final client = ApiClient(
          tokenStore: store,
          dio: _dioWith(
            'https://benxehue.cloud/api',
            _StubHttpAdapter((_) => _jsonResponse({})),
          ),
          allowedServerHosts: const {'benxehue.cloud', '192.168.1.62'},
          probeDioFactory: (_) =>
              _dioWith('http://192.168.1.62:8000/api', probeAdapter),
        );
        addTearDown(() async {
          await tester.pumpWidget(const SizedBox.shrink());
        });

        await tester.pumpWidget(
          ProviderScope(
            overrides: [apiClientProvider.overrideWithValue(client)],
            child: const MaterialApp(
              home: Scaffold(body: ServerSettingsSheet()),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await tester.enterText(
          find.byType(TextField),
          'http://192.168.1.62:8000/api',
        );
        await tester.ensureVisible(find.text('Kiểm tra'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Kiểm tra'));
        await tester.pumpAndSettle();

        expect(probeAdapter.lastOptions, isNotNull);
        expect(client.currentBaseUrl, 'https://benxehue.cloud/api');
        expect(store.serverUrl, isNull);
        expect(store.token, 'secret-token');
        expect(probeAdapter.lastOptions?.headers['Authorization'], isNull);
      },
    );
  });

  group('P0 - must change password', () {
    test('AuthUser parses must_change_password', () {
      final user = AuthUser.fromJson({
        'id': 7,
        'name': 'Nhân viên A',
        'email': 'staff@example.com',
        'role': 'staff',
        'must_change_password': true,
      });
      expect(user.mustChangePassword, isTrue);
    });

    test('ApiClient.parseError exposes MUST_CHANGE_PASSWORD code', () {
      final opts = RequestOptions(path: '/v1/staff/kiosks');
      final error = DioException(
        requestOptions: opts,
        type: DioExceptionType.badResponse,
        response: Response(
          requestOptions: opts,
          statusCode: 403,
          data: {
            'success': false,
            'error': 'MUST_CHANGE_PASSWORD',
            'code': 'MUST_CHANGE_PASSWORD',
            'message': 'Bạn phải đổi mật khẩu trước khi tiếp tục.',
          },
        ),
      );
      final parsed = ApiClient.parseError(error);
      expect(parsed.statusCode, 403);
      expect(parsed.code, 'MUST_CHANGE_PASSWORD');
    });
  });

  group('P0 - restore session offline safety', () {
    ApiClient clientFor(
      _MemoryTokenStore store,
      HttpClientAdapter adapter, {
      int statusCode = 200,
    }) {
      return ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
    }

    test('401 clears the token and returns null', () async {
      final store = _MemoryTokenStore(token: 'expired');
      final client = clientFor(
        store,
        _StubHttpAdapter(
          (_) => _jsonResponse({'message': 'Unauthenticated'}, statusCode: 401),
        ),
      );
      final repo = AuthRepository(apiClient: client, tokenStore: store);

      final session = await repo.restoreSession();
      expect(session, isNull);
      expect(store.token, isNull);
    });

    test('5xx keeps the token and rethrows', () async {
      final store = _MemoryTokenStore(token: 'keep-me');
      final client = clientFor(
        store,
        _StubHttpAdapter(
          (_) => _jsonResponse({'message': 'Server error'}, statusCode: 500),
        ),
      );
      final repo = AuthRepository(apiClient: client, tokenStore: store);

      await expectLater(repo.restoreSession(), throwsA(isA<ApiException>()));
      expect(store.token, 'keep-me');
    });

    test('connection error keeps the token and rethrows', () async {
      final store = _MemoryTokenStore(token: 'keep-me-offline');
      final adapter = _StubHttpAdapter((options) {
        throw DioException(
          requestOptions: options,
          type: DioExceptionType.connectionTimeout,
        );
      });
      final client = clientFor(store, adapter);
      final repo = AuthRepository(apiClient: client, tokenStore: store);

      await expectLater(repo.restoreSession(), throwsA(isA<ApiException>()));
      expect(store.token, 'keep-me-offline');
    });
  });

  group('P0 - forced password change gate', () {
    test(
      '403 MUST_CHANGE_PASSWORD triggers onPasswordChangeRequired callback',
      () async {
        final store = _MemoryTokenStore(token: 'still-authenticated');
        var callbackCalls = 0;
        final adapter = _StubHttpAdapter(
          (_) => _jsonResponse({
            'success': false,
            'error': 'MUST_CHANGE_PASSWORD',
            'code': 'MUST_CHANGE_PASSWORD',
            'message': 'Bạn phải đổi mật khẩu trước khi tiếp tục.',
          }, statusCode: 403),
        );
        final client = ApiClient(
          tokenStore: store,
          dio: _dioWith('https://api.example/api', adapter),
          allowedServerHosts: const {'api.example'},
          onPasswordChangeRequired: () => callbackCalls++,
        );

        await expectLater(
          client.dio.get<Map<String, dynamic>>('/v1/staff/kiosks'),
          throwsA(isA<DioException>()),
        );
        expect(callbackCalls, 1);
        expect(store.token, 'still-authenticated');
      },
    );

    testWidgets(
      'session with mustChangePassword shows forced screen, not Home',
      (tester) async {
        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              authControllerProvider.overrideWith(
                () => _InitialAuthController(
                  AuthState(
                    isRestoring: false,
                    session: _testSession(mustChangePassword: true),
                  ),
                ),
              ),
            ],
            child: const BenXeHueApp(),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Đổi mật khẩu bắt buộc'), findsOneWidget);
        expect(find.text('Trang chủ'), findsNothing);
      },
    );
  });

  group('P0 - device FCM token detach', () {
    test(
      'unregisterDeviceToken posts the real FCM token to detach endpoint',
      () async {
        final store = _MemoryTokenStore(token: 'secret-token');
        final adapter = _StubHttpAdapter(
          (_) => _jsonResponse({
            'success': true,
            'message': 'Đã gỡ token thiết bị.',
          }),
        );
        final api = ApiClient(
          tokenStore: store,
          dio: _dioWith('https://api.example/api', adapter),
          allowedServerHosts: const {'api.example'},
        );
        final client = PushNotificationClient(
          apiClient: api,
          externalFcmTokenProvider: () async => 'real-fcm-token-1',
        );

        expect(await client.unregisterDeviceToken(), isTrue);
        expect(adapter.lastOptions?.uri.path, '/api/v1/devices/detach-token');
        expect(
          (adapter.lastOptions?.data as Map)['fcm_token'],
          'real-fcm-token-1',
        );
      },
    );
  });

  group('P0 - deep-link authorization', () {
    test('capability guard blocks cross-role deep-link targets', () {
      final staff = _testSession();
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({
          'type': 'rfid_mismatch',
        }, staff),
        isTrue,
      );
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({
          'type': 'utility_paid',
        }, staff),
        isFalse,
      );

      final fleet = _testSession(
        canAccessStaffOps: false,
        canAccessVetcFleet: true,
      );
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({
          'type': 'vetc_deduction',
        }, fleet),
        isTrue,
      );
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({
          'type': 'rfid_mismatch',
        }, fleet),
        isFalse,
      );
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({'type': 'general'}, fleet),
        isTrue,
      );

      final merchant = _testSession(
        canAccessStaffOps: false,
        canAccessMerchant: true,
      );
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({
          'type': 'utility_paid',
        }, merchant),
        isTrue,
      );
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({
          'type': 'rfid_mismatch',
        }, merchant),
        isFalse,
      );

      final forced = _testSession(mustChangePassword: true);
      expect(
        NotificationDeepLinkRouter.isPayloadAllowed({
          'type': 'general',
        }, forced),
        isFalse,
      );
    });

    testWidgets('deep-link gate denies a target outside user capability', (
      tester,
    ) async {
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            authControllerProvider.overrideWith(
              () => _InitialAuthController(
                AuthState(isRestoring: false, session: _testSession()),
              ),
            ),
          ],
          child: const MaterialApp(
            home: NotificationDeepLinkGate(
              data: {'type': 'utility_paid', 'bill_id': 123},
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Bạn không có quyền mở thông báo này.'), findsOneWidget);
    });
  });

  group('P0 - session loss resets navigator', () {
    testWidgets('pushed routes are removed when the session becomes null', (
      tester,
    ) async {
      final container = ProviderContainer(
        overrides: [
          authControllerProvider.overrideWith(
            () => _ExpirableAuthController(
              AuthState(isRestoring: false, session: _testSession()),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const BenXeHueApp(),
        ),
      );
      // Home có shimmer/polling animation nên không dùng pumpAndSettle ở đây.
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 300));

      final navigator = appNavigatorKey.currentState!;
      navigator.push(
        MaterialPageRoute<void>(
          builder: (_) => const Scaffold(body: Text('Pushed probe')),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Pushed probe'), findsOneWidget);

      (container.read(authControllerProvider.notifier)
              as _ExpirableAuthController)
          .expire();
      await tester.pump();
      await tester.pumpAndSettle();

      expect(container.read(authControllerProvider).session, isNull);
      expect(find.text('Đăng nhập'), findsWidgets);
      expect(find.text('Pushed probe'), findsNothing);
    });
  });

  group('P0 - logout and 401 detach device token', () {
    test('logout unregisters the current device FCM token', () async {
      final store = _MemoryTokenStore(token: 'access-token');
      final adapter = _StubHttpAdapter((_) => _jsonResponse({'success': true}));
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final push = PushNotificationClient(
        apiClient: api,
        externalFcmTokenProvider: () async => 'device-token-logout',
      );
      final repo = _LogoutSpyRepository();
      final container = ProviderContainer(
        overrides: [
          authRepositoryProvider.overrideWithValue(repo),
          pushNotificationClientProvider.overrideWithValue(push),
          authControllerProvider.overrideWith(
            () => _InitialAuthController(
              AuthState(isRestoring: false, session: _testSession()),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      await container.read(authControllerProvider.notifier).logout();
      await container
          .read(authControllerProvider.notifier)
          .waitForBackgroundTasks();

      expect(repo.logoutCalls, 1);
      expect(adapter.lastOptions?.uri.path, '/api/v1/devices/detach-token');
      expect(
        (adapter.lastOptions?.data as Map)['fcm_token'],
        'device-token-logout',
      );
      expect(container.read(authControllerProvider).session, isNull);
    });

    test('401 handler also detaches the device FCM token', () async {
      final store = _MemoryTokenStore(token: 'expired-token');
      final adapter = _StubHttpAdapter((_) => _jsonResponse({'success': true}));
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final push = PushNotificationClient(
        apiClient: api,
        externalFcmTokenProvider: () async => 'device-token-401',
      );
      final container = ProviderContainer(
        overrides: [
          pushNotificationClientProvider.overrideWithValue(push),
          authControllerProvider.overrideWith(
            () => _InitialAuthController(
              AuthState(isRestoring: false, session: _testSession()),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      final notifier = container.read(authControllerProvider.notifier);
      notifier.handleUnauthorized();
      await notifier.waitForBackgroundTasks();

      expect(adapter.lastOptions?.uri.path, '/api/v1/devices/detach-token');
      expect(
        (adapter.lastOptions?.data as Map)['fcm_token'],
        'device-token-401',
      );
      expect(container.read(authControllerProvider).session, isNull);
    });
  });
}

AuthSession _testSession({
  bool mustChangePassword = false,
  bool canAccessStaffOps = true,
  bool canAccessVetcFleet = false,
  bool canAccessMerchant = false,
}) {
  return AuthSession(
    user: AuthUser(
      id: 1,
      name: 'Nhân viên kiểm thử',
      email: 'staff@example.com',
      role: 'staff',
      mustChangePassword: mustChangePassword,
    ),
    capabilities: AuthCapabilities(
      role: 'staff',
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

class _ExpirableAuthController extends _InitialAuthController {
  _ExpirableAuthController(super.initialState);

  void expire() {
    state = const AuthState(isRestoring: false, session: null);
  }
}

class _LogoutSpyRepository extends Fake implements AuthRepository {
  int logoutCalls = 0;
  String? lastAuthToken;

  @override
  Future<void> logout() async {
    logoutCalls++;
  }

  @override
  Future<void> logoutWithToken(String? authToken) async {
    logoutCalls++;
    lastAuthToken = authToken;
  }
}
