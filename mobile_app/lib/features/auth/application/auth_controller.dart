import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/navigation/navigation_badge_provider.dart';
import '../../../core/network/api_client.dart';
import '../../../core/network/api_providers.dart';
import '../../../core/notifications/push_notification_client.dart';
import '../data/auth_repository.dart';
import '../domain/auth_models.dart';

class AuthState {
  const AuthState({
    this.isRestoring = true,
    this.isLoading = false,
    this.session,
    this.sessionUnverified = false,
    this.errorMessage,
  });

  final bool isRestoring;
  final bool isLoading;
  final AuthSession? session;

  /// Có token cục bộ nhưng chưa xác minh được với máy chủ (lỗi mạng/5xx).
  /// Không coi là đăng xuất: WelcomeScreen hiển thị cảnh báo + nút Thử lại.
  final bool sessionUnverified;
  final String? errorMessage;

  bool get isAuthenticated => session != null;

  AuthState copyWith({
    bool? isRestoring,
    bool? isLoading,
    AuthSession? session,
    bool clearSession = false,
    bool? sessionUnverified,
    String? errorMessage,
    bool clearError = false,
  }) {
    return AuthState(
      isRestoring: isRestoring ?? this.isRestoring,
      isLoading: isLoading ?? this.isLoading,
      session: clearSession ? null : (session ?? this.session),
      sessionUnverified: sessionUnverified ?? this.sessionUnverified,
      errorMessage: clearError ? null : (errorMessage ?? this.errorMessage),
    );
  }
}

final authControllerProvider = NotifierProvider<AuthController, AuthState>(
  AuthController.new,
);

class AuthController extends Notifier<AuthState> {
  /// Tăng mỗi lần login/logout/401/đổi server để kết quả bất đồng bộ của
  /// phiên cũ (restore/refresh/changePassword) không ghi đè phiên mới.
  int _sessionGeneration = 0;
  bool _restoreInFlight = false;
  Future<void>? _backgroundTask;

  @override
  AuthState build() {
    Future.microtask(restoreSession);
    return const AuthState(isRestoring: true);
  }

  Future<void> restoreSession() async {
    if (_restoreInFlight) return;
    _restoreInFlight = true;
    final generation = _sessionGeneration;
    state = state.copyWith(
      isRestoring: state.session == null,
      isLoading: false,
      clearError: true,
      sessionUnverified: false,
    );
    try {
      try {
        await ref.read(apiClientProvider).initCustomBaseUrl();
      } catch (_) {}
      // Gửi lại hàng đợi detach cũ (best-effort); không chặn khôi phục phiên.
      unawaited(_flushDetachQueueSafely());
      final repo = ref.read(authRepositoryProvider);
      var hadStoredToken = false;
      try {
        final stored = await ref.read(tokenStoreProvider).readToken();
        hadStoredToken = stored != null && stored.isNotEmpty;
      } catch (_) {}
      final restored = await repo.restoreSession();
      if (generation != _sessionGeneration) return;
      if (restored == null) {
        if (hadStoredToken) {
          // 401 → phiên đã hết hạn: dọn state liên quan + enqueue detach.
          ref.read(notificationsListProvider.notifier).clearLocal();
          ref.read(navigationBadgeProvider.notifier).reset();
          // Phòng thủ: nếu ApiClient không nối onUnauthorized thì 401 vẫn
          // phải enqueue detach cho FCM token của phiên vừa hết hạn.
          _trackBackground(_enqueueDetachAndFlush());
        }
        state = AuthState(
          isRestoring: false,
          session: null,
          sessionUnverified: false,
          errorMessage: hadStoredToken
              ? 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.'
              : null,
        );
        return;
      }
      ref.read(navigationBadgeProvider.notifier).reset();
      state = state.copyWith(
        isRestoring: false,
        isLoading: false,
        session: restored,
        sessionUnverified: false,
        clearError: true,
      );
      Future.microtask(() {
        ref.read(pushNotificationClientProvider).registerDeviceToken();
        ref.read(notificationsListProvider.notifier).fetchNotifications();
      });
    } catch (error) {
      if (generation != _sessionGeneration) return;
      // Giữ token cục bộ; đánh dấu phiên chưa xác minh để UI cho Thử lại.
      final message = error is ApiException ? error.message : null;
      state = state.copyWith(
        isRestoring: false,
        isLoading: false,
        clearSession: true,
        sessionUnverified: true,
        errorMessage: (message == null || message.isEmpty)
            ? 'Không thể kết nối máy chủ. Phiên đăng nhập vẫn được giữ lại, vui lòng thử lại.'
            : 'Không thể kết nối máy chủ. $message',
      );
    } finally {
      _restoreInFlight = false;
    }
  }

