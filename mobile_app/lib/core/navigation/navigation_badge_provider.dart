import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../features/merchant/data/merchant_repository.dart';

/// Trạng thái số lượng công nợ, vi phạm và thông báo chờ xử lý trên thanh điều hướng.
class NavigationBadgeState {
  const NavigationBadgeState({
    this.merchantPendingCount = 0,
    this.staffOpsPendingCount = 0,
    this.unreadNotificationsCount = 0,
  });

  /// Số lượng hóa đơn chưa thanh toán + vi phạm Kiosk cần giải trình
  final int merchantPendingCount;

  /// Số lượng vi phạm trật tự hiện trường hoặc sự cố barie cần xử lý
  final int staffOpsPendingCount;

  /// Số lượng thông báo chưa đọc trong trung tâm thông báo
  final int unreadNotificationsCount;

  /// Tổng số lượng các việc cần chú ý trên toàn hệ thống
  int get totalPending =>
      merchantPendingCount + staffOpsPendingCount + unreadNotificationsCount;

  NavigationBadgeState copyWith({
    int? merchantPendingCount,
    int? staffOpsPendingCount,
    int? unreadNotificationsCount,
  }) {
    return NavigationBadgeState(
      merchantPendingCount: merchantPendingCount ?? this.merchantPendingCount,
      staffOpsPendingCount: staffOpsPendingCount ?? this.staffOpsPendingCount,
      unreadNotificationsCount:
          unreadNotificationsCount ?? this.unreadNotificationsCount,
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is NavigationBadgeState &&
          runtimeType == other.runtimeType &&
          merchantPendingCount == other.merchantPendingCount &&
          staffOpsPendingCount == other.staffOpsPendingCount &&
          unreadNotificationsCount == other.unreadNotificationsCount;

  @override
  int get hashCode =>
      merchantPendingCount.hashCode ^
      staffOpsPendingCount.hashCode ^
      unreadNotificationsCount.hashCode;
}

/// Notifier quản lý cập nhật huy hiệu (Badge) phản ứng nhanh trên thanh Navigation Bar.
class NavigationBadgeNotifier extends Notifier<NavigationBadgeState> {
  int _sessionGeneration = 0;

  @override
  NavigationBadgeState build() {
    return const NavigationBadgeState(
      merchantPendingCount: 0,
      staffOpsPendingCount: 0,
      unreadNotificationsCount: 0,
    );
  }

  /// Xoá toàn bộ badge khi đăng nhập/đăng xuất/401 hoặc đổi tài khoản.
  void reset() {
    _sessionGeneration++;
    state = const NavigationBadgeState();
  }

  void updateMerchantPending(int count) {
    state = state.copyWith(merchantPendingCount: count < 0 ? 0 : count);
  }

  void updateStaffOpsPending(int count) {
    state = state.copyWith(staffOpsPendingCount: count < 0 ? 0 : count);
  }

  void updateUnreadNotifications(int count) {
    state = state.copyWith(unreadNotificationsCount: count < 0 ? 0 : count);
  }

  void markNotificationAsRead() {
    if (state.unreadNotificationsCount > 0) {
      state = state.copyWith(
        unreadNotificationsCount: state.unreadNotificationsCount - 1,
      );
    }
  }

  void clearAllNotifications() {
    state = state.copyWith(unreadNotificationsCount: 0);
  }

  /// Tự động đồng bộ số lượng công nợ & vi phạm Kiosk từ MerchantRepository
  Future<void> refreshMerchantBadges() async {
    final generation = _sessionGeneration;
    try {
      final merchantRepo = ref.read(merchantRepositoryProvider);
      final overview = await merchantRepo.fetchOverview();
      if (generation != _sessionGeneration) return;
      final total =
          overview.summary.unpaidBillsCount +
          overview.summary.unpaidRentCount +
          overview.summary.activeViolationsCount;
      updateMerchantPending(total);
    } catch (_) {
      // Giữ nguyên trạng thái an toàn nếu mạng chập chờn
    }
  }
}

final navigationBadgeProvider =
    NotifierProvider<NavigationBadgeNotifier, NavigationBadgeState>(
      NavigationBadgeNotifier.new,
    );
