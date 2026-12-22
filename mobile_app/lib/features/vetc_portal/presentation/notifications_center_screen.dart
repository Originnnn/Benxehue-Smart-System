import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/notifications/notification_deep_link_router.dart';
import '../../../core/notifications/push_notification_client.dart';
import '../../../core/theme/app_theme.dart';
import '../../auth/application/auth_controller.dart';

class NotificationsCenterScreen extends ConsumerStatefulWidget {
  const NotificationsCenterScreen({super.key});

  @override
  ConsumerState<NotificationsCenterScreen> createState() =>
      _NotificationsCenterScreenState();
}

class _NotificationsCenterScreenState
    extends ConsumerState<NotificationsCenterScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;

  static const Set<String> _vetcTypes = {
    'vetc',
    'vetc_deduction',
    'fleet_gate_issue',
    'gate_passage',
  };

  static const Set<String> _merchantTypes = {
    'merchant',
    'bill',
    'utility',
    'utility_bill',
    'utility_bill_issued',
    'utility_paid',
    'rent',
    'rent_paid',
    'rent_schedule',
    'violation',
    'kiosk_violation',
  };

  static const Set<String> _opsTypes = {
    'ops',
    'system',
    'rfid_mismatch',
    'general',
  };

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);
    Future.microtask(
      () => ref.read(notificationsListProvider.notifier).fetchNotifications(),
    );
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  String _formatTimeAgo(DateTime dt) {
    final diff = DateTime.now().difference(dt);
    if (diff.inMinutes < 60) {
      return '${diff.inMinutes} phút trước';
    } else if (diff.inHours < 24) {
      return '${diff.inHours} giờ trước';
    } else {
      return '${dt.day}/${dt.month}/${dt.year}';
    }
  }

  String _normalizeType(String type) => type.trim().toLowerCase();

  bool _isVetcType(String type) => _vetcTypes.contains(_normalizeType(type));

  bool _isMerchantType(String type) =>
      _merchantTypes.contains(_normalizeType(type));

  bool _isOpsType(String type) {
    final normalized = _normalizeType(type);
    return _opsTypes.contains(normalized) ||
        (!_isVetcType(normalized) && !_isMerchantType(normalized));
  }

  IconData _iconForType(String type) {
    if (_isVetcType(type)) return Icons.directions_bus;
    if (_isMerchantType(type)) return Icons.receipt_long;
    if (_isOpsType(type)) return Icons.shield_outlined;
    return Icons.notifications;
  }

  Color _colorForType(String type) {
    if (_isVetcType(type)) return AppTheme.brandEmerald;
    if (_isMerchantType(type)) return AppTheme.brandPrimary;
    if (_isOpsType(type)) return AppTheme.warningText;
    return AppTheme.brandPrimary;
  }

  @override
  Widget build(BuildContext context) {
    final notifications = ref.watch(notificationsListProvider);
    final vetcItems =
        notifications.where((n) => _isVetcType(n.type)).toList();
    final merchantItems =
        notifications.where((n) => _isMerchantType(n.type)).toList();
    final opsItems =
        notifications.where((n) => _isOpsType(n.type)).toList();

    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Trung Tâm Thông Báo'),
        bottom: TabBar(
          controller: _tabController,
          labelColor: AppTheme.brandPrimary,
          indicatorColor: AppTheme.brandPrimary,
          indicatorWeight: 3,
          isScrollable: true,
          tabs: [
            Tab(text: 'Tất cả (${notifications.length})'),
            const Tab(text: 'Giao dịch VETC'),
            const Tab(text: 'Điện Nước & Kiosk'),
            const Tab(text: 'Cảnh báo Vận hành'),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () {
              ref.read(notificationsListProvider.notifier).markAllAsRead();
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Đã đánh dấu đọc tất cả thông báo.'),
                ),
              );
            },
            child: const Text(
              'Đọc tất cả',
              style: TextStyle(
                color: AppTheme.brandPrimary,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () =>
            ref.read(notificationsListProvider.notifier).fetchNotifications(),
        child: TabBarView(
          controller: _tabController,
          children: [
            _buildNotificationList(notifications),
            _buildNotificationList(vetcItems),
            _buildNotificationList(merchantItems),
            _buildNotificationList(opsItems),
          ],
        ),
      ),
    );
  }

  Widget _buildNotificationList(List<AppNotificationItem> items) {
    if (items.isEmpty) {
      return const Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.notifications_none, size: 48, color: AppTheme.textMuted),
            SizedBox(height: 8),
            Text(
              'Không có thông báo nào trong mục này',
              style: TextStyle(color: AppTheme.textMuted),
            ),
          ],
        ),
      );
    }

    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: items.length,
      separatorBuilder: (context, index) => const SizedBox(height: 10),
      itemBuilder: (ctx, index) {
        final item = items[index];
        final isUnread = !item.isRead;
        final color = _colorForType(item.type);
        final icon = _iconForType(item.type);

        return Semantics(
          button: true,
          label:
              '${item.title}. ${item.body}. ${_formatTimeAgo(item.timestamp)}'
              '${isUnread ? '. Chưa đọc' : ''}',
          child: Card(
            elevation: 0,
            color: isUnread ? Colors.white : AppTheme.slate50,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              side: BorderSide(
                color: isUnread ? color.withAlpha(80) : AppTheme.cardBorder,
                width: isUnread ? 1.5 : 1,
              ),
            ),
            child: InkWell(
              borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              onTap: () {
                if (isUnread) {
                  unawaited(
                    ref
                        .read(notificationsListProvider.notifier)
                        .markAsRead(item.id),
                  );
                }
                if (item.payload.isNotEmpty) {
                  final session = ref.read(authControllerProvider).session;
                  if (session == null ||
                      !NotificationDeepLinkRouter.isPayloadAllowed(
                        item.payload,
                        session,
                      )) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                        content: Text(
                          'Bạn không có quyền mở thông báo này.',
                        ),
                      ),
                    );
                    return;
                  }
                  final target =
                      NotificationDeepLinkRouter.resolveTargetScreen(
                    item.payload,
                  );
                  if (target is! NotificationsCenterScreen) {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => target),
                    );
                  }
                }
              },
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: color.withAlpha(25),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(
                        icon,
                        color: color,
                        size: 22,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  item.title,
                                  style: TextStyle(
                                    fontWeight: isUnread
                                        ? FontWeight.w700
                                        : FontWeight.w600,
                                    fontSize: 14,
                                    color: AppTheme.darkSlate,
                                  ),
                                ),
                              ),
                              if (isUnread) ...[
                                const SizedBox(width: 6),
                                Container(
                                  width: 8,
                                  height: 8,
                                  decoration: const BoxDecoration(
                                    color: AppTheme.brandEmerald,
                                    shape: BoxShape.circle,
                                  ),
                                ),
                              ],
                            ],
                          ),
                          const SizedBox(height: 4),
                          Text(
                            item.body,
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppTheme.textMuted,
                              height: 1.35,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            _formatTimeAgo(item.timestamp),
                            style: const TextStyle(
                              fontSize: 11,
                              color: AppTheme.textMuted,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}