  Future<bool> login({
    required String identifier,
    required String password,
  }) async {
    _sessionGeneration++;
    final generation = _sessionGeneration;
    // Xoá phiên cũ NGAY trước khi dùng token mới.
    ref.read(notificationsListProvider.notifier).clearLocal();
    state = state.copyWith(
      isLoading: true,
      clearError: true,
      clearSession: true,
      sessionUnverified: false,
    );
    try {
      final session = await ref
          .read(authRepositoryProvider)
          .login(identifier: identifier, password: password);
      if (generation != _sessionGeneration) return false;
      ref.read(navigationBadgeProvider.notifier).reset();
      state = AuthState(isRestoring: false, isLoading: false, session: session);
      Future.microtask(() {
        ref.read(pushNotificationClientProvider).registerDeviceToken();
        ref.read(notificationsListProvider.notifier).fetchNotifications();
      });
      return true;
    } catch (e) {
      if (generation != _sessionGeneration) return false;
      final msg = e is ApiException ? e.message : 'Đăng nhập thất bại.';
      state = state.copyWith(
        isRestoring: false,
        isLoading: false,
        sessionUnverified: false,
        errorMessage: msg,
      );
      return false;
    }
  }

  Future<void> refreshSession() async {
    if (!state.isAuthenticated) return;
    final generation = _sessionGeneration;
    try {
      final refreshed = await ref.read(authRepositoryProvider).fetchMe();
      if (generation != _sessionGeneration) return;
      state = state.copyWith(session: refreshed, clearError: true);
    } catch (_) {
      // Keep current session state on transient network failure.
    }
  }

  Future<void> logout() async {
    _sessionGeneration++;
    final tokenStore = ref.read(tokenStoreProvider);
    final push = ref.read(pushNotificationClientProvider);
    final repo = ref.read(authRepositoryProvider);

    // 1) Xoá state cục bộ NGAY (đồng bộ) — UI không chờ mạng 8–12s.
    ref.read(notificationsListProvider.notifier).clearLocal();
    ref.read(navigationBadgeProvider.notifier).reset();
    state = const AuthState(isRestoring: false, isLoading: false, session: null);

    // 2) Xoá token local ngay (thao tác cục bộ, không gọi mạng).
    String? oldToken;
    try {
      oldToken = await tokenStore.readToken();
      await tokenStore.clearToken();
    } catch (_) {}

    // 3) Detach FCM + /auth/logout chạy nền, không chặn UI.
    _trackBackground(
      _runLogoutInBackground(
        oldToken: oldToken,
        push: push,
        repo: repo,
      ),
    );
  }

  Future<void> _runLogoutInBackground({
    required String? oldToken,
    required PushNotificationClient push,
    required AuthRepository repo,
  }) async {
    // Lưu entry detach bền vững TRƯỚC khi gọi mạng.
    try {
      await push.enqueueDetach();
    } catch (_) {}
    await Future.wait([
      () async {
        try {
          await push.flushDetachQueue();
        } catch (_) {}
      }(),
      () async {
        try {
          await repo.logoutWithToken(oldToken);
        } catch (_) {}
      }(),
    ]);
  }

