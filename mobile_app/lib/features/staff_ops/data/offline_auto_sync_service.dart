import 'dart:async';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/auth_controller.dart';
import 'offline_utility_storage.dart';
import 'offline_violation_storage.dart';

/// Dịch vụ lắng nghe trạng thái mạng (connectivity_plus) và tự động đồng bộ
/// toàn bộ bản nháp điện nước & biên bản vi phạm ngay khi có kết nối trở lại.
class OfflineAutoSyncService {
  OfflineAutoSyncService(this._container);

  final ProviderContainer _container;
  StreamSubscription<List<ConnectivityResult>>? _sub;
  ProviderSubscription<AuthState>? _authSub;
  bool _isSyncing = false;

  void start() {
    if (_sub != null) return;
    try {
      _sub = Connectivity().onConnectivityChanged.listen(
        (results) {
          final online = results.any((r) => r != ConnectivityResult.none);
          if (online) {
            syncNow();
          }
        },
        onError: (Object error, StackTrace stackTrace) {
          debugPrint('[OfflineAutoSync] Lỗi stream connectivity: $error');
        },
      );
    } catch (e) {
      debugPrint(
        '[OfflineAutoSync] Bỏ qua listener connectivity (test env): $e',
      );
    }
    // Khi app mở lại lúc đã online (hoặc sau khi đăng nhập/khôi phục phiên),
    // phải tự sync; không chờ một sự kiện thay đổi mạng mới.
    _authSub = _container.listen<AuthState>(authControllerProvider, (
      previous,
      next,
    ) {
      if (next.session != null &&
          next.session!.capabilities.canAccessStaffOps) {
        syncNow();
      }
    }, fireImmediately: true);
    _syncIfOnlineAtStart();
  }

  Future<void> _syncIfOnlineAtStart() async {
    try {
      final results = await Connectivity().checkConnectivity();
      if (results.any((r) => r != ConnectivityResult.none)) {
        await syncNow();
      }
    } catch (_) {
      // Plugin connectivity không có trong test env: bỏ qua an toàn.
    }
  }

  Future<void> syncNow() async {
    final session = _container.read(authControllerProvider).session;
    if (session == null || !session.capabilities.canAccessStaffOps) return;
    if (_isSyncing) return;
    _isSyncing = true;
    try {
      final utilNotifier = _container.read(offlineUtilityProvider.notifier);
      if (utilNotifier.pendingCount > 0) {
        await utilNotifier.syncAll();
      }
      final vioNotifier = _container.read(offlineViolationProvider.notifier);
      if (vioNotifier.pendingCount > 0) {
        await vioNotifier.syncAll();
      }
    } catch (e) {
      debugPrint('[OfflineAutoSync] Lỗi đồng bộ nền: $e');
    } finally {
      _isSyncing = false;
    }
  }

  void dispose() {
    _sub?.cancel();
    _sub = null;
    _authSub?.close();
    _authSub = null;
  }
}
