import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/merchant_repository.dart';
import '../domain/merchant_models.dart';
import 'invoice_vat_detail_screen.dart';

class MerchantBillsScreen extends ConsumerStatefulWidget {
  const MerchantBillsScreen({super.key, this.kioskId});

  final int? kioskId;

  @override
  ConsumerState<MerchantBillsScreen> createState() => _MerchantBillsScreenState();
}

class _MerchantBillsScreenState extends ConsumerState<MerchantBillsScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  bool _isLoading = true;
  String? _errorMessage;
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
    });

    try {
      final repo = ref.read(merchantRepositoryProvider);
      final bills = await repo.fetchUtilityBills(
        kioskId: widget.kioskId,
      );
      List<MerchantRentSchedule> schedules = const [];
      try {
        schedules = await repo.fetchRentSchedules(kioskId: widget.kioskId);
      } catch (_) {}
      if (!mounted) return;
      setState(() {
        _allBills = bills;
        _rentSchedules = schedules;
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
      builder: (ctx) => _VietQrBillSheet(bill: bill, onRefreshParent: _loadBills),
    );
  }

  Future<void> _openRentQrPayment(MerchantRentSchedule schedule) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => _VietQrBillSheet(rentSchedule: schedule, onRefreshParent: _loadBills),
    );
  }

  @override
  Widget build(BuildContext context) {
    final unpaidCount = _allBills.where((b) => !b.isPaid).length;
    final unpaidRentCount = _rentSchedules.where((s) => !s.isPaid).length;

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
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
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: AppTheme.dangerRed,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Text(
                        '$unpaidCount',
                        style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold),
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
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: AppTheme.brandAmber,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Text(
                        '$unpaidRentCount',
                        style: const TextStyle(color: Colors.black, fontSize: 10, fontWeight: FontWeight.bold),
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
              const Icon(Icons.error_outline, size: 48, color: AppTheme.dangerRed),
              const SizedBox(height: 12),
              Text(_errorMessage!, textAlign: TextAlign.center, style: const TextStyle(color: AppTheme.dangerRed)),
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
      if (_rentSchedules.isEmpty) {
        return const Center(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.storefront_outlined, size: 56, color: Colors.grey),
                SizedBox(height: 12),
                Text(
                  'Chưa có kỳ thanh toán tiền thuê mặt bằng nào.',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 14, color: Colors.grey),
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
          itemBuilder: (context, index) => _buildRentScheduleCard(_rentSchedules[index]),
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
              const Icon(Icons.receipt_long_outlined, size: 56, color: Colors.grey),
              const SizedBox(height: 12),
              Text(
                _tabController.index == 1
                    ? 'Bạn không có hóa đơn nào chưa thanh toán! Tuyệt vời.'
                    : 'Chưa có hóa đơn nào trong danh mục này.',
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 14, color: Colors.grey),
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
        border: Border.all(color: s.isPaid ? const Color(0xFFE2E8F0) : const Color(0xFFFDE68A)),
        boxShadow: const [
          BoxShadow(color: Color(0x060B1C30), blurRadius: 4, offset: Offset(0, 1)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  '${s.kioskCode} • ${s.contractCode}',
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13.5, color: Color(0xFF0F172A)),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: s.isPaid ? const Color(0xFFECFDF5) : const Color(0xFFFEF3C7),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  s.isPaid ? 'Đã đóng' : 'Đến hạn ${s.dueDateFormatted}',
                  style: TextStyle(
                    fontSize: 10.5,
                    fontWeight: FontWeight.bold,
                    color: s.isPaid ? const Color(0xFF047857) : const Color(0xFFB45309),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                s.isPaid ? 'Đã thanh toán đủ' : 'Còn phải nộp: ${CurrencyFormatter.formatVnd(s.remainingDebt)}',
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w800,
                  color: s.isPaid ? const Color(0xFF059669) : AppTheme.brandDanger,
                ),
              ),
              Text(
                'Kỳ: ${CurrencyFormatter.formatVnd(s.amount)}',
                style: const TextStyle(fontSize: 11.5, color: Color(0xFF64748B)),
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
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    ),
                    icon: const Icon(Icons.qr_code_2, size: 16),
                    label: const Text('Nộp VietQR', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.bold)),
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
                  label: const Text('Chứng từ', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.bold)),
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
                gradient: const LinearGradient(
                  colors: [Color(0xFF004D3C), Color(0xFF006C53), Color(0xFF12A480)],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                borderRadius: BorderRadius.circular(20),
                boxShadow: const [
                  BoxShadow(color: Color(0x25006C53), blurRadius: 10, offset: Offset(0, 4)),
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
                          style: const TextStyle(
                            color: Color(0xFFA7F3D0),
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 0.5,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                        decoration: BoxDecoration(
                          color: const Color(0xFFEF4444),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          'HẠN: ${bill.dueDate ?? "20/11"}',
                          style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.w900),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    bill.totalAmountFormatted,
                    style: const TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.w900,
                      color: Colors.white,
                      fontFamily: 'monospace',
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Mã tra cứu: ${bill.referenceCode} • ${bill.kioskCode}',
                    style: const TextStyle(fontSize: 11, color: Color(0xFFA7F3D0)),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: ElevatedButton.icon(
                          onPressed: () => _openVietQrPayment(bill),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFFF59E0B),
                            foregroundColor: const Color(0xFF451A03),
                            elevation: 0,
                            padding: const EdgeInsets.symmetric(vertical: 10),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                          icon: const Icon(Icons.qr_code_2, size: 18),
                          label: const Text('Nộp VietQR', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 12)),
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
                                  issueDate: bill.recordedDate ?? bill.dueDate ?? '--',
                                  dueDate: bill.dueDate ?? '--',
                                  kioskCode: '${bill.kioskCode} - ${bill.kioskName}',
                                  contractCode: bill.contractCode,
                                  totalAmount: bill.totalAmount,
                                  isPaid: bill.isPaid,
                                  receiptUrl: bill.receiptUrl,
                                ),
                              ),
                            );
                          },
                          style: OutlinedButton.styleFrom(
                            backgroundColor: Colors.white.withAlpha(35),
                            side: const BorderSide(color: Colors.white54),
                            foregroundColor: Colors.white,
                            padding: const EdgeInsets.symmetric(vertical: 10),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                          icon: const Icon(Icons.receipt_long, size: 16),
                          label: const Text('Hóa đơn VAT', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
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
                border: Border.all(color: const Color(0xFFE2E8F0)),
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
                      const Text(
                        'CHỈ SỐ TIÊU THỤ KỲ NÀY',
                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Color(0xFF475569), letterSpacing: 0.5),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: const Color(0xFFECFDF5),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: const Text('Đã chốt chỉ số', style: TextStyle(color: Color(0xFF047857), fontSize: 9.5, fontWeight: FontWeight.w800)),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),

                  // Electricity amber box
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFFFBEB),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: const Color(0xFFFDE68A)),
                    ),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.bolt, size: 16, color: Color(0xFFD97706)),
                                const SizedBox(width: 4),
                                Text(
                                  'Điện kinh doanh (${bill.electricityUsage.toInt()} kWh)',
                                  style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: Color(0xFF78350F)),
                                ),
                              ],
                            ),
                            Text(
                              CurrencyFormatter.formatVnd(bill.electricityAmount),
                              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Color(0xFF451A03), fontFamily: 'monospace'),
                            ),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'Số cũ: ${bill.electricityOldIndex.toInt()} ➔ Số mới: ${bill.electricityNewIndex.toInt()}',
                              style: const TextStyle(fontSize: 10.5, color: Color(0xFF92400E)),
                            ),
                            Text(
                              bill.electricityRate > 0
                                  ? '${CurrencyFormatter.formatVnd(bill.electricityRate).replaceAll(' VNĐ', '')} đ/kWh'
                                  : 'Theo đơn giá điện',
                              style: const TextStyle(fontSize: 10, color: Color(0xFFB45309)),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 6),

                  // Water blue box
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEFF6FF),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: const Color(0xFFBFDBFE)),
                    ),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.water_drop, size: 16, color: Color(0xFF2563EB)),
                                const SizedBox(width: 4),
                                Text(
                                  'Nước sinh hoạt (${bill.waterUsage.toInt()} m³)',
                                  style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: Color(0xFF1E3A8A)),
                                ),
                              ],
                            ),
                            Text(
                              CurrencyFormatter.formatVnd(bill.waterAmount),
                              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Color(0xFF1E3A8A), fontFamily: 'monospace'),
                            ),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'Số cũ: ${bill.waterOldIndex.toInt()} ➔ Số mới: ${bill.waterNewIndex.toInt()}',
                              style: const TextStyle(fontSize: 10.5, color: Color(0xFF1D4ED8)),
                            ),
                            Text(
                              bill.waterRate > 0
                                  ? '${CurrencyFormatter.formatVnd(bill.waterRate).replaceAll(' VNĐ', '')} đ/m³'
                                  : 'Theo đơn giá nước',
                              style: const TextStyle(fontSize: 10, color: Color(0xFF2563EB)),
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
                        const Text('Phí vệ sinh, an ninh bến bãi:', style: TextStyle(fontSize: 11, color: Color(0xFF64748B))),
                        Text(CurrencyFormatter.formatVnd(bill.serviceFee), style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.bold, color: Color(0xFF0F172A), fontFamily: 'monospace')),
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
      final monthParts = bill.billingMonth.split('/');
      final monthTag = monthParts.isNotEmpty ? 'T${monthParts.first}' : 'T${bill.id}';
      return Container(
        margin: const EdgeInsets.only(bottom: 10),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: const Color(0xFFE2E8F0)),
          boxShadow: const [
            BoxShadow(color: Color(0x060B1C30), blurRadius: 4, offset: Offset(0, 1)),
          ],
        ),
        child: Row(
          children: [
            Container(
              width: 36,
              height: 36,
              decoration: BoxDecoration(
                color: const Color(0xFFECFDF5),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Center(
                child: Text(
                  monthTag,
                  style: const TextStyle(color: Color(0xFF059669), fontWeight: FontWeight.w900, fontSize: 13),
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
                    style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: Color(0xFF0F172A)),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Đã nộp ${bill.dueDate ?? "đúng hạn"} • VietQR Napas247',
                    style: const TextStyle(fontSize: 10, color: Color(0xFF94A3B8)),
                  ),
                ],
              ),
            ),
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(
                  bill.totalAmountFormatted,
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w900, color: Color(0xFF0F172A), fontFamily: 'monospace'),
                ),
                const SizedBox(height: 2),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1.5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFECFDF5),
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: const Text('Đã thanh toán ✓', style: TextStyle(color: Color(0xFF047857), fontSize: 9.5, fontWeight: FontWeight.w800)),
                ),
              ],
            ),
          ],
        ),
      );
    }
  }
}

