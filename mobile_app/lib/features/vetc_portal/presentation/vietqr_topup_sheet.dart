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
  required VoidCallback onTopupCompleted,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    backgroundColor: Colors.white,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(
        top: Radius.circular(AppTheme.radiusSheet),
      ),
    ),
    builder: (ctx) => _VietQrTopupSheet(
      wallet: wallet,
      isAuthenticated: isAuthenticated,
      onTopupCompleted: onTopupCompleted,
    ),
  );
}

class _VietQrTopupSheet extends ConsumerStatefulWidget {
  const _VietQrTopupSheet({
    required this.wallet,
    required this.isAuthenticated,
    required this.onTopupCompleted,
  });

  final VetcWallet wallet;
  final bool isAuthenticated;
  final VoidCallback onTopupCompleted;

  @override
  ConsumerState<_VietQrTopupSheet> createState() => _VietQrTopupSheetState();
}

class _VietQrTopupSheetState extends ConsumerState<_VietQrTopupSheet>
    with WidgetsBindingObserver {
  static const String _pollFailureMessage =
      'Chưa kiểm tra được trạng thái đơn nạp. Đang thử lại...';

  static const List<int> _presetAmounts = [
    100000,
    200000,
    500000,
    1000000,
    2000000,
    5000000,
  ];

  late int _selectedAmount;
  late TextEditingController _amountController;
  VietQrPayload? _qrPayload;
  bool _isGenerating = false;
  bool _isSimulating = false;
  bool _isPaid = false;
  String? _errorMessage;
  String? _successMessage;
  bool _needsReview = false;

  Timer? _pollTimer;
  Timer? _countdownTimer;
  Timer? _autoCloseTimer;
  int _secondsLeft = 300;
  bool _isCheckingStatus = false;
  bool _isExpired = false;
  int _trackingGeneration = 0;
  int _consecutivePollFailures = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _selectedAmount = 500000;
    _amountController = TextEditingController(text: _selectedAmount.toString());
    _generateQr(_selectedAmount);
  }

  int _remainingSeconds(VietQrPayload qr) {
    final expiresAt = qr.expiresAt;
    if (expiresAt == null) return 300;
    return expiresAt
        .difference(DateTime.now().toUtc())
        .inSeconds
        .clamp(0, 3600)
        .toInt();
  }

  void _startCountdown(VietQrPayload qr) {
    _countdownTimer?.cancel();
    _secondsLeft = _remainingSeconds(qr);
    _isExpired = false;
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted || _isPaid || _needsReview || _isExpired) return;
      if (_secondsLeft <= 1) {
        _countdownTimer?.cancel();
        if (mounted) setState(() => _secondsLeft = 0);
        // Hết giờ hiển thị chỉ là tín hiệu hỏi lại server. Trạng thái hết hạn
        // thật do trạng thái đơn nạp trên server quyết định.
        _checkTopupStatus();
      } else {
        setState(() => _secondsLeft--);
      }
    });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _trackingGeneration++;
    _autoCloseTimer?.cancel();
    _pollTimer?.cancel();
    _countdownTimer?.cancel();
    _amountController.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _resumePollingIfPending();
    } else if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.hidden ||
        state == AppLifecycleState.paused ||
        state == AppLifecycleState.detached) {
      // Ứng dụng rời foreground: dừng timer để không poll ngầm.
      _pollTimer?.cancel();
    }
  }

  void _resumePollingIfPending() {
    final qr = _qrPayload;
    if (!mounted ||
        _isGenerating ||
        _isPaid ||
        _isExpired ||
        _needsReview ||
        qr == null ||
        qr.topupCode == null ||
        qr.topupCode!.isEmpty) {
      return;
    }
    // Resume: poll ngay nếu đơn còn pending (in-flight guard vẫn được giữ).
    _startPolling(resetFailures: false);
  }

  void _startPolling({bool resetFailures = true}) {
    _pollTimer?.cancel();
    if (resetFailures) {
      _consecutivePollFailures = 0;
    }
    _pollTimer = Timer.periodic(
      const Duration(milliseconds: 2500),
      (_) => _checkTopupStatus(),
    );
    _checkTopupStatus();
  }

  Future<void> _checkTopupStatus() async {
    final qr = _qrPayload;
    final topupCode = qr?.topupCode;
    if (!mounted ||
        _isPaid ||
        _isCheckingStatus ||
        _isExpired ||
        _needsReview ||
        qr == null ||
        topupCode == null ||
        topupCode.isEmpty) {
      return;
    }
    final generation = _trackingGeneration;
    _isCheckingStatus = true;
    try {
      final status = await ref
          .read(vetcRepositoryProvider)
          .pollTopupOrder(topupCode);
      if (!mounted || generation != _trackingGeneration || _isPaid) return;
      final hadPollFailure = _consecutivePollFailures > 0;
      _consecutivePollFailures = 0;
      if (hadPollFailure && _errorMessage == _pollFailureMessage) {
        setState(() => _errorMessage = null);
      }

      if (status.isPaid) {
        _pollTimer?.cancel();
        _countdownTimer?.cancel();
        HapticFeedback.heavyImpact();
        final balance = status.walletBalance;
        final balanceText = balance == null
            ? ''
            : ' Số dư hiện tại: ${CurrencyFormatter.formatVnd(balance)}.';
        setState(() {
          _isPaid = true;
          _successMessage =
              'Ví đã được cộng ${CurrencyFormatter.formatVnd(status.amount)}!'
              '$balanceText Mã đơn: ${status.topupCode}.';
        });
        widget.onTopupCompleted();

        _autoCloseTimer?.cancel();
        _autoCloseTimer = Timer(const Duration(milliseconds: 1800), () {
          if (mounted && Navigator.canPop(context)) {
            Navigator.of(context).pop();
          }
        });
        return;
      }

      if (status.isExpired) {
        _pollTimer?.cancel();
        _countdownTimer?.cancel();
        setState(() {
          _secondsLeft = 0;
          _isExpired = true;
          _errorMessage = 'Mã VietQR đã hết hạn. Vui lòng tạo mã mới.';
        });
        return;
      }

      if (status.needsReview) {
        _pollTimer?.cancel();
        _countdownTimer?.cancel();
        setState(() {
          _needsReview = true;
          _errorMessage =
              'Giao dịch của đơn nạp này đang được đối soát. '
              'Vui lòng không chuyển thêm và liên hệ trực ban.';
        });
        return;
      }

      if (status.isPending && status.expiresAt != null && mounted) {
        setState(() {
          _secondsLeft = status.expiresAt!
              .difference(DateTime.now().toUtc())
              .inSeconds
              .clamp(0, 3600)
              .toInt();
        });
      }
    } catch (_) {
      // Lỗi mạng tạm thời không được coi là đã thanh toán hay hết hạn.
      _consecutivePollFailures++;
      if (mounted && _consecutivePollFailures >= 3) {
        setState(() {
          _errorMessage = _pollFailureMessage;
        });
      }
    } finally {
      // Chỉ generation hiện tại mới được mở lại in-flight guard; request của
      // generation cũ hoàn tất muộn không được phá cờ của request mới.
      if (generation == _trackingGeneration) {
        _isCheckingStatus = false;
      }
    }
  }

  Future<void> _generateQr(int amount) async {
    if (amount < 10000) {
      setState(() => _errorMessage = 'Số tiền nạp tối thiểu là 10.000 VNĐ.');
      return;
    }

    _pollTimer?.cancel();
    _countdownTimer?.cancel();
    _autoCloseTimer?.cancel();
    _trackingGeneration++;
    _isCheckingStatus = false;
    setState(() {
      _isGenerating = true;
      _errorMessage = null;
      _successMessage = null;
      _isPaid = false;
      _isExpired = false;
      _needsReview = false;
      _qrPayload = null;
      _consecutivePollFailures = 0;
      _selectedAmount = amount;
      _amountController.text = amount.toString();
    });

    try {
      final qr = await ref
          .read(vetcRepositoryProvider)
          .generateTopupQr(
            isAuthenticated: widget.isAuthenticated,
            walletId: widget.wallet.id,
            walletCode: widget.wallet.walletCode,
            amount: amount,
          );
      if (!mounted) return;
      if (qr.topupCode == null || qr.topupCode!.isEmpty) {
        setState(() {
          _isGenerating = false;
          _errorMessage = 'Máy chủ chưa trả về mã đơn nạp. Vui lòng thử lại.';
        });
        return;
      }
      setState(() {
        _qrPayload = qr;
        _isGenerating = false;
        _secondsLeft = _remainingSeconds(qr);
      });
      _startCountdown(qr);
      _startPolling();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isGenerating = false;
        _errorMessage = e is ApiException
            ? e.message
            : 'Không tạo được mã VietQR.';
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
      await ref
          .read(vetcRepositoryProvider)
          .simulateBankTransfer(content: qr.transferSyntax, amount: qr.amount);
      await _checkTopupStatus();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMessage = e is ApiException
            ? e.message
            : 'Giả lập chuyển khoản thất bại.';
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
                  color: AppTheme.slate300,
                  borderRadius: BorderRadius.circular(AppTheme.radiusPill),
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
                  child: const Icon(
                    Icons.qr_code_scanner,
                    color: AppTheme.brandEmerald,
                    size: 22,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Nạp quỹ VietQR • ${widget.wallet.walletCode}',
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.darkSlate,
                        ),
                      ),
                      const Text(
                        'VietQR Động Napas 247 • Tự động ghi nhận 24/7',
                        style: TextStyle(
                          fontSize: 11,
                          color: AppTheme.textMuted,
                        ),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  onPressed: () => Navigator.of(context).pop(),
                  tooltip: 'Đóng bảng nạp quỹ',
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
        color: AppTheme.brandPrimaryLight,
        borderRadius: BorderRadius.circular(AppTheme.radiusCard),
        border: Border.all(color: AppTheme.brandEmerald.withAlpha(70)),
      ),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: const BoxDecoration(
              color: Colors.white,
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.check_circle,
              color: AppTheme.brandEmerald,
              size: 48,
            ),
          ),
          const SizedBox(height: 14),
          const Text(
            'Nạp quỹ VietQR thành công!',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w800,
              color: AppTheme.brandPrimaryDark,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _successMessage ?? '',
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 13,
              color: AppTheme.brandPrimary,
              height: 1.4,
              fontFeatures: [FontFeature.tabularFigures()],
            ),
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
            decoration: BoxDecoration(
              color: AppTheme.brandPrimaryLight,
              borderRadius: BorderRadius.circular(AppTheme.radiusPill),
            ),
            child: const Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                SizedBox(
                  width: 12,
                  height: 12,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: AppTheme.brandPrimary,
                  ),
                ),
                SizedBox(width: 6),
                Flexible(
                  child: Text(
                    'Đang tự động hoàn tất...',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.brandPrimary,
                    ),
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
          style: TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w600,
            color: AppTheme.darkSlate,
          ),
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
              label: Text(
                CurrencyFormatter.formatVnd(amt),
                style: AppTheme.tabularNums(),
              ),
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
                        _amountController.text.replaceAll(
                          RegExp(r'[^0-9]'),
                          '',
                        ),
                      );
                      if (parsed != null) {
                        _generateQr(parsed);
                      } else {
                        setState(() => _errorMessage = 'Số tiền không hợp lệ.');
                      }
                    },
              child: const Text(
                'Tạo QR',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
            ),
          ],
        ),
        if (_errorMessage != null && qr != null) ...[
          const SizedBox(height: 10),
          Text(
            _errorMessage!,
            style: const TextStyle(color: AppTheme.dangerText, fontSize: 13),
          ),
        ],
        const SizedBox(height: 14),
        if (_isExpired || _needsReview)
          _buildTerminalCard()
        else if (_isGenerating)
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
        else if (qr == null)
          _buildQrErrorCard()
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
                            color: AppTheme.brandPrimary,
                            borderRadius: AppTheme.roundedSmall,
                          ),
                          child: Text(
                            qr.bankName.isNotEmpty ? qr.bankName : 'VietQR',
                            style: const TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.bold,
                              fontSize: 10,
                            ),
                          ),
                        ),
                        const SizedBox(width: 6),
                        const Text(
                          'VietQR Napas247',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.textMuted,
                          ),
                        ),
                      ],
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: _secondsLeft < 60
                            ? AppTheme.brandDanger.withAlpha(30)
                            : AppTheme.brandAmber.withAlpha(30),
                        borderRadius: AppTheme.roundedSmall,
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.timer_outlined,
                            size: 12,
                            color: _secondsLeft < 60
                                ? AppTheme.brandDanger
                                : AppTheme.warningText,
                          ),
                          const SizedBox(width: 4),
                          Text(
                            _formatCountdown(_secondsLeft),
                            style: CurrencyFormatter.tabularStyle(
                              TextStyle(
                                color: _secondsLeft < 60
                                    ? AppTheme.dangerText
                                    : AppTheme.warningText,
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
                  child: Semantics(
                    image: true,
                    excludeSemantics: true,
                    label:
                        'Mã VietQR thanh toán ${CurrencyFormatter.formatVnd(qr.amount)} cho ${qr.transferSyntax}',
                    child: QrImageView(
                      data: qr.emvCoPayload.isNotEmpty
                          ? qr.emvCoPayload
                          : qr.transferSyntax,
                      size: 190,
                      backgroundColor: Colors.white,
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  CurrencyFormatter.formatVnd(qr.amount),
                  style: AppTheme.tabularNums(
                    const TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.w900,
                      color: AppTheme.brandPrimary,
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                const Divider(height: 16),
                _buildCopyRow('Ngân hàng', qr.bankName),
                _buildCopyRow(
                  'Số tài khoản',
                  qr.accountNo,
                  copyValue: qr.accountNo,
                ),
                _buildCopyRow('Chủ tài khoản', qr.accountName),
                _buildCopyRow(
                  'Nội dung CK',
                  qr.transferSyntax,
                  copyValue: qr.transferSyntax,
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: AppTheme.brandPrimaryLight,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.brandEmerald.withAlpha(70)),
            ),
            child: const Row(
              children: [
                SizedBox(
                  width: 14,
                  height: 14,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: AppTheme.brandEmerald,
                  ),
                ),
                SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Hệ thống đang tự động kiểm tra trạng thái đơn nạp...',
                    style: TextStyle(
                      fontSize: 12,
                      color: AppTheme.brandPrimaryDark,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
          ),
          if (EnvConfig.showDevTools) ...[
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: _isSimulating ? null : _simulateTransfer,
              style: OutlinedButton.styleFrom(
                foregroundColor: AppTheme.brandPrimary,
                side: const BorderSide(color: AppTheme.cardBorder),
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
                _isSimulating
                    ? 'Đang gửi webhook ngân hàng...'
                    : '⚡ Test Giả lập tiền về (Dev)',
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),
            ),
          ],
        ],
      ],
    );
  }

  Widget _buildQrErrorCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppTheme.dangerBg,
        borderRadius: BorderRadius.circular(AppTheme.radiusCard),
        border: Border.all(color: AppTheme.dangerText.withAlpha(80)),
      ),
      child: Column(
        children: [
          const Icon(
            Icons.error_outline,
            size: 40,
            color: AppTheme.dangerText,
          ),
          const SizedBox(height: 10),
          const Text(
            'Không tạo được mã VietQR',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w800,
              color: AppTheme.darkSlate,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            _errorMessage ?? 'Vui lòng kiểm tra kết nối và thử lại.',
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 12,
              color: AppTheme.slate600,
              height: 1.4,
            ),
          ),
          const SizedBox(height: 14),
          FilledButton.icon(
            onPressed: _isGenerating
                ? null
                : () => _generateQr(_selectedAmount),
            icon: const Icon(Icons.refresh),
            label: const Text('Thử lại'),
          ),
        ],
      ),
    );
  }

  Widget _buildTerminalCard() {
    final review = _needsReview;
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: review ? AppTheme.warningBg : AppTheme.slate100,
        borderRadius: BorderRadius.circular(AppTheme.radiusCard),
        border: Border.all(
          color: review ? AppTheme.warningText : AppTheme.cardBorder,
        ),
      ),
      child: Column(
        children: [
          Icon(
            review ? Icons.support_agent : Icons.timer_off_outlined,
            size: 40,
            color: review ? AppTheme.warningText : AppTheme.slate600,
          ),
          const SizedBox(height: 10),
          Text(
            review ? 'Giao dịch cần đối soát' : 'Mã VietQR đã hết hạn',
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w800,
              color: AppTheme.darkSlate,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            review
                ? 'Vui lòng không chuyển thêm tiền cho đến khi trực ban xác nhận.'
                : 'Mã cũ không còn được hệ thống chấp nhận. Hãy tạo mã mới để nạp quỹ.',
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 12,
              color: AppTheme.slate600,
              height: 1.4,
            ),
          ),
          const SizedBox(height: 14),
          FilledButton.icon(
            onPressed: review
                ? () => Navigator.of(context).pop()
                : (_isGenerating ? null : () => _generateQr(_selectedAmount)),
            icon: Icon(review ? Icons.close : Icons.refresh),
            label: Text(review ? 'Đóng' : 'Tạo mã mới'),
          ),
        ],
      ),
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
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
            ),
          ),
          Expanded(
            child: Text(
              value,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: AppTheme.darkSlate,
              ),
            ),
          ),
          if (copyValue != null)
            Tooltip(
              message: 'Sao chép $label',
              child: InkWell(
                borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                onTap: () => _copy(label, copyValue),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(
                    minWidth: 48,
                    minHeight: 48,
                  ),
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimary.withAlpha(20),
                      borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                    ),
                    child: const Center(
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.copy,
                            size: 12,
                            color: AppTheme.brandPrimary,
                          ),
                          SizedBox(width: 4),
                          Text(
                            'Chép',
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.brandPrimary,
                            ),
                          ),
                        ],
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
