import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../features/auth/application/auth_controller.dart';
import '../network/api_client.dart';
import '../storage/token_storage.dart';

final tokenStoreProvider = Provider<TokenStore>((ref) => SecureTokenStorage());

final apiClientProvider = Provider<ApiClient>(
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
  ),
);
