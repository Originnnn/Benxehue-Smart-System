import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../features/auth/application/auth_controller.dart';
import '../notifications/push_notification_client.dart';
import '../network/api_client.dart';
import '../storage/token_storage.dart';

final tokenStoreProvider = Provider<TokenStore>((ref) => SecureTokenStorage());

final Provider<ApiClient> apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(
    tokenStore: ref.watch(tokenStoreProvider),
    onUnauthorized: () {
      try {
        ref.read(authControllerProvider.notifier).handleUnauthorized();
      } catch (_) {
        // Provider container may already be disposed when a late 401 resolves.
      }
    },
    onPasswordChangeRequired: () {
      try {
        ref
            .read(authControllerProvider.notifier)
            .handlePasswordChangeRequired();
      } catch (_) {
        // Provider container may already be disposed when a late 403 resolves.
      }
    },
    // Đổi server: enqueue detach FCM cho base_url CŨ trước khi áp URL mới để
    // token trên server cũ vẫn được gỡ, server mới không nhận token cũ.
    onBeforeBaseUrlChange: (oldBaseUrl) async {
      try {
        await ref
            .read(pushNotificationClientProvider)
            .enqueueDetach(baseUrl: oldBaseUrl);
      } catch (_) {
        // Không để lỗi lưu queue chặn thao tác đổi máy chủ.
      }
    },
    onServerChanged: (oldBaseUrl) {
      try {
        ref
            .read(authControllerProvider.notifier)
            .handleServerChanged(oldBaseUrl);
      } catch (_) {
        // Provider container may already be disposed when a late switch resolves.
      }
    },
  ),
);
