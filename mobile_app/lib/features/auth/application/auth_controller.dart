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
    this.errorMessage,
  });

  final bool isRestoring;
  final bool isLoading;
  final AuthSession? session;
  final String? errorMessage;

  bool get isAuthenticated => session != null;

  AuthState copyWith({
    bool? isRestoring,
    bool? isLoading,
    AuthSession? session,
    bool clearSession = false,
    String? errorMessage,
    bool clearError = false,
  }) {
    return AuthState(
      isRestoring: isRestoring ?? this.isRestoring,
      isLoading: isLoading ?? this.isLoading,
      session: clearSession ? null : (session ?? this.session),
      errorMessage: clearError ? null : (errorMessage ?? this.errorMessage),
    );
  }
}

final authControllerProvider = NotifierProvider<AuthController, AuthState>(
  AuthController.new,
);

class AuthController extends Notifier<AuthState> {
  @override
  AuthState build() {
    Future.microtask(restoreSession);
    return const AuthState(isRestoring: true);
  }

  Future<void> restoreSession() async {
    try {
      await ref.read(apiClientProvider).initCustomBaseUrl();
    } catch (_) {}
    final repo = ref.read(authRepositoryProvider);
    try {
      final restored = await repo.restoreSession();
      ref.read(navigationBadgeProvider.notifier).reset();
      state = state.copyWith(
        isRestoring: false,
        session: restored,
        clearSession: restored == null,
        clearError: true,
      );
      if (restored != null) {
        Future.microtask(() {
          ref.read(pushNotificationClientProvider).registerDeviceToken();
          ref.read(notificationsListProvider.notifier).fetchNotifications();
        });
      }
    } catch (error) {
      // Token vẫn được giữ lại trong storage để có thể khôi phục khi mạng báo lại.
      final message = error is ApiException ? error.message : null;
      state = state.copyWith(
        isRestoring: false,
        isLoading: false,
        clearSession: true,
        errorMessage: (message == null || message.isEmpty)
            ? 'Không thể kết nối máy chủ. Phiên đăng nhập vẫn được giữ lại, vui lòng thử lại.'
            : 'Không thể kết nối máy chủ. $message',
      );
    }
  }

  Future<bool> login({
    required String identifier,
    required String password,
  }) async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final session = await ref
          .read(authRepositoryProvider)
          .login(identifier: identifier, password: password);
      ref.read(navigationBadgeProvider.notifier).reset();
      state = AuthState(isRestoring: false, isLoading: false, session: session);
      Future.microtask(() {
        ref.read(pushNotificationClientProvider).registerDeviceToken();
        ref.read(notificationsListProvider.notifier).fetchNotifications();
      });
      return true;
    } catch (e) {
      final msg = e is ApiException ? e.message : 'Đăng nhập thất bại.';
      state = state.copyWith(
        isRestoring: false,
        isLoading: false,
        errorMessage: msg,
      );
      return false;
    }
  }

  Future<void> refreshSession() async {
    if (!state.isAuthenticated) return;
    try {
      final refreshed = await ref.read(authRepositoryProvider).fetchMe();
      state = state.copyWith(session: refreshed, clearError: true);
    } catch (_) {
      // Keep current session state on transient network failure.
    }
  }

  Future<void> logout() async {
    state = state.copyWith(isLoading: true, clearError: true);
    // Gỡ FCM token của thiết bị trước khi access token bị thu hồi. Nếu mất
    // mạng, lỗi được bỏ qua bên trong client và logout cục bộ vẫn tiếp tục.
    final pushClient = ref.read(pushNotificationClientProvider);
    await Future.wait([
      pushClient.unregisterDeviceToken(),
      ref.read(authRepositoryProvider).logout(),
    ]);
    ref.read(notificationsListProvider.notifier).clearLocal();
    ref.read(navigationBadgeProvider.notifier).reset();
    state = const AuthState(
      isRestoring: false,
      isLoading: false,
      session: null,
    );
  }

  void handleUnauthorized() {
    if (state.session == null) return;
    // Access token đã mất hiệu lực: gỡ token FCM khỏi backend bằng token
    // thiết bị (endpoint detach công khai, có throttle).
    Future.microtask(() async {
      try {
        await ref.read(pushNotificationClientProvider).unregisterDeviceToken();
      } catch (_) {}
    });
    ref.read(notificationsListProvider.notifier).clearLocal();
    ref.read(navigationBadgeProvider.notifier).reset();
    state = const AuthState(
      isRestoring: false,
      isLoading: false,
      session: null,
      errorMessage: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
    );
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
    final message = await ref
        .read(authRepositoryProvider)
        .changePassword(
          currentPassword: currentPassword,
          password: password,
          passwordConfirmation: passwordConfirmation,
        );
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
