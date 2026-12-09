import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/staff_repository.dart';
import '../domain/staff_models.dart';
import 'utility_recording_screen.dart';
import 'violation_report_screen.dart';

class StaffKioskDirectoryScreen extends ConsumerStatefulWidget {
  const StaffKioskDirectoryScreen({super.key});

  @override
  ConsumerState<StaffKioskDirectoryScreen> createState() => _StaffKioskDirectoryScreenState();
}

class _StaffKioskDirectoryScreenState extends ConsumerState<StaffKioskDirectoryScreen> {
  final TextEditingController _searchController = TextEditingController();
  String _selectedFloor = 'all';
  String _selectedStatus = 'all';

  StaffKioskDirectoryBundle? _bundle;
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadDirectory);
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadDirectory() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final res = await ref.read(staffRepositoryProvider).fetchKiosksDirectory(
            floor: _selectedFloor,
            status: _selectedStatus,
            search: _searchController.text.trim(),
          );
      if (!mounted) return;
      setState(() {
        _bundle = res;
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

  Future<void> _callCustomer(String? phone) async {
    if (phone == null || phone.trim().isEmpty || phone == '---') {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Không có số điện thoại liên hệ của chủ Kiosk.')),
      );
      return;
    }

    HapticFeedback.selectionClick();
    await Clipboard.setData(ClipboardData(text: phone));
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Đã sao chép SĐT chủ hộ: $phone (Sẵn sàng gọi điện)'),
          action: SnackBarAction(
            label: 'ĐÃ HIỂU',
            onPressed: () {},
          ),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Giám Sát Mặt Bằng Kiosk'),
        actions: [
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Làm mới danh sách',
            icon: const Icon(Icons.refresh),
            onPressed: _loadDirectory,
          ),
        ],
      ),
      body: RefreshIndicator(
        color: AppTheme.brandPrimary,
        onRefresh: _loadDirectory,
        child: ListView(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          children: [
            // Thẻ thống kê tổng quan
            if (_bundle != null) _buildSummaryHeader(_bundle!.summary),
            const SizedBox(height: 12),

            // Thanh tìm kiếm
            _buildSearchBar(),
            const SizedBox(height: 10),

            // Thanh lọc Tầng & Trạng thái
            _buildFilterChips(),
            const SizedBox(height: 14),

            // Trạng thái Loading / Error / Empty / Danh sách
            if (_isLoading)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 40),
                child: Center(child: CircularProgressIndicator(color: AppTheme.brandPrimary)),
              )
            else if (_errorMessage != null)
              _buildErrorCard()
            else if (_bundle == null || _bundle!.kiosks.isEmpty)
              _buildEmptyCard()
            else
              ..._bundle!.kiosks.map((kiosk) => _buildKioskCard(kiosk)),

            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildSummaryHeader(StaffKioskDirectorySummary summary) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF0F172A), Color(0xFF1E293B)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(18),
        boxShadow: const [
          BoxShadow(color: Color(0x1A000000), blurRadius: 8, offset: Offset(0, 3)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Expanded(
                child: Row(
                  children: [
                    Icon(Icons.storefront_rounded, color: Color(0xFF38BDF8), size: 20),
                    SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Hiện Trạng Mặt Bằng Kiosk',
                        style: TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 13.5),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: Colors.white.withAlpha(30),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  '${summary.totalKiosks} Kiosk',
                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 11),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              _buildSummaryStatItem(
                label: 'Đang thuê',
                value: '${summary.occupiedKiosks}',
                color: const Color(0xFF34D399),
              ),
              const SizedBox(width: 8),
              _buildSummaryStatItem(
                label: 'Còn trống',
                value: '${summary.availableKiosks}',
                color: const Color(0xFF60A5FA),
              ),
              const SizedBox(width: 8),
              _buildSummaryStatItem(
                label: 'Bảo trì / Sửa',
                value: '${summary.maintenanceKiosks}',
                color: const Color(0xFFFBBF24),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildSummaryStatItem({required String label, required String value, required Color color}) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 8),
        decoration: BoxDecoration(
          color: Colors.white.withAlpha(15),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: color.withAlpha(60)),
        ),
        child: Column(
          children: [
            Text(
              value,
              style: TextStyle(color: color, fontSize: 18, fontWeight: FontWeight.w900),
            ),
            const SizedBox(height: 2),
            Text(
              label,
              style: const TextStyle(color: Colors.white70, fontSize: 10.5),
              textAlign: TextAlign.center,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSearchBar() {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: const [
          BoxShadow(color: Color(0x06000000), blurRadius: 4, offset: Offset(0, 1)),
        ],
      ),
      child: TextField(
        controller: _searchController,
        textInputAction: TextInputAction.search,
        onSubmitted: (_) => _loadDirectory(),
        decoration: InputDecoration(
          hintText: 'Tìm theo mã KS-101, tên quầy, chủ hộ...',
          hintStyle: const TextStyle(fontSize: 13, color: AppTheme.textMuted),
          prefixIcon: const Icon(Icons.search, color: AppTheme.brandPrimary, size: 20),
          suffixIcon: _searchController.text.isNotEmpty
              ? IconButton(
                  icon: const Icon(Icons.clear, size: 18),
                  onPressed: () {
                    _searchController.clear();
                    _loadDirectory();
                  },
                )
              : null,
          border: InputBorder.none,
          contentPadding: const EdgeInsets.symmetric(vertical: 12, horizontal: 14),
        ),
      ),
    );
  }

  Widget _buildFilterChips() {
    final floors = ['all', 'Tầng 1', 'Tầng 2', 'Ngoài trời'];
    final statuses = [
      {'val': 'all', 'label': 'Tất cả trạng thái'},
      {'val': 'occupied', 'label': 'Đang thuê'},
      {'val': 'available', 'label': 'Còn trống'},
      {'val': 'maintenance', 'label': 'Sửa chữa'},
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Hàng lọc Tầng
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: floors.map((f) {
              final isSel = _selectedFloor == f;
              final label = f == 'all' ? 'Tất cả tầng' : f;
              return Padding(
                padding: const EdgeInsets.only(right: 6),
                child: FilterChip(
                  label: Text(label),
                  selected: isSel,
                  selectedColor: AppTheme.brandPrimary.withAlpha(30),
                  checkmarkColor: AppTheme.brandPrimary,
                  labelStyle: TextStyle(
                    fontSize: 11.5,
                    fontWeight: isSel ? FontWeight.bold : FontWeight.w500,
                    color: isSel ? AppTheme.brandPrimary : AppTheme.darkSlate,
                  ),
                  onSelected: (val) {
                    setState(() => _selectedFloor = val ? f : 'all');
                    _loadDirectory();
                  },
                ),
              );
            }).toList(),
          ),
        ),
        const SizedBox(height: 4),

        // Hàng lọc Trạng thái
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: statuses.map((s) {
              final val = s['val']!;
              final isSel = _selectedStatus == val;
              return Padding(
                padding: const EdgeInsets.only(right: 6),
                child: ChoiceChip(
                  label: Text(s['label']!),
                  selected: isSel,
                  selectedColor: AppTheme.brandAmber.withAlpha(40),
                  labelStyle: TextStyle(
                    fontSize: 11,
                    fontWeight: isSel ? FontWeight.bold : FontWeight.w500,
                    color: isSel ? const Color(0xFFB45309) : AppTheme.textMuted,
                  ),
                  onSelected: (_) {
                    setState(() => _selectedStatus = val);
                    _loadDirectory();
                  },
                ),
              );
            }).toList(),
          ),
        ),
      ],
    );
  }

  Widget _buildKioskCard(StaffKioskItem kiosk) {
    final hasOccupant = kiosk.isOccupied && kiosk.customerName != null;
    final isBilled = kiosk.isBilledThisMonth;

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: kiosk.pendingViolationsCount > 0
              ? AppTheme.brandDanger.withAlpha(150)
              : AppTheme.cardBorder,
        ),
        boxShadow: const [
          BoxShadow(color: Color(0x06000000), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header Card: Mã Kiosk, Tầng, Diện tích, Badge trạng thái
          Row(
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: AppTheme.brandPrimary.withAlpha(20),
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(color: AppTheme.brandPrimary.withAlpha(80)),
                ),
                child: Text(
                  kiosk.code,
                  style: const TextStyle(
                    color: AppTheme.brandPrimary,
                    fontWeight: FontWeight.w900,
                    fontSize: 12.5,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  '${kiosk.floor} • ${kiosk.area.toStringAsFixed(1)} m²',
                  style: const TextStyle(fontSize: 11.5, color: AppTheme.textMuted, fontWeight: FontWeight.w500),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: 6),
              _buildStatusBadge(kiosk),
            ],
          ),
          const SizedBox(height: 8),

          // Tên quầy thương mại
          Text(
            kiosk.name,
            style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14.5, color: AppTheme.darkSlate),
          ),
          const SizedBox(height: 6),

          // Thông tin chủ hộ & Hợp đồng
          if (hasOccupant) ...[
            Row(
              children: [
                const Icon(Icons.person_outline, size: 15, color: AppTheme.textMuted),
                const SizedBox(width: 4),
                Expanded(
                  child: Text(
                    'Chủ hộ: ${kiosk.customerName!}',
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AppTheme.darkSlate),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                if (kiosk.customerPhone != null)
                  InkWell(
                    onTap: () => _callCustomer(kiosk.customerPhone),
                    borderRadius: BorderRadius.circular(6),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(Icons.phone, size: 13, color: Color(0xFF2563EB)),
                          const SizedBox(width: 3),
                          Text(
                            kiosk.customerPhone!,
                            style: const TextStyle(fontSize: 11, color: Color(0xFF2563EB), fontWeight: FontWeight.bold),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 4),
          ] else ...[
            Row(
              children: [
                const Icon(Icons.info_outline, size: 14, color: Color(0xFF3B82F6)),
                const SizedBox(width: 4),
                Expanded(
                  child: Text(
                    kiosk.isMaintenance ? 'Mặt bằng đang được bảo trì kỹ thuật' : 'Mặt bằng sẵn sàng cho thuê mới',
                    style: TextStyle(
                      fontSize: 11.5,
                      color: kiosk.isMaintenance ? const Color(0xFFD97706) : const Color(0xFF2563EB),
                      fontStyle: FontStyle.italic,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
          ],

          // Hàng cờ trạng thái: Điện nước tháng này + Vi phạm trật tự
          Wrap(
            spacing: 6,
            runSpacing: 4,
            children: [
              if (hasOccupant)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),
                  decoration: BoxDecoration(
                    color: isBilled ? const Color(0xFFECFDF5) : const Color(0xFFFFFBEB),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(
                      color: isBilled ? const Color(0xFFA7F3D0) : const Color(0xFFFDE68A),
                    ),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        isBilled ? Icons.check_circle : Icons.warning_amber_rounded,
                        size: 13,
                        color: isBilled ? const Color(0xFF059669) : const Color(0xFFD97706),
                      ),
                      const SizedBox(width: 4),
                      Text(
                        isBilled
                            ? 'Đã chốt T${DateTime.now().month} (${CurrencyFormatter.formatVnd(kiosk.thisMonthBillAmount)})'
                            : 'Chưa chốt số T${DateTime.now().month}',
                        style: TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.bold,
                          color: isBilled ? const Color(0xFF047857) : const Color(0xFFB45309),
                        ),
                      ),
                    ],
                  ),
                ),
              if (kiosk.pendingViolationsCount > 0)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFFEF2F2),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(color: const Color(0xFFFECDD3)),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(Icons.report_problem, size: 13, color: Color(0xFFDC2626)),
                      const SizedBox(width: 4),
                      Text(
                        'Có ${kiosk.pendingViolationsCount} vi phạm trật tự',
                        style: const TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.bold,
                          color: Color(0xFFB91C1C),
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
          const SizedBox(height: 10),

          // Action Triggers: Ghi điện nước & Lập biên bản
          Container(
            padding: const EdgeInsets.only(top: 8),
            decoration: const BoxDecoration(
              border: Border(top: BorderSide(color: Color(0xFFF1F5F9))),
            ),
            child: Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      side: const BorderSide(color: AppTheme.cardBorder),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => ViolationReportScreen(initialKioskCode: kiosk.code),
                        ),
                      );
                    },
                    icon: const Icon(Icons.assignment_late_outlined, size: 14, color: AppTheme.brandDanger),
                    label: const Text('Lập Biên Bản', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.darkSlate)),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: AppTheme.brandPrimary,
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => UtilityRecordingScreen(initialKioskCode: kiosk.code),
                        ),
                      );
                    },
                    icon: const Icon(Icons.speed, size: 14),
                    label: const Text('Ghi Điện Nước', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatusBadge(StaffKioskItem kiosk) {
    Color bg;
    Color text;
    String label;

    if (kiosk.isOccupied) {
      bg = const Color(0xFFECFDF5);
      text = const Color(0xFF047857);
      label = 'Đang thuê';
    } else if (kiosk.isMaintenance) {
      bg = const Color(0xFFFFFBEB);
      text = const Color(0xFFB45309);
      label = 'Bảo trì';
    } else {
      bg = const Color(0xFFEFF6FF);
      text = const Color(0xFF1D4ED8);
      label = 'Còn trống';
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        label,
        style: TextStyle(color: text, fontSize: 10, fontWeight: FontWeight.w800),
      ),
    );
  }

  Widget _buildEmptyCard() {
    return Container(
      padding: const EdgeInsets.all(32),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.cardBorder),
      ),
      child: Column(
        children: [
          Icon(Icons.storefront_outlined, size: 48, color: Colors.grey.shade400),
          const SizedBox(height: 12),
          const Text(
            'Không tìm thấy Kiosk phù hợp',
            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: AppTheme.darkSlate),
          ),
          const SizedBox(height: 4),
          const Text(
            'Thử thay đổi từ khóa tìm kiếm hoặc bỏ chọn các bộ lọc tầng / trạng thái.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
          ),
        ],
      ),
    );
  }

  Widget _buildErrorCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFFFEF2F2),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFFECDD3)),
      ),
      child: Column(
        children: [
          const Icon(Icons.error_outline, color: Color(0xFFEF4444), size: 36),
          const SizedBox(height: 8),
          const Text(
            'Lỗi tải danh bạ Kiosk',
            style: TextStyle(fontWeight: FontWeight.bold, color: Color(0xFFB91C1C)),
          ),
          const SizedBox(height: 4),
          Text(
            _errorMessage ?? '',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12, color: Color(0xFF991B1B)),
          ),
          const SizedBox(height: 12),
          ElevatedButton.icon(
            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.brandPrimary),
            onPressed: _loadDirectory,
            icon: const Icon(Icons.refresh, size: 16),
            label: const Text('Thử Lại'),
          ),
        ],
      ),
    );
  }
}
