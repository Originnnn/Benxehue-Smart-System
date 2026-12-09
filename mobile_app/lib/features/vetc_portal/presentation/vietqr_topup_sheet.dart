import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../../core/config/env_config.dart';
import '../../../core/network/api_client.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/shimmer_loading.dart';
import '../data/vetc_repository.dart';
import '../domain/vetc_models.dart';

Future<void> showVietQrTopupSheet({
  required BuildContext context,
  required VetcWallet wallet,
  required bool isAuthenticated,
  String? plateNumber,
  VietQrPayload? initialQr,
  required VoidCallback onTopupCompleted,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    backgroundColor: Colors.white,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(AppTheme.radiusSheet)),
    ),
    builder: (ctx) => _VietQrTopupSheet(
      wallet: wallet,
      isAuthenticated: isAuthenticated,
      plateNumber: plateNumber,
      initialQr: initialQr,
      onTopupCompleted: onTopupCompleted,
    ),
  );
}

class _VietQrTopupSheet extends ConsumerStatefulWidget {
  const _VietQrTopupSheet({
    required this.wallet,
    required this.isAuthenticated,
    required this.onTopupCompleted,
    this.plateNumber,
    this.initialQr,
  });

  final VetcWallet wallet;
  final bool isAuthenticated;
  final String? plateNumber;
  final VietQrPayload? initialQr;
  final VoidCallback onTopupCompleted;

  @override
  ConsumerState<_VietQrTopupSheet> createState() => _VietQrTopupSheetState();
}

class _VietQrTopupSheetState extends ConsumerState<_VietQrTopupSheet> {
  static const List<int> _presetAmounts = [100000, 200000, 500000, 1000000, 2000000, 5000000];

  late int _selectedAmount;
  late TextEditingController _amountController;
  VietQrPayload? _qrPayload;
  bool _isGenerating = false;
  bool _isSimulating = false;
  bool _isPaid = false;
  String? _errorMessage;
  String? _successMessage;

  Timer? _pollTimer;
  Timer? _countdownTimer;
  Timer? _autoCloseTimer;
  int _secondsLeft = 300; // 5 minutes countdown
  late double _initialBalance;
  int? _initialLatestTxId;
  bool _baselineFetched = false;

  @override
  void initState() {
    super.initState();
    _selectedAmount = widget.initialQr?.amount ?? 500000;
    _amountController = TextEditingController(text: _selectedAmount.toString());
    _qrPayload = widget.initialQr;
    _initialBalance = widget.wallet.balance;

    _startCountdown();
    _initBaselineAndStartPolling();
    if (_qrPayload == null) {
      _generateQr(_selectedAmount);
    }
  }

