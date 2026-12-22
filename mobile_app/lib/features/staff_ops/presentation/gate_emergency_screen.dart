import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/staff_repository.dart';
import '../domain/staff_models.dart';

class GateEmergencyScreen extends ConsumerStatefulWidget {
  const GateEmergencyScreen({super.key});

  @override
  ConsumerState<GateEmergencyScreen> createState() =>
      _GateEmergencyScreenState();
}

class _GateEmergencyScreenState extends ConsumerState<GateEmergencyScreen> {
  GateMonitorSummary? _summary;
  bool _isLoading = true;
  String? _errorMessage;
  Timer? _pollingTimer;
  DateTime? _lastSuccessAt;
  bool _isFetching = false;

  String _selectedGateType = 'out';
  String _selectedReason = 'Xe cứu thương 115 / Cứu hỏa 114';
  final List<String> _reasons = [
    'Xe cứu thương 115 / Cứu hỏa 114',
    'Mất kết nối trạm thu phí SmartGate',
    'Phương tiện chết máy tại cổng',
    'Lệnh điều động đặc biệt của Ban Giám Đốc',
    'Khôi phục chế độ tự động (Auto)',
  ];

  bool get _laneInOnline =>
      _summary != null && _summary!.rfidInOnline && _summary!.camInOnline;

  bool get _laneOutOnline =>
      _summary != null && _summary!.rfidOutOnline && _summary!.camOutOnline;

  String _gateName(String gateType) =>
      gateType == 'in' ? 'Làn Vào (Cổng IN)' : 'Làn Ra (Cổng OUT)';

  String _laneStatusLabel(String gateType) {
    if (_summary == null) {
      return _isLoading ? 'Đang kết nối...' : 'Chưa có dữ liệu';
    }
    if (_errorMessage != null) return 'Dữ liệu cũ · mất kết nối';
    final online = gateType == 'in' ? _laneInOnline : _laneOutOnline;
    if (!online) return 'Mất kết nối thiết bị';
    final lane = gateType == 'in' ? _summary!.laneIn : _summary!.laneOut;
    return lane.isBarrierOpen
        ? 'Trực tuyến · Barie mở'
        : 'Trực tuyến · Barie đóng';
  }

  Color _laneStatusColor(String gateType) {
    if (_summary == null) return AppTheme.textMuted;
    if (_errorMessage != null) return AppTheme.dangerText;
    final online = gateType == 'in' ? _laneInOnline : _laneOutOnline;
    return online ? AppTheme.brandEmerald : AppTheme.dangerText;
  }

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
    if (_isFetching) return;
    _isFetching = true;
    if (!silent) {
      setState(() => _isLoading = true);
    }

