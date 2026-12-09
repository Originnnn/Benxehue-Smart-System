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
      ref.read(navigationBadgeProvider.notifier).updateMerchantPending(
        data.summary.unpaidBillsCount + data.summary.activeViolationsCount,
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
      backgroundColor: const Color(0xFFF8FAFC),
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
              const Icon(Icons.error_outline, size: 48, color: AppTheme.dangerRed),
              const SizedBox(height: 12),
              Text(_errorMessage!, textAlign: TextAlign.center, style: const TextStyle(color: AppTheme.dangerRed)),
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
                  color: AppTheme.hueBlue,
                  label: 'Kiosk thuê',
                  value: '${summary.activeKiosksCount}',
                  subtitle: 'Đang hoạt động',
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const MyKiosksScreen()),
                    ).then((_) => _loadOverview());
                  },
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildSummaryCard(
                  icon: Icons.receipt_long,
                  color: summary.unpaidBillsCount > 0 ? AppTheme.dangerRed : AppTheme.vetcGreen,
                  label: 'Nợ hóa đơn',
                  value: '${summary.unpaidBillsCount} kỳ',
                  subtitle: summary.unpaidBillsTotal > 0
                      ? CurrencyFormatter.formatVnd(summary.unpaidBillsTotal)
                      : 'Đã hoàn tất',
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const MerchantBillsScreen()),
                    ).then((_) => _loadOverview());
                  },
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _buildSummaryCard(
                  icon: Icons.warning_amber_rounded,
                  color: summary.activeViolationsCount > 0 ? Colors.amber.shade800 : AppTheme.vetcGreen,
                  label: 'Vi phạm',
                  value: '${summary.activeViolationsCount} vụ',
                  subtitle: summary.activeViolationsCount > 0 ? 'Cần xử lý' : 'Không có',
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const MerchantViolationsScreen()),
                    ).then((_) => _loadOverview());
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          const Text(
            'Chức năng quản lý Kiosk',
            style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: Color(0xFF0F172A)),
          ),
          const SizedBox(height: 8),

          // Menu Card 1: Kiosk của tôi
          _buildMenuTile(
            icon: Icons.store,
            color: AppTheme.hueBlue,
            title: 'Mặt Bằng & Hợp Đồng Kiosk',
            description: 'Xem thông tin mặt bằng thuê, diện tích, giá và thời hạn hợp đồng.',
            badge: '${overview.kiosks.length} quầy',
            onTap: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const MyKiosksScreen()),
              ).then((_) => _loadOverview());
            },
          ),
          const SizedBox(height: 8),

          // Menu Card 2: Hóa đơn điện nước & QR
          _buildMenuTile(
            icon: Icons.bolt,
            color: Colors.amber.shade800,
            title: 'Hóa Đơn Điện Nước & VietQR',
            description: 'Theo dõi chỉ số tiêu thụ hàng tháng và quét mã VietQR Napas 247 thanh toán.',
            badge: summary.unpaidBillsCount > 0 ? '${summary.unpaidBillsCount} chưa đóng' : 'Hoàn tất',
            badgeColor: summary.unpaidBillsCount > 0 ? AppTheme.dangerRed : AppTheme.vetcGreen,
            onTap: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const MerchantBillsScreen()),
              ).then((_) => _loadOverview());
            },
          ),
          const SizedBox(height: 8),

          // Menu Card 3: Biên bản vi phạm & Giải trình
          _buildMenuTile(
            icon: Icons.shield_outlined,
            color: summary.activeViolationsCount > 0 ? AppTheme.dangerRed : AppTheme.vetcGreen,
            title: 'Biên Bản Vi Phạm & Giải Trình',
            description: 'Xem ảnh hiện trường BQL chụp, gửi giải trình kèm ảnh chứng minh đã khắc phục.',
            badge: summary.activeViolationsCount > 0 ? '${summary.activeViolationsCount} cần phản hồi' : 'Sạch sẽ',
            badgeColor: summary.activeViolationsCount > 0 ? AppTheme.dangerRed : AppTheme.vetcGreen,
            onTap: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const MerchantViolationsScreen()),
              ).then((_) => _loadOverview());
            },
          ),
          const SizedBox(height: 8),

          // Menu Card 4: Hóa đơn điện tử VAT & Chứng từ thuế
          _buildMenuTile(
            icon: Icons.receipt_long,
            color: AppTheme.brandPrimary,
            title: 'Hóa Đơn Điện Tử VAT & Chứng Từ',
            description: 'Tra cứu hóa đơn điện tử hợp lệ của CQT, tải file PDF và xác minh chữ ký số.',
            badge: 'CQT Cấp Mã',
            badgeColor: AppTheme.brandEmerald,
            onTap: () {
              Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const InvoiceVatDetailScreen()),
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
              border: Border.all(color: const Color(0xFFE2E8F0)),
            ),
            child: Row(
              children: const [
                Icon(Icons.headset_mic_outlined, color: AppTheme.hueBlue, size: 24),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Đường dây nóng hỗ trợ Kiosk Bến xe Phía Nam TP. Huế: 0234.3813.226 | 089.818.7299.',
                    style: TextStyle(fontSize: 12, color: Color(0xFF475569), height: 1.4),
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
        border: Border.all(color: const Color(0xFFE2E8F0)),
        boxShadow: const [
          BoxShadow(color: Color(0x060B1C30), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 22,
            backgroundColor: const Color(0xFFF59E0B),
            child: Text(
              m.name.isNotEmpty ? m.name.substring(0, 1).toUpperCase() : 'M',
              style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.bold),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Hộ kinh doanh',
                  style: TextStyle(fontSize: 11, color: Color(0xFF64748B)),
                ),
                Text(
                  m.name,
                  style: const TextStyle(
                    color: Color(0xFF0B1C30),
                    fontWeight: FontWeight.w800,
                    fontSize: 15,
                  ),
                ),
                const SizedBox(height: 2),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFFEF3C7),
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    'Mã: ${m.code.isNotEmpty ? m.code : "KH-001"} • Bến xe Phía Nam TP. Huế',
                    style: const TextStyle(color: Color(0xFFB45309), fontSize: 10, fontWeight: FontWeight.w700),
                  ),
                ),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: const Color(0xFFECFDF5),
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Text(
              'Tiểu thương',
              style: TextStyle(color: Color(0xFF047857), fontSize: 10.5, fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTotalDueCard(MerchantSummary summary) {
    final hasDebt = summary.unpaidBillsTotal > 0;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF004D3C), Color(0xFF006C53), Color(0xFF12A480)],
          begin: Alignment.bottomLeft,
          end: Alignment.topRight,
        ),
        borderRadius: BorderRadius.circular(14),
        boxShadow: const [
          BoxShadow(
            color: Color(0x33006C53),
            blurRadius: 8,
            offset: Offset(0, 3),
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
                    color: Color(0xFFD1FAE5),
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.5,
                  ),
                ),
              ),
              const SizedBox(width: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
                decoration: BoxDecoration(
                  color: const Color(0xFFFBBF24),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  hasDebt ? 'HẠN: 20' : 'ĐÃ HOÀN TẤT',
                  style: const TextStyle(
                    color: Color(0xFF451A03),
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
            children: [
              Text(
                hasDebt ? CurrencyFormatter.formatVnd(summary.unpaidBillsTotal) : '0 đ',
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 20,
                  fontWeight: FontWeight.w900,
                  fontFamily: 'monospace',
                ),
              ),
              Text(
                hasDebt ? 'HĐĐT CQT • VietQR 24/7' : 'Đã thanh toán',
                style: const TextStyle(color: Color(0xFFD1FAE5), fontSize: 10),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: SizedBox(
                  height: 32,
                  child: ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFFFBBF24),
                      foregroundColor: const Color(0xFF451A03),
                      padding: const EdgeInsets.symmetric(horizontal: 8),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(builder: (_) => const MerchantBillsScreen()),
                      ).then((_) => _loadOverview());
                    },
                    icon: const Icon(Icons.receipt_long, size: 14),
                    label: const Text('Hóa đơn & VietQR', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: SizedBox(
                  height: 32,
                  child: ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.white.withAlpha(45),
                      foregroundColor: Colors.white,
                      elevation: 0,
                      padding: const EdgeInsets.symmetric(horizontal: 8),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(8),
                        side: const BorderSide(color: Colors.white38),
                      ),
                    ),
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(builder: (_) => const InvoiceVatDetailScreen()),
                      );
                    },
                    icon: const Icon(Icons.verified, size: 14),
                    label: const Text('Xem HĐ VAT', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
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
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: const Color(0xFFE2E8F0)),
          boxShadow: const [BoxShadow(color: Color(0x06000000), blurRadius: 3, offset: Offset(0, 1))],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, size: 18, color: color),
            const SizedBox(height: 3),
            Text(value, style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w900, color: color)),
            const SizedBox(height: 1),
            Text(label, style: const TextStyle(fontSize: 10, color: Color(0xFF64748B))),
            Text(
              subtitle,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 9.5, color: Color(0xFF94A3B8)),
            ),
          ],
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
    return Card(
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: const BorderSide(color: Color(0xFFE2E8F0)),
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
                            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12.5, color: Color(0xFF0F172A)),
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
                          decoration: BoxDecoration(
                            color: (badgeColor ?? color).withAlpha(25),
                            borderRadius: BorderRadius.circular(4),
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
                      style: const TextStyle(fontSize: 11, color: Color(0xFF64748B)),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 4),
              const Icon(Icons.chevron_right, size: 18, color: Colors.grey),
            ],
          ),
        ),
      ),
    );
  }
}
