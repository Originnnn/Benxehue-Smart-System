import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/merchant_repository.dart';
import '../domain/merchant_models.dart';
import 'widgets/viet_qr_payment_sheet.dart';

class InvoiceVatDetailScreen extends StatefulWidget {
  const InvoiceVatDetailScreen({
    super.key,
    this.invoiceType,
    this.invoiceId,
    this.invoiceNumber = '--',
    this.lookupCode = '--',
    this.issueDate = '--',
    this.dueDate = '--',
    this.kioskCode = 'Kiosk',
    this.merchantName = 'Chủ Kiosk',
    this.totalAmount = 0,
    this.isPaid = false,
    this.lineItems,
    this.contractCode,
    this.customerTaxId,
    this.receiptUrl,
  });

  final String? invoiceType;
  final int? invoiceId;
  final String invoiceNumber;
  final String lookupCode;
  final String issueDate;
  final String dueDate;
  final String kioskCode;
  final String merchantName;
  final double totalAmount;
  final bool isPaid;
  final List<MerchantInvoiceLineItem>? lineItems;
  final String? contractCode;
  final String? customerTaxId;
  final String? receiptUrl;

  @override
  State<InvoiceVatDetailScreen> createState() => _InvoiceVatDetailScreenState();
}

class _InvoiceVatDetailScreenState extends State<InvoiceVatDetailScreen> {
  static const String _missingInvoiceInfoMessage =
      'Thiếu thông tin chứng từ. Vui lòng mở lại từ thông báo hoặc danh sách hóa đơn.';

  MerchantInvoiceDetail? _detail;
  bool _isLoading = false;
  String? _errorMessage;
  bool _isExportingPdf = false;
  bool _isOpeningPayment = false;
  bool _hasNoInvoices = false;
  bool _missingInvoiceInfo = false;
  String? _activeType;
  int? _activeId;
  List<({String type, int id, String code, String label})> _availableInvoices =
      const [];

  /// Chứng từ được dựng sẵn từ màn hình khác (hợp đồng, hóa đơn truyền tay)
  /// thì không gọi API danh sách/chi tiết — tránh hiển thị nhầm 0đ.
  bool get _hasPrefilledInvoice =>
      widget.lineItems != null ||
      widget.invoiceNumber != '--' ||
      widget.totalAmount != 0 ||
      widget.isPaid;

  @override
  void initState() {
    super.initState();
    _activeType = widget.invoiceType;
    _activeId = widget.invoiceId;
    final hasExplicitInvoice =
        widget.invoiceType != null || widget.invoiceId != null;
    if (hasExplicitInvoice) {
      if (widget.invoiceType == null ||
          widget.invoiceType!.trim().isEmpty ||
          widget.invoiceId == null ||
          widget.invoiceId! <= 0) {
        // Deep link thiếu id/type: báo lỗi thay vì âm thầm mở list.first.
        _missingInvoiceInfo = true;
        _errorMessage = _missingInvoiceInfoMessage;
      } else {
        _isLoading = true;
        Future.microtask(_loadInvoiceDetail);
      }
    } else if (!_hasPrefilledInvoice) {
      _isLoading = true;
      Future.microtask(_loadLatestMerchantInvoice);
    }
  }

  Future<void> _loadLatestMerchantInvoice() async {
    try {
      final repo = ProviderScope.containerOf(
        context,
        listen: false,
      ).read(merchantRepositoryProvider);
      if (!mounted) return;
      setState(() {
        _isLoading = true;
        _errorMessage = null;
        _hasNoInvoices = false;
      });

      final bills = await repo.fetchUtilityBills();
      final schedules = await repo.fetchRentSchedules();
      final list = <({String type, int id, String code, String label})>[
        ...bills.map(
          (b) => (
            type: 'utility',
            id: b.id,
            code: b.referenceCode,
            label: 'Điện nước ${b.billingMonth} (${b.kioskCode})',
          ),
        ),
        ...schedules.map(
          (s) => (
            type: 'rent',
            id: s.id,
            code: '${s.contractCode}-K${s.id}',
            label: 'Tiền thuê ${s.dueDateFormatted} (${s.kioskCode})',
          ),
        ),
      ];

      if (!mounted) return;
      setState(() => _availableInvoices = list);

      if (list.isNotEmpty) {
        _activeType = list.first.type;
        _activeId = list.first.id;
        await _loadInvoiceDetail();
      } else {
        setState(() {
          _isLoading = false;
          _hasNoInvoices = true;
          _detail = null;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _errorMessage = e.toString();
        });
      }
    }
  }

