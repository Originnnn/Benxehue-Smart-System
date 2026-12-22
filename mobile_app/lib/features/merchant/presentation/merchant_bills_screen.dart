import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/merchant_repository.dart';
import '../domain/merchant_models.dart';
import 'invoice_vat_detail_screen.dart';
import 'widgets/viet_qr_payment_sheet.dart';

/// Định dạng kỳ hóa đơn ngắn gọn hiển thị trong badge (VD: "2026-12" hoặc "12/2026" -> "T12").
String formatBillingMonthShort(String billingMonth) {
  final normalized = billingMonth.trim();
  if (normalized.isEmpty) return '--';

  final iso = RegExp(
    r'^(\d{4})[-/](\d{1,2})(?:[-/]\d{1,2})?$',
  ).firstMatch(normalized);
  if (iso != null) {
    final month = int.tryParse(iso.group(2)!);
    if (month != null && month >= 1 && month <= 12) {
      return 'T$month';
    }
  }

  final vn = RegExp(r'^(\d{1,2})[-/](\d{4})$').firstMatch(normalized);
  if (vn != null) {
    final month = int.tryParse(vn.group(1)!);
    if (month != null && month >= 1 && month <= 12) {
      return 'T$month';
    }
  }

  return normalized.length <= 4 ? normalized : '--';
}

/// Định dạng hạn thanh toán (YYYY-MM-DD -> dd/MM/yyyy), không bịa ngày fallback.
String formatBillingDueDate(String? raw) {
  final value = (raw ?? '').trim();
  if (value.isEmpty) return 'Chưa có hạn';

  final parsed = DateTime.tryParse(value);
  if (parsed != null) {
    final day = parsed.day.toString().padLeft(2, '0');
    final month = parsed.month.toString().padLeft(2, '0');
    return '$day/$month/${parsed.year}';
  }

  return value;
}

class MerchantBillsScreen extends ConsumerStatefulWidget {
  const MerchantBillsScreen({super.key, this.kioskId});

  final int? kioskId;

  @override
  ConsumerState<MerchantBillsScreen> createState() =>
      _MerchantBillsScreenState();
}

