import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/navigation/navigation_badge_provider.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/merchant_repository.dart';
import '../domain/merchant_models.dart';
import 'invoice_vat_detail_screen.dart';
import 'merchant_bills_screen.dart';
import 'merchant_violations_screen.dart';
import 'my_kiosks_screen.dart';

class MerchantHubScreen extends ConsumerStatefulWidget {
  const MerchantHubScreen({super.key});

  @override
  ConsumerState<MerchantHubScreen> createState() => _MerchantHubScreenState();
}

class _MerchantHubScreenState extends ConsumerState<MerchantHubScreen> {
  bool _isLoading = true;
  String? _errorMessage;
  MerchantOverview? _overview;

  @override
  void initState() {
    super.initState();
    _loadOverview();
  }

  Future<void> _loadOverview() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final data = await ref.read(merchantRepositoryProvider).fetchOverview();
      if (!mounted) return;
      setState(() {
        _overview = data;
        _isLoading = false;
      });
      ref
          .read(navigationBadgeProvider.notifier)
          .updateMerchantPending(
            data.summary.unpaidBillsCount +
                data.summary.unpaidRentCount +
                data.summary.activeViolationsCount,
          );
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
      backgroundColor: AppTheme.slate50,
      appBar: AppBar(
        title: const Text('Phân Hệ Tiểu Thương Kiosk'),
        actions: [
          IconButton(
            tooltip: 'Làm mới',
            icon: const Icon(Icons.refresh),
            onPressed: _loadOverview,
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
                onPressed: _loadOverview,
                icon: const Icon(Icons.refresh),
                label: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      );
    }

    final overview = _overview!;
    final summary = overview.summary;
    final merchant = overview.merchant;

    return RefreshIndicator(
      onRefresh: _loadOverview,
      child: ListView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
        children: [
          // Thẻ định danh tiểu thương
          _buildMerchantHeaderCard(merchant),
          const SizedBox(height: 10),

          // Thẻ cước mặt bằng & điện nước (Gradient chuẩn Prototype)
          _buildTotalDueCard(summary),
          const SizedBox(height: 10),

          // 3 Thẻ thống kê nhanh
          Row(
            children: [
              Expanded(
                child: _buildSummaryCard(
                  icon: Icons.storefront,
                  color: AppTheme.brandPrimary,
                  label: 'Kiosk thuê',
                  value: '${summary.activeKiosksCount}',
                  subtitle: 'Đang hoạt động',
                  onTap: () {
                    Navigator.of(context)
                        .push(
                          MaterialPageRoute<void>(
                            builder: (_) => const MyKiosksScreen(),
                          ),
                        )
                        .then((_) => _loadOverview());
                  },
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildSummaryCard(
                  icon: Icons.receipt_long,
                  color: summary.unpaidBillsCount > 0
                      ? AppTheme.dangerText
                      : AppTheme.brandPrimary,
                  label: 'Nợ hóa đơn',
                  value: '${summary.unpaidBillsCount} kỳ',
                  subtitle: summary.unpaidBillsTotal > 0
                      ? CurrencyFormatter.formatVnd(summary.unpaidBillsTotal)
                      : 'Đã hoàn tất',
                  onTap: () {
                    Navigator.of(context)
                        .push(
                          MaterialPageRoute<void>(
                            builder: (_) => const MerchantBillsScreen(),
                          ),
                        )
                        .then((_) => _loadOverview());
                  },
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildSummaryCard(
                  icon: Icons.warning_amber_rounded,
                  color: summary.activeViolationsCount > 0
                      ? AppTheme.warningText
                      : AppTheme.brandPrimary,
                  label: 'Vi phạm',
                  value: '${summary.activeViolationsCount} vụ',
                  subtitle: summary.activeViolationsCount > 0
                      ? 'Cần xử lý'
                      : 'Không có',
                  onTap: () {
                    Navigator.of(context)
                        .push(
                          MaterialPageRoute<void>(
                            builder: (_) => const MerchantViolationsScreen(),
                          ),
                        )
                        .then((_) => _loadOverview());
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          const Text(
            'Chức năng quản lý Kiosk',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.bold,
              color: AppTheme.darkSlate,
            ),
          ),
          const SizedBox(height: 8),

          // Menu Card 1: Kiosk của tôi
          _buildMenuTile(
            icon: Icons.store,
            color: AppTheme.brandPrimary,
            title: 'Mặt Bằng & Hợp Đồng Kiosk',
            description:
                'Xem thông tin mặt bằng thuê, diện tích, giá và thời hạn hợp đồng.',
            badge: '${overview.kiosks.length} quầy',
            onTap: () {
              Navigator.of(context)
                  .push(
                    MaterialPageRoute<void>(
                      builder: (_) => const MyKiosksScreen(),
                    ),
                  )
                  .then((_) => _loadOverview());
            },
          ),
          const SizedBox(height: 8),

          // Menu Card 2: Hóa đơn điện nước & QR
          _buildMenuTile(
            icon: Icons.bolt,
            color: AppTheme.warningText,
            title: 'Hóa Đơn Điện Nước & VietQR',
            description:
                'Theo dõi chỉ số tiêu thụ hàng tháng và quét mã VietQR Napas 247 thanh toán.',
            badge: summary.unpaidBillsCount > 0
                ? '${summary.unpaidBillsCount} chưa đóng'
                : 'Hoàn tất',
            badgeColor: summary.unpaidBillsCount > 0
                ? AppTheme.dangerText
                : AppTheme.brandPrimary,
            onTap: () {
              Navigator.of(context)
                  .push(
                    MaterialPageRoute<void>(
                      builder: (_) => const MerchantBillsScreen(),
                    ),
                  )
                  .then((_) => _loadOverview());
            },
          ),
          const SizedBox(height: 8),

          // Menu Card 3: Biên bản vi phạm & Giải trình
          _buildMenuTile(
            icon: Icons.shield_outlined,
            color: summary.activeViolationsCount > 0
                ? AppTheme.dangerText
                : AppTheme.brandPrimary,
            title: 'Biên Bản Vi Phạm & Giải Trình',
            description:
                'Xem ảnh hiện trường BQL chụp, gửi giải trình kèm ảnh chứng minh đã khắc phục.',
            badge: summary.activeViolationsCount > 0
                ? '${summary.activeViolationsCount} cần phản hồi'
                : 'Sạch sẽ',
            badgeColor: summary.activeViolationsCount > 0
                ? AppTheme.dangerText
                : AppTheme.brandPrimary,
            onTap: () {
              Navigator.of(context)
                  .push(
                    MaterialPageRoute<void>(
                      builder: (_) => const MerchantViolationsScreen(),
                    ),
                  )
                  .then((_) => _loadOverview());
            },
          ),
          const SizedBox(height: 8),

          // Menu Card 4: Hóa đơn điện tử VAT & Chứng từ thuế
          _buildMenuTile(
            icon: Icons.receipt_long,
            color: AppTheme.brandPrimary,
            title: 'Hóa Đơn Điện Tử VAT & Chứng Từ',
            description:
                'Tra cứu hóa đơn điện tử hợp lệ của CQT, tải file PDF và xác minh chữ ký số.',
            badge: 'CQT Cấp Mã',
            badgeColor: AppTheme.brandPrimary,
            onTap: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => const InvoiceVatDetailScreen(),
                ),
              );
            },
          ),
          const SizedBox(height: 14),

          // Băng thông tin hỗ trợ
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.slate200),
            ),
            child: Row(
              children: const [
                Icon(
                  Icons.headset_mic_outlined,
                  color: AppTheme.brandPrimary,
                  size: 24,
                ),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Đường dây nóng hỗ trợ Kiosk Bến xe Phía Nam TP. Huế: 0234.3813.226 | 089.818.7299.',
                    style: TextStyle(
                      fontSize: 12,
                      color: AppTheme.slate600,
                      height: 1.4,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMerchantHeaderCard(MerchantProfile m) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.slate200),
        boxShadow: AppTheme.cardShadow,
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 22,
            backgroundColor: AppTheme.brandPrimary,
            child: Text(
              m.name.isNotEmpty ? m.name.substring(0, 1).toUpperCase() : 'M',
              style: const TextStyle(
                color: Colors.white,
                fontSize: 16,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Hộ kinh doanh',
                  style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                ),
                Text(
                  m.name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: AppTheme.darkSlate,
                    fontWeight: FontWeight.w800,
                    fontSize: 15,
                  ),
                ),
                const SizedBox(height: 2),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 6,
                    vertical: 1.5,
                  ),
                  decoration: BoxDecoration(
                    color: AppTheme.warningBg,
                    borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                  ),
                  child: Text(
                    'Mã: ${m.code.isNotEmpty ? m.code : "--"} • Bến xe Phía Nam TP. Huế',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: AppTheme.warningText,
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: AppTheme.brandPrimaryLight,
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Text(
              'Tiểu thương',
              style: TextStyle(
                color: AppTheme.brandPrimaryDark,
                fontSize: 10.5,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTotalDueCard(MerchantSummary summary) {
    final combinedTotal = summary.unpaidBillsTotal + summary.unpaidRentTotal;
    final hasDebt = combinedTotal > 0;
    final hasUtilityDebt = summary.unpaidBillsTotal > 0;
    final hasRentDebt = summary.unpaidRentTotal > 0;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        gradient: AppTheme.vetcCardGradient,
        borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
        boxShadow: [
          BoxShadow(
            color: AppTheme.brandPrimary.withAlpha(50),
            blurRadius: 8,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Flexible(
                child: Text(
                  'CƯỚC MẶT BẰNG & ĐIỆN NƯỚC KỲ NÀY',
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: AppTheme.brandPrimaryLight,
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.5,
                  ),
                ),
              ),
              const SizedBox(width: 6),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 6,
                  vertical: 1.5,
                ),
                decoration: BoxDecoration(
                  color: AppTheme.brandAmber,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                ),
                child: Text(
                  hasDebt ? 'HẠN: 20' : 'ĐÃ HOÀN TẤT',
                  style: const TextStyle(
                    color: AppTheme.darkSlate,
                    fontSize: 9,
                    fontWeight: FontWeight.w900,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerLeft,
                  child: Text(
                    hasDebt
                        ? CurrencyFormatter.formatVnd(combinedTotal)
                        : '0 đ',
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        color: Colors.white,
                        fontSize: 20,
                        fontWeight: FontWeight.w900,
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Flexible(
                child: Text(
                  hasDebt ? 'HĐĐT CQT • VietQR 24/7' : 'Đã thanh toán',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  textAlign: TextAlign.right,
                  style: const TextStyle(
                    color: AppTheme.brandPrimaryLight,
                    fontSize: 10,
                  ),
                ),
              ),
            ],
          ),
          if (hasUtilityDebt || hasRentDebt) ...[
            const SizedBox(height: 4),
            Wrap(
              spacing: 12,
              runSpacing: 2,
              children: [
                if (hasUtilityDebt)
                  Text(
                    'Điện nước: ${CurrencyFormatter.formatVnd(summary.unpaidBillsTotal)}',
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        color: AppTheme.brandPrimaryLight,
                        fontSize: 10.5,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                if (hasRentDebt)
                  Text(
                    'Mặt bằng: ${CurrencyFormatter.formatVnd(summary.unpaidRentTotal)}',
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        color: AppTheme.brandPrimaryLight,
                        fontSize: 10.5,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
              ],
            ),
          ],
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.brandAmber,
                    foregroundColor: AppTheme.darkSlate,
                    minimumSize: const Size(48, 48),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 6,
                      vertical: 8,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  onPressed: () {
                    Navigator.of(context)
                        .push(
                          MaterialPageRoute<void>(
                            builder: (_) => const MerchantBillsScreen(),
                          ),
                        )
                        .then((_) => _loadOverview());
                  },
                  icon: const Icon(Icons.receipt_long, size: 14),
                  label: const Text(
                    'Hóa đơn & VietQR',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.white.withAlpha(45),
                    foregroundColor: Colors.white,
                    elevation: 0,
                    minimumSize: const Size(48, 48),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 6,
                      vertical: 8,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                      side: const BorderSide(color: Colors.white38),
                    ),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const InvoiceVatDetailScreen(),
                      ),
                    );
                  },
                  icon: const Icon(Icons.verified, size: 14),
                  label: const Text(
                    'Xem HĐ VAT',
                    style: TextStyle(
                      fontSize: 11,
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

  Widget _buildSummaryCard({
    required IconData icon,
    required Color color,
    required String label,
    required String value,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    return Semantics(
      button: true,
      label: '$label: $value. $subtitle',
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
            border: Border.all(color: AppTheme.slate200),
            boxShadow: AppTheme.cardShadow,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon, size: 18, color: color),
              const SizedBox(height: 3),
              Text(
                value,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: AppTheme.tabularNums(
                  TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w900,
                    color: color,
                  ),
                ),
              ),
              const SizedBox(height: 1),
              Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 10, color: AppTheme.textMuted),
              ),
              Text(
                subtitle,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 9.5,
                  color: AppTheme.textMuted,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildMenuTile({
    required IconData icon,
    required Color color,
    required String title,
    required String description,
    required String badge,
    Color? badgeColor,
    required VoidCallback onTap,
  }) {
    return Semantics(
      button: true,
      label: '$title. $description. $badge',
      child: Card(
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
          side: const BorderSide(color: AppTheme.slate200),
        ),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(12),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: Row(
              children: [
                Container(
                  width: 36,
                  height: 36,
                  decoration: BoxDecoration(
                    color: color.withAlpha(25),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Icon(icon, color: color, size: 20),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              title,
                              style: const TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 12.5,
                                color: AppTheme.darkSlate,
                              ),
                            ),
                          ),
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 6,
                              vertical: 1.5,
                            ),
                            decoration: BoxDecoration(
                              color: (badgeColor ?? color).withAlpha(25),
                              borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                            ),
                            child: Text(
                              badge,
                              style: TextStyle(
                                color: badgeColor ?? color,
                                fontSize: 9.5,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 2),
                      Text(
                        description,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 11,
                          color: AppTheme.textMuted,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 4),
                const Icon(
                  Icons.chevron_right,
                  size: 18,
                  color: AppTheme.textMuted,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