  void handleUnauthorized() {
    // Tăng generation để mọi kết quả restore/refresh đang bay của phiên cũ bị bỏ.
    _sessionGeneration++;
    ref.read(notificationsListProvider.notifier).clearLocal();
    ref.read(navigationBadgeProvider.notifier).reset();
    state = const AuthState(
      isRestoring: false,
      isLoading: false,
      session: null,
      errorMessage: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
    );
    // Kể cả khi state.session đã null (vd restore 401 lúc khởi động), FCM token
    // vẫn phải được enqueue detach để server không gửi push cho phiên đã chết.
    _trackBackground(_enqueueDetachAndFlush());
  }

  /// Đổi máy chủ: xoá phiên cục bộ ngay. Entry detach FCM của base_url cũ đã
  /// được enqueue trước khi đổi URL; flush nền tới đúng host cũ.
  void handleServerChanged(String oldBaseUrl) {
    _sessionGeneration++;
    ref.read(notificationsListProvider.notifier).clearLocal();
    ref.read(navigationBadgeProvider.notifier).reset();
    state = const AuthState(
      isRestoring: false,
      isLoading: false,
      session: null,
      errorMessage: 'Đã đổi máy chủ. Vui lòng đăng nhập lại để tiếp tục.',
    );
    _trackBackground(_enqueueDetachAndFlush(baseUrl: oldBaseUrl));
  }

  Future<void> _enqueueDetachAndFlush({String? baseUrl}) async {
    try {
      final push = ref.read(pushNotificationClientProvider);
      await push.enqueueDetach(baseUrl: baseUrl);
      await push.flushDetachQueue();
    } catch (_) {
      // Lỗi mạng/queue không được làm hỏng luồng đăng xuất/đổi máy chủ.
    }
  }

  Future<void> _flushDetachQueueSafely() async {
    try {
      await ref.read(pushNotificationClientProvider).flushDetachQueue();
    } catch (_) {}
  }

  void _trackBackground(Future<void> task) {
    _backgroundTask = task;
    unawaited(task);
  }

  /// Chờ các tác vụ nền (detach FCM, /auth/logout) hoàn tất — dùng cho test.
  Future<void> waitForBackgroundTasks() async {
    final pending = _backgroundTask;
    if (pending == null) return;
    try {
      await pending;
    } catch (_) {}
  }

  /// Backend trả 403 MUST_CHANGE_PASSWORD khi phiên hiện tại phải đổi mật khẩu trước.
  void handlePasswordChangeRequired() {
    final session = state.session;
    if (session == null || session.user.mustChangePassword) return;
    state = state.copyWith(
      session: AuthSession(
        user: session.user.copyWith(mustChangePassword: true),
        capabilities: session.capabilities,
        linkedWallets: session.linkedWallets,
      ),
      clearError: true,
    );
  }

  Future<String> changePassword({
    required String currentPassword,
    required String password,
    required String passwordConfirmation,
  }) async {
    final generation = _sessionGeneration;
    final message = await ref
        .read(authRepositoryProvider)
        .changePassword(
          currentPassword: currentPassword,
          password: password,
          passwordConfirmation: passwordConfirmation,
        );
    if (generation != _sessionGeneration) return message;
    // Backend đã đổi mật khẩu thành công: hạ cờ cục bộ ngay để không bị kẹt
    // màn hình buộc đổi mật khẩu nếu request refresh session gặp lỗi mạng.
    final session = state.session;
    if (session != null) {
      state = state.copyWith(
        session: AuthSession(
          user: session.user.copyWith(mustChangePassword: false),
          capabilities: session.capabilities,
          linkedWallets: session.linkedWallets,
        ),
        clearError: true,
      );
    }
    await refreshSession();
    return message;
  }

  void clearError() {
    if (state.errorMessage != null) {
      state = state.copyWith(clearError: true);
    }
  }
}
