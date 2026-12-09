import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../auth/application/auth_controller.dart';
import '../data/staff_repository.dart';
import '../domain/staff_models.dart';
import 'gate_emergency_screen.dart';
import 'staff_kiosk_directory_screen.dart';
import 'utility_recording_screen.dart';
import 'violation_report_screen.dart';

/// Staff Operations Hub Screen.
/// Dynamic data binding with AuthSession and Live Gate Hardware/Stats.
class StaffOpsHubScreen extends ConsumerStatefulWidget {
  const StaffOpsHubScreen({super.key});

  @override
  ConsumerState<StaffOpsHubScreen> createState() => _StaffOpsHubScreenState();
}

class _StaffOpsHubScreenState extends ConsumerState<StaffOpsHubScreen> {
  GateMonitorSummary? _liveSummary;
  bool _isLoadingStats = false;

  @override
  void initState() {
    super.initState();
    _loadLiveStats();
  }

  Future<void> _loadLiveStats() async {
    setState(() => _isLoadingStats = true);
    try {
      final data = await ref.read(staffRepositoryProvider).fetchGateMonitorLive();
      if (!mounted) return;
      setState(() {
        _liveSummary = data;
        _isLoadingStats = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _isLoadingStats = false);
    }
  }

  Future<void> _openRecentRecordsSheet(BuildContext context) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.65,
        maxChildSize: 0.9,
        builder: (_, scrollCtrl) => FutureBuilder<Map<String, dynamic>>(
          future: ref.read(staffRepositoryProvider).fetchRecentRecords(),
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snapshot.hasError) {
              return Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Text('Không tải được nhật ký ca trực: ${snapshot.error}', textAlign: TextAlign.center),
                ),
              );
            }
            final data = snapshot.data ?? const {};
            final bills = (data['utility_bills'] as List? ?? const []).whereType<Map<String, dynamic>>().toList();
            final violations = (data['violations'] as List? ?? const []).whereType<Map<String, dynamic>>().toList();

            return ListView(
              controller: scrollCtrl,
              padding: const EdgeInsets.all(16),
              children: [
                const Text(
                  'Nhật Ký Tác Nghiệp Gần Đây',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: AppTheme.darkSlate),
                ),
                const SizedBox(height: 12),
                Text('Chốt số điện nước (${bills.length})', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                const SizedBox(height: 6),
                if (bills.isEmpty)
                  const Text('Chưa có hóa đơn điện nước nào gần đây.', style: TextStyle(color: AppTheme.textMuted, fontSize: 12))
                else
                  ...bills.map((b) => ListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        leading: const Icon(Icons.electric_bolt, color: AppTheme.brandAmber),
                        title: Text('${b['kiosk_code'] ?? "Kiosk"} • ${b['billing_period'] ?? ""}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                        subtitle: Text('Mã: ${b['reference_code'] ?? "--"} • ${b['status'] ?? ""}', style: const TextStyle(fontSize: 11.5)),
                        trailing: Text(CurrencyFormatter.formatVnd((b['total_amount'] as num?)?.toDouble() ?? 0), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                      )),
                const Divider(height: 24),
                Text('Biên bản vi phạm (${violations.length})', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                const SizedBox(height: 6),
                if (violations.isEmpty)
                  const Text('Chưa có biên bản vi phạm nào gần đây.', style: TextStyle(color: AppTheme.textMuted, fontSize: 12))
                else
                  ...violations.map((v) => ListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        leading: const Icon(Icons.assignment_late, color: AppTheme.brandDanger),
                        title: Text('${v['title'] ?? "Biên bản"}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                        subtitle: Text('${v['kiosk_code'] ?? "Hiện trường"} • ${v['created_at_formatted'] ?? ""}', style: const TextStyle(fontSize: 11.5)),
                        trailing: Text('${v['status'] ?? ""}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600)),
                      )),
              ],
            );
          },
        ),
      ),
    );
  }

  String _getCurrentShift() {
    final hour = DateTime.now().hour;
    if (hour >= 6 && hour < 14) {
      return 'Ca trực Sáng (06:00 - 14:00)';
    } else if (hour >= 14 && hour < 22) {
      return 'Ca trực Chiều (14:00 - 22:00)';
    } else {
      return 'Ca trực Đêm (22:00 - 06:00)';
    }
  }

  String _getInitials(String name) {
    final parts = name.trim().split(RegExp(r'\s+'));
    if (parts.isEmpty || parts[0].isEmpty) return 'NV';
    if (parts.length == 1) return parts[0].substring(0, parts[0].length.clamp(1, 2)).toUpperCase();
    return (parts.first[0] + parts.last[0]).toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);
    final session = authState.session;
    final user = session?.user;
    final staffName = (user != null && user.name.isNotEmpty) ? user.name : 'Cán bộ Điều độ Bến';
    final staffCode = user?.employeeCode ?? (user?.id != null ? 'NV-${user!.id}' : 'NV-8821');
    final department = user?.department ?? 'Cán bộ Điều độ & An ninh';
    final initials = _getInitials(staffName);

    final inYard = _liveSummary?.vehiclesInYard ?? 0;
    final todayExits = _liveSummary?.todayExits ?? 0;
    final ratio = (inYard / 200).clamp(0.0, 1.0);

    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Tác Nghiệp Hiện Trường'),
        actions: [
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Làm mới dữ liệu bến',
            icon: _isLoadingStats
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                  )
                : const Icon(Icons.refresh),
            onPressed: () async {
              await _loadLiveStats();
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Đã cập nhật trạng thái thiết bị & cổng bến.')),
                );
              }
            },
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadLiveStats,
        color: AppTheme.brandPrimary,
        child: ListView(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          children: [
            // Staff Profile Header (Dynamic from AuthSession)
            Container(
              padding: const EdgeInsets.all(10),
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
                  CircleAvatar(
                    radius: 20,
                    backgroundColor: const Color(0xFF0F172A),
                    child: Text(
                      initials,
                      style: const TextStyle(color: Colors.white, fontSize: 13, fontWeight: FontWeight.bold),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          department,
                          style: const TextStyle(fontSize: 10.5, color: Color(0xFF64748B)),
                        ),
                        Text(
                          '$staffName ($staffCode)',
                          style: const TextStyle(
                            color: Color(0xFF0B1C30),
                            fontWeight: FontWeight.w800,
                            fontSize: 13.5,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                          decoration: BoxDecoration(
                            color: const Color(0xFFECFDF5),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Text(
                            '${_getCurrentShift()} • Bến xe Phía Nam TP. Huế',
                            style: const TextStyle(color: Color(0xFF047857), fontSize: 9.5, fontWeight: FontWeight.w700),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEFF6FF),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: const Text(
                      'Vận hành',
                      style: TextStyle(color: Color(0xFF1D4ED8), fontSize: 10, fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),

            // Station Realtime Stats (Dynamic Gate Live Stats)
            Row(
              children: [
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0xFFE2E8F0)),
                      boxShadow: const [
                        BoxShadow(color: Color(0x060B1C30), blurRadius: 4, offset: Offset(0, 1)),
                      ],
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'XE TRONG BẾN',
                          style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: Color(0xFF64748B)),
                        ),
                        const SizedBox(height: 1),
                        Text.rich(
                          TextSpan(
                            children: [
                              TextSpan(
                                text: '$inYard',
                                style: const TextStyle(
                                  fontSize: 16,
                                  fontWeight: FontWeight.w900,
                                  color: Color(0xFF006C53),
                                  fontFamily: 'monospace',
                                ),
                              ),
                              const TextSpan(
                                text: '/200',
                                style: TextStyle(fontSize: 10, color: Color(0xFF94A3B8), fontWeight: FontWeight.bold),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 3),
                        ClipRRect(
                          borderRadius: BorderRadius.circular(2),
                          child: LinearProgressIndicator(
                            value: ratio,
                            backgroundColor: const Color(0xFFF1F5F9),
                            valueColor: const AlwaysStoppedAnimation<Color>(Color(0xFF10B981)),
                            minHeight: 4,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '${(ratio * 100).toStringAsFixed(0)}% công suất bãi đỗ',
                          style: const TextStyle(fontSize: 9, color: Color(0xFF94A3B8)),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0xFFE2E8F0)),
                      boxShadow: const [
                        BoxShadow(color: Color(0x060B1C30), blurRadius: 4, offset: Offset(0, 1)),
                      ],
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'XUẤT BẾN HÔM NAY',
                          style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: Color(0xFF64748B)),
                        ),
                        const SizedBox(height: 1),
                        Text.rich(
                          TextSpan(
                            children: [
                              TextSpan(
                                text: '$todayExits',
                                style: const TextStyle(
                                  fontSize: 16,
                                  fontWeight: FontWeight.w900,
                                  color: Color(0xFF2563EB),
                                  fontFamily: 'monospace',
                                ),
                              ),
                              const TextSpan(
                                text: ' lượt',
                                style: TextStyle(fontSize: 10, color: Color(0xFF94A3B8), fontWeight: FontWeight.bold),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 4),
                        const Row(
                          children: [
                            Icon(Icons.check_circle_rounded, size: 11, color: Color(0xFF10B981)),
                            SizedBox(width: 3),
                            Expanded(
                              child: Text(
                                '100% qua SmartGate',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(fontSize: 9, color: Color(0xFF059669), fontWeight: FontWeight.bold),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),

            // Barrier Gates Status Card (Dynamic IoT hardware state)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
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
                        'TRẠNG THÁI 4 CỔNG BARRIER',
                        style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: Color(0xFF475569), letterSpacing: 0.5),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                        decoration: BoxDecoration(
                          color: const Color(0xFFECFDF5),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          _liveSummary != null ? 'ONLINE' : 'ĐANG NỐI...',
                          style: const TextStyle(color: Color(0xFF047857), fontSize: 9, fontWeight: FontWeight.w900),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Row(
                    children: [
                      _buildGateStatusItem(
                        'Vào 1',
                        _liveSummary?.laneIn.isBarrierOpen == true ? 'Mở' : 'Đóng',
                        _liveSummary?.laneIn.isBarrierOpen == true ? const Color(0xFF10B981) : const Color(0xFF64748B),
                      ),
                      const SizedBox(width: 5),
                      _buildGateStatusItem(
                        'Vào 2',
                        _liveSummary?.camInOnline == false ? 'Mất sóng' : 'Đóng',
                        _liveSummary?.camInOnline == false ? const Color(0xFFEF4444) : const Color(0xFF10B981),
                      ),
                      const SizedBox(width: 5),
                      _buildGateStatusItem(
                        'Ra A',
                        _liveSummary?.laneOut.isBarrierOpen == true ? 'Mở' : 'Đóng',
                        _liveSummary?.laneOut.isBarrierOpen == true ? const Color(0xFF10B981) : const Color(0xFF64748B),
                      ),
                      const SizedBox(width: 5),
                      _buildGateStatusItem(
                        'Ra B',
                        _liveSummary?.camOutOnline == false ? 'Mất sóng' : 'Đóng',
                        _liveSummary?.camOutOnline == false ? const Color(0xFFEF4444) : const Color(0xFF10B981),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),

            const Text(
              'CÔNG CỤ TÁC NGHIỆP TRỰC TIẾP',
              style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: AppTheme.textMuted, letterSpacing: 0.5),
            ),
            const SizedBox(height: 6),

            // 0. Quản lý & Giám sát Mặt bằng Kiosk
            _buildActionCard(
              context: context,
              title: 'Giám Sát Mặt Bằng & Kiosk Bến',
              subtitle: 'Tra cứu danh bạ quầy theo tầng, kiểm tra trạng thái thuê/trống, gọi nhanh chủ hộ và kiểm soát chốt số kỳ này.',
              icon: Icons.storefront_outlined,
              iconColor: const Color(0xFF0284C7),
              badgeText: 'MẶT BẰNG',
              badgeColor: const Color(0xFFE0F2FE),
              badgeTextColor: const Color(0xFF0369A1),
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(builder: (_) => const StaffKioskDirectoryScreen()),
                );
              },
            ),
            const SizedBox(height: 8),

            // 1. Ghi điện nước
            _buildActionCard(
              context: context,
              title: 'Ghi Chỉ Số Điện & Nước',
              subtitle: 'Chụp ảnh công tơ qua AI OCR, tự động nhận diện chỉ số kWh & m³, hỗ trợ lưu offline khi mất sóng.',
              icon: Icons.speed_outlined,
              iconColor: AppTheme.brandAmber,
              badgeText: 'ĐIỆN NƯỚC',
              badgeColor: AppTheme.brandAmber.withAlpha(30),
              badgeTextColor: Colors.orange.shade900,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(builder: (_) => const UtilityRecordingScreen()),
                );
              },
            ),
            const SizedBox(height: 8),

            // 2. Lập biên bản vi phạm
            _buildActionCard(
              context: context,
              title: 'Lập Biên Bản Vi Phạm Trật Tự',
              subtitle: 'Ghi nhận hành vi lấn chiếm, gắn ảnh bằng chứng GPS và chữ ký điện tử cảm ứng trực tiếp.',
              icon: Icons.assignment_late_outlined,
              iconColor: AppTheme.brandDanger,
              badgeText: 'VI PHẠM',
              badgeColor: AppTheme.brandDanger.withAlpha(25),
              badgeTextColor: AppTheme.brandDanger,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(builder: (_) => const ViolationReportScreen()),
                );
              },
            ),
            const SizedBox(height: 8),

            // 3. Giám sát cổng & Barie khẩn
            _buildActionCard(
              context: context,
              title: 'Giám Sát Cổng & Mở Barie Khẩn',
              subtitle: 'Kích hoạt mở cưỡng chế cổng xe ưu tiên (Cứu thương, Cứu hỏa) ghi nhận lý do an toàn.',
              icon: Icons.door_sliding_outlined,
              iconColor: AppTheme.brandEmerald,
              badgeText: 'BARIE KHẨN',
              badgeColor: AppTheme.brandEmerald.withAlpha(25),
              badgeTextColor: const Color(0xFF065F46),
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(builder: (_) => const GateEmergencyScreen()),
                );
              },
            ),
            const SizedBox(height: 8),
            OutlinedButton.icon(
              onPressed: () => _openRecentRecordsSheet(context),
              icon: const Icon(Icons.history_edu_outlined, size: 18),
              label: const Text('Nhật ký chốt số & biên bản ca trực'),
            ),
            const SizedBox(height: 16),
          ],
        ),
      ),
    );
  }

  Widget _buildGateStatusItem(String name, String status, Color color, {bool isAlert = false}) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 4),
        decoration: BoxDecoration(
          color: isAlert ? const Color(0xFFFEF3C7) : const Color(0xFFF1F5F9),
          borderRadius: BorderRadius.circular(8),
          border: isAlert ? Border.all(color: const Color(0xFFF59E0B).withAlpha(120)) : null,
        ),
        child: Column(
          children: [
            Text(
              name,
              style: TextStyle(fontSize: 9, color: isAlert ? const Color(0xFF92400E) : const Color(0xFF64748B), fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 1),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  width: 5,
                  height: 5,
                  decoration: BoxDecoration(
                    color: color,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 3),
                Text(
                  status,
                  style: TextStyle(
                    fontSize: 9.5,
                    fontWeight: FontWeight.w800,
                    color: isAlert ? const Color(0xFFB45309) : const Color(0xFF0F172A),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildActionCard({
    required BuildContext context,
    required String title,
    required String subtitle,
    required IconData icon,
    required Color iconColor,
    required String badgeText,
    required Color badgeColor,
    required Color badgeTextColor,
    required VoidCallback onTap,
  }) {
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(14),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: const Color(0xFFE2E8F0)),
            boxShadow: const [
              BoxShadow(color: Color(0x060B1C30), blurRadius: 4, offset: Offset(0, 1)),
            ],
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 38,
                height: 38,
                decoration: BoxDecoration(
                  color: iconColor.withAlpha(20),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(icon, color: iconColor, size: 20),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Flexible(
                          child: Text(
                            title,
                            style: const TextStyle(
                              color: Color(0xFF0B1C30),
                              fontWeight: FontWeight.w800,
                              fontSize: 13,
                            ),
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1.5),
                          decoration: BoxDecoration(
                            color: badgeColor,
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Text(
                            badgeText,
                            style: TextStyle(color: badgeTextColor, fontSize: 8.5, fontWeight: FontWeight.w900),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Text(
                      subtitle,
                      style: const TextStyle(fontSize: 11, color: Color(0xFF64748B), height: 1.3),
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right, color: Color(0xFF94A3B8), size: 18),
            ],
          ),
        ),
      ),
    );
  }
}