class _MerchantBillsScreenState extends ConsumerState<MerchantBillsScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;
  bool _isLoading = true;
  String? _errorMessage;
  String? _rentSchedulesError;
  List<MerchantUtilityBill> _allBills = const [];
  List<MerchantRentSchedule> _rentSchedules = const [];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);
    _tabController.addListener(() {
      if (mounted) setState(() {});
    });
    _loadBills();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadBills() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
      _rentSchedulesError = null;
    });

    try {
      final repo = ref.read(merchantRepositoryProvider);
      final bills = await repo.fetchUtilityBills(kioskId: widget.kioskId);
      List<MerchantRentSchedule> schedules = const [];
      String? rentSchedulesError;
      try {
        schedules = await repo.fetchRentSchedules(kioskId: widget.kioskId);
      } catch (e) {
        rentSchedulesError = e.toString();
      }
      if (!mounted) return;
      setState(() {
        _allBills = bills;
        _rentSchedules = schedules;
        _rentSchedulesError = rentSchedulesError;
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

  List<MerchantUtilityBill> get _filteredBills {
    switch (_tabController.index) {
      case 1:
        return _allBills.where((b) => !b.isPaid).toList();
      case 2:
        return _allBills.where((b) => b.isPaid).toList();
      default:
        return _allBills;
    }
  }

  Future<void> _openVietQrPayment(MerchantUtilityBill bill) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => VietQrPaymentSheet(
        invoiceType: 'utility',
        invoiceId: bill.id,
        subtitle: 'Hóa đơn ${bill.referenceCode} • ${bill.kioskCode}',
        onRefreshParent: _loadBills,
      ),
    );
  }

  Future<void> _openRentQrPayment(MerchantRentSchedule schedule) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => VietQrPaymentSheet(
        invoiceType: 'rent',
        invoiceId: schedule.id,
        subtitle: 'Kỳ thuê ${schedule.contractCode} • ${schedule.kioskCode}',
        onRefreshParent: _loadBills,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final unpaidCount = _allBills.where((b) => !b.isPaid).length;
    final unpaidRentCount = _rentSchedules.where((s) => !s.isPaid).length;

    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Hóa Đơn & Thuê Mặt Bằng'),
        bottom: TabBar(
          controller: _tabController,
          isScrollable: true,
          tabs: [
            Tab(text: 'Tất cả (${_allBills.length})'),
            Tab(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Text('Chưa đóng'),
                  if (unpaidCount > 0) ...[
                    const SizedBox(width: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: AppTheme.dangerText,
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusMedium,
                        ),
                      ),
                      child: Text(
                        '$unpaidCount',
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            color: Colors.white,
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
            const Tab(text: 'Đã đóng'),
            Tab(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Text('Tiền thuê mặt bằng'),
                  if (unpaidRentCount > 0) ...[
                    const SizedBox(width: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: AppTheme.brandAmber,
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusMedium,
                        ),
                      ),
                      child: Text(
                        '$unpaidRentCount',
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            color: Colors.black,
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Làm mới',
            icon: const Icon(Icons.refresh),
            onPressed: _loadBills,
          ),
        ],
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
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
                onPressed: _loadBills,
                icon: const Icon(Icons.refresh),
                label: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      );
    }

    if (_tabController.index == 3) {
      if (_rentSchedulesError != null) {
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
                  'Không tải được danh sách tiền thuê: $_rentSchedulesError',
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: AppTheme.dangerText),
                ),
                const SizedBox(height: 16),
                ElevatedButton.icon(
                  onPressed: _loadBills,
                  icon: const Icon(Icons.refresh),
                  label: const Text('Thử lại'),
                ),
              ],
            ),
          ),
        );
      }
      if (_rentSchedules.isEmpty) {
        return const Center(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  Icons.storefront_outlined,
                  size: 56,
                  color: AppTheme.textMuted,
                ),
                SizedBox(height: 12),
                Text(
                  'Chưa có kỳ thanh toán tiền thuê mặt bằng nào.',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 14, color: AppTheme.textMuted),
                ),
              ],
            ),
          ),
        );
      }
      return RefreshIndicator(
        onRefresh: _loadBills,
        child: ListView.builder(
          padding: const EdgeInsets.all(16),
          itemCount: _rentSchedules.length,
          itemBuilder: (context, index) =>
              _buildRentScheduleCard(_rentSchedules[index]),
        ),
      );
    }

    final bills = _filteredBills;
    if (bills.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.receipt_long_outlined,
                size: 56,
                color: AppTheme.textMuted,
              ),
              const SizedBox(height: 12),
              Text(
                _tabController.index == 1
                    ? 'Bạn không có hóa đơn nào chưa thanh toán! Tuyệt vời.'
                    : 'Chưa có hóa đơn nào trong danh mục này.',
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 14, color: AppTheme.textMuted),
              ),
            ],
          ),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadBills,
      child: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: bills.length,
        itemBuilder: (context, index) {
          final bill = bills[index];
          return _buildBillCard(bill);
        },
      ),
    );
  }

  Widget _buildRentScheduleCard(MerchantRentSchedule s) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: s.isPaid
              ? AppTheme.cardBorder
              : AppTheme.warningText.withAlpha(60),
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
                  '${s.kioskCode} • ${s.contractCode}',
                  style: const TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 13.5,
                    color: AppTheme.darkSlate,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: s.isPaid
                      ? AppTheme.brandPrimaryLight
                      : AppTheme.warningBg,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                ),
                child: Text(
                  s.isPaid ? 'Đã đóng' : 'Đến hạn ${s.dueDateFormatted}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 10.5,
                    fontWeight: FontWeight.bold,
                    color: s.isPaid
                        ? AppTheme.brandPrimary
                        : AppTheme.warningText,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  s.isPaid
                      ? 'Đã thanh toán đủ'
                      : 'Còn phải nộp: ${CurrencyFormatter.formatVnd(s.remainingDebt)}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: AppTheme.tabularNums(
                    TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w800,
                      color: s.isPaid
                          ? AppTheme.brandPrimary
                          : AppTheme.dangerText,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Text(
                'Kỳ: ${CurrencyFormatter.formatVnd(s.amount)}',
                style: AppTheme.tabularNums(
                  const TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              if (!s.isPaid) ...[
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: () => _openRentQrPayment(s),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.brandPrimary,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusMedium,
                        ),
                      ),
                    ),
                    icon: const Icon(Icons.qr_code_2, size: 16),
                    label: const Text(
                      'Nộp VietQR',
                      style: TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
              ],
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => InvoiceVatDetailScreen(
                          invoiceType: 'rent',
                          invoiceId: s.id,
                          invoiceNumber: 'THUE-${s.contractCode}-${s.id}',
                          lookupCode: 'RENT-${s.id}',
                          issueDate: s.dueDateFormatted,
                          dueDate: s.dueDateFormatted,
                          kioskCode: '${s.kioskCode} - ${s.kioskName}',
                          totalAmount: s.amount,
                          isPaid: s.isPaid,
                        ),
                      ),
                    );
                  },
                  icon: const Icon(Icons.receipt_long, size: 16),
                  label: const Text(
                    'Chứng từ',
                    style: TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildBillCard(MerchantUtilityBill bill) {
    if (!bill.isPaid) {
      // Unpaid bill -> Hero Card matching Prototype Screen 8
      return Container(
        margin: const EdgeInsets.only(bottom: 16),
        child: Column(
          children: [
            // Hero Emerald Card
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                gradient: AppTheme.vetcCardGradient,
                borderRadius: BorderRadius.circular(AppTheme.radiusCard),
                boxShadow: [
                  BoxShadow(
                    color: AppTheme.brandPrimary.withAlpha(37),
                    blurRadius: 10,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Flexible(
                        child: Text(
                          'HÓA ĐƠN KỲ ${bill.billingMonth} (CHƯA NỘP)',
                          style: TextStyle(
                            color: Colors.white.withAlpha(235),
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 0.5,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 7,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: AppTheme.dangerText,
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusSmall,
                          ),
                        ),
                        child: Text(
                          'HẠN: ${formatBillingDueDate(bill.dueDate)}',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 9.5,
                            fontWeight: FontWeight.w900,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    bill.totalAmountFormatted,
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.w900,
                        color: Colors.white,
                      ),
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Mã tra cứu: ${bill.referenceCode} • ${bill.kioskCode}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 11, color: Colors.white),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: ElevatedButton.icon(
                          onPressed: () => _openVietQrPayment(bill),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: AppTheme.brandAmber,
                            foregroundColor: AppTheme.darkSlate,
                            elevation: 0,
                            padding: const EdgeInsets.symmetric(vertical: 10),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                          ),
                          icon: const Icon(Icons.qr_code_2, size: 18),
                          label: const Text(
                            'Nộp VietQR',
                            style: TextStyle(
                              fontWeight: FontWeight.w900,
                              fontSize: 12,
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
                                  invoiceType: 'utility',
                                  invoiceId: bill.id,
                                  invoiceNumber: bill.referenceCode,
                                  lookupCode: 'EINV-${bill.referenceCode}',
                                  issueDate:
                                      bill.recordedDate ?? bill.dueDate ?? '--',
                                  dueDate: bill.dueDate ?? '--',
                                  kioskCode:
                                      '${bill.kioskCode} - ${bill.kioskName}',
                                  contractCode: bill.contractCode,
                                  totalAmount: bill.totalAmount,
                                  isPaid: bill.isPaid,
                                  receiptUrl: bill.receiptUrl,
                                ),
                              ),
                            );
                          },
                          style: OutlinedButton.styleFrom(
                            backgroundColor: Colors.black.withAlpha(65),
                            side: const BorderSide(color: Colors.white54),
                            foregroundColor: Colors.white,
                            padding: const EdgeInsets.symmetric(vertical: 10),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                          ),
                          icon: const Icon(Icons.receipt_long, size: 16),
                          label: const Text(
                            'Hóa đơn VAT',
                            style: TextStyle(
                              fontWeight: FontWeight.w800,
                              fontSize: 12,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),

            // Utility Breakdown Card
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: AppTheme.cardBorder),
                boxShadow: AppTheme.cardShadow,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Expanded(
                        child: Text(
                          'CHỈ SỐ TIÊU THỤ KỲ NÀY',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w800,
                            color: AppTheme.slate600,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: AppTheme.brandPrimaryLight,
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusSmall,
                          ),
                        ),
                        child: const Text(
                          'Đã chốt chỉ số',
                          style: TextStyle(
                            color: AppTheme.brandPrimary,
                            fontSize: 9.5,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),

                  // Electricity amber box
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: AppTheme.warningBg,
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                      border: Border.all(
                        color: AppTheme.warningText.withAlpha(60),
                      ),
                    ),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Row(
                                children: [
                                  const Icon(
                                    Icons.bolt,
                                    size: 16,
                                    color: AppTheme.warningText,
                                  ),
                                  const SizedBox(width: 4),
                                  Flexible(
                                    child: Text(
                                      'Điện kinh doanh (${bill.electricityUsage.toInt()} kWh)',
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(
                                        fontSize: 11.5,
                                        fontWeight: FontWeight.w800,
                                        color: AppTheme.warningText,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            const SizedBox(width: 6),
                            Text(
                              CurrencyFormatter.formatVnd(
                                bill.electricityAmount,
                              ),
                              style: AppTheme.tabularNums(
                                const TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w900,
                                  color: AppTheme.warningText,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(
                                'Số cũ: ${bill.electricityOldIndex.toInt()} ➔ Số mới: ${bill.electricityNewIndex.toInt()}',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: AppTheme.tabularNums(
                                  const TextStyle(
                                    fontSize: 10.5,
                                    color: AppTheme.warningText,
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(width: 6),
                            Flexible(
                              child: Text(
                                bill.electricityRate > 0
                                    ? '${CurrencyFormatter.formatVnd(bill.electricityRate).replaceAll(' VNĐ', '')} đ/kWh'
                                    : 'Theo đơn giá điện',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 10,
                                  color: AppTheme.warningText,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 6),

                  // Water pine-green box (brand token parity)
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimaryLight,
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                      border: Border.all(
                        color: AppTheme.brandEmerald.withAlpha(90),
                      ),
                    ),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Row(
                                children: [
                                  Icon(
                                    Icons.water_drop,
                                    size: 16,
                                    color: AppTheme.brandPrimary,
                                  ),
                                  const SizedBox(width: 4),
                                  Flexible(
                                    child: Text(
                                      'Nước sinh hoạt (${bill.waterUsage.toInt()} m³)',
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(
                                        fontSize: 11.5,
                                        fontWeight: FontWeight.w800,
                                        color: AppTheme.brandPrimaryDark,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            const SizedBox(width: 6),
                            Text(
                              CurrencyFormatter.formatVnd(bill.waterAmount),
                              style: AppTheme.tabularNums(
                                TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w900,
                                  color: AppTheme.brandPrimaryDark,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(
                                'Số cũ: ${bill.waterOldIndex.toInt()} ➔ Số mới: ${bill.waterNewIndex.toInt()}',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: AppTheme.tabularNums(
                                  TextStyle(
                                    fontSize: 10.5,
                                    color: AppTheme.brandPrimary,
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(width: 6),
                            Flexible(
                              child: Text(
                                bill.waterRate > 0
                                    ? '${CurrencyFormatter.formatVnd(bill.waterRate).replaceAll(' VNĐ', '')} đ/m³'
                                    : 'Theo đơn giá nước',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(
                                  fontSize: 10,
                                  color: AppTheme.brandPrimary,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 8),

                  // Base rent & fees
                  if (bill.serviceFee > 0)
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Flexible(
                          child: Text(
                            'Phí vệ sinh, an ninh bến bãi:',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 11,
                              color: AppTheme.textMuted,
                            ),
                          ),
                        ),
                        const SizedBox(width: 6),
                        Text(
                          CurrencyFormatter.formatVnd(bill.serviceFee),
                          style: AppTheme.tabularNums(
                            const TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.darkSlate,
                            ),
                          ),
                        ),
                      ],
                    ),
                ],
              ),
            ),
          ],
        ),
      );
    } else {
      // Paid bill history card matching prototype
      final monthTag = formatBillingMonthShort(bill.billingMonth);
      return Container(
        margin: const EdgeInsets.only(bottom: 10),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
          border: Border.all(color: AppTheme.cardBorder),
          boxShadow: AppTheme.cardShadow,
        ),
        child: Row(
          children: [
            Container(
              width: 36,
              height: 36,
              decoration: BoxDecoration(
                color: AppTheme.brandPrimaryLight,
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              ),
              child: Center(
                child: Text(
                  monthTag,
                  style: const TextStyle(
                    color: AppTheme.brandPrimary,
                    fontWeight: FontWeight.w900,
                    fontSize: 13,
                  ),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Hóa đơn Kỳ ${bill.billingMonth}',
                    style: const TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 13,
                      color: AppTheme.darkSlate,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Đã nộp ${bill.dueDate != null && bill.dueDate!.isNotEmpty ? formatBillingDueDate(bill.dueDate) : "đúng hạn"} • VietQR Napas247',
                    style: const TextStyle(
                      fontSize: 10,
                      color: AppTheme.textMuted,
                    ),
                  ),
                ],
              ),
            ),
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(
                  bill.totalAmountFormatted,
                  style: AppTheme.tabularNums(
                    const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w900,
                      color: AppTheme.darkSlate,
                    ),
                  ),
                ),
                const SizedBox(height: 2),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 5,
                    vertical: 1.5,
                  ),
                  decoration: BoxDecoration(
                    color: AppTheme.brandPrimaryLight,
                    borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                  ),
                  child: const Text(
                    'Đã thanh toán ✓',
                    style: TextStyle(
                      color: AppTheme.brandPrimary,
                      fontSize: 9.5,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      );
    }
  }
}
