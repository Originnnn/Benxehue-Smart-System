import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/core/utils/currency_formatter.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';

/// Modal bottom sheet hiển thị danh sách các bản nháp ghi chỉ số điện nước
/// đang chờ đồng bộ từ bộ nhớ ngoại tuyến lên máy chủ.
class OfflineDraftsSheet extends ConsumerStatefulWidget {
  const OfflineDraftsSheet({
    super.key,
    this.onSelectDraft,
  });

  /// Callback khi cán bộ muốn nạp dữ liệu một bản nháp vào form ghi chỉ số
  final void Function(OfflineUtilityDraft draft)? onSelectDraft;

  /// Hiển thị modal bottom sheet tiện lợi
  static Future<void> show(
    BuildContext context, {
    void Function(OfflineUtilityDraft draft)? onSelectDraft,
  }) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => OfflineDraftsSheet(onSelectDraft: onSelectDraft),
    );
  }

  @override
  ConsumerState<OfflineDraftsSheet> createState() => _OfflineDraftsSheetState();
}

class _OfflineDraftsSheetState extends ConsumerState<OfflineDraftsSheet> {
  bool _isSyncing = false;

  Future<void> _handleSyncAll() async {
    HapticFeedback.mediumImpact();
    setState(() => _isSyncing = true);

    try {
      final result = await ref.read(offlineUtilityProvider.notifier).syncAll();
      if (!mounted) return;
      setState(() => _isSyncing = false);

      if (result.totalAttempted == 0) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Không có bản ghi nào cần đồng bộ.')),
        );
        return;
      }

