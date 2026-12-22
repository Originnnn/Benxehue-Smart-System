import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/enum_labels.dart';
import '../data/vetc_repository.dart';
import '../domain/vetc_models.dart';

class ParkingSessionDetailScreen extends ConsumerStatefulWidget {
  const ParkingSessionDetailScreen({
    super.key,
    this.session,
    this.sessionId,
    this.plateNumber = '',
    this.lane = 'Cổng Smart Gate',
    this.checkInTime = '--',
    this.walletCode = '--',
    this.vehicleType = 'Phương tiện',
    this.parkingFee = 0,
    this.durationMinutes,
    this.isActive = true,
    this.fusionStatus = 'verified',
    this.paymentStatus = 'unpaid',
    this.snapshotUrl,
    this.exitSnapshotUrl,
  });

  final FleetSession? session;
  final int? sessionId;
  final String plateNumber;
  final String lane;
  final String checkInTime;
  final String walletCode;
  final String vehicleType;
  final double parkingFee;
  final int? durationMinutes;
  final bool isActive;
  final String fusionStatus;
  final String paymentStatus;
  final String? snapshotUrl;
  final String? exitSnapshotUrl;

  @override
  ConsumerState<ParkingSessionDetailScreen> createState() =>
      _ParkingSessionDetailScreenState();
}

enum _SessionDetailStatus { loading, ready, forbidden, error }

