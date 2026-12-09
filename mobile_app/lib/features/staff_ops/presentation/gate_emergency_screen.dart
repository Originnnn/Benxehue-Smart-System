import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/staff_repository.dart';
import '../domain/staff_models.dart';

class GateEmergencyScreen extends ConsumerStatefulWidget {
  const GateEmergencyScreen({super.key});

  @override
  ConsumerState<GateEmergencyScreen> createState() => _GateEmergencyScreenState();
}

class _GateEmergencyScreenState extends ConsumerState<GateEmergencyScreen> {
  GateMonitorSummary? _summary;
  bool _isLoading = true;
  String? _errorMessage;
  Timer? _pollingTimer;

  String _selectedGate = 'Cổng Ra A';
  String _selectedReason = '🚑 Xe cứu thương 115 / Cứu hỏa 114';
  final List<String> _reasons = [
    '🚑 Xe cứu thương 115 / Cứu hỏa 114',
    '⚠️ Mất kết nối trạm thu phí SmartGate',
    '🚗 Phương tiện chết máy tại cổng',
    '👮 Lệnh điều động đặc biệt của Ban Giám Đốc',
  ];

  @override
  void initState() {
    super.initState();
    _loadLive();
    // Tự động làm mới dữ liệu cổng mỗi 3 giây
    _pollingTimer = Timer.periodic(const Duration(seconds: 3), (_) {
      if (mounted) _loadLive(silent: true);
    });
  }

  @override
  void dispose() {
    _pollingTimer?.cancel();
    super.dispose();
  }

  Future<void> _loadLive({bool silent = false}) async {
    if (!silent) {
      setState(() => _isLoading = true);
    }

    try {
      final res = await ref.read(staffRepositoryProvider).fetchGateMonitorLive();
      if (!mounted) return;
      setState(() {
        _summary = res;
        _isLoading = false;
        _errorMessage = null;
      });
    } catch (e) {
      if (!mounted) return;
      if (!silent) {
        setState(() {
          _isLoading = false;
          _errorMessage = e.toString();
        });
      }
    }
  }

  Future<void> _promptBarrierOverride(String gateType, String gateName) async {
    String selectedReason = '🚑 Xe cứu thương 115 khẩn cấp';
    final List<String> reasons = [
      '🚑 Xe cứu thương 115 khẩn cấp',
      '🚒 Xe chữa cháy PCCC',
      '⚠️ Sự cố kẹt barie / lỗi kỹ thuật',
      '👮 Xe công vụ / Chỉ đạo Ban Quản Lý',
      '🔄 Khôi phục tự động (Auto)',
    ];

    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (context, setDlgState) => AlertDialog(
          title: Row(
            children: [
              const Icon(Icons.warning, color: Colors.red, size: 28),
              const SizedBox(width: 8),
              Expanded(child: Text('Mở Barie $gateName Khẩn Cấp')),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Lưu ý: Mọi lệnh can thiệp thủ công sẽ được ghi nhật ký an ninh (Audit Log) kèm tài khoản nhân viên.',
                style: TextStyle(fontSize: 12, color: Colors.black54),
              ),
              const SizedBox(height: 12),
              const Text('Chọn lý do can thiệp:', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
              const SizedBox(height: 6),
              DropdownButtonFormField<String>(
                isExpanded: true,
                initialValue: selectedReason,
                items: reasons.map((r) => DropdownMenuItem(value: r, child: Text(r, style: const TextStyle(fontSize: 13)))).toList(),
                onChanged: (val) => setDlgState(() => selectedReason = val ?? selectedReason),
                decoration: InputDecoration(
                  contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Hủy Bỏ'),
            ),
            ElevatedButton(
              onPressed: () => Navigator.of(ctx).pop(true),
              style: ElevatedButton.styleFrom(backgroundColor: Colors.red),
              child: const Text('XÁC NHẬN MỞ', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      ),
    );

    if (confirmed == true && mounted) {
      final action = selectedReason.contains('Khôi phục tự động') ? 'auto' : 'open';
      try {
        final msg = await ref.read(staffRepositoryProvider).overrideBarrier(
              gateType: gateType,
              action: action,
              reason: selectedReason,
            );
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(msg), backgroundColor: Colors.green),
        );
        _loadLive(silent: true);
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Lỗi: $e'), backgroundColor: Colors.red),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Giám Sát Cổng Bến'),
        backgroundColor: const Color(0xFF0F172A),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: () => _loadLive(),
          ),
        ],
      ),
      backgroundColor: const Color(0xFFF1F5F9),
      body: _isLoading && _summary == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                if (_errorMessage != null)
                  Card(
                    color: Colors.red.shade50,
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text(_errorMessage!, style: const TextStyle(color: Colors.red)),
                    ),
                  ),