    try {
      final res = await ref
          .read(staffRepositoryProvider)
          .fetchGateMonitorLive();
      if (!mounted) return;
      setState(() {
        _summary = res;
        _isLoading = false;
        _errorMessage = null;
        _lastSuccessAt = DateTime.now();
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = e is ApiException ? e.message : e.toString();
      });
    } finally {
      _isFetching = false;
    }
  }

  Future<void> _promptBarrierOverride(String gateType, String gateName) async {
    String selectedReason = _selectedReason;
    String customNote = '';
    final customNoteController = TextEditingController();
    bool? confirmed;

    try {
      confirmed = await showDialog<bool>(
        context: context,
        builder: (ctx) => StatefulBuilder(
          builder: (context, setDlgState) {
            final dialogReasons = _reasons.contains(selectedReason)
                ? _reasons
                : <String>[selectedReason, ..._reasons];
            return AlertDialog(
              scrollable: true,
              title: Row(
                children: [
                  const Icon(
                    Icons.warning,
                    color: AppTheme.dangerText,
                    size: 28,
                  ),
                  const SizedBox(width: 8),
                  Expanded(child: Text('Mở Barie $gateName Khẩn Cấp')),
                ],
              ),
              content: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Lưu ý: Mọi lệnh can thiệp thủ công sẽ được ghi nhật ký an ninh kèm tài khoản nhân viên.',
                    style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Chọn lý do can thiệp:',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
                  ),
                  const SizedBox(height: 6),
                  DropdownButtonFormField<String>(
                    isExpanded: true,
                    initialValue: selectedReason,
                    items: dialogReasons
                        .map(
                          (r) => DropdownMenuItem(
                            value: r,
                            child: Text(
                              r,
                              style: const TextStyle(fontSize: 13),
                            ),
                          ),
                        )
                        .toList(),
                    onChanged: (val) => setDlgState(
                      () => selectedReason = val ?? selectedReason,
                    ),
                    decoration: InputDecoration(
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 8,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(8),
                      ),
                    ),
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    'Ghi chú bổ sung (không bắt buộc):',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
                  ),
                  const SizedBox(height: 6),
                  TextField(
                    controller: customNoteController,
                    maxLength: 120,
                    onChanged: (value) => customNote = value,
                    decoration: InputDecoration(
                      hintText: 'Ví dụ: Biển số xe, vị trí cổng...',
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 8,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(8),
                      ),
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
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.dangerText,
                  ),
                  child: const Text(
                    'XÁC NHẬN MỞ',
                    style: TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      );
    } finally {
      customNoteController.dispose();
    }

    if (confirmed == true && mounted) {
      final trimmedNote = customNote.trim();
      final reasonToSend = trimmedNote.isEmpty
          ? selectedReason
          : '$selectedReason - $trimmedNote';
      final action = selectedReason.contains('Khôi phục chế độ tự động')
          ? 'auto'
          : 'open';
      try {
        final msg = await ref
            .read(staffRepositoryProvider)
            .overrideBarrier(
              gateType: gateType,
              action: action,
              reason: reasonToSend,
            );
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(msg), backgroundColor: AppTheme.brandPrimary),
        );
        _loadLive(silent: true);
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Lỗi: $e'),
            backgroundColor: AppTheme.dangerText,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Giám Sát Cổng Bến'),
        backgroundColor: AppTheme.darkSlate,
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Làm mới dữ liệu cổng',
            onPressed: () => _loadLive(),
          ),
        ],
      ),
      backgroundColor: AppTheme.surfaceBg,
      body: _isLoading && _summary == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                if (_errorMessage != null)
                  Card(
                    color: AppTheme.dangerBg,
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text(
                        _lastSuccessAt == null
                            ? 'Không thể tải dữ liệu cổng: $_errorMessage'
                            : 'Không thể cập nhật dữ liệu cổng: $_errorMessage\n'
                                  'Đang hiển thị dữ liệu cũ từ lần đồng bộ gần nhất.',
                        style: const TextStyle(color: AppTheme.dangerText),
                      ),
                    ),
                  ),

                // Emergency Alert Header Banner matching Stitch Screen 9
                Container(
                  padding: const EdgeInsets.all(16),
                  margin: const EdgeInsets.only(bottom: 16),
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      colors: [AppTheme.dangerText, const Color(0xFF991B1B)],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                    borderRadius: BorderRadius.circular(16),
                    boxShadow: [
                      BoxShadow(
                        color: AppTheme.dangerText.withAlpha(51),
                        blurRadius: 10,
                        offset: const Offset(0, 4),
                      ),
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
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusMedium,
                              ),
                            ),
                            child: const Icon(
                              Icons.warning_amber_rounded,
                              color: Colors.white,
                              size: 24,
                            ),
                          ),
                          const SizedBox(width: 12),
                          const Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'ĐIỀU KHIỂN BARIE KHẨN CẤP',
                                  style: TextStyle(
                                    color: Colors.white,
                                    fontWeight: FontWeight.w900,
                                    fontSize: 15,
                                    letterSpacing: 0.5,
                                  ),
                                ),
                                Text(
                                  'Cứu thương 115 • PCCC 114 • Xe công vụ',
                                  style: TextStyle(
                                    color: Colors.white,
                                    fontSize: 11,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 14),
                      // Operator authorization indicator (no hardcoded PIN)
                      Row(
                        children: [
                          const Icon(
                            Icons.verified_user_outlined,
                            color: Colors.white,
                            size: 15,
                          ),
                          const SizedBox(width: 6),
                          const Expanded(
                            child: Text(
                              'Ủy quyền mở barie được ghi nhật ký an toàn',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 11,
                              ),
                            ),
                          ),
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 8,
                              vertical: 3,
                            ),
                            decoration: BoxDecoration(
                              color: AppTheme.brandPrimary,
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusSmall,
                              ),
                            ),
                            child: const Text(
                              'ĐÃ XÁC THỰC',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 9.5,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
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
                    borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                    border: Border.all(color: AppTheme.cardBorder),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        '1. Chọn cổng cần can thiệp',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 12,
                          color: AppTheme.darkSlate,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          _buildGateSelectButton(
                            'Làn Vào (Cổng IN)',
                            'in',
                            statusLabel: _laneStatusLabel('in'),
                            statusColor: _laneStatusColor('in'),
                          ),
                          const SizedBox(width: 6),
                          _buildGateSelectButton(
                            'Làn Ra (Cổng OUT)',
                            'out',
                            isAlert: true,
                            statusLabel: _laneStatusLabel('out'),
                            statusColor: _laneStatusColor('out'),
                          ),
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
                    borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                    border: Border.all(color: AppTheme.cardBorder),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        '2. Lý do can thiệp mở cổng',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 12,
                          color: AppTheme.darkSlate,
                        ),
                      ),
                      const SizedBox(height: 6),
                      DropdownButtonFormField<String>(
                        isExpanded: true,
                        initialValue: _selectedReason,
                        items: _reasons
                            .map(
                              (r) => DropdownMenuItem(
                                value: r,
                                child: Text(
                                  r,
                                  style: const TextStyle(
                                    fontSize: 12,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                            )
                            .toList(),
                        onChanged: (val) => setState(
                          () => _selectedReason = val ?? _selectedReason,
                        ),
                        decoration: InputDecoration(
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 8,
                          ),
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(8),
                            borderSide: const BorderSide(
                              color: AppTheme.slate300,
                            ),
                          ),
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
                      _promptBarrierOverride(
                        _selectedGateType,
                        _gateName(_selectedGateType),
                      );
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.dangerText,
                      foregroundColor: Colors.white,
                      elevation: 4,
                      shadowColor: AppTheme.dangerText.withAlpha(96),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusMedium,
                        ),
                      ),
                    ),
                    icon: const Icon(Icons.lock_open_rounded, size: 20),
                    label: const Text(
                      'XÁC NHẬN MỞ BARRIER CƯỠNG BỨC',
                      style: TextStyle(
                        fontWeight: FontWeight.w900,
                        fontSize: 12.5,
                        letterSpacing: 0.5,
                      ),
                    ),
                  ),
                ),

                // LÀN VÀO (CỔNG 01)
                _buildLaneCard(
                  title: 'CỔNG VÀO (LÀN 01)',
                  gateType: 'in',
                  laneInfo: _summary?.laneIn,
                  cardColor: AppTheme.brandPrimary,
                ),
                const SizedBox(height: 16),

                // LÀN RA (CỔNG 02)
                _buildLaneCard(
                  title: 'CỔNG RA (LÀN 02)',
                  gateType: 'out',
                  laneInfo: _summary?.laneOut,
                  cardColor: AppTheme.darkSlate,
                ),
                const SizedBox(height: 16),

                // Thẻ thông tin an ninh
                Card(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Row(
                          children: [
                            Icon(
                              Icons.shield_outlined,
                              color: AppTheme.brandPrimary,
                            ),
                            SizedBox(width: 8),
                            Text(
                              'Quy Chuẩn An Ninh Cổng Bến',
                              style: TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 15,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          '• Barie tự động mở 90° khi xe khớp sóng RFID UHF + Biển số AI hợp lệ.\n'
                          '• Trong trường hợp khẩn cấp (cứu hỏa, cứu thương), nhân viên dùng nút Mở Khẩn Cấp trên màn hình này.\n'
                          '• Lệnh cưỡng chế giữ mở trong 30 giây, sau đó tự động trả về chế độ cảm biến thông minh.',
                          style: TextStyle(
                            fontSize: 12,
                            color: AppTheme.slate600,
                            height: 1.5,
                          ),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          'Thời gian máy chủ: ${_summary?.serverTime ?? 'Đang cập nhật...'}${_errorMessage != null ? ' (dữ liệu cũ)' : ''}',
                          style: const TextStyle(
                            fontSize: 11,
                            fontStyle: FontStyle.italic,
                            color: AppTheme.slate500,
                          ),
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
    final isOpen =
        laneInfo?.barrierState == 'open' ||
        laneInfo?.barrierState == 'open_manual';

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppTheme.radiusCard),
        boxShadow: AppTheme.cardShadow,
      ),
      child: Column(
        children: [
          // Header Barie
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: cardColor,
              borderRadius: const BorderRadius.vertical(
                top: Radius.circular(AppTheme.radiusCard),
              ),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                      fontSize: 14,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Semantics(
                  label: isOpen ? 'Barie đang mở' : 'Barie đang đóng',
                  excludeSemantics: true,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: isOpen
                          ? AppTheme.brandPrimary
                          : AppTheme.dangerText,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          isOpen ? Icons.lock_open : Icons.lock,
                          size: 14,
                          color: Colors.white,
                        ),
                        const SizedBox(width: 4),
                        Text(
                          isOpen ? 'BARIE MỞ' : 'BARIE ĐÓNG',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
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
                      padding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 6,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        border: Border.all(color: AppTheme.darkSlate, width: 2),
                        borderRadius: BorderRadius.circular(8),
                        boxShadow: AppTheme.cardShadow,
                      ),
                      child: Text(
                        laneInfo?.detectedPlate ?? 'CHỜ XE...',
                        style: const TextStyle(
                          fontWeight: FontWeight.w900,
                          fontSize: 18,
                          letterSpacing: 2,
                        ),
                      ),
                    ),
                    Text(
                      laneInfo?.eventTime ?? '---',
                      style: const TextStyle(
                        color: AppTheme.slate500,
                        fontSize: 13,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(
                  'Đơn vị: ${laneInfo?.operatorName ?? 'Khách vãng lai'}',
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                if (gateType == 'out' && (laneInfo?.fee ?? 0) > 0) ...[
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      const Flexible(
                        child: Text(
                          'Cước phí bến: ',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 13,
                            color: AppTheme.textMuted,
                          ),
                        ),
                      ),
                      Text(
                        CurrencyFormatter.formatVnd(laneInfo!.fee),
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.brandPrimary,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: laneInfo.paymentStatus == 'paid'
                              ? AppTheme.brandPrimaryLight
                              : AppTheme.warningBg,
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusSmall,
                          ),
                        ),
                        child: Text(
                          laneInfo.paymentStatus == 'paid'
                              ? 'ĐÃ TRỪ VÍ'
                              : 'CHỜ THU',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                            color: laneInfo.paymentStatus == 'paid'
                                ? AppTheme.brandPrimaryDark
                                : AppTheme.warningText,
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
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(minHeight: 48),
                    child: ElevatedButton.icon(
                      onPressed: () => _promptBarrierOverride(gateType, title),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.dangerText,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                      icon: const Icon(
                        Icons.flash_on,
                        color: Colors.white,
                        size: 20,
                      ),
                      label: Text(
                        'MỞ BARIE $title KHẨN CẤP',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.bold,
                          fontSize: 13,
                        ),
                      ),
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

  Widget _buildGateSelectButton(
    String name,
    String type, {
    bool isAlert = false,
    required String statusLabel,
    required Color statusColor,
  }) {
    final isSelected = _selectedGateType == type;
    return Expanded(
      child: Semantics(
        button: true,
        selected: isSelected,
        label: 'Chọn $name',
        excludeSemantics: true,
        child: InkWell(
          onTap: () => setState(() => _selectedGateType = type),
          borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 48),
            child: Container(
              padding: const EdgeInsets.symmetric(vertical: 8),
              decoration: BoxDecoration(
                color: isSelected
                    ? (isAlert ? AppTheme.dangerBg : AppTheme.brandPrimaryLight)
                    : AppTheme.slate50,
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                border: Border.all(
                  color: isSelected
                      ? (isAlert ? AppTheme.dangerText : AppTheme.brandPrimary)
                      : AppTheme.slate300,
                  width: isSelected ? 1.8 : 1,
                ),
              ),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 6),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 11.5,
                        fontWeight: isSelected
                            ? FontWeight.w900
                            : FontWeight.w600,
                        color: isSelected
                            ? (isAlert
                                  ? AppTheme.dangerText
                                  : AppTheme.brandPrimaryDark)
                            : AppTheme.slate600,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 5,
                          height: 5,
                          decoration: BoxDecoration(
                            color: statusColor,
                            shape: BoxShape.circle,
                          ),
                        ),
                        const SizedBox(width: 4),
                        Flexible(
                          child: Text(
                            statusLabel,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 9,
                              fontWeight: FontWeight.w600,
                              color: statusColor,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
