import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';

/// Modal bottom sheet hiển thị danh sách các bản nháp ghi chỉ số điện nước
/// đang chờ đồng bộ từ bộ nhớ ngoại tuyến lên máy chủ.
class OfflineDraftsSheet extends ConsumerStatefulWidget {
  const OfflineDraftsSheet({super.key, this.onSelectDraft});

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
      final result = await ref
          .read(offlineUtilityQueueProvider.notifier)
          .syncAll(force: true);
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
            backgroundColor: AppTheme.brandPrimary,
            content: Text(
              'Đã đồng bộ thành công toàn bộ ${result.successCount} bản ghi lên máy chủ!',
            ),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: AppTheme.warningText,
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
          backgroundColor: AppTheme.dangerText,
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
        content: Text(
          'Bạn có chắc muốn xóa bản nháp cho Kiosk ${draft.kioskCode} (${draft.customerName})?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Hủy'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            style: ElevatedButton.styleFrom(
              backgroundColor: AppTheme.dangerText,
            ),
            child: const Text('Xóa', style: TextStyle(color: Colors.white)),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted) {
      try {
        await ref
            .read(offlineUtilityQueueProvider.notifier)
            .deleteDraft(draft.id);
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Đã xóa bản nháp Kiosk ${draft.kioskCode}.')),
          );
        }
      } on OfflineDraftReadException catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              backgroundColor: AppTheme.dangerText,
              content: Text('Không xoá được bản nháp: ${e.message}'),
            ),
          );
        }
      }
    }
  }

  Widget _buildReadError(OfflineDraftReadException error) {
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(
            Icons.error_outline_rounded,
            size: 56,
            color: AppTheme.dangerText,
          ),
          const SizedBox(height: 12),
          const Text(
            'Không đọc được hàng đợi ngoại tuyến',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontWeight: FontWeight.bold,
              fontSize: 16,
              color: AppTheme.darkSlate,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            '${error.message}\nDữ liệu nháp chưa bị xoá. Hãy thử lại sau khi khoá/ổ lưu lượng sẵn sàng.',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12.5, color: AppTheme.textMuted),
          ),
          const SizedBox(height: 12),
          ElevatedButton.icon(
            onPressed: () =>
                ref.read(offlineUtilityQueueProvider.notifier).reload(),
            icon: const Icon(Icons.refresh_rounded, size: 18),
            label: const Text('Thử lại'),
            style: ElevatedButton.styleFrom(
              backgroundColor: AppTheme.brandPrimary,
              foregroundColor: Colors.white,
              minimumSize: const Size(48, 48),
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final queue = ref.watch(offlineUtilityQueueProvider);
    final drafts = queue.drafts;
    final readError = queue.readError;
    final pendingCount = drafts.where((d) => d.syncStatus != 'synced').length;

    return Container(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.85,
      ),
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(AppTheme.radiusSheet)),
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
                color: AppTheme.slate300,
                borderRadius: AppTheme.roundedPill,
              ),
            ),
          ),

          // Header
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: AppTheme.warningBg,
                          shape: BoxShape.circle,
                        ),
                        child: const Icon(
                          Icons.cloud_queue_rounded,
                          color: AppTheme.warningText,
                          size: 24,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'Hàng Đợi Ngoại Tuyến',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w900,
                                color: AppTheme.darkSlate,
                              ),
                            ),
                            Text(
                              readError != null
                                  ? 'Không đọc được hàng đợi'
                                  : '$pendingCount bản ghi chờ đồng bộ',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: AppTheme.tabularNums(
                                TextStyle(
                                  fontSize: 12,
                                  color: readError != null
                                      ? AppTheme.dangerText
                                      : AppTheme.textMuted,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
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
            child: readError != null
                ? _buildReadError(readError)
                : drafts.isEmpty
                ? Padding(
                    padding: const EdgeInsets.all(32),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const Icon(
                          Icons.cloud_done_outlined,
                          size: 56,
                          color: AppTheme.brandEmerald,
                        ),
                        const SizedBox(height: 12),
                        const Text(
                          'Hàng đợi trống',
                          style: TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: 16,
                            color: AppTheme.darkSlate,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Tất cả chỉ số điện nước đã được đồng bộ lên máy chủ thành công.',
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 12.5,
                            color: AppTheme.textMuted,
                          ),
                        ),
                      ],
                    ),
                  )
                : ListView.separated(
                    padding: const EdgeInsets.all(16),
                    itemCount: drafts.length,
                    separatorBuilder: (context, index) =>
                        const SizedBox(height: 10),
                    itemBuilder: (ctx, index) {
                      final draft = drafts[index];
                      final isFailed = draft.syncStatus == 'failed';

                      return Semantics(
                        label:
                            'Bản nháp ${draft.kioskCode}, ${draft.customerName}, '
                            '${isFailed ? "lỗi đồng bộ" : "đang chờ đồng bộ"}',
                        child: Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: isFailed ? AppTheme.dangerBg : Colors.white,
                            borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                            border: Border.all(
                              color: isFailed
                                  ? AppTheme.dangerText.withAlpha(70)
                                  : AppTheme.slate200,
                            ),
                            boxShadow: AppTheme.cardShadow,
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                mainAxisAlignment:
                                    MainAxisAlignment.spaceBetween,
                                children: [
                                  Expanded(
                                    child: Row(
                                      children: [
                                        Container(
                                          padding: const EdgeInsets.symmetric(
                                            horizontal: 8,
                                            vertical: 3,
                                          ),
                                          decoration: BoxDecoration(
                                            color: isFailed
                                                ? AppTheme.dangerBg
                                                : AppTheme.warningBg,
                                            borderRadius: BorderRadius.circular(
                                              6,
                                            ),
                                          ),
                                          child: Text(
                                            draft.kioskCode,
                                            style: TextStyle(
                                              fontSize: 12,
                                              fontWeight: FontWeight.w900,
                                              color: isFailed
                                                  ? AppTheme.dangerText
                                                  : AppTheme.warningText,
                                            ),
                                          ),
                                        ),
                                        const SizedBox(width: 8),
                                        Expanded(
                                          child: Text(
                                            draft.customerName,
                                            style: const TextStyle(
                                              fontWeight: FontWeight.bold,
                                              fontSize: 13,
                                              color: AppTheme.darkSlate,
                                            ),
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  IconButton(
                                    icon: const Icon(
                                      Icons.delete_outline,
                                      size: 20,
                                      color: AppTheme.textMuted,
                                    ),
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
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 8,
                                        vertical: 4,
                                      ),
                                      decoration: BoxDecoration(
                                        color: AppTheme.warningBg,
                                        borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                                      ),
                                      child: Row(
                                        children: [
                                          const Icon(
                                            Icons.bolt,
                                            size: 14,
                                            color: AppTheme.warningText,
                                          ),
                                          const SizedBox(width: 4),
                                          Expanded(
                                            child: Text(
                                              'Điện: ${draft.electricityNewIndex.toStringAsFixed(1)} kWh',
                                              maxLines: 1,
                                              overflow: TextOverflow.ellipsis,
                                              style: AppTheme.tabularNums(
                                                const TextStyle(
                                                  fontSize: 11,
                                                  fontWeight: FontWeight.bold,
                                                  color: AppTheme.warningText,
                                                ),
                                              ),
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                  ),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Container(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 8,
                                        vertical: 4,
                                      ),
                                      decoration: BoxDecoration(
                                        color: AppTheme.brandPrimaryLight,
                                        borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                                      ),
                                      child: Row(
                                        children: [
                                          const Icon(
                                            Icons.water_drop,
                                            size: 14,
                                            color: AppTheme.brandPrimary,
                                          ),
                                          const SizedBox(width: 4),
                                          Expanded(
                                            child: Text(
                                              'Nước: ${draft.waterNewIndex.toStringAsFixed(1)} m³',
                                              maxLines: 1,
                                              overflow: TextOverflow.ellipsis,
                                              style: AppTheme.tabularNums(
                                                const TextStyle(
                                                  fontSize: 11,
                                                  fontWeight: FontWeight.bold,
                                                  color:
                                                      AppTheme.brandPrimaryDark,
                                                ),
                                              ),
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
                                    const Icon(
                                      Icons.camera_alt_outlined,
                                      size: 13,
                                      color: AppTheme.brandPrimary,
                                    ),
                                    const SizedBox(width: 4),
                                    Expanded(
                                      child: Text(
                                        'Có ảnh minh chứng đính kèm',
                                        style: const TextStyle(
                                          fontSize: 11,
                                          color: AppTheme.brandPrimary,
                                          fontWeight: FontWeight.w600,
                                        ),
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
                                    const Icon(
                                      Icons.error_outline,
                                      size: 14,
                                      color: AppTheme.dangerText,
                                    ),
                                    const SizedBox(width: 4),
                                    Expanded(
                                      child: Text(
                                        'Lỗi gửi: ${draft.errorMessage}',
                                        style: const TextStyle(
                                          fontSize: 10.5,
                                          color: AppTheme.dangerText,
                                        ),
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
                                  child: Tooltip(
                                    message:
                                        'Nạp bản nháp vào biểu mẫu ghi chỉ số',
                                    child: TextButton.icon(
                                      style: TextButton.styleFrom(
                                        padding: const EdgeInsets.symmetric(
                                          horizontal: 8,
                                          vertical: 8,
                                        ),
                                        minimumSize: const Size(48, 48),
                                      ),
                                      icon: const Icon(
                                        Icons.edit_note,
                                        size: 16,
                                        color: AppTheme.brandPrimary,
                                      ),
                                      label: const Text(
                                        'Nạp vào biểu mẫu',
                                        style: TextStyle(
                                          fontSize: 11.5,
                                          color: AppTheme.brandPrimary,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                      onPressed: () {
                                        widget.onSelectDraft!(draft);
                                        Navigator.of(context).pop();
                                      },
                                    ),
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ),
                      );
                    },
                  ),
          ),

          // Bottom Action
          if (drafts.isNotEmpty && readError == null)
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                border: Border(top: BorderSide(color: AppTheme.slate200)),
              ),
              child: SafeArea(
                top: false,
                child: Tooltip(
                  message: 'Đồng bộ toàn bộ bản nháp lên máy chủ',
                  child: SizedBox(
                    width: double.infinity,
                    height: 48,
                    child: ElevatedButton.icon(
                      onPressed: _isSyncing ? null : _handleSyncAll,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.brandPrimary,
                        foregroundColor: Colors.white,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                        elevation: 0,
                      ),
                      icon: _isSyncing
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Icon(Icons.cloud_upload_rounded, size: 20),
                      label: Text(
                        _isSyncing
                            ? 'ĐANG ĐỒNG BỘ...'
                            : 'ĐỒNG BỘ TẤT CẢ ($pendingCount BẢN GHI)',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            fontWeight: FontWeight.w900,
                            fontSize: 13,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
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