  void _startCountdown() {
    _countdownTimer?.cancel();
    _secondsLeft = 300;
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted) return;
      if (_secondsLeft > 0) {
        setState(() => _secondsLeft--);
      } else {
        _countdownTimer?.cancel();
      }
    });
  }

  @override
  void dispose() {
    _autoCloseTimer?.cancel();
    _pollTimer?.cancel();
    _countdownTimer?.cancel();
    _amountController.dispose();
    super.dispose();
  }

  Future<void> _initBaselineAndStartPolling() async {
    try {
      final baseline = await ref.read(vetcRepositoryProvider).pollWalletStatus(widget.wallet.walletCode);
      if (!mounted) return;
      if (!_isPaid && !_isSimulating && (baseline.balance - _initialBalance).abs() < 0.01) {
        _initialBalance = baseline.balance;
        _initialLatestTxId = baseline.latestTransactionId;
        _baselineFetched = true;
      }
    } catch (_) {
      // Keep wallet initial balance fallback if baseline poll fails once.
    }

    if (!mounted || _isPaid) return;
    _pollTimer = Timer.periodic(const Duration(milliseconds: 2500), (_) => _checkWalletStatus());
  }

  Future<void> _checkWalletStatus() async {
    if (!mounted || _isPaid) return;

    try {
      final status = await ref.read(vetcRepositoryProvider).pollWalletStatus(widget.wallet.walletCode);
      if (!mounted) return;

      final balanceChanged = (status.balance - _initialBalance).abs() > 0.01;
      final txChanged = _baselineFetched &&
          status.latestTransactionId != null &&
          status.latestTransactionId != _initialLatestTxId;

      if (balanceChanged || txChanged) {
        _pollTimer?.cancel();
        _countdownTimer?.cancel();
        HapticFeedback.heavyImpact();
        final addedAmount = status.balance - _initialBalance;
        setState(() {
          _isPaid = true;
          _successMessage = addedAmount > 0
              ? 'Ví đã được cộng ${CurrencyFormatter.formatVnd(addedAmount)}! Số dư hiện tại: ${CurrencyFormatter.formatVnd(status.balance)}.'
              : 'Giao dịch đã được ghi nhận vào ví ${status.walletCode}!';
        });
        widget.onTopupCompleted();

        // Tự động đóng sheet sau 1.8 giây hoàn tất vòng lặp trải nghiệm
        _autoCloseTimer?.cancel();
        _autoCloseTimer = Timer(const Duration(milliseconds: 1800), () {
          if (mounted && Navigator.canPop(context)) {
            Navigator.of(context).pop();
          }
        });
      }
    } catch (_) {
      // Ignore transient polling failures cleanly while user keeps QR open.
    }
  }

  Future<void> _generateQr(int amount) async {
    if (amount < 10000) {
      setState(() => _errorMessage = 'Số tiền nạp tối thiểu là 10.000 VNĐ.');
      return;
    }

    setState(() {
      _isGenerating = true;
      _errorMessage = null;
      _selectedAmount = amount;
      _amountController.text = amount.toString();
    });

    try {
      final qr = await ref.read(vetcRepositoryProvider).generateTopupQr(
            isAuthenticated: widget.isAuthenticated,
            walletId: widget.wallet.id,
            walletCode: widget.wallet.walletCode,
            plateNumber: widget.plateNumber,
            amount: amount,
          );
      if (!mounted) return;
      setState(() {
        _qrPayload = qr;
        _isGenerating = false;
      });
      _startCountdown();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isGenerating = false;
        _errorMessage = e is ApiException ? e.message : 'Không tạo được mã VietQR.';
      });
    }
  }

  Future<void> _simulateTransfer() async {
    final qr = _qrPayload;
    if (qr == null) return;

    setState(() {
      _isSimulating = true;
      _errorMessage = null;
    });

    try {
      await ref.read(vetcRepositoryProvider).simulateBankTransfer(
            content: qr.transferSyntax,
            amount: qr.amount,
          );
      await _checkWalletStatus();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMessage = e is ApiException ? e.message : 'Giả lập chuyển khoản thất bại.';
      });
    } finally {
      if (mounted) {
        setState(() => _isSimulating = false);
      }
    }
  }

  void _copy(String label, String text) {
    HapticFeedback.selectionClick();
    Clipboard.setData(ClipboardData(text: text));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Đã sao chép $label: $text'),
        duration: const Duration(seconds: 2),
      ),
    );
  }

  String _formatCountdown(int seconds) {
    final m = (seconds ~/ 60).toString().padLeft(2, '0');
    final s = (seconds % 60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  @override
  Widget build(BuildContext context) {
    final bottomInset = MediaQuery.of(context).viewInsets.bottom;

    return Padding(
      padding: EdgeInsets.fromLTRB(20, 14, 20, 20 + bottomInset),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Center(
              child: Container(
                width: 44,
                height: 4,
                decoration: BoxDecoration(
                  color: const Color(0xFFCBD5E1),
                  borderRadius: BorderRadius.circular(999),
                ),
              ),
            ),
            const SizedBox(height: 14),
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(6),
                  decoration: BoxDecoration(
                    color: AppTheme.brandEmerald.withAlpha(25),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: const Icon(Icons.qr_code_scanner, color: AppTheme.brandEmerald, size: 22),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Nạp quỹ VietQR • ${widget.wallet.walletCode}',
                        style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: AppTheme.darkSlate),
                      ),
                      const Text(
                        'VietQR Động Napas 247 • Tự động ghi nhận 24/7',
                        style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close, color: AppTheme.textMuted),
                ),
              ],
            ),
            const SizedBox(height: 12),
            if (_isPaid) _buildSuccessCard() else _buildTopupBody(),
          ],
        ),
      ),
    );
  }

  Widget _buildSuccessCard() {
    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: const Color(0xFFECFDF5),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: const Color(0xFFA7F3D0)),
      ),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: const BoxDecoration(
              color: Colors.white,
              shape: BoxShape.circle,
            ),
            child: const Icon(Icons.check_circle, color: AppTheme.brandEmerald, size: 48),
          ),
          const SizedBox(height: 14),
          const Text(
            'Nạp quỹ VietQR thành công!',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w800,
              color: Color(0xFF065F46),
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _successMessage ?? '',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 13, color: Color(0xFF047857), height: 1.4),
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
            decoration: BoxDecoration(
              color: const Color(0xFFD1FAE5),
              borderRadius: BorderRadius.circular(20),
            ),
            child: const Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                SizedBox(
                  width: 12,
                  height: 12,
                  child: CircularProgressIndicator(strokeWidth: 2, color: Color(0xFF047857)),
                ),
                SizedBox(width: 6),
                Flexible(
                  child: Text(
                    'Đang tự động hoàn tất...',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF047857)),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          FilledButton.icon(
            style: FilledButton.styleFrom(
              backgroundColor: AppTheme.brandPrimary,
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
              minimumSize: const Size(double.infinity, 48),
            ),
            onPressed: () => Navigator.of(context).pop(),
            icon: const Icon(Icons.arrow_back),
            label: const Text('Quay lại Thẻ VETC ngay'),
          ),
        ],
      ),
    );
  }

  Widget _buildTopupBody() {
    final qr = _qrPayload;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Chọn nhanh mệnh giá nạp:',
          style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: AppTheme.darkSlate),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: _presetAmounts.map((amt) {
            final selected = amt == _selectedAmount;
            return ChoiceChip(
              selectedColor: AppTheme.brandPrimary,
              labelStyle: TextStyle(
                color: selected ? Colors.white : AppTheme.darkSlate,
                fontWeight: selected ? FontWeight.bold : FontWeight.w500,
                fontSize: 12,
              ),
              label: Text(CurrencyFormatter.formatVnd(amt)),
              selected: selected,
              onSelected: _isGenerating ? null : (_) => _generateQr(amt),
            );
          }).toList(),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _amountController,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Hoặc nhập số tiền khác',
                  hintText: '500000',
                  isDense: true,
                ),
              ),
            ),
            const SizedBox(width: 8),
            FilledButton.tonal(
              style: FilledButton.styleFrom(
                backgroundColor: AppTheme.brandEmerald.withAlpha(30),
                foregroundColor: AppTheme.brandPrimary,
              ),
              onPressed: _isGenerating
                  ? null
                  : () {
                      final parsed = int.tryParse(
                        _amountController.text.replaceAll(RegExp(r'[^0-9]'), ''),
                      );
                      if (parsed != null) {
                        _generateQr(parsed);
                      } else {
                        setState(() => _errorMessage = 'Số tiền không hợp lệ.');
                      }
                    },
              child: const Text('Tạo QR', style: TextStyle(fontWeight: FontWeight.bold)),
            ),
          ],
        ),
        if (_errorMessage != null) ...[
          const SizedBox(height: 10),
          Text(
            _errorMessage!,
            style: const TextStyle(color: AppTheme.brandDanger, fontSize: 13),
          ),
        ],
        const SizedBox(height: 14),
        if (_isGenerating || qr == null)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 24),
            child: AppShimmer(
              child: Container(
                height: 320,
                decoration: BoxDecoration(
                  color: AppTheme.slate100,
                  borderRadius: AppTheme.roundedCard,
                ),
              ),
            ),
          )
        else ...[
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: AppTheme.roundedCard,
              border: Border.all(color: AppTheme.cardBorder),
              boxShadow: AppTheme.cardShadow,
            ),
            child: Column(
              children: [
                // Bank & Napas Header
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Container(
                          padding: const EdgeInsets.all(4),
                          decoration: BoxDecoration(
                            color: const Color(0xFF003B71),
                            borderRadius: AppTheme.roundedSmall,
                          ),
                          child: const Text('VietinBank', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 10)),
                        ),
                        const SizedBox(width: 6),
                        const Text('VietQR Napas247', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.textMuted)),
                      ],
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                      decoration: BoxDecoration(
                        color: _secondsLeft < 60 ? AppTheme.brandDanger.withAlpha(30) : AppTheme.brandAmber.withAlpha(30),
                        borderRadius: AppTheme.roundedSmall,
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.timer_outlined, size: 12, color: _secondsLeft < 60 ? AppTheme.brandDanger : AppTheme.brandAmber),
                          const SizedBox(width: 4),
                          Text(
                            _formatCountdown(_secondsLeft),
                            style: CurrencyFormatter.tabularStyle(
                              TextStyle(
                                color: _secondsLeft < 60 ? AppTheme.brandDanger : Colors.orange.shade900,
                                fontSize: 11,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // Scannable QR Image
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.cardBorder, width: 1.5),
                  ),
                  child: QrImageView(
                    data: qr.emvCoPayload.isNotEmpty ? qr.emvCoPayload : qr.transferSyntax,
                    size: 190,
                    backgroundColor: Colors.white,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  CurrencyFormatter.formatVnd(qr.amount),
                  style: const TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.w900,
                    color: AppTheme.brandPrimary,
                  ),
                ),
                const SizedBox(height: 10),
                const Divider(height: 16),
                _buildCopyRow('Ngân hàng', qr.bankName),
                _buildCopyRow('Số tài khoản', qr.accountNo, copyValue: qr.accountNo),
                _buildCopyRow('Chủ tài khoản', qr.accountName),
                _buildCopyRow('Nội dung CK', qr.transferSyntax, copyValue: qr.transferSyntax),
              ],
            ),
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: const Color(0xFFF0FDF4),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0xFFBBF7D0)),
            ),
            child: const Row(
              children: [
                SizedBox(
                  width: 14,
                  height: 14,
                  child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.brandEmerald),
                ),
                SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Hệ thống đang tự động kiểm tra số dư mỗi 3 giây...',
                    style: TextStyle(fontSize: 12, color: Color(0xFF166534), fontWeight: FontWeight.w600),
                  ),
                ),
              ],
            ),
          ),
          if (EnvConfig.enableDevTools) ...[
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: _isSimulating ? null : _simulateTransfer,
              style: OutlinedButton.styleFrom(
                foregroundColor: const Color(0xFF7C3AED),
                side: const BorderSide(color: Color(0xFFC4B5FD)),
                padding: const EdgeInsets.symmetric(vertical: 12),
              ),
              icon: _isSimulating
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.flash_on),
              label: Text(
                _isSimulating ? 'Đang gửi webhook ngân hàng...' : '⚡ Test Giả lập tiền về (Dev)',
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),
            ),
          ],
        ],
      ],
    );
  }

  Widget _buildCopyRow(String label, String value, {String? copyValue}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          SizedBox(
            width: 96,
            child: Text(
              label,
              style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: AppTheme.darkSlate),
            ),
          ),
          if (copyValue != null)
            InkWell(
              borderRadius: BorderRadius.circular(6),
              onTap: () => _copy(label, copyValue),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: AppTheme.brandPrimary.withAlpha(20),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.copy, size: 12, color: AppTheme.brandPrimary),
                    SizedBox(width: 4),
                    Text('Chép', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.brandPrimary)),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}