class _VietQrBillSheet extends ConsumerStatefulWidget {
  const _VietQrBillSheet({
    this.bill,
    this.rentSchedule,
    this.onRefreshParent,
  });

  final MerchantUtilityBill? bill;
  final MerchantRentSchedule? rentSchedule;
  final VoidCallback? onRefreshParent;

  @override
  ConsumerState<_VietQrBillSheet> createState() => _VietQrBillSheetState();
}

class _VietQrBillSheetState extends ConsumerState<_VietQrBillSheet> {
  bool _isLoading = true;
  bool _isPaidDetected = false;
  String? _errorMessage;
  MerchantBillQrResult? _qrResult;
  Timer? _pollTimer;

  String get _subtitle => widget.bill != null
      ? 'Hóa đơn ${widget.bill!.referenceCode} • ${widget.bill!.kioskCode}'
      : 'Kỳ thuê ${widget.rentSchedule?.contractCode ?? ""} • ${widget.rentSchedule?.kioskCode ?? ""}';

  @override
  void initState() {
    super.initState();
    _fetchQr();
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  void _startStatusPolling() {
    _pollTimer?.cancel();
    final invoiceType = widget.bill != null ? 'utility' : 'rent';
    final invoiceId = widget.bill?.id ?? widget.rentSchedule?.id;
    if (invoiceId == null || invoiceId <= 0) return;

    _pollTimer = Timer.periodic(const Duration(seconds: 3), (_) async {
      if (!mounted || _isPaidDetected) return;
      try {
        final detail = await ref.read(merchantRepositoryProvider).fetchInvoiceDetail(
              invoiceType: invoiceType,
              invoiceId: invoiceId,
            );
        if (!mounted || _isPaidDetected) return;
        if (detail.status == 'paid') {
          _pollTimer?.cancel();
          setState(() => _isPaidDetected = true);
          widget.onRefreshParent?.call();
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Đã ghi nhận thanh toán VietQR thành công!'),
              backgroundColor: Color(0xFF059669),
            ),
          );
          await Future<void>.delayed(const Duration(milliseconds: 900));
          if (mounted) Navigator.of(context).pop();
        }
      } catch (_) {
        // Giữ polling im lặng khi mạng chập chờn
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
      final res = widget.bill != null
          ? await repo.generateBillPaymentQr(widget.bill!.id)
          : await repo.generateRentScheduleQr(widget.rentSchedule!.id);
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
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Đã sao chép $label: $text')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 40,
            height: 4,
            decoration: BoxDecoration(
              color: Colors.grey.shade300,
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              const Icon(Icons.qr_code_2, color: AppTheme.hueBlue, size: 28),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Thanh Toán VietQR Napas 247',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                    ),
                    Text(
                      _subtitle,
                      style: const TextStyle(fontSize: 12, color: Color(0xFF64748B)),
                    ),
                  ],
                ),
              ),
              IconButton(
                icon: const Icon(Icons.close),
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
                  const Icon(Icons.error_outline, size: 40, color: AppTheme.dangerRed),
                  const SizedBox(height: 10),
                  Text(_errorMessage!, textAlign: TextAlign.center, style: const TextStyle(color: AppTheme.dangerRed)),
                  const SizedBox(height: 12),
                  ElevatedButton(onPressed: _fetchQr, child: const Text('Thử lại')),
                ],
              ),
            )
          else if (_qrResult != null) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: const Color(0xFFE2E8F0)),
                boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 8, offset: Offset(0, 2))],
              ),
              child: Column(
                children: [
                  Image.network(
                    _qrResult!.vietqr.qrImageUrl,
                    width: 220,
                    height: 220,
                    fit: BoxFit.contain,
                    errorBuilder: (context, error, stackTrace) {
                      if (_qrResult!.vietqr.emvcoPayload.isNotEmpty) {
                        return QrImageView(
                          data: _qrResult!.vietqr.emvcoPayload,
                          version: QrVersions.auto,
                          size: 210,
                          backgroundColor: Colors.white,
                        );
                      }
                      return Container(
                        width: 200,
                        height: 200,
                        color: Colors.grey.shade100,
                        child: const Center(
                          child: Text('Không tải được ảnh VietQR trực tiếp', textAlign: TextAlign.center),
                        ),
                      );
                    },
                  ),
                  const SizedBox(height: 6),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        _isPaidDetected ? Icons.check_circle : Icons.sync,
                        size: 14,
                        color: _isPaidDetected ? const Color(0xFF059669) : Colors.grey.shade600,
                      ),
                      const SizedBox(width: 6),
                      Text(
                        _isPaidDetected ? 'Đã nhận thanh toán!' : 'Đang chờ xác nhận giao dịch (tự động 3s)...',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: _isPaidDetected ? const Color(0xFF059669) : Colors.grey.shade600,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    _qrResult!.vietqr.amountFormatted,
                    style: const TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w900,
                      color: AppTheme.hueBlue,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFF8FAFC),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFFE2E8F0)),
              ),
              child: Column(
                children: [
                  _buildCopyRow(
                    label: 'Tài khoản thụ hưởng',
                    value: '${_qrResult!.vietqr.accountNo} (${_qrResult!.vietqr.bankId})',
                    copyText: _qrResult!.vietqr.accountNo,
                  ),
                  const Divider(height: 14),
                  _buildCopyRow(
                    label: 'Tên người nhận',
                    value: _qrResult!.vietqr.accountName,
                    copyText: _qrResult!.vietqr.accountName,
                  ),
                  const Divider(height: 14),
                  _buildCopyRow(
                    label: 'Nội dung chuyển khoản',
                    value: _qrResult!.vietqr.transferSyntax,
                    copyText: _qrResult!.vietqr.transferSyntax,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
            const Text(
              'Mở ứng dụng Ngân hàng của bạn và quét mã QR ở trên để hoàn tất thanh toán tức thời.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12, color: Color(0xFF64748B)),
            ),
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                style: FilledButton.styleFrom(backgroundColor: AppTheme.brandPrimary),
                onPressed: () {
                  Navigator.of(context).pop();
                  widget.onRefreshParent?.call();
                },
                icon: const Icon(Icons.sync, size: 18),
                label: const Text('Đã chuyển khoản • Cập nhật trạng thái'),
              ),
            ),
          ],
        ],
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
              Text(label, style: const TextStyle(fontSize: 11, color: Color(0xFF64748B))),
              Text(
                value,
                style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Color(0xFF0F172A)),
              ),
            ],
          ),
        ),
        InkWell(
          onTap: () => _copyToClipboard(copyText, label),
          borderRadius: BorderRadius.circular(6),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: const [
                Icon(Icons.copy, size: 14, color: AppTheme.hueBlue),
                SizedBox(width: 4),
                Text('Sao chép', style: TextStyle(color: AppTheme.hueBlue, fontSize: 12, fontWeight: FontWeight.bold)),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
