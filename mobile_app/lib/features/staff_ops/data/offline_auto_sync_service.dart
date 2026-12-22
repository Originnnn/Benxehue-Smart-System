import 'dart:async';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/auth_controller.dart';
import '../domain/offline_utility_draft.dart';
import '../domain/offline_violation_draft.dart';
import 'offline_queue_state.dart';
import 'offline_utility_storage.dart';
import 'offline_violation_storage.dart';

/// Dịch vụ tự động đồng bộ bản nháp điện nước & biên bản vi phạm:
/// - Khi lưu draft mới (queue state đổi) → thử sync ngay.
/// - Connectivity online / auth staff → thử sync (draft nào chưa đến hạn
///   nextRetryAt sẽ bị bỏ qua nên không spam mạng).
/// - Timer định kỳ quét lại các draft đã đến hạn backoff.
/// - Cờ `_isSyncing` chống tái nhập; chỉ sync khi có AuthSession staff.
class OfflineAutoSyncService {
  OfflineAutoSyncService(
    this._container, {
    this.periodicInterval = const Duration(seconds: 30),
  });

  final ProviderContainer _container;
  final Duration periodicInterval;
  StreamSubscription<List<ConnectivityResult>>? _sub;
  ProviderSubscription<AuthState>? _authSub;
  ProviderSubscription<OfflineQueueState<OfflineUtilityDraft>>? _utilQueueSub;
  ProviderSubscription<OfflineQueueState<OfflineViolationDraft>>?
  _vioQueueSub;
  Timer? _timer;
  bool _isSyncing = false;
  bool _started = false;

  void start() {
    if (_started) return;
    _started = true;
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

    // Trigger khi lưu/xoá draft: queue state đổi và còn draft → thử sync.
    _utilQueueSub = _container.listen<OfflineQueueState<OfflineUtilityDraft>>(
      offlineUtilityQueueProvider,
      (previous, next) {
        if (next.hasReadError || next.drafts.isEmpty) return;
        syncNow();
      },
    );
    _vioQueueSub = _container.listen<OfflineQueueState<OfflineViolationDraft>>(
      offlineViolationQueueProvider,
      (previous, next) {
        if (next.hasReadError || next.drafts.isEmpty) return;
        syncNow();
      },
    );

    _timer = Timer.periodic(periodicInterval, (_) {
      syncNow();
    });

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
      final utilNotifier = _container.read(offlineUtilityQueueProvider.notifier);
      if (!utilNotifier.hasReadError && utilNotifier.hasAutoSyncEligible) {
        await utilNotifier.syncAll();
      }
      final vioNotifier = _container.read(
        offlineViolationQueueProvider.notifier,
      );
      if (!vioNotifier.hasReadError && vioNotifier.hasAutoSyncEligible) {
        await vioNotifier.syncAll();
      }
    } on OfflineDraftReadException catch (e) {
      debugPrint('[OfflineAutoSync] Không đọc được hàng đợi: ${e.message}');
    } catch (e) {
      debugPrint('[OfflineAutoSync] Lỗi đồng bộ nền: $e');
    } finally {
      _isSyncing = false;
    }
  }

  void dispose() {
    _timer?.cancel();
    _timer = null;
    _sub?.cancel();
    _sub = null;
    _authSub?.close();
    _authSub = null;
    _utilQueueSub?.close();
    _utilQueueSub = null;
    _vioQueueSub?.close();
    _vioQueueSub = null;
    _started = false;
  }
}
