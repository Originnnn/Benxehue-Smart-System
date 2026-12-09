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
    final restored = await repo.restoreSession();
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
  }

  Future<bool> login({
    required String identifier,
    required String password,
  }) async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final session = await ref.read(authRepositoryProvider).login(
            identifier: identifier,
            password: password,
          );
      state = AuthState(
        isRestoring: false,
        isLoading: false,
        session: session,
      );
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
    await ref.read(authRepositoryProvider).logout();
    ref.read(notificationsListProvider.notifier).clearLocal();
    ref.read(navigationBadgeProvider.notifier).clearAllNotifications();
    state = const AuthState(isRestoring: false, isLoading: false, session: null);
  }

  Future<String> changePassword({
    required String currentPassword,
    required String password,
    required String passwordConfirmation,
  }) async {
    return ref.read(authRepositoryProvider).changePassword(
          currentPassword: currentPassword,
          password: password,
          passwordConfirmation: passwordConfirmation,
        );
  }

  void clearError() {
    if (state.errorMessage != null) {
      state = state.copyWith(clearError: true);
    }
  }
}
