import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/enum_labels.dart';
import '../../../core/utils/shimmer_loading.dart';
import '../data/merchant_repository.dart';
import '../domain/merchant_models.dart';
import 'invoice_vat_detail_screen.dart';
import 'merchant_bills_screen.dart';
import 'merchant_violations_screen.dart';

class MyKiosksScreen extends ConsumerStatefulWidget {
  const MyKiosksScreen({super.key});

  @override
  ConsumerState<MyKiosksScreen> createState() => _MyKiosksScreenState();
}

class _MyKiosksScreenState extends ConsumerState<MyKiosksScreen> {
  bool _isLoading = true;
  String? _errorMessage;
  List<MerchantKiosk> _kiosks = const [];

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final overview = await ref
          .read(merchantRepositoryProvider)
          .fetchOverview();
      if (!mounted) return;
      setState(() {
        _kiosks = overview.kiosks;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = e.toString();
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Mặt Bằng & Kiosk Của Tôi'),
        actions: [
          IconButton(
            tooltip: 'Làm mới',
            icon: const Icon(Icons.refresh),
            onPressed: _loadData,
          ),
        ],
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: 3,
        itemBuilder: (context, index) => const AppSkeletonCard(height: 260),
      );
    }

    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.error_outline,
                size: 48,
                color: AppTheme.dangerText,
              ),
              const SizedBox(height: 12),
              Text(
                _errorMessage!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: AppTheme.dangerText),
              ),
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: _loadData,
                icon: const Icon(Icons.refresh),
                label: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      );
    }

    if (_kiosks.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.storefront_outlined,
                size: 64,
                color: AppTheme.slate500,
              ),
              SizedBox(height: 12),
              Text(
                'Bạn chưa có hợp đồng thuê Kiosk nào đang có hiệu lực.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 15, color: AppTheme.slate500),
              ),
            ],
          ),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadData,
      child: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: _kiosks.length,
        itemBuilder: (context, index) {
          final kiosk = _kiosks[index];
          return _buildKioskCard(kiosk);
        },
      ),
    );
  }

  Widget _buildKioskCard(MerchantKiosk kiosk) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: AppTheme.roundedCard,
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: AppTheme.cardShadow,
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Kiosk Header Card with Gradient Photo/Brand Placeholder
            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
              decoration: BoxDecoration(
                gradient: AppTheme.headerBannerGradient,
                borderRadius: BorderRadius.circular(16),
                boxShadow: [
                  BoxShadow(
                    color: AppTheme.brandPrimary.withAlpha(50),
                    blurRadius: 8,
                    offset: const Offset(0, 3),
                  ),
                ],
              ),
              child: Column(
                children: [
                  const Icon(
                    Icons.storefront_rounded,
                    size: 36,
                    color: AppTheme.brandPrimaryLight,
                  ),
                  const SizedBox(height: 6),
                  Text(
                    kiosk.kioskName.toUpperCase(),
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.w800,
                      fontSize: 14.5,
                      letterSpacing: 0.5,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Mã mặt bằng: ${kiosk.kioskCode.isNotEmpty ? kiosk.kioskCode : "--"}',
                    style: const TextStyle(
                      color: AppTheme.brandPrimaryLight,
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Specifications rows
            _buildSpecRow('Diện tích:', '${kiosk.area.toStringAsFixed(1)} m²'),
            const SizedBox(height: 6),
            _buildSpecRow(
              'Ngành hàng:',
              kiosk.description?.isNotEmpty == true
                  ? kiosk.description!
                  : 'Kinh doanh thương mại',
            ),
            const SizedBox(height: 6),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Trạng thái:',
                  style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                ),
                Semantics(
                  label:
                      'Trạng thái hợp đồng: ${EnumLabels.contractStatus(kiosk.contractStatus)}',
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 2.5,
                    ),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimaryLight,
                      borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                      border: Border.all(color: AppTheme.brandEmerald),
                    ),
                    child: Text(
                      EnumLabels.contractStatus(kiosk.contractStatus),
                      style: const TextStyle(
                        color: AppTheme.brandPrimaryDark,
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const Divider(height: 24),

            // Contract Progress computed dynamically from startDate & endDate
            Builder(
              builder: (context) {
                final progress = _computeContractProgress(
                  kiosk.startDate,
                  kiosk.endDate,
                );
                return Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppTheme.slate50,
                    borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                    border: Border.all(color: AppTheme.slate200),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Text(
                              'Hợp đồng: ${kiosk.contractCode.isNotEmpty ? kiosk.contractCode : "--"}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w800,
                                color: AppTheme.darkSlate,
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Text(
                            progress.remainingLabel,
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.brandPrimary,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                        child: LinearProgressIndicator(
                          value: progress.ratio,
                          minHeight: 6,
                          backgroundColor: AppTheme.slate200,
                          valueColor: const AlwaysStoppedAnimation<Color>(
                            AppTheme.brandEmerald,
                          ),
                        ),
                      ),
                      const SizedBox(height: 6),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Flexible(
                            child: Text(
                              'Bắt đầu: ${kiosk.startDate ?? "--"}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: AppTheme.tabularNums(
                                const TextStyle(
                                  fontSize: 11,
                                  color: AppTheme.textMuted,
                                ),
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Flexible(
                            child: Text(
                              'Hết hạn: ${kiosk.endDate ?? "--"}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              textAlign: TextAlign.end,
                              style: AppTheme.tabularNums(
                                const TextStyle(
                                  fontSize: 11,
                                  color: AppTheme.textMuted,
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                      const Divider(height: 18),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          const Expanded(
                            child: Text(
                              'Giá thuê niêm yết:',
                              style: TextStyle(
                                fontSize: 11.5,
                                color: AppTheme.textMuted,
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Flexible(
                            child: Text(
                              '${CurrencyFormatter.formatVnd(kiosk.price)}/tháng',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              textAlign: TextAlign.end,
                              style: AppTheme.tabularNums(
                                const TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w800,
                                  color: AppTheme.darkSlate,
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          const Expanded(
                            child: Text(
                              'Tiền cọc bảo đảm:',
                              style: TextStyle(
                                fontSize: 11.5,
                                color: AppTheme.textMuted,
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Flexible(
                            child: Text(
                              kiosk.depositAmount > 0
                                  ? '${CurrencyFormatter.formatVnd(kiosk.depositAmount)} (Đã ký quỹ)'
                                  : 'Chưa ký quỹ',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              textAlign: TextAlign.end,
                              style: AppTheme.tabularNums(
                                const TextStyle(
                                  fontSize: 11.5,
                                  fontWeight: FontWeight.w700,
                                  color: AppTheme.darkSlate,
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                );
              },
            ),
            const SizedBox(height: 12),

            // Contract Summary Badges (Real Metadata instead of fake hardcoded neighbors)
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                border: Border.all(color: AppTheme.slate200),
              ),
              child: Row(
                children: [
                  _buildFloorSlot(kiosk.kioskCode, 'Mã Kiosk ★', true),
                  const SizedBox(width: 6),
                  _buildFloorSlot(
                    '${kiosk.area.toStringAsFixed(0)} m²',
                    'Diện tích',
                    false,
                  ),
                  const SizedBox(width: 6),
                  _buildFloorSlot(
                    EnumLabels.kioskStatus(kiosk.kioskStatus ?? 'rented'),
                    'Tình trạng',
                    false,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Contract Action Buttons Grid
            Row(
              children: [
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) =>
                              MerchantBillsScreen(kioskId: kiosk.kioskId),
                        ),
                      );
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.brandAmber,
                      foregroundColor: AppTheme.darkSlate,
                      padding: const EdgeInsets.symmetric(vertical: 10),
                      elevation: 1,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    icon: const Icon(Icons.receipt_long, size: 16),
                    label: const Text(
                      'Hóa đơn & Nộp cước',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => InvoiceVatDetailScreen(
                            invoiceNumber: kiosk.contractCode,
                            lookupCode: 'HD-${kiosk.contractCode}',
                            issueDate: kiosk.startDate ?? '--',
                            dueDate: kiosk.endDate ?? '--',
                            kioskCode:
                                '${kiosk.kioskCode} - ${kiosk.kioskName}',
                            contractCode: kiosk.contractCode,
                            totalAmount: kiosk.price,
                            isPaid: true,
                            lineItems: [
                              MerchantInvoiceLineItem(
                                title: 'Tiền thuê mặt bằng ${kiosk.kioskCode}',
                                detail:
                                    'Diện tích ${kiosk.area.toStringAsFixed(1)} m² • Theo hợp đồng ${kiosk.contractCode}',
                                amount: kiosk.price,
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                    style: OutlinedButton.styleFrom(
                      side: const BorderSide(color: AppTheme.slate300),
                      padding: const EdgeInsets.symmetric(vertical: 10),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    icon: const Icon(
                      Icons.verified,
                      size: 16,
                      color: AppTheme.brandPrimary,
                    ),
                    label: const Text(
                      'HĐĐT VAT',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                        color: AppTheme.darkSlate,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => const MerchantViolationsScreen(),
                        ),
                      );
                    },
                    style: OutlinedButton.styleFrom(
                      backgroundColor: AppTheme.dangerBg,
                      side: BorderSide(
                        color: AppTheme.dangerText.withAlpha(70),
                      ),
                      padding: const EdgeInsets.symmetric(vertical: 10),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    icon: const Icon(
                      Icons.gavel,
                      size: 15,
                      color: AppTheme.dangerText,
                    ),
                    label: const Text(
                      'Biên bản vi phạm',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.dangerText,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: () => _openRenewalDialog(kiosk),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.brandPrimary,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 10),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    icon: const Icon(Icons.update, size: 16),
                    label: const Text(
                      'Xin gia hạn HĐ',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  ({double ratio, String remainingLabel}) _computeContractProgress(
    String? startStr,
    String? endStr,
  ) {
    final start = startStr != null ? DateTime.tryParse(startStr) : null;
    final end = endStr != null ? DateTime.tryParse(endStr) : null;
    if (start == null || end == null || !end.isAfter(start)) {
      return (ratio: 0.0, remainingLabel: 'Đang hiệu lực');
    }
    final now = DateTime.now();
    final totalDays = end.difference(start).inDays;
    final elapsedDays = now.difference(start).inDays.clamp(0, totalDays);
    final remainingDays = end.difference(now).inDays;
    final monthsLeft = (remainingDays / 30).ceil();
    final label = remainingDays <= 0
        ? 'Đã hết hạn'
        : (monthsLeft >= 1
              ? 'Còn $monthsLeft tháng'
              : 'Còn $remainingDays ngày');
    return (
      ratio: totalDays > 0 ? elapsedDays / totalDays : 0.0,
      remainingLabel: label,
    );
  }

  Future<void> _openRenewalDialog(MerchantKiosk kiosk) async {
    int selectedMonths = 12;
    final notesCtrl = TextEditingController();
    bool isSending = false;

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          scrollable: true,
          title: Text('Xin gia hạn ${kiosk.kioskCode}'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Hợp đồng hiện tại: ${kiosk.contractCode}',
                style: const TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<int>(
                initialValue: selectedMonths,
                decoration: const InputDecoration(
                  labelText: 'Thời gian đề nghị gia hạn',
                  border: OutlineInputBorder(),
                ),
                items: const [
                  DropdownMenuItem(value: 6, child: Text('6 tháng')),
                  DropdownMenuItem(value: 12, child: Text('12 tháng (1 năm)')),
                  DropdownMenuItem(value: 24, child: Text('24 tháng (2 năm)')),
                  DropdownMenuItem(value: 36, child: Text('36 tháng (3 năm)')),
                ],
                onChanged: (v) =>
                    setDialogState(() => selectedMonths = v ?? 12),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: notesCtrl,
                maxLines: 2,
                decoration: const InputDecoration(
                  labelText: 'Ghi chú / Đề xuất thêm',
                  border: OutlineInputBorder(),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: isSending ? null : () => Navigator.of(ctx).pop(),
              child: const Text('Hủy'),
            ),
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AppTheme.brandPrimary,
              ),
              onPressed: isSending
                  ? null
                  : () async {
                      setDialogState(() => isSending = true);
                      try {
                        final msg = await ref
                            .read(merchantRepositoryProvider)
                            .requestContractRenewal(
                              contractId: kiosk.contractId,
                              durationMonths: selectedMonths,
                              notes: notesCtrl.text,
                            );
                        if (!ctx.mounted) return;
                        Navigator.of(ctx).pop();
                        if (mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text(msg),
                              backgroundColor: AppTheme.brandPrimary,
                            ),
                          );
                        }
                      } catch (e) {
                        setDialogState(() => isSending = false);
                        if (ctx.mounted) {
                          ScaffoldMessenger.of(ctx).showSnackBar(
                            SnackBar(
                              content: Text(e.toString()),
                              backgroundColor: AppTheme.dangerText,
                            ),
                          );
                        }
                      }
                    },
              child: Text(isSending ? 'Đang gửi...' : 'Gửi yêu cầu'),
            ),
          ],
        ),
      ),
    );
    notesCtrl.dispose();
  }

  Widget _buildSpecRow(String label, String value) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Expanded(
          child: Text(
            label,
            style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
          ),
        ),
        const SizedBox(width: 8),
        Flexible(
          child: Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.end,
            style: AppTheme.tabularNums(
              const TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w700,
                color: AppTheme.darkSlate,
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildFloorSlot(String code, String label, bool isCurrent) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 2),
        decoration: BoxDecoration(
          color: isCurrent ? AppTheme.brandPrimary : Colors.white,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: isCurrent ? AppTheme.brandPrimaryDark : AppTheme.slate300,
            width: isCurrent ? 1.5 : 1,
          ),
          boxShadow: isCurrent
              ? [
                  BoxShadow(
                    color: AppTheme.darkSlate.withAlpha(20),
                    blurRadius: 4,
                    offset: const Offset(0, 1),
                  ),
                ]
              : null,
        ),
        child: Column(
          children: [
            Text(
              code,
              style: TextStyle(
                fontWeight: FontWeight.w900,
                fontSize: 12,
                color: isCurrent ? Colors.white : AppTheme.darkSlate,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                fontSize: 9,
                fontWeight: isCurrent ? FontWeight.bold : FontWeight.normal,
                color: isCurrent
                    ? Colors.white.withAlpha(235)
                    : AppTheme.textMuted,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
