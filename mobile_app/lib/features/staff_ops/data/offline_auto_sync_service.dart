import 'dart:async';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'offline_utility_storage.dart';
import 'offline_violation_storage.dart';

/// Dịch vụ lắng nghe trạng thái mạng (connectivity_plus) và tự động đồng bộ
/// toàn bộ bản nháp điện nước & biên bản vi phạm ngay khi có kết nối trở lại.
class OfflineAutoSyncService {
  OfflineAutoSyncService(this._container);

  final ProviderContainer _container;
  StreamSubscription<List<ConnectivityResult>>? _sub;
  bool _isSyncing = false;

  void start() {
    if (_sub != null) return;
    try {
      _sub = Connectivity().onConnectivityChanged.listen((results) {
        final online = results.any((r) => r != ConnectivityResult.none);
        if (online) {
          syncNow();
        }
      });
    } catch (e) {
      debugPrint('[OfflineAutoSync] Bỏ qua listener connectivity (test env): $e');
    }
  }

  Future<void> syncNow() async {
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
  }
}
