import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../../../core/theme/app_theme.dart';
import '../../../../core/utils/currency_formatter.dart';
import '../../data/merchant_repository.dart';
import '../../domain/merchant_models.dart';

/// Bottom sheet hiển thị mã VietQR Napas 247 cho hóa đơn điện nước hoặc kỳ thuê.
class VietQrPaymentSheet extends ConsumerStatefulWidget {
  const VietQrPaymentSheet({
    super.key,
    required this.invoiceType,
    required this.invoiceId,
    this.qrResult,
    this.subtitle,
    this.onRefreshParent,
  });

  final String invoiceType;
  final int invoiceId;
  final MerchantBillQrResult? qrResult;
  final String? subtitle;
  final VoidCallback? onRefreshParent;

  @override
  ConsumerState<VietQrPaymentSheet> createState() => _VietQrPaymentSheetState();
}

class _VietQrPaymentSheetState extends ConsumerState<VietQrPaymentSheet> {
  bool _isLoading = true;
  bool _isPaidDetected = false;
  String? _errorMessage;
  MerchantBillQrResult? _qrResult;
  Timer? _pollTimer;

  String get _subtitle => widget.subtitle ?? '';

  @override
  void initState() {
    super.initState();
    if (widget.qrResult != null) {
      _qrResult = widget.qrResult;
      _isLoading = false;
      _startStatusPolling();
    } else {
      _fetchQr();
    }
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  void _startStatusPolling() {
    _pollTimer?.cancel();
    if (widget.invoiceId <= 0) return;

    _pollTimer = Timer.periodic(const Duration(seconds: 3), (_) async {
      if (!mounted || _isPaidDetected) return;
      try {
        final detail = await ref
            .read(merchantRepositoryProvider)
            .fetchInvoiceDetail(
              invoiceType: widget.invoiceType,
              invoiceId: widget.invoiceId,
            );
        if (!mounted || _isPaidDetected) return;
        if (detail.status == 'paid') {
          _pollTimer?.cancel();
          setState(() => _isPaidDetected = true);
          widget.onRefreshParent?.call();
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Đã ghi nhận thanh toán VietQR thành công!'),
              backgroundColor: AppTheme.brandPrimary,
            ),
          );
          await Future<void>.delayed(const Duration(milliseconds: 900));
          if (mounted) Navigator.of(context).pop();
        }
      } catch (_) {
        // Giữ polling im lặng khi mạng chập chờn.
      }
    });
  }

  Future<void> _fetchQr() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final repo = ref.read(merchantRepositoryProvider);
      final res = widget.invoiceType == 'utility'
          ? await repo.generateBillPaymentQr(widget.invoiceId)
          : await repo.generateRentScheduleQr(widget.invoiceId);
      if (!mounted) return;
      setState(() {
        _qrResult = res;
        _isLoading = false;
      });
      _startStatusPolling();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = e.toString();
      });
    }
  }

  void _copyToClipboard(String text, String label) {
    Clipboard.setData(ClipboardData(text: text));
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text('Đã sao chép $label: $text')));
  }

  @override
  Widget build(BuildContext context) {
    final qr = _qrResult?.vietqr;
    final amountText = qr == null
        ? ''
        : qr.amountFormatted.isNotEmpty
        ? qr.amountFormatted
        : CurrencyFormatter.formatVnd(qr.amount.toDouble());

    final bottomInset = MediaQuery.viewInsetsOf(context).bottom;
    final maxSheetHeight = MediaQuery.sizeOf(context).height * 0.92;

    return Padding(
      padding: EdgeInsets.only(bottom: bottomInset),
      child: Container(
        constraints: BoxConstraints(maxHeight: maxSheetHeight),
        decoration: const BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.vertical(
            top: Radius.circular(AppTheme.radiusSheet),
          ),
        ),
        child: SafeArea(
          top: false,
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: AppTheme.slate300,
                    borderRadius: BorderRadius.circular(AppTheme.radiusPill),
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    const Icon(
                      Icons.qr_code_2,
                      color: AppTheme.brandPrimary,
                      size: 28,
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Thanh Toán VietQR Napas 247',
                            style: TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 16,
                            ),
                          ),
                          if (_subtitle.isNotEmpty)
                            Text(
                              _subtitle,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 12,
                                color: AppTheme.textMuted,
                              ),
                            ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.close),
                      tooltip: 'Đóng bảng thanh toán VietQR',
                      onPressed: () => Navigator.of(context).pop(),
                    ),
                  ],
                ),
                const Divider(height: 20),
                if (_isLoading)
                  const Padding(
                    padding: EdgeInsets.all(32),
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (_errorMessage != null)
                  Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      children: [
                        const Icon(
                          Icons.error_outline,
                          size: 40,
                          color: AppTheme.dangerText,
                        ),
                        const SizedBox(height: 10),
                        Text(
                          _errorMessage!,
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: AppTheme.dangerText),
                        ),
                        const SizedBox(height: 12),
                        ElevatedButton(
                          onPressed: _fetchQr,
                          child: const Text('Thử lại'),
                        ),
                      ],
                    ),
                  )
                else if (qr != null) ...[
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: AppTheme.cardBorder),
                      boxShadow: AppTheme.cardShadow,
                    ),
                    child: Column(
                      children: [
                        Semantics(
                          image: true,
                          excludeSemantics: true,
                          label:
                              'Mã VietQR thanh toán hóa đơn ${_qrResult!.referenceCode}',
                          child: Image.network(
                            qr.qrImageUrl,
                            width: 220,
                            height: 220,
                            fit: BoxFit.contain,
                            errorBuilder: (context, error, stackTrace) {
                              if (qr.emvcoPayload.isNotEmpty) {
                                return QrImageView(
                                  data: qr.emvcoPayload,
                                  version: QrVersions.auto,
                                  size: 210,
                                  backgroundColor: Colors.white,
                                );
                              }
                              return Container(
                                width: 200,
                                height: 200,
                                color: AppTheme.slate100,
                                child: const Center(
                                  child: Text(
                                    'Không tải được ảnh VietQR trực tiếp',
                                    textAlign: TextAlign.center,
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
                        const SizedBox(height: 6),
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              _isPaidDetected ? Icons.check_circle : Icons.sync,
                              size: 14,
                              color: _isPaidDetected
                                  ? AppTheme.brandPrimary
                                  : AppTheme.textMuted,
                            ),
                            const SizedBox(width: 6),
                            Flexible(
                              child: Text(
                                _isPaidDetected
                                    ? 'Đã nhận thanh toán!'
                                    : 'Đang chờ xác nhận giao dịch (tự động 3s)...',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w600,
                                  color: _isPaidDetected
                                      ? AppTheme.brandPrimary
                                      : AppTheme.textMuted,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          amountText,
                          style: AppTheme.tabularNums(
                            const TextStyle(
                              fontSize: 22,
                              fontWeight: FontWeight.w900,
                              color: AppTheme.brandPrimary,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: AppTheme.slate50,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: AppTheme.cardBorder),
                    ),
                    child: Column(
                      children: [
                        _buildCopyRow(
                          label: 'Tài khoản thụ hưởng',
                          value: '${qr.accountNo} (${qr.bankId})',
                          copyText: qr.accountNo,
                        ),
                        const Divider(height: 14),
                        _buildCopyRow(
                          label: 'Tên người nhận',
                          value: qr.accountName,
                          copyText: qr.accountName,
                        ),
                        const Divider(height: 14),
                        _buildCopyRow(
                          label: 'Nội dung chuyển khoản',
                          value: qr.transferSyntax,
                          copyText: qr.transferSyntax,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Mở ứng dụng Ngân hàng của bạn và quét mã QR ở trên để hoàn tất thanh toán tức thời.',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      style: FilledButton.styleFrom(
                        backgroundColor: AppTheme.brandPrimary,
                      ),
                      onPressed: () {
                        Navigator.of(context).pop();
                        widget.onRefreshParent?.call();
                      },
                      icon: const Icon(Icons.sync, size: 18),
                      label: const Text(
                        'Đã chuyển khoản • Cập nhật trạng thái',
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildCopyRow({
    required String label,
    required String value,
    required String copyText,
  }) {
    return Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
              ),
              Text(
                value,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.darkSlate,
                ),
              ),
            ],
          ),
        ),
        Tooltip(
          message: 'Sao chép $label',
          child: InkWell(
            onTap: () => _copyToClipboard(copyText, label),
            borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
            child: ConstrainedBox(
              constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: const [
                    Icon(Icons.copy, size: 14, color: AppTheme.brandPrimary),
                    SizedBox(width: 4),
                    Text(
                      'Sao chép',
                      style: TextStyle(
                        color: AppTheme.brandPrimary,
                        fontSize: 12,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