  Future<void> _loadInvoiceDetail() async {
    if (_activeType == null || _activeId == null) return;
    try {
      final repo = ProviderScope.containerOf(
        context,
        listen: false,
      ).read(merchantRepositoryProvider);
      if (!mounted) return;
      setState(() {
        _isLoading = true;
        _errorMessage = null;
        _hasNoInvoices = false;
      });
      final fetched = await repo.fetchInvoiceDetail(
        invoiceType: _activeType!,
        invoiceId: _activeId!,
      );
      if (!mounted) return;
      setState(() {
        _detail = fetched;
        _isLoading = false;
        _errorMessage = null;
      });
    } catch (e) {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _errorMessage = e.toString();
        });
      }
    }
  }

  Future<void> _downloadAndSharePdf() async {
    if (_activeType == null || _activeId == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Chưa có chứng từ cụ thể để xuất PDF.')),
      );
      return;
    }
    setState(() => _isExportingPdf = true);
    try {
      final repo = ProviderScope.containerOf(
        context,
        listen: false,
      ).read(merchantRepositoryProvider);
      final bytes = await repo.downloadInvoicePdfBytes(
        invoiceType: _activeType!,
        invoiceId: _activeId!,
      );
      final tempDir = await getTemporaryDirectory();
      final safeCode = _invoiceNumber.replaceAll(
        RegExp(r'[^A-Za-z0-9\-_]'),
        '_',
      );
      final file = File('${tempDir.path}/ChungTu_$safeCode.pdf');
      await file.writeAsBytes(bytes, flush: true);

      if (!mounted) return;
      setState(() => _isExportingPdf = false);
      await SharePlus.instance.share(
        ShareParams(
          files: [XFile(file.path)],
          text: 'Chứng từ điện tử Bến xe Huế - $_invoiceNumber',
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isExportingPdf = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Không xuất được PDF: $e'),
          backgroundColor: AppTheme.dangerText,
        ),
      );
    }
  }

  Future<void> _callHotline() async {
    final uri = Uri(scheme: 'tel', path: '02343813226');
    if (await canLaunchUrl(uri)) {
      await launchUrl(uri);
    } else if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Hotline Bến xe Huế: 0234.3813.226')),
      );
    }
  }

  Future<void> _copyInvoiceNumberFallback() async {
    await Clipboard.setData(ClipboardData(text: _invoiceNumber));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          'Vui lòng thanh toán hóa đơn $_invoiceNumber tại màn hình Hóa đơn & Nộp cước.',
        ),
      ),
    );
  }

  Future<void> _openVietQrPayment() async {
    final type = _activeType;
    final id = _activeId;
    if (type == null || id == null || (type != 'utility' && type != 'rent')) {
      await _copyInvoiceNumberFallback();
      return;
    }

    if (_isOpeningPayment) return;
    setState(() => _isOpeningPayment = true);
    try {
      final repo = ProviderScope.containerOf(
        context,
        listen: false,
      ).read(merchantRepositoryProvider);
      final MerchantBillQrResult qrResult;
      if (type == 'utility') {
        qrResult = await repo.generateBillPaymentQr(id);
      } else {
        qrResult = await repo.generateRentScheduleQr(id);
      }
      if (!mounted) return;
      setState(() => _isOpeningPayment = false);
      await showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        backgroundColor: Colors.transparent,
        builder: (ctx) => VietQrPaymentSheet(
          invoiceType: type,
          invoiceId: id,
          qrResult: qrResult,
          subtitle: '$_invoiceNumber • $_kioskLabel',
          onRefreshParent: _loadInvoiceDetail,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isOpeningPayment = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Không tạo được mã VietQR: $e'),
          backgroundColor: AppTheme.dangerText,
        ),
      );
    }
  }

  String get _invoiceNumber => _detail?.invoiceCode.isNotEmpty == true
      ? _detail!.invoiceCode
      : widget.invoiceNumber;
  String get _lookupCode =>
      widget.lookupCode != '--' ? widget.lookupCode : 'EINV-$_invoiceNumber';
  String get _issueDate => _detail?.issueDate.isNotEmpty == true
      ? _detail!.issueDate
      : widget.issueDate;
  String get _dueDate =>
      _detail?.dueDate.isNotEmpty == true ? _detail!.dueDate : widget.dueDate;
  String get _kioskLabel => _detail != null
      ? '${_detail!.kioskCode} - ${_detail!.kioskName}'
      : widget.kioskCode;
  String get _merchantName => _detail?.customerName.isNotEmpty == true
      ? _detail!.customerName
      : widget.merchantName;
  double get _totalAmount =>
      _detail != null ? _detail!.totalAmount : widget.totalAmount;
  bool get _isPaid =>
      _detail != null ? _detail!.status == 'paid' : widget.isPaid;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: _buildAppBar(),
      body: _buildBody(),
    );
  }

  PreferredSizeWidget _buildAppBar() {
    return AppBar(
      title: const Text('Hóa Đơn Điện Tử VAT'),
      actions: [
        IconButton(
          tooltip: 'Sao chép liên kết',
          icon: const Icon(Icons.share_outlined),
          onPressed: () {
            final url = _detail?.receiptUrl ?? widget.receiptUrl ?? _lookupCode;
            Clipboard.setData(ClipboardData(text: url));
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Đã sao chép thông tin tra cứu hóa đơn: $url'),
              ),
            );
          },
        ),
      ],
    );
  }

  Widget _buildBody() {
    if (_missingInvoiceInfo) {
      return _buildStatusState(
        icon: Icons.receipt_long_outlined,
        title: 'Thiếu thông tin chứng từ',
        message: _missingInvoiceInfoMessage,
        actionLabel: 'Quay lại',
        actionIcon: Icons.arrow_back,
        onAction: () => Navigator.of(context).maybePop(),
      );
    }
    if (_isLoading && _detail == null && !_hasPrefilledInvoice) {
      return _buildLoadingState();
    }
    if (_hasNoInvoices) {
      return _buildStatusState(
        icon: Icons.receipt_long_outlined,
        title: 'Chưa có hóa đơn nào',
        message: 'Hiện tại chưa có hóa đơn điện nước hoặc kỳ thuê nào để xem.',
        actionLabel: 'Tải lại',
        onAction: _loadLatestMerchantInvoice,
      );
    }
    if (_errorMessage != null && _detail == null && !_hasPrefilledInvoice) {
      return _buildStatusState(
        icon: Icons.error_outline,
        iconColor: AppTheme.dangerText,
        title: 'Không tải được chi tiết hóa đơn',
        message: _errorMessage!,
        actionLabel: 'Thử lại',
        onAction: _retryCurrentInvoice,
      );
    }
    return _buildInvoiceBody();
  }

  void _retryCurrentInvoice() {
    if (_activeType != null && _activeId != null) {
      _loadInvoiceDetail();
    } else {
      _loadLatestMerchantInvoice();
    }
  }

  Widget _buildLoadingState() {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircularProgressIndicator(color: AppTheme.brandPrimary),
            SizedBox(height: 12),
            Text('Đang tải chứng từ...'),
          ],
        ),
      ),
    );
  }

  Widget _buildStatusState({
    required IconData icon,
    required String title,
    required String message,
    required String actionLabel,
    required VoidCallback onAction,
    Color? iconColor,
    IconData actionIcon = Icons.refresh,
  }) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Container(
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(AppTheme.radiusCard),
            border: Border.all(color: AppTheme.cardBorder),
          ),
          child: Column(
            children: [
              Icon(icon, size: 44, color: iconColor ?? AppTheme.textMuted),
              const SizedBox(height: 12),
              Text(
                title,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w800,
                  color: AppTheme.darkSlate,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                message,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 12.5,
                  color: AppTheme.textMuted,
                  height: 1.4,
                ),
              ),
              const SizedBox(height: 16),
              OutlinedButton.icon(
                onPressed: onAction,
                icon: Icon(actionIcon, size: 18),
                label: Text(actionLabel),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildInvoiceBody() {
    final items =
        _detail?.items ??
        widget.lineItems ??
        [
          MerchantInvoiceLineItem(
            title: 'Khoản thu mặt bằng / dịch vụ $_kioskLabel',
            detail: 'Kỳ hóa đơn: $_issueDate',
            amount: _totalAmount,
          ),
        ];

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
          if (_isLoading)
            const Padding(
              padding: EdgeInsets.only(bottom: 12),
              child: LinearProgressIndicator(color: AppTheme.brandPrimary),
            ),
          if (_errorMessage != null) ...[
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppTheme.dangerBg,
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                border: Border.all(color: AppTheme.dangerText.withAlpha(80)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Không tải được chi tiết hóa đơn: $_errorMessage',
                    style: const TextStyle(color: AppTheme.dangerText),
                  ),
                  Align(
                    alignment: Alignment.centerRight,
                    child: TextButton.icon(
                      onPressed: () {
                        if (_activeType != null && _activeId != null) {
                          _loadInvoiceDetail();
                        } else {
                          _loadLatestMerchantInvoice();
                        }
                      },
                      icon: const Icon(Icons.refresh, size: 18),
                      label: const Text('Thử lại'),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
          ],
          if (_availableInvoices.length > 1) ...[
            DropdownButtonFormField<String>(
              initialValue: '$_activeType:$_activeId',
              decoration: const InputDecoration(
                labelText: 'Chọn chứng từ cần xem',
                border: OutlineInputBorder(),
                isDense: true,
              ),
              items: _availableInvoices
                  .map(
                    (inv) => DropdownMenuItem(
                      value: '${inv.type}:${inv.id}',
                      child: Text(
                        '${inv.code} • ${inv.label}',
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  )
                  .toList(),
              onChanged: (val) {
                if (val == null) return;
                final parts = val.split(':');
                if (parts.length == 2) {
                  _activeType = parts[0];
                  _activeId = int.tryParse(parts[1]);
                  _loadInvoiceDetail();
                }
              },
            ),
            const SizedBox(height: 12),
          ],
          // Header Status Badge
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: _isPaid
                    ? [AppTheme.brandEmerald, AppTheme.brandPrimaryDark]
                    : [AppTheme.brandPrimary, AppTheme.brandPrimaryDark],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(AppTheme.radiusCard),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 8,
                  runSpacing: 6,
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 4,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white24,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        'Số HĐ: $_invoiceNumber',
                        style: const TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.bold,
                          fontSize: 13,
                        ),
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 4,
                      ),
                      decoration: BoxDecoration(
                        color: _isPaid ? Colors.white : AppTheme.brandAmber,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        _isPaid ? 'ĐÃ THANH TOÁN' : 'CHỜ THANH TOÁN',
                        style: TextStyle(
                          color: _isPaid ? AppTheme.brandPrimary : Colors.black,
                          fontWeight: FontWeight.bold,
                          fontSize: 11,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                const Text(
                  'TỔNG TIỀN THANH TOÁN',
                  style: TextStyle(color: Colors.white, fontSize: 11),
                ),
                const SizedBox(height: 4),
                Text(
                  CurrencyFormatter.formatVnd(_totalAmount),
                  style: AppTheme.tabularNums(
                    const TextStyle(
                      color: Colors.white,
                      fontSize: 28,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  'Hạn thanh toán: $_dueDate • Mã tra cứu CQT: $_lookupCode',
                  style: const TextStyle(color: Colors.white, fontSize: 11),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Parties Details Card
          Card(
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
              side: const BorderSide(color: AppTheme.cardBorder),
            ),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'ĐƠN VỊ PHÁT HÀNH',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.textMuted,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'CÔNG TY CỔ PHẦN BẾN XE HUẾ',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
                  ),
                  const Text(
                    'Đ/c: 97 An Dương Vương, TP. Huế • ĐT: 0234.3813.226',
                    style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                  ),
                  const Divider(height: 24),
                  const Text(
                    'KHÁCH HÀNG / TIỂU THƯƠNG',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.textMuted,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '$_merchantName - $_kioskLabel',
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  Text(
                    'CCCD/MST: ${_detail?.customerCccd ?? widget.customerTaxId ?? "--"} • Hợp đồng: ${_detail?.contractCode ?? widget.contractCode ?? "--"}',
                    style: const TextStyle(
                      fontSize: 12,
                      color: AppTheme.textMuted,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),

          // Itemized Breakdown
          Card(
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
              side: const BorderSide(color: AppTheme.cardBorder),
            ),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'CHI TIẾT DỊCH VỤ & CHỈ SỐ TIÊU THỤ',
                    style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
                  ),
                  const Divider(height: 20),
                  ...items.asMap().entries.map((entry) {
                    final item = entry.value;
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: _buildLineItem(
                        title: '${entry.key + 1}. ${item.title}',
                        detail: item.detail,
                        amount:
                            '${CurrencyFormatter.formatVnd(item.amount).replaceAll(' VNĐ', '')} đ',
                      ),
                    );
                  }),
                  const Divider(height: 16),
                  Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'TỔNG CỘNG TIỀN THANH TOÁN:',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 13,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        CurrencyFormatter.formatVnd(_totalAmount),
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            color: AppTheme.brandPrimary,
                            fontWeight: FontWeight.w900,
                            fontSize: 16,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 20),

          // Digital signature status
          Semantics(
            label: 'Chứng từ điện tử đã được xác thực chữ ký số',
            child: Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppTheme.brandPrimaryLight,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppTheme.brandEmerald, width: 1.5),
              ),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimaryLight,
                      shape: BoxShape.circle,
                      border: Border.all(
                        color: AppTheme.brandPrimary,
                        width: 2,
                      ),
                    ),
                    child: const Icon(
                      Icons.verified_rounded,
                      color: AppTheme.brandPrimaryDark,
                      size: 30,
                    ),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'CHỨNG TỪ ĐIỆN TỬ BẾN XE HUẾ',
                          style: TextStyle(
                            fontWeight: FontWeight.w900,
                            fontSize: 13,
                            color: AppTheme.brandPrimaryDark,
                            letterSpacing: 0.3,
                          ),
                        ),
                        const SizedBox(height: 2),
                        const Text(
                          'Đơn vị phát hành: CÔNG TY CỔ PHẦN BẾN XE HUẾ',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            color: AppTheme.brandPrimaryDark,
                          ),
                        ),
                        Text(
                          'Ngày lập: $_issueDate • Mã: $_invoiceNumber',
                          style: const TextStyle(
                            fontSize: 10.5,
                            color: AppTheme.brandPrimaryDark,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 20),

          if (!_isPaid) ...[
            FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: AppTheme.brandPrimary,
                padding: const EdgeInsets.symmetric(vertical: 14),
              ),
              onPressed: _isOpeningPayment ? null : _openVietQrPayment,
              icon: _isOpeningPayment
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Icon(Icons.qr_code),
              label: Text(
                _isOpeningPayment
                    ? 'Đang tạo mã VietQR...'
                    : 'Thanh toán VietQR Ngay',
              ),
            ),
            const SizedBox(height: 10),
          ],

          Tooltip(
            message: 'Tải và chia sẻ chứng từ VAT dạng PDF',
            child: FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: AppTheme.brandPrimary,
                padding: const EdgeInsets.symmetric(vertical: 13),
              ),
              onPressed: _isExportingPdf ? null : _downloadAndSharePdf,
              icon: _isExportingPdf
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Icon(Icons.picture_as_pdf_outlined),
              label: Text(
                _isExportingPdf
                    ? 'Đang tạo tệp PDF...'
                    : 'Tải & Chia sẻ Chứng Từ PDF',
              ),
            ),
          ),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(
              padding: const EdgeInsets.symmetric(vertical: 12),
              side: const BorderSide(color: AppTheme.cardBorder),
            ),
            onPressed: _callHotline,
            icon: const Icon(
              Icons.phone_in_talk_outlined,
              color: AppTheme.brandPrimary,
            ),
            label: const Text(
              'Gọi Hotline Kế Toán (0234.3813.226)',
              style: TextStyle(
                color: AppTheme.darkSlate,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          const SizedBox(height: 20),
        ],
    );
  }

  Widget _buildLineItem({
    required String title,
    required String detail,
    required String amount,
  }) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontWeight: FontWeight.w700,
                  fontSize: 13,
                  color: AppTheme.darkSlate,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                detail,
                style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
              ),
            ],
          ),
        ),
        const SizedBox(width: 12),
        Flexible(
          child: Text(
            amount,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.end,
            style: AppTheme.tabularNums(
              const TextStyle(
                fontWeight: FontWeight.w700,
                fontSize: 13,
                color: AppTheme.darkSlate,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