                // Emergency Alert Header Banner matching Stitch Screen 9
                Container(
                  padding: const EdgeInsets.all(16),
                  margin: const EdgeInsets.only(bottom: 16),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      colors: [Color(0xFF991B1B), Color(0xFF7F1D1D)],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                    borderRadius: BorderRadius.circular(16),
                    boxShadow: const [
                      BoxShadow(color: Color(0x33DC2626), blurRadius: 10, offset: Offset(0, 4)),
                    ],
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.all(8),
                            decoration: BoxDecoration(
                              color: Colors.white.withAlpha(40),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: const Icon(Icons.warning_amber_rounded, color: Colors.white, size: 24),
                          ),
                          const SizedBox(width: 12),
                          const Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'ĐIỀU KHIỂN BARIE KHẨN CẤP',
                                  style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 15, letterSpacing: 0.5),
                                ),
                                Text(
                                  'Cứu thương 115 • PCCC 114 • Xe công vụ',
                                  style: TextStyle(color: Colors.white70, fontSize: 11),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 14),
                      // Sanctum Operator Security Indicator (No hardcoded PIN)
                      Row(
                        children: [
                          const Icon(Icons.verified_user_outlined, color: Colors.white70, size: 15),
                          const SizedBox(width: 6),
                          const Expanded(
                            child: Text(
                              'Ủy quyền mở barie được ghi nhật ký Sanctum',
                              style: TextStyle(color: Colors.white70, fontSize: 11),
                            ),
                          ),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                            decoration: BoxDecoration(
                              color: const Color(0xFF10B981),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: const Text('SANCTUM TOKEN', style: TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.bold)),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),

                // Step 1: Chọn cổng cần mở
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: const Color(0xFFE2E8F0)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('1. Chọn cổng cần can thiệp', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF0F172A))),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          _buildGateSelectButton('Cổng Vào 1', 'in'),
                          const SizedBox(width: 6),
                          _buildGateSelectButton('Cổng Vào 2', 'in'),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Row(
                        children: [
                          _buildGateSelectButton('Cổng Ra A', 'out', isAlert: true),
                          const SizedBox(width: 6),
                          _buildGateSelectButton('Cổng Ra B', 'out'),
                        ],
                      ),
                    ],
                  ),
                ),

                // Step 2: Lý do mở cưỡng bức
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: const Color(0xFFE2E8F0)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('2. Lý do can thiệp mở cổng', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF0F172A))),
                      const SizedBox(height: 6),
                      DropdownButtonFormField<String>(
                        isExpanded: true,
                        initialValue: _selectedReason,
                        items: _reasons.map((r) => DropdownMenuItem(value: r, child: Text(r, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)))).toList(),
                        onChanged: (val) => setState(() => _selectedReason = val ?? _selectedReason),
                        decoration: InputDecoration(
                          contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: const BorderSide(color: Color(0xFFCBD5E1))),
                        ),
                      ),
                    ],
                  ),
                ),

                // Big Red Emergency Hold CTA Button
                Container(
                  margin: const EdgeInsets.only(bottom: 16),
                  width: double.infinity,
                  height: 48,
                  child: ElevatedButton.icon(
                    onPressed: () {
                      final gateType = _selectedGate.contains('Vào') ? 'in' : 'out';
                      _promptBarrierOverride(gateType, _selectedGate);
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFFDC2626),
                      foregroundColor: Colors.white,
                      elevation: 4,
                      shadowColor: const Color(0x60DC2626),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                    ),
                    icon: const Icon(Icons.lock_open_rounded, size: 20),
                    label: const Text(
                      'XÁC NHẬN MỞ BARRIER CƯỠNG BỨC',
                      style: TextStyle(fontWeight: FontWeight.w900, fontSize: 12.5, letterSpacing: 0.5),
                    ),
                  ),
                ),

                // LÀN VÀO (CỔNG 01)
                _buildLaneCard(
                  title: 'CỔNG VÀO (LÀN 01)',
                  gateType: 'in',
                  laneInfo: _summary?.laneIn,
                  cardColor: Colors.blue.shade900,
                ),
                const SizedBox(height: 16),

                // LÀN RA (CỔNG 02)
                _buildLaneCard(
                  title: 'CỔNG RA (LÀN 02)',
                  gateType: 'out',
                  laneInfo: _summary?.laneOut,
                  cardColor: Colors.indigo.shade900,
                ),
                const SizedBox(height: 16),

                // Thẻ thông tin an ninh
                Card(
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Row(
                          children: [
                            Icon(Icons.shield_outlined, color: AppTheme.hueBlue),
                            SizedBox(width: 8),
                            Text('Quy Chuẩn An Ninh Cổng Bến', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                          ],
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          '• Barie tự động mở 90° khi xe khớp sóng RFID UHF + Biển số AI hợp lệ.\n'
                          '• Trong trường hợp khẩn cấp (cứu hỏa, cứu thương), nhân viên dùng nút Mở Khẩn Cấp trên màn hình này.\n'
                          '• Lệnh cưỡng chế giữ mở trong 30 giây, sau đó tự động trả về chế độ cảm biến thông minh.',
                          style: TextStyle(fontSize: 12, color: Color(0xFF475569), height: 1.5),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          'Thời gian máy chủ: ${_summary?.serverTime ?? 'Đang cập nhật...'}',
                          style: const TextStyle(fontSize: 11, fontStyle: FontStyle.italic, color: Colors.black45),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
    );
  }

  Widget _buildLaneCard({
    required String title,
    required String gateType,
    required GateLaneInfo? laneInfo,
    required Color cardColor,
  }) {
    final isOpen = laneInfo?.barrierState == 'open' || laneInfo?.barrierState == 'open_manual';

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 8, offset: Offset(0, 3))],
      ),
      child: Column(
        children: [
          // Header Barie
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: cardColor,
              borderRadius: const BorderRadius.vertical(top: Radius.circular(18)),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(title, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 14)),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(
                    color: isOpen ? Colors.green : Colors.red.shade700,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(isOpen ? Icons.lock_open : Icons.lock, size: 14, color: Colors.white),
                      const SizedBox(width: 4),
                      Text(
                        isOpen ? 'BARIE MỞ' : 'BARIE ĐÓNG',
                        style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.bold),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),

          // Nội dung xe mới nhất
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    // Biển số xe dập nổi
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        border: Border.all(color: Colors.black87, width: 2),
                        borderRadius: BorderRadius.circular(8),
                        boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 4)],
                      ),
                      child: Text(
                        laneInfo?.detectedPlate ?? 'CHỜ XE...',
                        style: const TextStyle(
                          fontFamily: 'monospace',
                          fontWeight: FontWeight.w900,
                          fontSize: 18,
                          letterSpacing: 2,
                        ),
                      ),
                    ),
                    Text(
                      laneInfo?.eventTime ?? '---',
                      style: const TextStyle(color: Colors.black45, fontSize: 13, fontWeight: FontWeight.w500),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text('Đơn vị: ${laneInfo?.operatorName ?? 'Khách vãng lai'}', style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
                if (gateType == 'out' && (laneInfo?.fee ?? 0) > 0) ...[
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      const Text('Cước phí bến: ', style: TextStyle(fontSize: 13, color: Colors.black54)),
                      Text(
                        CurrencyFormatter.formatVnd(laneInfo!.fee),
                        style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: Colors.green),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: laneInfo.paymentStatus == 'paid' ? Colors.green.shade50 : Colors.amber.shade50,
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          laneInfo.paymentStatus == 'paid' ? 'ĐÃ TRỪ VÍ' : 'CHỜ THU',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                            color: laneInfo.paymentStatus == 'paid' ? Colors.green.shade800 : Colors.amber.shade900,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
                const SizedBox(height: 16),

                // Nút mở barie khẩn cấp
                SizedBox(
                  width: double.infinity,
                  height: 44,
                  child: ElevatedButton.icon(
                    onPressed: () => _promptBarrierOverride(gateType, title),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.red.shade700,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    icon: const Icon(Icons.flash_on, color: Colors.white, size: 20),
                    label: Text(
                      'MỞ BARIE $title KHẨN CẤP',
                      style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 13),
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

  Widget _buildGateSelectButton(String name, String type, {bool isAlert = false}) {
    final isSelected = _selectedGate == name;
    return Expanded(
      child: InkWell(
        onTap: () => setState(() => _selectedGate = name),
        borderRadius: BorderRadius.circular(10),
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 8),
          decoration: BoxDecoration(
            color: isSelected
                ? (isAlert ? const Color(0xFFFFF1F2) : const Color(0xFFEFF6FF))
                : const Color(0xFFF8FAFC),
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: isSelected
                  ? (isAlert ? const Color(0xFFE11D48) : const Color(0xFF2563EB))
                  : const Color(0xFFCBD5E1),
              width: isSelected ? 1.8 : 1,
            ),
          ),
          child: Center(
            child: Text(
              name,
              style: TextStyle(
                fontSize: 11.5,
                fontWeight: isSelected ? FontWeight.w900 : FontWeight.w600,
                color: isSelected
                    ? (isAlert ? const Color(0xFF9F1239) : const Color(0xFF1D4ED8))
                    : const Color(0xFF475569),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
