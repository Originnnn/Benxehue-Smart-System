import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/enum_labels.dart';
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
  String? _statsError;
  DateTime? _lastStatsSuccessAt;

  String _formatClock(DateTime value) {
    String two(int n) => n.toString().padLeft(2, '0');
    return '${two(value.hour)}:${two(value.minute)}:${two(value.second)}';
  }

  @override
  void initState() {
    super.initState();
    _loadLiveStats();
  }

  Future<void> _loadLiveStats() async {
    setState(() {
      _isLoadingStats = true;
      _statsError = null;
    });
    try {
      final data = await ref
          .read(staffRepositoryProvider)
          .fetchGateMonitorLive();
      if (!mounted) return;
      setState(() {
        _liveSummary = data;
        _isLoadingStats = false;
        _statsError = null;
        _lastStatsSuccessAt = DateTime.now();
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _liveSummary = null;
        _isLoadingStats = false;
        _statsError = e is ApiException
            ? e.message
            : 'Không tải được dữ liệu cổng.';
      });
    }
  }

  Future<void> _openRecentRecordsSheet(BuildContext context) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(AppTheme.radiusSheet),
        ),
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
                  child: Text(
                    'Không tải được nhật ký ca trực: ${snapshot.error}',
                    textAlign: TextAlign.center,
                  ),
                ),
              );
            }
            final data = snapshot.data ?? const {};
            final bills = (data['utility_bills'] as List? ?? const [])
                .whereType<Map<String, dynamic>>()
                .toList();
            final violations = (data['violations'] as List? ?? const [])
                .whereType<Map<String, dynamic>>()
                .toList();

            return ListView(
              controller: scrollCtrl,
              padding: const EdgeInsets.all(16),
              children: [
                const Text(
                  'Nhật Ký Tác Nghiệp Gần Đây',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w800,
                    color: AppTheme.darkSlate,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  'Chốt số điện nước (${bills.length})',
                  style: AppTheme.tabularNums(
                    const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                  ),
                ),
                const SizedBox(height: 6),
                if (bills.isEmpty)
                  const Text(
                    'Chưa có hóa đơn điện nước nào gần đây.',
                    style: TextStyle(color: AppTheme.textMuted, fontSize: 12),
                  )
                else
                  ...bills.map((b) {
                    final billingPeriod =
                        (b['billing_period'] ?? b['billing_month'] ?? '')
                            .toString();
                    return ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: const Icon(
                        Icons.electric_bolt,
                        color: AppTheme.warningText,
                      ),
                      title: Text(
                        '${b['kiosk_code'] ?? "Kiosk"} • $billingPeriod',
                        style: const TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 13,
                        ),
                      ),
                      subtitle: Text(
                        'Mã: ${b['reference_code'] ?? "--"} • ${EnumLabels.billStatus(b['status']?.toString())}',
                        style: const TextStyle(fontSize: 11.5),
                      ),
                      trailing: Text(
                        CurrencyFormatter.formatVnd(
                          (b['total_amount'] as num?)?.toDouble() ?? 0,
                        ),
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            fontWeight: FontWeight.w700,
                            fontSize: 12,
                          ),
                        ),
                      ),
                    );
                  }),
                const Divider(height: 24),
                Text(
                  'Biên bản vi phạm (${violations.length})',
                  style: AppTheme.tabularNums(
                    const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                  ),
                ),
                const SizedBox(height: 6),
                if (violations.isEmpty)
                  const Text(
                    'Chưa có biên bản vi phạm nào gần đây.',
                    style: TextStyle(color: AppTheme.textMuted, fontSize: 12),
                  )
                else
                  ...violations.map((v) {
                    final createdAt =
                        (v['created_at_formatted'] ?? v['created_at'] ?? '')
                            .toString();
                    return ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: const Icon(
                        Icons.assignment_late,
                        color: AppTheme.dangerText,
                      ),
                      title: Text(
                        '${v['title'] ?? "Biên bản"}',
                        style: const TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 13,
                        ),
                      ),
                      subtitle: Text(
                        '${v['kiosk_code'] ?? "Hiện trường"} • $createdAt',
                        style: const TextStyle(fontSize: 11.5),
                      ),
                      trailing: Text(
                        EnumLabels.violationStatus(v['status']?.toString()),
                        style: const TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    );
                  }),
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
    if (parts.length == 1) {
      return parts[0].substring(0, parts[0].length.clamp(1, 2)).toUpperCase();
    }
    return (parts.first[0] + parts.last[0]).toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);
    final session = authState.session;
    final user = session?.user;
    final staffName = (user != null && user.name.isNotEmpty)
        ? user.name
        : 'Cán bộ Điều độ Bến';
    final staffCode =
        user?.employeeCode ?? (user?.id != null ? 'NV-${user!.id}' : '--');
    final department = user?.department ?? 'Cán bộ Điều độ & An ninh';
    final initials = _getInitials(staffName);

    final statsAvailable = _liveSummary != null;
    final inYardText = statsAvailable
        ? '${_liveSummary!.vehiclesInYard}'
        : '--';
    final todayExitsText = statsAvailable
        ? '${_liveSummary!.todayExits}'
        : '--';
    final todayEntriesText = statsAvailable
        ? '${_liveSummary!.todayEntries}'
        : '--';
    final statsLabel = _statsError != null
        ? 'MẤT KẾT NỐI'
        : (statsAvailable ? 'TRỰC TUYẾN' : 'ĐANG NỐI...');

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
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      color: AppTheme.brandPrimary,
                    ),
                  )
                : const Icon(Icons.refresh),
            onPressed: () async {
              await _loadLiveStats();
              if (context.mounted) {
                final error = _statsError;
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(
                    content: Text(
                      error == null
                          ? 'Đã cập nhật trạng thái thiết bị & cổng bến.'
                          : 'Không cập nhật được dữ liệu cổng: $error',
                    ),
                    backgroundColor: error == null ? null : AppTheme.dangerText,
                  ),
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
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                border: Border.all(color: AppTheme.slate200),
                boxShadow: AppTheme.cardShadow,
              ),
              child: Row(
                children: [
                  CircleAvatar(
                    radius: 20,
                    backgroundColor: AppTheme.darkSlate,
                    child: Text(
                      initials,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 13,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          department,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 10.5,
                            color: AppTheme.textMuted,
                          ),
                        ),
                        Text(
                          '$staffName ($staffCode)',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            color: AppTheme.darkSlate,
                            fontWeight: FontWeight.w800,
                            fontSize: 13.5,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 5,
                            vertical: 1,
                          ),
                          decoration: BoxDecoration(
                            color: AppTheme.brandPrimaryLight,
                            borderRadius: BorderRadius.circular(
                              AppTheme.radiusSmall,
                            ),
                          ),
                          child: Text(
                            '${_getCurrentShift()} • Bến xe Phía Nam TP. Huế',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: AppTheme.brandPrimaryDark,
                              fontSize: 9.5,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 7,
                      vertical: 3,
                    ),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimaryLight,
                      borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                    ),
                    child: const Text(
                      'Vận hành',
                      style: TextStyle(
                        color: AppTheme.brandPrimary,
                        fontSize: 10,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),

            if (_statsError != null) ...[
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: AppTheme.dangerBg,
                  borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                  border: Border.all(color: AppTheme.dangerText.withAlpha(80)),
                ),
                child: Text(
                  'Không tải được dữ liệu cổng: $_statsError',
                  style: const TextStyle(color: AppTheme.dangerText),
                ),
              ),
              const SizedBox(height: 8),
            ] else if (_lastStatsSuccessAt != null) ...[
              Text(
                'Dữ liệu cổng cập nhật lúc ${_formatClock(_lastStatsSuccessAt!)}',
                style: const TextStyle(fontSize: 10, color: AppTheme.textMuted),
              ),
              const SizedBox(height: 4),
            ],
            // Station Realtime Stats (Dynamic Gate Live Stats)
            Row(
              children: [
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 8,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: AppTheme.slate200),
                      boxShadow: AppTheme.cardShadow,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'XE TRONG BẾN',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: AppTheme.textMuted,
                          ),
                        ),
                        const SizedBox(height: 1),
                        Text.rich(
                          TextSpan(
                            children: [
                              TextSpan(
                                text: inYardText,
                                style: AppTheme.tabularNums(
                                  const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w900,
                                    color: AppTheme.brandPrimary,
                                  ),
                                ),
                              ),
                              const TextSpan(
                                text: ' xe',
                                style: TextStyle(
                                  fontSize: 10,
                                  color: AppTheme.textMuted,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          statsAvailable
                              ? 'Số liệu thực từ lần đồng bộ gần nhất'
                              : 'Chưa có số liệu cổng',
                          style: const TextStyle(
                            fontSize: 9,
                            color: AppTheme.textMuted,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 8,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: AppTheme.slate200),
                      boxShadow: AppTheme.cardShadow,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'XUẤT BẾN HÔM NAY',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: AppTheme.textMuted,
                          ),
                        ),
                        const SizedBox(height: 1),
                        Text.rich(
                          TextSpan(
                            children: [
                              TextSpan(
                                text: todayExitsText,
                                style: AppTheme.tabularNums(
                                  const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w900,
                                    color: AppTheme.brandPrimary,
                                  ),
                                ),
                              ),
                              const TextSpan(
                                text: ' lượt',
                                style: TextStyle(
                                  fontSize: 10,
                                  color: AppTheme.textMuted,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 4),
                        Row(
                          children: [
                            const Icon(
                              Icons.login_rounded,
                              size: 11,
                              color: AppTheme.brandPrimary,
                            ),
                            const SizedBox(width: 3),
                            Expanded(
                              child: Text(
                                'Lượt vào hôm nay: $todayEntriesText',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 9,
                                  color: AppTheme.brandPrimary,
                                  fontWeight: FontWeight.bold,
                                ),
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

            // Barrier Gates & AI Camera Status Card (Dynamic IoT hardware state)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.slate200),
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
                          'TRẠNG THÁI HỆ THỐNG CỔNG & CAMERA',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 9.5,
                            fontWeight: FontWeight.w800,
                            color: AppTheme.slate600,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 5,
                          vertical: 1,
                        ),
                        decoration: BoxDecoration(
                          color: _statsError != null
                              ? AppTheme.dangerBg
                              : AppTheme.brandPrimaryLight,
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusSmall,
                          ),
                        ),
                        child: Text(
                          statsLabel,
                          style: TextStyle(
                            color: _statsError != null
                                ? AppTheme.dangerText
                                : AppTheme.brandPrimaryDark,
                            fontSize: 9,
                            fontWeight: FontWeight.w900,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Row(
                    children: [
                      _buildGateStatusItem(
                        'Barrier Vào',
                        !statsAvailable
                            ? '--'
                            : (_liveSummary!.laneIn.isBarrierOpen
                                  ? 'Mở'
                                  : 'Đóng'),
                        !statsAvailable
                            ? AppTheme.textMuted
                            : (_liveSummary!.laneIn.isBarrierOpen
                                  ? AppTheme.brandEmerald
                                  : AppTheme.textMuted),
                      ),
                      const SizedBox(width: 5),
                      _buildGateStatusItem(
                        'Barrier Ra',
                        !statsAvailable
                            ? '--'
                            : (_liveSummary!.laneOut.isBarrierOpen
                                  ? 'Mở'
                                  : 'Đóng'),
                        !statsAvailable
                            ? AppTheme.textMuted
                            : (_liveSummary!.laneOut.isBarrierOpen
                                  ? AppTheme.brandEmerald
                                  : AppTheme.textMuted),
                      ),
                      const SizedBox(width: 5),
                      _buildGateStatusItem(
                        'Camera Làn Vào',
                        !statsAvailable
                            ? '--'
                            : (_liveSummary!.camInOnline
                                  ? 'Trực tuyến'
                                  : 'Mất kết nối'),
                        !statsAvailable
                            ? AppTheme.textMuted
                            : (_liveSummary!.camInOnline
                                  ? AppTheme.brandEmerald
                                  : AppTheme.dangerText),
                      ),
                      const SizedBox(width: 5),
                      _buildGateStatusItem(
                        'Camera Làn Ra',
                        !statsAvailable
                            ? '--'
                            : (_liveSummary!.camOutOnline
                                  ? 'Trực tuyến'
                                  : 'Mất kết nối'),
                        !statsAvailable
                            ? AppTheme.textMuted
                            : (_liveSummary!.camOutOnline
                                  ? AppTheme.brandEmerald
                                  : AppTheme.dangerText),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),

            const Text(
              'CÔNG CỤ TÁC NGHIỆP TRỰC TIẾP',
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w800,
                color: AppTheme.textMuted,
                letterSpacing: 0.5,
              ),
            ),
            const SizedBox(height: 6),

            // 0. Quản lý & Giám sát Mặt bằng Kiosk
            _buildActionCard(
              context: context,
              title: 'Giám Sát Mặt Bằng & Kiosk Bến',
              subtitle:
                  'Tra cứu danh bạ quầy theo tầng, kiểm tra trạng thái thuê/trống, gọi nhanh chủ hộ và kiểm soát chốt số kỳ này.',
              icon: Icons.storefront_outlined,
              iconColor: AppTheme.brandPrimary,
              badgeText: 'MẶT BẰNG',
              badgeColor: AppTheme.brandPrimaryLight,
              badgeTextColor: AppTheme.brandPrimary,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const StaffKioskDirectoryScreen(),
                  ),
                );
              },
            ),
            const SizedBox(height: 8),

            // 1. Ghi điện nước
            _buildActionCard(
              context: context,
              title: 'Ghi Chỉ Số Điện & Nước',
              subtitle:
                  'Chụp ảnh đối chứng công tơ, cảnh báo chỉ số bất thường và hỗ trợ lưu ngoại tuyến.',
              icon: Icons.speed_outlined,
              iconColor: AppTheme.warningText,
              badgeText: 'ĐIỆN NƯỚC',
              badgeColor: AppTheme.brandAmber.withAlpha(30),
              badgeTextColor: AppTheme.warningText,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const UtilityRecordingScreen(),
                  ),
                );
              },
            ),
            const SizedBox(height: 8),

            // 2. Lập biên bản vi phạm
            _buildActionCard(
              context: context,
              title: 'Lập Biên Bản Vi Phạm Trật Tự',
              subtitle:
                  'Ghi nhận hành vi lấn chiếm, gắn ảnh bằng chứng GPS và chữ ký điện tử cảm ứng trực tiếp.',
              icon: Icons.assignment_late_outlined,
              iconColor: AppTheme.dangerText,
              badgeText: 'VI PHẠM',
              badgeColor: AppTheme.dangerText.withAlpha(25),
              badgeTextColor: AppTheme.dangerText,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const ViolationReportScreen(),
                  ),
                );
              },
            ),
            const SizedBox(height: 8),

            // 3. Giám sát cổng & Barie khẩn
            _buildActionCard(
              context: context,
              title: 'Giám Sát Cổng & Mở Barie Khẩn',
              subtitle:
                  'Kích hoạt mở cưỡng chế cổng xe ưu tiên (Cứu thương, Cứu hỏa) ghi nhận lý do an toàn.',
              icon: Icons.door_sliding_outlined,
              iconColor: AppTheme.brandEmerald,
              badgeText: 'BARIE KHẨN',
              badgeColor: AppTheme.brandEmerald.withAlpha(25),
              badgeTextColor: AppTheme.brandPrimaryDark,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const GateEmergencyScreen(),
                  ),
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

  Widget _buildGateStatusItem(
    String name,
    String status,
    Color color, {
    bool isAlert = false,
  }) {
    return Expanded(
      child: Semantics(
        excludeSemantics: true,
        label: '$name: $status',
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 4),
          decoration: BoxDecoration(
            color: isAlert ? AppTheme.warningBg : AppTheme.slate100,
            borderRadius: BorderRadius.circular(8),
            border: isAlert
                ? Border.all(color: AppTheme.brandAmber.withAlpha(120))
                : null,
          ),
          child: Column(
            children: [
              Text(
                name,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: 9,
                  color: isAlert ? AppTheme.warningText : AppTheme.textMuted,
                  fontWeight: FontWeight.bold,
                ),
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
                  Flexible(
                    child: Text(
                      status,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 9.5,
                        fontWeight: FontWeight.w800,
                        color: isAlert
                            ? AppTheme.warningText
                            : AppTheme.darkSlate,
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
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
    return Semantics(
      button: true,
      excludeSemantics: true,
      label: '$title. $subtitle',
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              border: Border.all(color: AppTheme.slate200),
              boxShadow: AppTheme.cardShadow,
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: 38,
                  height: 38,
                  decoration: BoxDecoration(
                    color: iconColor.withAlpha(20),
                    borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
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
                                color: AppTheme.darkSlate,
                                fontWeight: FontWeight.w800,
                                fontSize: 13,
                              ),
                            ),
                          ),
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 5,
                              vertical: 1.5,
                            ),
                            decoration: BoxDecoration(
                              color: badgeColor,
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusSmall,
                              ),
                            ),
                            child: Text(
                              badgeText,
                              style: TextStyle(
                                color: badgeTextColor,
                                fontSize: 8.5,
                                fontWeight: FontWeight.w900,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 3),
                      Text(
                        subtitle,
                        style: const TextStyle(
                          fontSize: 11,
                          color: AppTheme.textMuted,
                          height: 1.3,
                        ),
                      ),
                    ],
                  ),
                ),
                const Icon(
                  Icons.chevron_right,
                  color: AppTheme.textMuted,
                  size: 18,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
