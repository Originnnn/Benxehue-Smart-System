// Phase 4 (P4-A) hồi quy C-18 + P4-0.1/P4-0.7:
// - hàng đợi detach FCM bền vững, retry backoff, detach đúng base_url cũ;
// - logout tức thì + chạy nền, restore lỗi mạng → sessionUnverified + Thử lại;
// - login mới xoá token cũ; 401 race không xoá phiên mới;
// - UI WelcomeScreen có banner sessionUnverified + nút Thử lại.
import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/network/api_providers.dart';
import 'package:benxehue_mobile/core/notifications/push_notification_client.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/data/auth_repository.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/welcome_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _MemoryTokenStore implements TokenStore {
  _MemoryTokenStore({this.token, this.serverUrl});

  String? token;
  String? serverUrl;
  int clearTokenCalls = 0;

  @override
  Future<void> clearToken() async {
    clearTokenCalls++;
    token = null;
  }

  @override
  Future<String?> readServerUrl() async => serverUrl;

  @override
  Future<String?> readToken() async => token;

  @override
  Future<void> writeServerUrl(String url) async => serverUrl = url;

  @override
  Future<void> writeToken(String token) async => this.token = token;
}

class _StubHttpAdapter implements HttpClientAdapter {
  _StubHttpAdapter(this.handler);

