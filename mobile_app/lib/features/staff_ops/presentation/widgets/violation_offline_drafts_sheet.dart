import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/core/utils/currency_formatter.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_violation_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_violation_draft.dart';

/// Modal bottom sheet quản lý biên bản vi phạm lưu nháp ngoại tuyến:
/// xem trạng thái/lỗi/số lần thử, sửa (nạp lại form), xoá và đồng bộ tay.
class ViolationOfflineDraftsSheet extends ConsumerStatefulWidget {
  const ViolationOfflineDraftsSheet({super.key, this.onSelectDraft});

  /// Callback khi cán bộ muốn nạp bản nháp vào form lập biên bản để sửa.
  final void Function(OfflineViolationDraft draft)? onSelectDraft;

  static Future<void> show(
    BuildContext context, {
    void Function(OfflineViolationDraft draft)? onSelectDraft,
  }) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => ViolationOfflineDraftsSheet(
        onSelectDraft: onSelectDraft,
      ),
    );
  }

  @override
  ConsumerState<ViolationOfflineDraftsSheet> createState() =>
      _ViolationOfflineDraftsSheetState();
}

class _ViolationOfflineDraftsSheetState
    extends ConsumerState<ViolationOfflineDraftsSheet> {
  bool _isSyncing = false;

  Future<void> _handleSyncAll() async {
    HapticFeedback.mediumImpact();
    setState(() => _isSyncing = true);
    try {
      final result = await ref
          .read(offlineViolationQueueProvider.notifier)
          .syncAll(force: true);
      if (!mounted) return;
      setState(() => _isSyncing = false);
      if (result.totalAttempted == 0) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Không có biên bản nào cần đồng bộ.')),
        );
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: result.failureCount == 0
              ? AppTheme.brandPrimary
              : AppTheme.warningText,
          content: Text(
            result.failureCount == 0
                ? 'Đã đồng bộ thành công ${result.successCount} biên bản!'
                : 'Đã đồng bộ ${result.successCount}/${result.totalAttempted} biên bản (${result.failureCount} lỗi).',
          ),
        ),
      );
    } on OfflineDraftReadException catch (e) {
      if (!mounted) return;
      setState(() => _isSyncing = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: AppTheme.dangerText,
          content: Text('Không đọc được hàng đợi: ${e.message}'),
        ),
      );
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

  Future<void> _confirmDelete(OfflineViolationDraft draft) async {
    HapticFeedback.selectionClick();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Xác nhận xóa bản nháp'),
        content: Text(
          'Bạn có chắc muốn xóa biên bản nháp "${draft.catalogTitle}"?',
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
            .read(offlineViolationQueueProvider.notifier)
            .deleteDraft(draft.id);
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Đã xóa biên bản nháp.')),
          );
        }
      } on OfflineDraftReadException catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              backgroundColor: AppTheme.dangerText,
              content: Text('Không xoá được biên bản nháp: ${e.message}'),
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
            'Không đọc được hàng đợi biên bản vi phạm',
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
                ref.read(offlineViolationQueueProvider.notifier).reload(),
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

  String _targetLine(OfflineViolationDraft draft) {
    switch (draft.targetType) {
      case 'vehicle':
        return 'Xe: ${draft.vehiclePlate ?? '---'}${draft.violatorName != null && draft.violatorName!.isNotEmpty ? ' • ${draft.violatorName}' : ''}';
      case 'person':
        return 'Cá nhân: ${draft.violatorName ?? '---'}';
      default:
        return 'Kiosk: ${draft.kioskLabel ?? draft.kioskId ?? '---'}';
    }
  }

  @override
  Widget build(BuildContext context) {
    final queue = ref.watch(offlineViolationQueueProvider);
    final drafts = queue.drafts;
    final readError = queue.readError;
    final pendingCount = drafts.where((d) => d.syncStatus != 'synced').length;

    return Container(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.85,
      ),
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(AppTheme.radiusSheet),
        ),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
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
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: const BoxDecoration(
                    color: AppTheme.dangerBg,
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(
                    Icons.gavel_rounded,
                    color: AppTheme.dangerText,
                    size: 22,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Biên Bản Vi Phạm Ngoại Tuyến',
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
                            : '$pendingCount biên bản chờ đồng bộ',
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
                IconButton(
                  tooltip: 'Đóng',
                  icon: const Icon(Icons.close, color: AppTheme.slate500),
                  onPressed: () => Navigator.of(context).pop(),
                ),
              ],
            ),
          ),
          const Divider(height: 1),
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
                          'Chưa có biên bản vi phạm ngoại tuyến',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: 16,
                            color: AppTheme.darkSlate,
                          ),
                        ),
                        const SizedBox(height: 4),
                        const Text(
                          'Các biên bản lập lúc mất mạng sẽ được lưu tại đây để đồng bộ sau.',
                          textAlign: TextAlign.center,
                          style: TextStyle(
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
                      final isBlocked = isFailed && !draft.retryable;
                      return Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: isFailed ? AppTheme.dangerBg : Colors.white,
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusMedium,
                          ),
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
                              children: [
                                Expanded(
                                  child: Text(
                                    draft.catalogTitle,
                                    style: const TextStyle(
                                      fontWeight: FontWeight.bold,
                                      fontSize: 13,
                                      color: AppTheme.darkSlate,
                                    ),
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
                            Text(
                              _targetLine(draft),
                              style: const TextStyle(
                                fontSize: 11.5,
                                color: AppTheme.slate600,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              draft.description,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 11.5,
                                color: AppTheme.textMuted,
                              ),
                            ),
                            const SizedBox(height: 6),
                            Wrap(
                              spacing: 8,
                              runSpacing: 4,
                              crossAxisAlignment: WrapCrossAlignment.center,
                              children: [
                                Container(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 8,
                                    vertical: 3,
                                  ),
                                  decoration: BoxDecoration(
                                    color: AppTheme.warningBg,
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    draft.fineAmount != null
                                        ? CurrencyFormatter.formatVnd(
                                            draft.fineAmount!,
                                          )
                                        : 'Theo danh mục',
                                    style: AppTheme.tabularNums(
                                      const TextStyle(
                                        fontSize: 11,
                                        fontWeight: FontWeight.bold,
                                        color: AppTheme.warningText,
                                      ),
                                    ),
                                  ),
                                ),
                                Text(
                                  isBlocked
                                      ? 'Lỗi — cần sửa & gửi lại'
                                      : isFailed
                                      ? 'Lỗi tạm thời — chờ thử lại'
                                      : 'Đang chờ đồng bộ',
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.w700,
                                    color: isFailed
                                        ? AppTheme.dangerText
                                        : AppTheme.textMuted,
                                  ),
                                ),
                                if (draft.attempts > 0)
                                  Text(
                                    'Đã thử ${draft.attempts} lần',
                                    style: AppTheme.tabularNums(
                                      const TextStyle(
                                        fontSize: 11,
                                        color: AppTheme.textMuted,
                                      ),
                                    ),
                                  ),
                              ],
                            ),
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
                                      maxLines: 3,
                                      overflow: TextOverflow.ellipsis,
                                    ),
                                  ),
                                ],
                              ),
                            ],
                            if (widget.onSelectDraft != null) ...[
                              const SizedBox(height: 6),
                              Align(
                                alignment: Alignment.centerRight,
                                child: TextButton.icon(
                                  style: TextButton.styleFrom(
                                    minimumSize: const Size(48, 48),
                                    padding: const EdgeInsets.symmetric(
                                      horizontal: 8,
                                    ),
                                  ),
                                  icon: const Icon(
                                    Icons.edit_note,
                                    size: 16,
                                    color: AppTheme.brandPrimary,
                                  ),
                                  label: const Text(
                                    'Sửa',
                                    style: TextStyle(
                                      fontSize: 12,
                                      color: AppTheme.brandPrimary,
                                      fontWeight: FontWeight.bold,
                                    ),
                                  ),
                                  onPressed: () {
                                    widget.onSelectDraft!(draft);
                                    if (Navigator.of(context).canPop()) {
                                      Navigator.of(context).pop();
                                    }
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
          if (drafts.isNotEmpty && readError == null)
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                border: Border(top: BorderSide(color: AppTheme.slate200)),
              ),
              child: SafeArea(
                top: false,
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
                          : 'ĐỒNG BỘ TẤT CẢ ($pendingCount BIÊN BẢN)',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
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