      if (result.isAllSuccess) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: AppTheme.brandEmerald,
            content: Text('Đã đồng bộ thành công toàn bộ ${result.successCount} bản ghi lên máy chủ!'),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: Colors.amber.shade900,
            content: Text(
              'Đã đồng bộ ${result.successCount}/${result.totalAttempted} bản ghi. Có ${result.failureCount} bản ghi lỗi mạng.',
            ),
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSyncing = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: Colors.red.shade700,
          content: Text('Lỗi trong quá trình đồng bộ: $e'),
        ),
      );
    }
  }

  Future<void> _confirmDelete(OfflineUtilityDraft draft) async {
    HapticFeedback.selectionClick();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Xác nhận xóa bản nháp'),
        content: Text('Bạn có chắc muốn xóa bản nháp cho Kiosk ${draft.kioskCode} (${draft.customerName})?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Hủy'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            style: ElevatedButton.styleFrom(backgroundColor: Colors.red),
            child: const Text('Xóa', style: TextStyle(color: Colors.white)),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted) {
      await ref.read(offlineUtilityProvider.notifier).deleteDraft(draft.id);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Đã xóa bản nháp Kiosk ${draft.kioskCode}.')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final drafts = ref.watch(offlineUtilityProvider);
    final pendingCount = drafts.where((d) => d.syncStatus != 'synced').length;

    return Container(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.85,
      ),
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Drag handle
          Center(
            child: Container(
              margin: const EdgeInsets.only(top: 12, bottom: 8),
              width: 40,
              height: 4,
              decoration: BoxDecoration(
                color: Colors.grey.shade300,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),

          // Header
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: Colors.amber.shade50,
                        shape: BoxShape.circle,
                      ),
                      child: Icon(Icons.cloud_queue_rounded, color: Colors.amber.shade800, size: 24),
                    ),
                    const SizedBox(width: 12),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Hàng Đợi Ngoại Tuyến',
                          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: AppTheme.darkSlate),
                        ),
                        Text(
                          '$pendingCount bản ghi chờ đồng bộ',
                          style: TextStyle(fontSize: 12, color: Colors.grey.shade600, fontWeight: FontWeight.w600),
                        ),
                      ],
                    ),
                  ],
                ),
                IconButton(
                  tooltip: 'Đóng',
                  icon: const Icon(Icons.close, color: AppTheme.slate500),
                  onPressed: () => Navigator.of(context).pop(),
                ),
              ],
            ),
          ),
          const Divider(height: 1),

          // Body list
          Flexible(
            child: drafts.isEmpty
                ? Padding(
                    padding: const EdgeInsets.all(32),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const Icon(Icons.cloud_done_outlined, size: 56, color: Color(0xFF10B981)),
                        const SizedBox(height: 12),
                        const Text(
                          'Hàng đợi trống',
                          style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16, color: AppTheme.darkSlate),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Tất cả chỉ số điện nước đã được đồng bộ lên máy chủ thành công.',
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 12.5, color: Colors.grey.shade600),
                        ),
                      ],
                    ),
                  )
                : ListView.separated(
                    padding: const EdgeInsets.all(16),
                    itemCount: drafts.length,
                    separatorBuilder: (context, index) => const SizedBox(height: 10),
                    itemBuilder: (ctx, index) {
                      final draft = drafts[index];
                      final isFailed = draft.syncStatus == 'failed';

                      return Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: isFailed ? const Color(0xFFFEF2F2) : Colors.white,
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(
                            color: isFailed ? const Color(0xFFFECDD3) : const Color(0xFFE2E8F0),
                          ),
                          boxShadow: const [
                            BoxShadow(color: Color(0x060B1C30), blurRadius: 4, offset: Offset(0, 1)),
                          ],
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Expanded(
                                  child: Row(
                                    children: [
                                      Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                        decoration: BoxDecoration(
                                          color: isFailed ? const Color(0xFFFEE2E2) : const Color(0xFFFEF3C7),
                                          borderRadius: BorderRadius.circular(6),
                                        ),
                                        child: Text(
                                          draft.kioskCode,
                                          style: TextStyle(
                                            fontSize: 12,
                                            fontWeight: FontWeight.w900,
                                            color: isFailed ? const Color(0xFFB91C1C) : const Color(0xFFB45309),
                                          ),
                                        ),
                                      ),
                                      const SizedBox(width: 8),
                                      Expanded(
                                        child: Text(
                                          draft.customerName,
                                          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: AppTheme.darkSlate),
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                                IconButton(
                                  icon: const Icon(Icons.delete_outline, size: 20, color: Colors.grey),
                                  tooltip: 'Xóa bản nháp',
                                  onPressed: () => _confirmDelete(draft),
                                ),
                              ],
                            ),
                            const SizedBox(height: 6),
                            Row(
                              children: [
                                Expanded(
                                  child: Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                    decoration: BoxDecoration(
                                      color: const Color(0xFFFFFBEB),
                                      borderRadius: BorderRadius.circular(6),
                                    ),
                                    child: Row(
                                      children: [
                                        const Icon(Icons.bolt, size: 14, color: Color(0xFFD97706)),
                                        const SizedBox(width: 4),
                                        Text(
                                          'Điện: ${draft.electricityNewIndex.toStringAsFixed(1)} kWh',
                                          style: CurrencyFormatter.tabularStyle(
                                            const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF92400E)),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                    decoration: BoxDecoration(
                                      color: const Color(0xFFEFF6FF),
                                      borderRadius: BorderRadius.circular(6),
                                    ),
                                    child: Row(
                                      children: [
                                        const Icon(Icons.water_drop, size: 14, color: Color(0xFF2563EB)),
                                        const SizedBox(width: 4),
                                        Text(
                                          'Nước: ${draft.waterNewIndex.toStringAsFixed(1)} m³',
                                          style: CurrencyFormatter.tabularStyle(
                                            const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF1E40AF)),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ),
                            if (draft.photoPath != null) ...[
                              const SizedBox(height: 6),
                              Row(
                                children: [
                                  const Icon(Icons.camera_alt_outlined, size: 13, color: Color(0xFF059669)),
                                  const SizedBox(width: 4),
                                  Expanded(
                                    child: Text(
                                      'Có ảnh minh chứng đính kèm',
                                      style: TextStyle(fontSize: 11, color: Colors.green.shade700, fontWeight: FontWeight.w600),
                                      overflow: TextOverflow.ellipsis,
                                    ),
                                  ),
                                ],
                              ),
                            ],
                            if (isFailed && draft.errorMessage != null) ...[
                              const SizedBox(height: 6),
                              Row(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  const Icon(Icons.error_outline, size: 14, color: Color(0xFFDC2626)),
                                  const SizedBox(width: 4),
                                  Expanded(
                                    child: Text(
                                      'Lỗi gửi: ${draft.errorMessage}',
                                      style: const TextStyle(fontSize: 10.5, color: Color(0xFFB91C1C)),
                                      maxLines: 2,
                                      overflow: TextOverflow.ellipsis,
                                    ),
                                  ),
                                ],
                              ),
                            ],
                            if (widget.onSelectDraft != null) ...[
                              const SizedBox(height: 8),
                              Align(
                                alignment: Alignment.centerRight,
                                child: TextButton.icon(
                                  style: TextButton.styleFrom(
                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                    minimumSize: Size.zero,
                                    tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                                  ),
                                  icon: const Icon(Icons.edit_note, size: 16, color: Color(0xFF12A480)),
                                  label: const Text('Nạp vào biểu mẫu', style: TextStyle(fontSize: 11.5, color: Color(0xFF12A480), fontWeight: FontWeight.bold)),
                                  onPressed: () {
                                    widget.onSelectDraft!(draft);
                                    Navigator.of(context).pop();
                                  },
                                ),
                              ),
                            ],
                          ],
                        ),
                      );
                    },
                  ),
          ),

          // Bottom Action
          if (drafts.isNotEmpty)
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                border: Border(top: BorderSide(color: Colors.grey.shade200)),
              ),
              child: SafeArea(
                top: false,
                child: SizedBox(
                  width: double.infinity,
                  height: 48,
                  child: ElevatedButton.icon(
                    onPressed: _isSyncing ? null : _handleSyncAll,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.brandEmerald,
                      foregroundColor: Colors.white,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      elevation: 0,
                    ),
                    icon: _isSyncing
                        ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.cloud_upload_rounded, size: 20),
                    label: Text(
                      _isSyncing ? 'ĐANG ĐỒNG BỘ...' : 'ĐỒNG BỘ TẤT CẢ ($pendingCount BẢN GHI)',
                      style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, letterSpacing: 0.5),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