  final Future<ResponseBody> Function(RequestOptions options) handler;
  final List<RequestOptions> requests = [];
  RequestOptions? get lastOptions => requests.isEmpty ? null : requests.last;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) {
    requests.add(options);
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

bool _isDetach(RequestOptions o) =>
    o.uri.path.endsWith('/devices/detach-token');
bool _isLogin(RequestOptions o) => o.uri.path.endsWith('/auth/login');
bool _isMe(RequestOptions o) => o.uri.path.endsWith('/auth/me');
bool _isLogout(RequestOptions o) => o.uri.path.endsWith('/auth/logout');

Map<String, dynamic> _meBody({int id = 7, String name = 'Nhân viên mới'}) => {
  'success': true,
  'data': {
    'user': {
      'id': id,
      'name': name,
      'email': 'new@example.com',
      'role': 'staff',
      'must_change_password': false,
    },
    'capabilities': {
      'role': 'staff',
      'can_access_vetc_fleet': false,
      'can_access_staff_ops': true,
      'can_access_merchant': false,
      'linked_wallet_count': 0,
      'has_customer_profile': false,
    },
    'linked_wallets': <dynamic>[],
  },
};

AuthSession _staffSession({String name = 'Nhân viên cũ'}) {
  return AuthSession(
    user: AuthUser(
      id: 1,
      name: name,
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

class _SeedAuthController extends AuthController {
  _SeedAuthController(this.initialState);

  final AuthState initialState;

  @override
  AuthState build() => initialState;
}

Future<void> _waitForRestore(ProviderContainer container) async {
  for (var i = 0; i < 400; i++) {
    if (!container.read(authControllerProvider).isRestoring) return;
    await Future<void>.delayed(const Duration(milliseconds: 5));
  }
  fail('restoreSession did not complete in time');
}

Future<void> _waitForRequest(
  _StubHttpAdapter adapter,
  bool Function(RequestOptions options) predicate,
) async {
  for (var i = 0; i < 400; i++) {
    if (adapter.requests.any(predicate)) return;
    await Future<void>.delayed(const Duration(milliseconds: 5));
  }
  fail('expected request was not dispatched in time');
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('P4-A - hàng đợi detach FCM bền vững (C-18)', () {
    test('enqueueDetach lưu đủ trường và tồn tại qua app restart trước khi gọi mạng', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'access-a');
      final adapter = _StubHttpAdapter(
        (_) async => _jsonResponse({'success': true}),
      );
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final now = DateTime.utc(2026, 12, 22, 10);
      final push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-queue-a',
        now: () => now,
      );
      addTearDown(push.dispose);

      final entry = await push.enqueueDetach();

      expect(adapter.requests, isEmpty);
      expect(entry, isNotNull);
      expect(entry!.fcmToken, 'fcm-queue-a');
      expect(entry.baseUrl, 'https://api.example/api');
      expect(entry.attempts, 0);
      expect(entry.nextAttemptAt, now);
      expect(entry.createdAt, now);

      final raw = prefs.getString(
        PushNotificationClient.detachQueueStorageKey,
      );
      expect(raw, isNotNull);
      final decoded = jsonDecode(raw!) as List<dynamic>;
      expect(decoded, hasLength(1));
      final json = (decoded.single as Map).cast<String, dynamic>();
      expect(
        json.keys.toSet(),
        containsAll(<String>[
          'fcm_token',
          'base_url',
          'attempts',
          'next_attempt_at',
          'created_at',
        ]),
      );
      expect(json['fcm_token'], 'fcm-queue-a');
      expect(json['base_url'], 'https://api.example/api');
      expect(json['attempts'], 0);
      expect(json['next_attempt_at'], now.millisecondsSinceEpoch);
      expect(json['created_at'], now.millisecondsSinceEpoch);

      // Mô phỏng app restart: client mới đọc lại cùng SharedPreferences.
      final restarted = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-queue-a',
        now: () => now,
      );
      addTearDown(restarted.dispose);
      expect(restarted.pendingDetachEntries, hasLength(1));
      expect(restarted.pendingDetachEntries.single.fcmToken, 'fcm-queue-a');
      expect(
        restarted.pendingDetachEntries.single.baseUrl,
        'https://api.example/api',
      );
    });

    test('flush lỗi mạng giữ entry + backoff; tới hạn online thì gửi đúng base_url và xoá entry', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'access-a');
      var online = false;
      final adapter = _StubHttpAdapter((options) async {
        if (!online) {
          throw DioException(
            requestOptions: options,
            type: DioExceptionType.connectionError,
          );
        }
        return _jsonResponse({
          'success': true,
          'message': 'Đã gỡ token thiết bị.',
        });
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      var clock = DateTime.utc(2026, 12, 22, 10);
      final push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-retry',
        now: () => clock,
        retryBackoff: (attempt) => Duration(seconds: attempt * 30),
      );
      addTearDown(push.dispose);

      await push.enqueueDetach();
      await push.flushDetachQueue();

      var entries = push.pendingDetachEntries;
      expect(entries, hasLength(1));
      expect(entries.single.attempts, 1);
      expect(
        entries.single.nextAttemptAt,
        clock.add(const Duration(seconds: 30)),
      );

      // Chưa tới hạn backoff → không gọi mạng thêm.
      await push.flushDetachQueue();
      expect(adapter.requests, hasLength(1));

      // Tới hạn nhưng vẫn lỗi → attempts tăng, next_attempt_at lùi tiếp.
      clock = clock.add(const Duration(seconds: 30));
      await push.flushDetachQueue();
      expect(adapter.requests, hasLength(2));
      entries = push.pendingDetachEntries;
      expect(entries.single.attempts, 2);
      expect(
        entries.single.nextAttemptAt,
        clock.add(const Duration(seconds: 60)),
      );

      // Online trở lại, đúng hạn → gửi đúng base_url, không kèm Authorization.
      online = true;
      clock = entries.single.nextAttemptAt;
      await push.flushDetachQueue();

      expect(push.pendingDetachEntries, isEmpty);
      expect(adapter.requests, hasLength(3));
      expect(
        adapter.requests.last.uri.toString(),
        'https://api.example/api/v1/devices/detach-token',
      );
      expect(
        (adapter.requests.last.data as Map)['fcm_token'],
        'fcm-retry',
      );
      expect(adapter.requests.last.headers['Authorization'], isNull);
      expect(
        prefs.getString(PushNotificationClient.detachQueueStorageKey),
        isNull,
      );
    });

    test('5xx và 429 được coi là retryable, entry vẫn giữ', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'access-a');
      var status = 503;
      final adapter = _StubHttpAdapter(
        (_) async => _jsonResponse({'message': 'err'}, statusCode: status),
      );
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      var clock = DateTime.utc(2026, 12, 22, 10);
      final push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-5xx',
        now: () => clock,
        retryBackoff: (attempt) => const Duration(seconds: 10),
      );
      addTearDown(push.dispose);

      await push.enqueueDetach();
      await push.flushDetachQueue();
      expect(push.pendingDetachEntries, hasLength(1));
      expect(push.pendingDetachEntries.single.attempts, 1);

      status = 429;
      clock = clock.add(const Duration(seconds: 10));
      await push.flushDetachQueue();
      expect(push.pendingDetachEntries, hasLength(1));
      expect(push.pendingDetachEntries.single.attempts, 2);
      expect(adapter.requests, hasLength(2));
    });

    test('4xx không retry vô hạn: entry bị loại sau một lần 422', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'access-a');
      final adapter = _StubHttpAdapter(
        (_) async => _jsonResponse(
          {'message': 'Unprocessable'},
          statusCode: 422,
        ),
      );
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-422',
      );
      addTearDown(push.dispose);

      await push.enqueueDetach();
      await push.flushDetachQueue();
      expect(push.pendingDetachEntries, isEmpty);
      expect(adapter.requests, hasLength(1));

      await push.flushDetachQueue(force: true);
      expect(adapter.requests, hasLength(1));
    });

    test('registerDeviceToken sau logout→login bỏ entry detach cũ cùng token + base', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'access-a');
      var online = false;
      final adapter = _StubHttpAdapter((options) async {
        if (!online) {
          throw DioException(
            requestOptions: options,
            type: DioExceptionType.connectionError,
          );
        }
        return _jsonResponse({'success': true});
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      var clock = DateTime.utc(2026, 12, 22, 10);
      final push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-reregister',
        now: () => clock,
      );
      addTearDown(push.dispose);

      // Logout lúc offline: entry detach tồn tại với backoff 30s.
      await push.enqueueDetach();
      await push.flushDetachQueue();
      expect(push.pendingDetachEntries, hasLength(1));

      // 5 giây sau, online, đăng nhập lại → đăng ký lại token thành công.
      online = true;
      clock = clock.add(const Duration(seconds: 5));
      final ok = await push.registerDeviceToken(customToken: 'fcm-reregister');
      expect(ok, isTrue);

      // Entry detach cũ bị bỏ: timer không được tự gỡ token vừa đăng ký.
      expect(push.pendingDetachEntries, isEmpty);
      expect(adapter.requests.where(_isDetach), hasLength(1));
      expect(
        adapter.requests
            .where((o) => o.uri.path.endsWith('/devices/register-token'))
            .length,
        1,
      );
      await push.flushDetachQueue(force: true);
      expect(adapter.requests.where(_isDetach), hasLength(1));
    });
  });

  group('P4-A - đổi server enqueue detach URL cũ trước khi áp URL mới', () {
    test('updateBaseUrl lưu queue cho base_url cũ trước khi đổi, flush chỉ tới host cũ', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(
        token: 'old-access',
        serverUrl: 'https://old.example/api',
      );
      final adapter = _StubHttpAdapter(
        (_) async => _jsonResponse({'success': true}),
      );
      final order = <String>[];
      String? baseDuringEnqueue;
      late ApiClient api;
      late PushNotificationClient push;

      api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://old.example/api', adapter),
        allowedServerHosts: const {'old.example', 'new.example'},
        onBeforeBaseUrlChange: (oldBaseUrl) async {
          order.add('before:$oldBaseUrl');
          baseDuringEnqueue = api.currentBaseUrl;
          await push.enqueueDetach(baseUrl: oldBaseUrl);
          order.add('queued:${push.pendingDetachEntries.length}');
        },
        onServerChanged: (oldBaseUrl) {
          order.add('changed:$oldBaseUrl');
        },
      );
      push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-switch',
        now: () => DateTime.utc(2026, 12, 22, 10),
      );
      addTearDown(push.dispose);

      final changed = await api.updateBaseUrl('https://new.example/api');

      expect(changed, isTrue);
      expect(api.currentBaseUrl, 'https://new.example/api');
      expect(store.token, isNull);
      expect(order, [
        'before:https://old.example/api',
        'queued:1',
        'changed:https://old.example/api',
      ]);
      expect(baseDuringEnqueue, 'https://old.example/api');
      final queued = push.pendingDetachEntries;
      expect(queued, hasLength(1));
      expect(queued.single.baseUrl, 'https://old.example/api');

      // Phiên mới (token mới) không được gửi kèm khi flush detach của server cũ.
      store.token = 'new-session-access';
      await push.flushDetachQueue(force: true);
      final detach = adapter.requests.where(_isDetach).toList();
      expect(detach, hasLength(1));
      expect(
        detach.single.uri.toString(),
        'https://old.example/api/v1/devices/detach-token',
      );
      expect(detach.single.headers['Authorization'], isNull);
      expect(push.pendingDetachEntries, isEmpty);
    });

    test('apiClientProvider nối đổi server → enqueue detach URL cũ + xoá phiên ngay', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'old-access');
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          authControllerProvider.overrideWith(
            () => _SeedAuthController(
              AuthState(isRestoring: false, session: _staffSession()),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      final adapter = _StubHttpAdapter(
        (_) async => _jsonResponse({'success': true}),
      );
      final client = container.read(apiClientProvider);
      client.dio.httpClientAdapter = adapter;
      client.dio.options.baseUrl = 'https://old.example/api';

      final push = container.read(pushNotificationClientProvider);
      await push.saveExternalToken('fcm-provider-switch');

      final changed = await client.updateBaseUrl('https://benxehue.cloud/api');
      expect(changed, isTrue);

      final state = container.read(authControllerProvider);
      expect(state.session, isNull);
      expect(
        state.errorMessage,
        'Đã đổi máy chủ. Vui lòng đăng nhập lại để tiếp tục.',
      );
      expect(store.token, isNull);

      await container
          .read(authControllerProvider.notifier)
          .waitForBackgroundTasks();

      final detach = adapter.requests.where(_isDetach).toList();
      expect(detach, isNotEmpty);
      expect(detach.every((r) => r.uri.host == 'old.example'), isTrue);
      expect(
        detach.last.uri.toString(),
        'https://old.example/api/v1/devices/detach-token',
      );
      expect(
        (detach.last.data as Map)['fcm_token'],
        'fcm-provider-switch',
      );
      expect(push.pendingDetachEntries, isEmpty);
    });
  });

  group('P4-A - logout tức thì + detach chạy nền', () {
    test('logout offline xoá state/token ngay, queue detach còn; online lại flush đúng URL cũ', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'access-old');
      var online = false;
      final adapter = _StubHttpAdapter((options) async {
        if (!online) {
          throw DioException(
            requestOptions: options,
            type: DioExceptionType.connectionError,
          );
        }
        return _jsonResponse({'success': true});
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://old.example/api', adapter),
        allowedServerHosts: const {'old.example'},
      );
      var clock = DateTime.utc(2026, 12, 22, 10);
      final push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-old',
        now: () => clock,
      );
      addTearDown(push.dispose);
      final repo = AuthRepository(apiClient: api, tokenStore: store);
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          pushNotificationClientProvider.overrideWithValue(push),
          authRepositoryProvider.overrideWithValue(repo),
          authControllerProvider.overrideWith(
            () => _SeedAuthController(
              AuthState(isRestoring: false, session: _staffSession()),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      final notifier = container.read(authControllerProvider.notifier);
      final logoutFuture = notifier.logout();
      // State phải về null NGAY (đồng bộ), không chờ mạng.
      expect(container.read(authControllerProvider).session, isNull);
      expect(container.read(authControllerProvider).isLoading, isFalse);
      await logoutFuture;
      expect(store.token, isNull);
      expect(store.clearTokenCalls, 1);

      await notifier.waitForBackgroundTasks();

      // Offline: detach entry được giữ lại kèm backoff, không mất sau logout.
      final pending = push.pendingDetachEntries;
      expect(pending, hasLength(1));
      expect(pending.single.fcmToken, 'fcm-old');
      expect(pending.single.baseUrl, 'https://old.example/api');
      expect(pending.single.attempts, 1);
      expect(
        pending.single.nextAttemptAt,
        clock.add(const Duration(seconds: 30)),
      );

      // /auth/logout nền vẫn gửi token cũ dù local đã xoá (revoke server-side).
      final logoutRequests = adapter.requests.where(_isLogout).toList();
      expect(logoutRequests, hasLength(1));
      expect(
        logoutRequests.single.headers['Authorization'],
        'Bearer access-old',
      );

      // Có mạng trở lại: token phiên mới không bị gửi kèm detach của phiên cũ.
      online = true;
      store.token = 'new-session-token';
      clock = pending.single.nextAttemptAt;
      await push.flushDetachQueue();

      expect(push.pendingDetachEntries, isEmpty);
      final detach = adapter.requests.where(_isDetach).toList();
      expect(detach, hasLength(2));
      expect(
        detach.last.uri.toString(),
        'https://old.example/api/v1/devices/detach-token',
      );
      expect((detach.last.data as Map)['fcm_token'], 'fcm-old');
      expect(detach.last.headers['Authorization'], isNull);
    });

    test('handleUnauthorized khi state.session null vẫn enqueue detach', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore();
      final adapter = _StubHttpAdapter(
        (_) async => _jsonResponse({'success': true}),
      );
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final push = PushNotificationClient(
        apiClient: api,
        prefs: prefs,
        externalFcmTokenProvider: () async => 'fcm-session-null',
      );
      addTearDown(push.dispose);
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          apiClientProvider.overrideWithValue(api),
          pushNotificationClientProvider.overrideWithValue(push),
          authControllerProvider.overrideWith(
            () => _SeedAuthController(
              const AuthState(isRestoring: false, session: null),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      final notifier = container.read(authControllerProvider.notifier);
      notifier.handleUnauthorized();
      await notifier.waitForBackgroundTasks();

      expect(container.read(authControllerProvider).session, isNull);
      expect(
        container.read(authControllerProvider).errorMessage,
        'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
      );
      final detach = adapter.requests.where(_isDetach).toList();
      expect(detach, hasLength(1));
      expect(
        detach.single.uri.toString(),
        'https://api.example/api/v1/devices/detach-token',
      );
      expect((detach.single.data as Map)['fcm_token'], 'fcm-session-null');
      expect(push.pendingDetachEntries, isEmpty);
    });
  });

  group('P4-A - restore sessionUnverified + Thử lại', () {
    test('restore lỗi mạng giữ token, sessionUnverified=true; retry thành công thì vào phiên', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'keep-token');
      var online = false;
      final adapter = _StubHttpAdapter((options) async {
        if (!online) {
          throw DioException(
            requestOptions: options,
            type: DioExceptionType.connectionError,
          );
        }
        if (_isMe(options)) return _jsonResponse(_meBody());
        return _jsonResponse({'success': true});
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          apiClientProvider.overrideWithValue(api),
        ],
      );
      addTearDown(container.dispose);
      final sub = container.listen(authControllerProvider, (_, _) {});
      addTearDown(sub.close);

      await _waitForRestore(container);

      var state = container.read(authControllerProvider);
      expect(state.isRestoring, isFalse);
      expect(state.session, isNull);
      expect(state.sessionUnverified, isTrue);
      expect(state.errorMessage, contains('Không thể kết nối máy chủ'));
      // Token còn nguyên, không bị coi là đăng xuất.
      expect(store.token, 'keep-token');
      expect(store.clearTokenCalls, 0);
      expect(
        container.read(pushNotificationClientProvider).pendingDetachEntries,
        isEmpty,
      );

      // Mạng trở lại → người dùng bấm Thử lại → restoreSession().
      online = true;
      await container.read(authControllerProvider.notifier).restoreSession();

      state = container.read(authControllerProvider);
      expect(state.sessionUnverified, isFalse);
      expect(state.session, isNotNull);
      expect(state.session!.user.id, 7);
      expect(store.token, 'keep-token');
      expect(adapter.requests.where(_isMe), isNotEmpty);
      await Future<void>.delayed(const Duration(milliseconds: 10));
    });

    test('restore 401 xoá token + enqueue detach dù state.session null', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'expired-token');
      var detachOnline = false;
      final adapter = _StubHttpAdapter((options) async {
        if (_isMe(options)) {
          return _jsonResponse(
            {'message': 'Unauthenticated'},
            statusCode: 401,
          );
        }
        if (_isDetach(options)) {
          if (!detachOnline) {
            throw DioException(
              requestOptions: options,
              type: DioExceptionType.connectionError,
            );
          }
          return _jsonResponse({'success': true});
        }
        return _jsonResponse({'success': true});
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          apiClientProvider.overrideWithValue(api),
        ],
      );
      addTearDown(container.dispose);

      final push = container.read(pushNotificationClientProvider);
      await push.saveExternalToken('fcm-restore-401');
      final sub = container.listen(authControllerProvider, (_, _) {});
      addTearDown(sub.close);

      await _waitForRestore(container);
      await container
          .read(authControllerProvider.notifier)
          .waitForBackgroundTasks();

      final state = container.read(authControllerProvider);
      expect(state.session, isNull);
      expect(state.sessionUnverified, isFalse);
      expect(
        state.errorMessage,
        'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
      );
      expect(store.token, isNull);
      expect(push.pendingDetachEntries, hasLength(1));
      expect(
        push.pendingDetachEntries.single.fcmToken,
        'fcm-restore-401',
      );
      expect(
        push.pendingDetachEntries.single.baseUrl,
        'https://api.example/api',
      );

      detachOnline = true;
      await push.flushDetachQueue(force: true);
      expect(push.pendingDetachEntries, isEmpty);
      expect(
        adapter.requests.where(_isDetach).last.uri.toString(),
        'https://api.example/api/v1/devices/detach-token',
      );
    });
  });

  group('P4-A - login mới & 401 race (session generation)', () {
    test('login xoá token/session/sessionUnverified cũ trước khi dùng token mới', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'stale-token');
      final adapter = _StubHttpAdapter((options) async {
        if (_isLogin(options)) {
          return _jsonResponse({
            'success': true,
            'data': {'token': 'fresh-token'},
          });
        }
        if (_isMe(options)) return _jsonResponse(_meBody());
        return _jsonResponse({'success': true, 'data': const {}});
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          apiClientProvider.overrideWithValue(api),
          authControllerProvider.overrideWith(
            () => _SeedAuthController(
              AuthState(
                isRestoring: false,
                session: _staffSession(name: 'Phiên cũ'),
                sessionUnverified: true,
              ),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      final notifier = container.read(authControllerProvider.notifier);
      final loginFuture = notifier.login(
        identifier: 'staff@example.com',
        password: 'secret',
      );
      // Trước khi chờ mạng: session cũ + sessionUnverified đã bị xoá.
      expect(container.read(authControllerProvider).session, isNull);
      expect(container.read(authControllerProvider).sessionUnverified, isFalse);
      expect(container.read(authControllerProvider).isLoading, isTrue);

      final ok = await loginFuture;
      expect(ok, isTrue);

      final state = container.read(authControllerProvider);
      expect(state.session, isNotNull);
      expect(state.session!.user.id, 7);
      expect(state.sessionUnverified, isFalse);
      expect(state.isLoading, isFalse);
      expect(store.token, 'fresh-token');

      final loginRequest = adapter.requests.firstWhere(_isLogin);
      expect(loginRequest.headers['Authorization'], isNull);
      expect(
        store.clearTokenCalls,
        1,
        reason: 'token cũ phải bị xoá trước khi đăng nhập',
      );
      await Future<void>.delayed(const Duration(milliseconds: 10));
    });

    test('401 của request phiên cũ không xoá token/state của phiên mới', () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'old-token');
      final staleGate = Completer<ResponseBody>();
      final adapter = _StubHttpAdapter((options) async {
        if (options.uri.path.endsWith('/v1/stale-probe')) {
          return staleGate.future;
        }
        if (_isLogin(options)) {
          return _jsonResponse({
            'success': true,
            'data': {'token': 'new-token'},
          });
        }
        if (_isMe(options)) {
          return _jsonResponse(_meBody(id: 99, name: 'Tài khoản mới'));
        }
        if (options.uri.path.endsWith('/v1/notifications')) {
          return _jsonResponse({
            'success': true,
            'data': {'items': <dynamic>[], 'unread_count': 0},
          });
        }
        return _jsonResponse({'success': true});
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          apiClientProvider.overrideWithValue(api),
          authControllerProvider.overrideWith(
            () => _SeedAuthController(
              AuthState(isRestoring: false, session: _staffSession()),
            ),
          ),
        ],
      );
      addTearDown(container.dispose);

      final notifier = container.read(authControllerProvider.notifier);
      // Request của phiên cũ (token old-token) đang treo ở server.
      final staleFuture = api.dio.get<Map<String, dynamic>>(
        '/v1/stale-probe',
      );
      await _waitForRequest(
        adapter,
        (o) => o.uri.path.endsWith('/v1/stale-probe'),
      );
      expect(
        adapter.requests.last.headers['Authorization'],
        'Bearer old-token',
      );

      final ok = await notifier.login(
        identifier: 'new@example.com',
        password: 'pw',
      );
      expect(ok, isTrue);
      expect(store.token, 'new-token');
      expect(container.read(authControllerProvider).session!.user.id, 99);

      // 401 về muộn cho token cũ — không được phá phiên mới.
      staleGate.complete(
        _jsonResponse({'message': 'Unauthenticated'}, statusCode: 401),
      );
      await expectLater(staleFuture, throwsA(isA<DioException>()));
      await Future<void>.delayed(const Duration(milliseconds: 20));

      final state = container.read(authControllerProvider);
      expect(state.session, isNotNull);
      expect(state.session!.user.id, 99);
      expect(state.errorMessage, isNull);
      expect(store.token, 'new-token');
      expect(store.clearTokenCalls, 1);
      expect(adapter.requests.where(_isDetach), isEmpty);
    });
  });

  group('P4-A - WelcomeScreen sessionUnverified UI', () {
    testWidgets('banner cảnh báo + nút Thử lại hiển thị khi restore lỗi mạng; bấm Thử lại khôi phục phiên', (tester) async {
      tester.view.physicalSize = const Size(400, 1200);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.reset);
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = _MemoryTokenStore(token: 'keep-token');
      var online = false;
      final adapter = _StubHttpAdapter((options) async {
        if (!online) {
          throw DioException(
            requestOptions: options,
            type: DioExceptionType.connectionError,
          );
        }
        if (_isMe(options)) return _jsonResponse(_meBody());
        return _jsonResponse({'success': true});
      });
      final api = ApiClient(
        tokenStore: store,
        dio: _dioWith('https://api.example/api', adapter),
        allowedServerHosts: const {'api.example'},
      );
      final container = ProviderContainer(
        overrides: [
          tokenStoreProvider.overrideWithValue(store),
          sharedPreferencesProvider.overrideWithValue(prefs),
          apiClientProvider.overrideWithValue(api),
        ],
      );
      addTearDown(container.dispose);

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const MaterialApp(home: WelcomeScreen()),
        ),
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 200));
      await tester.pump(const Duration(milliseconds: 200));

      expect(container.read(authControllerProvider).sessionUnverified, isTrue);
      expect(
        find.textContaining('Không thể xác minh phiên'),
        findsOneWidget,
      );
      final retryButton = find.byKey(
        const ValueKey('session_unverified_retry_button'),
      );
      expect(retryButton, findsOneWidget);
      expect(find.text('Thử lại'), findsOneWidget);

      // Mạng trở lại → bấm Thử lại → phiên được xác minh.
      online = true;
      await tester.ensureVisible(retryButton);
      await tester.tap(retryButton);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 300));
      await tester.pump(const Duration(milliseconds: 300));

      expect(container.read(authControllerProvider).session, isNotNull);
      expect(container.read(authControllerProvider).sessionUnverified, isFalse);
      await tester.pumpWidget(const SizedBox.shrink());
    });
  });
}