class _ParkingSessionDetailScreenState
    extends ConsumerState<ParkingSessionDetailScreen> {
  Timer? _timer;
  late int _secondsElapsed;
  FleetSession? _liveSession;
  bool _isRefreshing = false;
  bool _isSubmittingIssue = false;
  _SessionDetailStatus _status = _SessionDetailStatus.ready;
  String? _errorMessage;

  FleetSession? get _effectiveSession => _liveSession ?? widget.session;
  int? get _effectiveSessionId => _effectiveSession?.id ?? widget.sessionId;
  bool get _isActive => _effectiveSession?.isActive ?? widget.isActive;
  String get _plate => _effectiveSession?.plateNumber.isNotEmpty == true
      ? _effectiveSession!.plateNumber
      : widget.plateNumber;
  String get _lane => _effectiveSession?.lane ?? widget.lane;
  String get _checkInTime =>
      _effectiveSession?.entryTimeFormatted ?? widget.checkInTime;
  String get _vehicleType =>
      _effectiveSession?.vehicleType ?? widget.vehicleType;
  double get _parkingFee => _effectiveSession?.parkingFee ?? widget.parkingFee;
  String get _fusionStatus =>
      _effectiveSession?.fusionStatus ?? widget.fusionStatus;
  String get _paymentStatus =>
      _effectiveSession?.paymentStatus ?? widget.paymentStatus;
  String? get _snapshotUrl =>
      _effectiveSession?.snapshotUrl ?? widget.snapshotUrl;
  String? get _exitSnapshotUrl =>
      _effectiveSession?.exitSnapshotUrl ?? widget.exitSnapshotUrl;
  String get _assignedSlotLabel {
    final code = _effectiveSession?.parkingSlotCode;
    if (code == null || code.isEmpty) return 'Chưa được điều độ';
    final zone = _effectiveSession?.parkingZoneName;
    if (zone == null || zone.isEmpty) return code;
    return '$code · $zone';
  }

  @override
  void initState() {
    super.initState();
    _liveSession = widget.session;
    final mins =
        _effectiveSession?.durationMinutes ?? widget.durationMinutes ?? 0;
    _secondsElapsed = mins > 0 ? mins * 60 : 0;
    final needsInitialFetch =
        widget.session == null &&
        widget.sessionId != null &&
        widget.sessionId! > 0;
    if (needsInitialFetch) {
      // Chưa có dữ liệu server: chỉ báo loading, không render "đang đỗ/0đ" giả.
      _status = _SessionDetailStatus.loading;
      _isRefreshing = true;
      Future.microtask(_refreshSession);
    } else {
      _status = _SessionDetailStatus.ready;
      _syncTimer();
    }
  }

  /// Đồng bộ timer với `_isActive` sau mỗi lần refresh: dừng khi không active,
  /// chạy khi active; gọi lại nhiều lần vẫn chỉ có một timer.
  void _syncTimer() {
    if (_isActive) {
      _timer ??= Timer.periodic(const Duration(seconds: 1), (_) {
        if (mounted) {
          setState(() => _secondsElapsed++);
        }
      });
    } else {
      _timer?.cancel();
      _timer = null;
    }
  }

  Future<void> _refreshSession() async {
    final sid = _effectiveSessionId;
    if (sid == null || sid <= 0) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Phiên xe này chưa có mã phiên trên máy chủ để làm mới.',
            ),
          ),
        );
      }
      return;
    }
    setState(() => _isRefreshing = true);
    try {
      final fetched = await ref
          .read(vetcRepositoryProvider)
          .fetchSessionDetail(sid);
      if (!mounted) return;
      setState(() {
        _liveSession = fetched;
        _isRefreshing = false;
        _status = _SessionDetailStatus.ready;
        _errorMessage = null;
        final mins = fetched.durationMinutes ?? 0;
        _secondsElapsed = mins > 0 ? mins * 60 : 0;
      });
      // Timer phải theo trạng thái active mới nhất sau mỗi lần refresh.
      _syncTimer();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Đã đồng bộ trạng thái phiên đỗ mới nhất từ máy chủ.'),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      _handleRefreshFailure(e);
    }
  }

  void _handleRefreshFailure(Object error) {
    final apiError = error is ApiException
        ? error
        : ApiClient.parseError(
            error,
            fallback: 'Không tải được chi tiết phiên đỗ xe.',
          );
    final forbidden = apiError.statusCode == 403;
    final showErrorState = _liveSession == null && widget.session == null;
    setState(() {
      _isRefreshing = false;
      if (forbidden) {
        _status = _SessionDetailStatus.forbidden;
        _errorMessage = apiError.message;
      } else if (showErrorState) {
        _status = _SessionDetailStatus.error;
        _errorMessage = apiError.message;
      }
    });
    if (forbidden) {
      _timer?.cancel();
      _timer = null;
      return;
    }
    if (!showErrorState) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(apiError.message),
          backgroundColor: AppTheme.dangerText,
        ),
      );
    }
  }

  Future<void> _retryLoad() async {
    setState(() {
      _status = _SessionDetailStatus.loading;
      _errorMessage = null;
    });
    await _refreshSession();
  }

  Future<void> _submitIssue(String issueType, {String? description}) async {
    final sid = _effectiveSessionId;
    if (sid == null || sid <= 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Chưa xác định được mã phiên để gửi yêu cầu hỗ trợ.'),
        ),
      );
      return;
    }
    setState(() => _isSubmittingIssue = true);
    try {
      final msg = await ref
          .read(vetcRepositoryProvider)
          .reportSessionIssue(
            sid,
            issueType: issueType,
            description: description,
          );
      if (!mounted) return;
      setState(() => _isSubmittingIssue = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(msg), backgroundColor: AppTheme.brandPrimary),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSubmittingIssue = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e'), backgroundColor: AppTheme.dangerText),
      );
    }
  }

  Future<void> _showIssueDialog() async {
    String selectedType = 'barrier_stuck';
    final noteController = TextEditingController();
    final submitted = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          scrollable: true,
          title: const Text('Báo Sự Cố Tại Cổng'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<String>(
                initialValue: selectedType,
                decoration: const InputDecoration(
                  labelText: 'Loại sự cố',
                  border: OutlineInputBorder(),
                ),
                items: const [
                  DropdownMenuItem(
                    value: 'barrier_stuck',
                    child: Text('Barie không mở / Kẹt cổng'),
                  ),
                  DropdownMenuItem(
                    value: 'wrong_plate',
                    child: Text('Sai nhận diện biển số'),
                  ),
                  DropdownMenuItem(
                    value: 'fee_dispute',
                    child: Text('Khiếu nại cước lưu bến'),
                  ),
                  DropdownMenuItem(value: 'other', child: Text('Sự cố khác')),
                ],
                onChanged: (v) {
                  if (v != null) setDialogState(() => selectedType = v);
                },
              ),
              const SizedBox(height: 12),
              TextField(
                controller: noteController,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Mô tả thêm (tùy chọn)',
                  border: OutlineInputBorder(),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: const Text('Hủy'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(ctx, true),
              child: const Text('Gửi Trực Ban'),
            ),
          ],
        ),
      ),
    );
    if (submitted == true) {
      await _submitIssue(selectedType, description: noteController.text);
    }
    noteController.dispose();
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  String _formatDuration(int totalSeconds) {
    final hours = (totalSeconds ~/ 3600).toString().padLeft(2, '0');
    final minutes = ((totalSeconds % 3600) ~/ 60).toString().padLeft(2, '0');
    final seconds = (totalSeconds % 60).toString().padLeft(2, '0');
    return '$hours:$minutes:$seconds';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Chi Tiết Phiên Đỗ & Ra Vào'),
        actions: [
          IconButton(
            tooltip: 'Làm mới',
            icon: _isRefreshing
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.refresh),
            onPressed: _isRefreshing ? null : _refreshSession,
          ),
        ],
      ),
      body: switch (_status) {
        _SessionDetailStatus.loading => _buildLoadingState(),
        _SessionDetailStatus.forbidden => _buildForbiddenState(),
        _SessionDetailStatus.error => _buildErrorState(),
        _SessionDetailStatus.ready => ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Vehicle & Timer Card
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [AppTheme.brandPrimary, AppTheme.brandPrimaryDark],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(AppTheme.radiusCard),
              boxShadow: [
                BoxShadow(
                  color: AppTheme.brandPrimary.withAlpha(50),
                  blurRadius: 10,
                  offset: const Offset(0, 4),
                ),
              ],
            ),
            child: Column(
              children: [
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 8,
                  runSpacing: 4,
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
                        _lane,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 12,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    Semantics(
                      label:
                          'Trạng thái phiên: ${_isActive ? 'đang lưu bến' : 'đã xuất bến'}',
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: _isActive
                              ? AppTheme.brandPrimary
                              : Colors.white24,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              _isActive ? Icons.check_circle : Icons.history,
                              color: Colors.white,
                              size: 14,
                            ),
                            const SizedBox(width: 4),
                            Text(
                              _isActive ? 'ĐANG LƯU BẾN' : 'ĐÃ XUẤT BẾN',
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
                const SizedBox(height: 16),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 20,
                    vertical: 8,
                  ),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: Colors.black87, width: 2),
                  ),
                  child: Text(
                    _plate.isNotEmpty ? _plate : '---',
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        color: Colors.black,
                        fontSize: 26,
                        fontWeight: FontWeight.w900,
                        letterSpacing: 2,
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                const Text(
                  'THỜI GIAN ĐỖ HIỆN TẠI',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 11,
                    letterSpacing: 1,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  _formatDuration(_secondsElapsed),
                  style: AppTheme.tabularNums(
                    const TextStyle(
                      color: Colors.white,
                      fontSize: 32,
                      fontWeight: FontWeight.w900,
                      letterSpacing: 1.5,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // ANPR & Gate Passage Info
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
                  const Row(
                    children: [
                      Icon(
                        Icons.camera_alt_outlined,
                        color: AppTheme.brandPrimary,
                        size: 20,
                      ),
                      SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Thông Tin Nhận Diện ANPR Cổng Vào',
                          style: TextStyle(
                            fontWeight: FontWeight.w700,
                            fontSize: 15,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const Divider(height: 24),
                  // ANPR Camera Snapshot or Status Box
                  if (_snapshotUrl != null && _snapshotUrl!.isNotEmpty)
                    ClipRRect(
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                      child: Image.network(
                        _snapshotUrl!,
                        width: double.infinity,
                        height: 150,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) =>
                            _buildAnprStatusBox(),
                      ),
                    )
                  else
                    _buildAnprStatusBox(),
                  if (_exitSnapshotUrl != null &&
                      _exitSnapshotUrl!.isNotEmpty) ...[
                    const SizedBox(height: 14),
                    const Text(
                      'Ảnh nhận diện ANPR Cổng Ra',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                      ),
                    ),
                    const SizedBox(height: 6),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                      child: Image.network(
                        _exitSnapshotUrl!,
                        width: double.infinity,
                        height: 150,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) =>
                            _buildAnprStatusBox(),
                      ),
                    ),
                  ],
                  const SizedBox(height: 14),
                  _buildDetailRow('Thời điểm vào:', _checkInTime),
                  _buildDetailRow('Làn barie:', _lane),
                  _buildDetailRow('Vị trí được điều độ:', _assignedSlotLabel),
                  _buildDetailRow(
                    'Đối soát ANPR/RFID:',
                    EnumLabels.fusionStatus(_fusionStatus),
                  ),
                  _buildDetailRow(
                    'Loại phương tiện:',
                    EnumLabels.vehicleType(_vehicleType),
                  ),
                  _buildDetailRow(
                    'Trạng thái phiên:',
                    _isActive ? 'Đang lưu bến' : 'Đã hoàn tất',
                  ),
                  const SizedBox(height: 12),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: AppTheme.slate100,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.image_outlined,
                          color: AppTheme.brandPrimary,
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            _snapshotUrl != null && _snapshotUrl!.isNotEmpty
                                ? 'Ảnh chụp camera đối soát lúc xe qua cổng đã được đồng bộ.'
                                : 'Chưa có ảnh chụp đính kèm cho phiên ra vào này.',
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppTheme.darkSlate,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),

          // Billing & Deduction Details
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
                  const Row(
                    children: [
                      Icon(
                        Icons.receipt_outlined,
                        color: AppTheme.brandEmerald,
                        size: 20,
                      ),
                      SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Cước Phí & Trừ Ví VETC',
                          style: TextStyle(
                            fontWeight: FontWeight.w700,
                            fontSize: 15,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const Divider(height: 24),
                  _buildDetailRow('Tài khoản liên kết:', widget.walletCode),
                  _buildDetailRow(
                    'Trạng thái thanh toán:',
                    _paymentStatus == 'paid'
                        ? 'Đã thanh toán'
                        : 'Chờ đối soát / Thanh toán',
                  ),
                  _buildDetailRow('Hình thức:', 'VETC Tự động (Không dừng)'),
                  const Divider(height: 20),
                  Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'TỔNG CƯỚC TẠM TÍNH:',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 13,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        '${CurrencyFormatter.formatVnd(_parkingFee.round()).replaceAll(' VNĐ', '')} đ',
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            color: AppTheme.brandPrimary,
                            fontWeight: FontWeight.w900,
                            fontSize: 18,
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

          // Action Buttons
          FilledButton.icon(
            style: FilledButton.styleFrom(
              backgroundColor: AppTheme.brandPrimary,
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: _isSubmittingIssue
                ? null
                : () => _submitIssue(
                    'support_exit',
                    description:
                        'Nhà xe xác nhận chuẩn bị xuất bến cho xe $_plate',
                  ),
            icon: const Icon(Icons.exit_to_app),
            label: Text(
              _isSubmittingIssue
                  ? 'Đang gửi yêu cầu...'
                  : 'Xác nhận Xuất Bến & Mở Barie Ra',
            ),
          ),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(
              foregroundColor: AppTheme.dangerText,
              side: const BorderSide(color: AppTheme.cardBorder),
              padding: const EdgeInsets.symmetric(vertical: 12),
            ),
            onPressed: _isSubmittingIssue ? null : _showIssueDialog,
            icon: const Icon(Icons.help_outline),
            label: const Text('Báo Sự Cố / Cần Hỗ Trợ Tại Cổng'),
          ),
          const SizedBox(height: 20),
        ],
        ),
      },
    );
  }

  Widget _buildLoadingState() {
    return const Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          CircularProgressIndicator(),
          SizedBox(height: 12),
          Text(
            'Đang tải chi tiết phiên đỗ...',
            style: TextStyle(color: AppTheme.textMuted),
          ),
        ],
      ),
    );
  }

  Widget _buildForbiddenState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.lock_outline,
              size: 56,
              color: AppTheme.dangerText,
            ),
            const SizedBox(height: 12),
            const Text(
              'Không có quyền xem phiên đỗ',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w800,
                color: AppTheme.darkSlate,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _errorMessage?.isNotEmpty == true
                  ? _errorMessage!
                  : 'Bạn không có quyền xem phiên đỗ này.',
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppTheme.textMuted),
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: () => Navigator.of(context).maybePop(),
              icon: const Icon(Icons.arrow_back),
              label: const Text('Quay lại'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildErrorState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.cloud_off_outlined,
              size: 56,
              color: AppTheme.textMuted,
            ),
            const SizedBox(height: 12),
            const Text(
              'Không tải được chi tiết phiên đỗ',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w800,
                color: AppTheme.darkSlate,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _errorMessage?.isNotEmpty == true
                  ? _errorMessage!
                  : 'Vui lòng kiểm tra kết nối và thử lại.',
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppTheme.textMuted),
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: _retryLoad,
              icon: const Icon(Icons.refresh),
              label: const Text('Thử lại'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildAnprStatusBox() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 16),
      decoration: BoxDecoration(
        color: AppTheme.darkSlate,
        borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
        border: Border.all(color: AppTheme.slate700),
      ),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            decoration: BoxDecoration(
              border: Border.all(color: AppTheme.brandEmerald, width: 1.5),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              '[ ${_plate.isNotEmpty ? _plate : "---"} ] • ${EnumLabels.fusionStatus(_fusionStatus)}',
              style: const TextStyle(
                color: AppTheme.brandEmerald,
                fontWeight: FontWeight.w900,
                fontSize: 12,
                letterSpacing: 1,
              ),
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _checkInTime,
            style: const TextStyle(color: Colors.white, fontSize: 11),
          ),
        ],
      ),
    );
  }

  Widget _buildDetailRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Text(
              label,
              style: const TextStyle(fontSize: 13, color: AppTheme.textMuted),
            ),
          ),
          const SizedBox(width: 8),
          Flexible(
            child: Text(
              value,
              textAlign: TextAlign.end,
              style: AppTheme.tabularNums(
                const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: AppTheme.darkSlate,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
