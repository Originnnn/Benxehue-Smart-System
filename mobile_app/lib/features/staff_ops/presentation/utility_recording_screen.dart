import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/scanner/qr_scanner_screen.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/offline_utility_storage.dart';
import '../data/staff_repository.dart';
import '../domain/offline_utility_draft.dart';
import '../domain/staff_models.dart';
import 'widgets/offline_drafts_sheet.dart';

class UtilityRecordingScreen extends ConsumerStatefulWidget {
  const UtilityRecordingScreen({super.key, this.initialKioskCode});

  final String? initialKioskCode;

  @override
  ConsumerState<UtilityRecordingScreen> createState() => _UtilityRecordingScreenState();
}

class _UtilityRecordingScreenState extends ConsumerState<UtilityRecordingScreen> {
  final TextEditingController _kioskCodeController = TextEditingController();
  final TextEditingController _elecNewController = TextEditingController();
  final TextEditingController _waterNewController = TextEditingController();
  final TextEditingController _notesController = TextEditingController();

  UtilityPreviewBundle? _preview;
  bool _isLoadingPreview = false;
  bool _isSubmitting = false;
  bool _isMeterReset = false;
  String? _errorMessage;
  XFile? _meterPhoto;

  final ImagePicker _picker = ImagePicker();

  @override
  void initState() {
    super.initState();
    if (widget.initialKioskCode != null && widget.initialKioskCode!.isNotEmpty) {
      _kioskCodeController.text = widget.initialKioskCode!;
      Future.microtask(_lookupKiosk);
    }
  }

  @override
  void dispose() {
    _kioskCodeController.dispose();
    _elecNewController.dispose();
    _waterNewController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _scanMeterQr() async {
    HapticFeedback.selectionClick();
    final raw = await QrScannerScreen.scan(
      context,
      title: 'Quét Mã Đồng Hồ Kiosk',
      instruction: 'Căn chỉnh mã QR dán trên công tơ điện/nước để nhận diện Kiosk',
    );

    if (raw != null && raw.trim().isNotEmpty && mounted) {
      final code = QrCodeParser.parseKioskCode(raw);
      setState(() {
        _kioskCodeController.text = code;
      });
      _lookupKiosk();
    }
  }

  Future<void> _lookupKiosk() async {
    final code = _kioskCodeController.text.trim();
    if (code.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập mã Kiosk (Ví dụ: KS-101, K-01).')),
      );
      return;
    }

    setState(() {
      _isLoadingPreview = true;
      _errorMessage = null;
      _preview = null;
    });

    try {
      final result = await ref.read(staffRepositoryProvider).fetchUtilityPreview(code);
      if (!mounted) return;
      setState(() {
        _preview = result;
        _isLoadingPreview = false;
        _elecNewController.text = result.electricityOldIndex.toStringAsFixed(1);
        _waterNewController.text = result.waterOldIndex.toStringAsFixed(1);
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoadingPreview = false;
        _errorMessage = e.toString();
      });
    }
  }

  Future<void> _pickPhoto(ImageSource source) async {
    HapticFeedback.selectionClick();
    try {
      final picked = await _picker.pickImage(
        source: source,
        maxWidth: 1600,
        maxHeight: 1200,
        imageQuality: 85,
      );
      if (picked != null && mounted) {
        setState(() => _meterPhoto = picked);
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không mở được máy ảnh: $e')),
      );
    }
  }

  double get _calculatedTotal {
    if (_preview == null) return 0.0;
    final elecNew = double.tryParse(_elecNewController.text) ?? _preview!.electricityOldIndex;
    final waterNew = double.tryParse(_waterNewController.text) ?? _preview!.waterOldIndex;

    final elecUsage = (_isMeterReset || elecNew >= _preview!.electricityOldIndex)
        ? (elecNew - _preview!.electricityOldIndex).clamp(0.0, 999999.0)
        : 0.0;
    final waterUsage = (_isMeterReset || waterNew >= _preview!.waterOldIndex)
        ? (waterNew - _preview!.waterOldIndex).clamp(0.0, 999999.0)
        : 0.0;

    return (elecUsage * _preview!.electricityRate) +
        (waterUsage * _preview!.waterRate) +
        _preview!.serviceFee;
  }

  Future<void> _submitBill() async {
    if (_preview == null) return;

    final elecNew = double.tryParse(_elecNewController.text);
    final waterNew = double.tryParse(_waterNewController.text);

    if (elecNew == null || waterNew == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập chỉ số điện và nước hợp lệ.')),
      );
      return;
    }

    // 1. Kiểm soát sai số: Chỉ số mới nhỏ hơn chỉ số cũ (Đồng hồ quay vòng hoặc ghi nhầm)
    if (!_isMeterReset) {
      final isElecDecreased = elecNew < _preview!.electricityOldIndex;
      final isWaterDecreased = waterNew < _preview!.waterOldIndex;

      if (isElecDecreased || isWaterDecreased) {
        final confirmReset = await showDialog<bool>(
          context: context,
          barrierDismissible: false,
          builder: (ctx) => AlertDialog(
            shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedCard),
            title: const Row(
              children: [
                Icon(Icons.warning_amber_rounded, color: Color(0xFFD97706), size: 26),
                SizedBox(width: 8),
                Expanded(
                  child: Text('Cảnh Báo Giảm Chỉ Số', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                ),
              ],
            ),
            content: Text(
              'Chỉ số mới ghi nhận nhỏ hơn chỉ số cũ:\n'
              '${isElecDecreased ? "• Điện: $elecNew < ${_preview!.electricityOldIndex} kWh\n" : ""}'
              '${isWaterDecreased ? "• Nước: $waterNew < ${_preview!.waterOldIndex} m³\n" : ""}'
              '\nĐây có phải trường hợp đồng hồ quay vòng qua chu kỳ 9999 hoặc Kiosk vừa thay đồng hồ mới không?',
              style: const TextStyle(fontSize: 13, height: 1.4),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(ctx).pop(false),
                child: const Text('Kiểm Tra Lại'),
              ),
              ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.brandAmber,
                  foregroundColor: Colors.black87,
                ),
                onPressed: () => Navigator.of(ctx).pop(true),
                child: const Text('Đúng: Đã Thay/Quay Vòng', style: TextStyle(fontWeight: FontWeight.bold)),
              ),
            ],
          ),
        );

        if (confirmReset == true && mounted) {
          setState(() => _isMeterReset = true);
        } else {
          return;
        }
      }
    }

    // 2. Kiểm soát sai số: Mức tiêu thụ tăng vọt bất thường (> 500 kWh điện hoặc > 50 m³ nước)
    final elecDiff = _isMeterReset ? elecNew : (elecNew - _preview!.electricityOldIndex);
    final waterDiff = _isMeterReset ? waterNew : (waterNew - _preview!.waterOldIndex);

    if (elecDiff > 500 || waterDiff > 50) {
      final confirmSurge = await showDialog<bool>(
        context: context,
        barrierDismissible: false,
        builder: (ctx) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedCard),
          title: const Row(
            children: [
              Icon(Icons.trending_up_rounded, color: Color(0xFFEF4444), size: 26),
              SizedBox(width: 8),
              Expanded(
                child: Text('Cảnh Báo Tiêu Thụ Đột Biến', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
              ),
            ],
          ),
          content: Text(
            'Lượng tiêu thụ kỳ này tăng vọt bất thường:\n'
            '${elecDiff > 500 ? "• Điện tiêu thụ: +${elecDiff.toStringAsFixed(1)} kWh (${CurrencyFormatter.formatVnd(elecDiff * _preview!.electricityRate)})\n" : ""}'
            '${waterDiff > 50 ? "• Nước tiêu thụ: +${waterDiff.toStringAsFixed(1)} m³ (${CurrencyFormatter.formatVnd(waterDiff * _preview!.waterRate)})\n" : ""}'
            '\nVui lòng đối chiếu kỹ với ảnh chụp công tơ để tránh nhầm số trước khi phát hành hóa đơn.',
            style: const TextStyle(fontSize: 13, height: 1.4),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Xem Lại'),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.brandPrimary,
                foregroundColor: Colors.white,
              ),
              onPressed: () => Navigator.of(ctx).pop(true),
              child: const Text('Xác Nhận Số Liệu Đúng', style: TextStyle(fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      );

      if (confirmSurge != true) {
        return;
      }
    }

    setState(() => _isSubmitting = true);

    try {
      final res = await ref.read(staffRepositoryProvider).recordUtilityBill(
            contractId: _preview!.contractId,
            electricityNewIndex: elecNew,
            waterNewIndex: waterNew,
            isMeterReset: _isMeterReset,
            notes: _notesController.text.trim(),
            meterPhoto: _meterPhoto,
          );

      if (!mounted) return;
      setState(() => _isSubmitting = false);
      HapticFeedback.heavyImpact();

      await showDialog<void>(
        context: context,
        barrierDismissible: false,
        builder: (_) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedCard),
          title: const Row(
            children: [
              Icon(Icons.check_circle, color: AppTheme.brandEmerald, size: 28),
              SizedBox(width: 8),
              Text('Ghi Nhận Thành Công'),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Mã hóa đơn: ${res.referenceCode}', style: const TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 4),
              Text('Kiosk: ${res.kioskCode ?? _preview!.kioskCode}'),
              Text('Khách thuê: ${res.customerName ?? _preview!.customerName}'),
              Text('Tổng thành tiền: ${CurrencyFormatter.formatVnd(res.totalAmount)}'),
              const SizedBox(height: 12),
              const Text(
                'Hóa đơn đã được lưu vào hệ thống và sẵn sàng xuất biên nhận VietQR cho tiểu thương.',
                style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
              ),
            ],
          ),
          actions: [
            ElevatedButton(
              onPressed: () {
                Navigator.of(context).pop();
                Navigator.of(context).pop(); // Quay về Hub
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.brandPrimary,
                shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedMedium),
              ),
              child: const Text('Hoàn Tất', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSubmitting = false);

      final shouldSaveOffline = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedCard),
          title: const Row(
            children: [
              Icon(Icons.wifi_off_rounded, color: Color(0xFFD97706), size: 26),
              SizedBox(width: 8),
              Expanded(
                child: Text('Mất Kết Nối Máy Chủ', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
              ),
            ],
          ),
          content: Text(
            'Không thể gửi chỉ số lên máy chủ ($e).\n\nBạn có muốn lưu bản nháp vào hàng đợi ngoại tuyến để tiếp tục công việc và tự động đồng bộ khi có mạng không?',
            style: const TextStyle(fontSize: 13),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Thử Lại'),
            ),
            ElevatedButton.icon(
              onPressed: () => Navigator.of(ctx).pop(true),
              icon: const Icon(Icons.cloud_upload_outlined, size: 18),
              label: const Text('Lưu Ngoại Tuyến'),
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFFD97706),
                foregroundColor: Colors.white,
              ),
            ),
          ],
        ),
      );

      if (shouldSaveOffline == true && mounted) {
        await _saveDraftLocally();
      } else if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Lỗi: $e'), backgroundColor: Colors.red),
        );
      }
    }
  }

  void _populateFromDraft(OfflineUtilityDraft draft) {
    setState(() {
      _kioskCodeController.text = draft.kioskCode;
      _elecNewController.text = draft.electricityNewIndex.toStringAsFixed(1);
      _waterNewController.text = draft.waterNewIndex.toStringAsFixed(1);
      _notesController.text = draft.notes ?? '';
      if (draft.photoPath != null && draft.photoPath!.isNotEmpty) {
        _meterPhoto = XFile(draft.photoPath!);
      }
    });
    _lookupKiosk();
  }

  Future<void> _saveDraftLocally() async {
    final kioskCode = _kioskCodeController.text.trim();
    if (kioskCode.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập hoặc tra cứu mã Kiosk trước khi lưu nháp.')),
      );
      return;
    }

    final elecNew = double.tryParse(_elecNewController.text);
    final waterNew = double.tryParse(_waterNewController.text);

    if (elecNew == null || waterNew == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập chỉ số điện và nước hợp lệ trước khi lưu.')),
      );
      return;
    }

    final draft = OfflineUtilityDraft(
      id: DateTime.now().millisecondsSinceEpoch.toString(),
      contractId: _preview?.contractId ?? 0,
      kioskCode: _preview?.kioskCode ?? kioskCode,
      kioskName: _preview?.kioskName ?? 'Kiosk $kioskCode',
      customerName: _preview?.customerName ?? 'Chưa xác định',
      electricityOldIndex: _preview?.electricityOldIndex ?? 0.0,
      waterOldIndex: _preview?.waterOldIndex ?? 0.0,
      electricityNewIndex: elecNew,
      waterNewIndex: waterNew,
      billingMonth: '${DateTime.now().year}-${DateTime.now().month.toString().padLeft(2, '0')}',
      isMeterReset: _isMeterReset,
      notes: _notesController.text.trim().isEmpty ? null : _notesController.text.trim(),
      photoPath: _meterPhoto?.path,
      recordedAt: DateTime.now(),
      syncStatus: 'pending',
    );

    await ref.read(offlineUtilityProvider.notifier).saveDraft(draft);
    HapticFeedback.lightImpact();

    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        backgroundColor: const Color(0xFFD97706),
        content: Row(
          children: [
            const Icon(Icons.cloud_queue, color: Colors.white, size: 20),
            const SizedBox(width: 8),
            Expanded(
              child: Text('Đã lưu bản nháp ngoại tuyến cho $kioskCode!'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final offlineDrafts = ref.watch(offlineUtilityProvider);
    final pendingCount = offlineDrafts.where((d) => d.syncStatus != 'synced').length;

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text('Ghi Chỉ Số Điện Nước'),
        backgroundColor: Colors.white,
        foregroundColor: const Color(0xFF0B1C30),
        elevation: 0,
        actions: [
          Stack(
            alignment: Alignment.center,
            children: [
              IconButton(
                constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
                padding: const EdgeInsets.all(12),
                tooltip: 'Hàng đợi ngoại tuyến ($pendingCount)',
                icon: Icon(
                  Icons.cloud_queue_rounded,
                  color: pendingCount > 0 ? const Color(0xFFD97706) : const Color(0xFF64748B),
                ),
                onPressed: () => OfflineDraftsSheet.show(context, onSelectDraft: _populateFromDraft),
              ),
              if (pendingCount > 0)
                Positioned(
                  right: 6,
                  top: 8,
                  child: Container(
                    padding: const EdgeInsets.all(4),
                    decoration: const BoxDecoration(
                      color: Color(0xFFDC2626),
                      shape: BoxShape.circle,
                    ),
                    constraints: const BoxConstraints(minWidth: 16, minHeight: 16),
                    child: Text(
                      '$pendingCount',
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 9.5,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ),
            ],
          ),
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Quét QR đồng hồ',
            icon: const Icon(Icons.qr_code_scanner, color: Color(0xFF12A480)),
            onPressed: _scanMeterQr,
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (pendingCount > 0)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              decoration: BoxDecoration(
                color: const Color(0xFFFEF3C7),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFFFDE68A)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.cloud_off_rounded, color: Color(0xFFB45309), size: 22),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Có $pendingCount bản ghi ngoại tuyến chờ đồng bộ',
                          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12, color: Color(0xFF92400E)),
                        ),
                        const Text(
                          'Chạm để xem chi tiết hoặc gửi dữ liệu lên máy chủ',
                          style: TextStyle(fontSize: 11, color: Color(0xFFB45309)),
                        ),
                      ],
                    ),
                  ),
                  ElevatedButton(
                    onPressed: () => OfflineDraftsSheet.show(context, onSelectDraft: _populateFromDraft),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFFD97706),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      minimumSize: Size.zero,
                      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    child: const Text('Xem', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),
                  ),
                ],
              ),
            ),

          // Khối tìm kiếm Kiosk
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
                const Text(
                  '1. Tra cứu Kiosk / Đồng hồ',
                  style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14, color: Color(0xFF0F172A)),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _kioskCodeController,
                        textCapitalization: TextCapitalization.characters,
                        decoration: InputDecoration(
                          hintText: 'Nhập mã Kiosk (VD: KS-101)...',
                          prefixIcon: const Icon(Icons.storefront_outlined, size: 20),
                          suffixIcon: IconButton(
                            tooltip: 'Quét mã QR',
                            icon: const Icon(Icons.qr_code_scanner, color: Color(0xFF12A480), size: 20),
                            onPressed: _scanMeterQr,
                          ),
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xFFCBD5E1))),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        ),
                        onSubmitted: (_) => _lookupKiosk(),
                      ),
                    ),
                    const SizedBox(width: 8),
                    ElevatedButton(
                      onPressed: _isLoadingPreview ? null : _lookupKiosk,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFF12A480),
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      child: _isLoadingPreview
                          ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : const Text('Tra cứu', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),

          if (_errorMessage != null)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFFEF2F2),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFFFECDD3)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.error_outline, color: Color(0xFFEF4444), size: 20),
                  const SizedBox(width: 8),
                  Expanded(child: Text(_errorMessage!, style: const TextStyle(color: Color(0xFFB91C1C), fontSize: 12))),
                ],
              ),
            ),

          if (_preview != null) ...[
            // Kiosk header card matching Prototype Screen 12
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
                        'Kiosk cần chốt số:',
                        style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF64748B)),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: const Color(0xFFFFFBEB),
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(color: const Color(0xFFFDE68A)),
                        ),
                        child: Text(
                          'Chưa chốt T${DateTime.now().month}',
                          style: const TextStyle(color: Color(0xFFB45309), fontSize: 9.5, fontWeight: FontWeight.bold),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${_preview!.kioskName} (${_preview!.kioskCode})',
                    style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w900, color: Color(0xFF006C53)),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Chủ hộ: ${_preview!.customerName} (${_preview!.customerPhone}) • ${_preview!.floor}',
                    style: const TextStyle(fontSize: 11, color: Color(0xFF64748B)),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Electricity input card
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: AppTheme.roundedCard,
                border: Border.all(color: AppTheme.cardBorder),
                boxShadow: AppTheme.cardShadow,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Row(
                          children: [
                            const Icon(Icons.bolt, size: 18, color: Color(0xFFD97706)),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                'Đồng Hồ Điện (kWh) - ${_preview!.kioskCode}',
                                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: AppTheme.darkSlate),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'Số cũ: ${_preview!.electricityOldIndex.toStringAsFixed(1)}',
                        style: CurrencyFormatter.tabularStyle(
                          const TextStyle(fontSize: 11, color: AppTheme.slate500, fontWeight: FontWeight.bold),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _elecNewController,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    style: CurrencyFormatter.tabularStyle(
                      const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: AppTheme.darkSlate),
                    ),
                    decoration: InputDecoration(
                      hintText: 'Nhập số điện mới...',
                      suffixText: 'kWh',
                      suffixStyle: const TextStyle(fontWeight: FontWeight.bold, color: AppTheme.textMuted),
                      border: OutlineInputBorder(borderRadius: AppTheme.roundedMedium, borderSide: const BorderSide(color: AppTheme.cardBorder)),
                      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    ),
                    onChanged: (_) => setState(() {}),
                  ),
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    decoration: BoxDecoration(
                      color: const Color(0xFFECFDF5),
                      borderRadius: AppTheme.roundedSmall,
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Tiêu thụ: ${((double.tryParse(_elecNewController.text) ?? _preview!.electricityOldIndex) - _preview!.electricityOldIndex).clamp(0.0, 999999.0).toStringAsFixed(1)} kWh',
                          style: CurrencyFormatter.tabularStyle(
                            const TextStyle(fontSize: 11.5, fontWeight: FontWeight.bold, color: Color(0xFF047857)),
                          ),
                        ),
                        Text(
                          CurrencyFormatter.formatVnd(((double.tryParse(_elecNewController.text) ?? _preview!.electricityOldIndex) - _preview!.electricityOldIndex).clamp(0.0, 999999.0) * _preview!.electricityRate),
                          style: CurrencyFormatter.tabularStyle(
                            const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Color(0xFF065F46)),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Water input card
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: AppTheme.roundedCard,
                border: Border.all(color: AppTheme.cardBorder),
                boxShadow: AppTheme.cardShadow,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Row(
                          children: [
                            const Icon(Icons.water_drop, size: 18, color: Color(0xFF2563EB)),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                'Đồng Hồ Nước (m³) - ${_preview!.kioskCode}',
                                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: AppTheme.darkSlate),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'Số cũ: ${_preview!.waterOldIndex.toStringAsFixed(1)}',
                        style: CurrencyFormatter.tabularStyle(
                          const TextStyle(fontSize: 11, color: AppTheme.slate500, fontWeight: FontWeight.bold),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _waterNewController,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    style: CurrencyFormatter.tabularStyle(
                      const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: AppTheme.darkSlate),
                    ),
                    decoration: InputDecoration(
                      hintText: 'Nhập số nước mới...',
                      suffixText: 'm³',
                      suffixStyle: const TextStyle(fontWeight: FontWeight.bold, color: AppTheme.textMuted),
                      border: OutlineInputBorder(borderRadius: AppTheme.roundedMedium, borderSide: const BorderSide(color: AppTheme.cardBorder)),
                      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    ),
                    onChanged: (_) => setState(() {}),
                  ),
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEFF6FF),
                      borderRadius: AppTheme.roundedSmall,
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Tiêu thụ: ${((double.tryParse(_waterNewController.text) ?? _preview!.waterOldIndex) - _preview!.waterOldIndex).clamp(0.0, 999999.0).toStringAsFixed(1)} m³',
                          style: CurrencyFormatter.tabularStyle(
                            const TextStyle(fontSize: 11.5, fontWeight: FontWeight.bold, color: Color(0xFF1D4ED8)),
                          ),
                        ),
                        Text(
                          CurrencyFormatter.formatVnd(((double.tryParse(_waterNewController.text) ?? _preview!.waterOldIndex) - _preview!.waterOldIndex).clamp(0.0, 999999.0) * _preview!.waterRate),
                          style: CurrencyFormatter.tabularStyle(
                            const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Color(0xFF1E3A8A)),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Meter reset toggle card
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              decoration: BoxDecoration(
                color: _isMeterReset ? const Color(0xFFFEF3C7) : Colors.white,
                borderRadius: AppTheme.roundedCard,
                border: Border.all(color: _isMeterReset ? const Color(0xFFF59E0B) : AppTheme.cardBorder),
                boxShadow: AppTheme.cardShadow,
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Đồng hồ quay vòng / Thay mới',
                          style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.darkSlate),
                        ),
                        const SizedBox(height: 2),
                        const Text(
                          'Bật nếu công tơ cơ vượt 9999 quay về 0 hoặc Kiosk vừa thay mới',
                          style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Switch.adaptive(
                    value: _isMeterReset,
                    activeThumbColor: AppTheme.brandAmber,
                    onChanged: (val) => setState(() => _isMeterReset = val),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Real Meter Photo Capture & Notes Card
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
                      const Expanded(
                        child: Text(
                          'ẢNH CHỤP CÔNG TƠ ĐỐI CHỨNG',
                          style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Color(0xFF475569), letterSpacing: 0.5),
                        ),
                      ),
                      Row(
                        children: [
                          IconButton(
                            icon: const Icon(Icons.photo_camera, size: 20, color: Color(0xFF12A480)),
                            tooltip: 'Chụp ảnh công tơ',
                            onPressed: () => _pickPhoto(ImageSource.camera),
                          ),
                          IconButton(
                            icon: const Icon(Icons.photo_library, size: 20, color: Color(0xFF64748B)),
                            tooltip: 'Chọn ảnh từ thư viện',
                            onPressed: () => _pickPhoto(ImageSource.gallery),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  if (_meterPhoto != null) ...[
                    ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: FutureBuilder<Uint8List>(
                        future: _meterPhoto!.readAsBytes(),
                        builder: (context, snapshot) {
                          if (!snapshot.hasData) {
                            return Container(
                              height: 140,
                              color: const Color(0xFFF1F5F9),
                              child: const Center(child: CircularProgressIndicator(strokeWidth: 2)),
                            );
                          }
                          return Image.memory(
                            snapshot.data!,
                            width: double.infinity,
                            height: 150,
                            fit: BoxFit.cover,
                          );
                        },
                      ),
                    ),
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        const Icon(Icons.check_circle, color: Color(0xFF10B981), size: 14),
                        const SizedBox(width: 4),
                        Expanded(
                          child: Text(
                            'Đã đính kèm ảnh thực địa: ${_meterPhoto!.name}',
                            style: const TextStyle(fontSize: 11, color: Color(0xFF047857), fontWeight: FontWeight.bold),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.close, size: 16),
                          onPressed: () => setState(() => _meterPhoto = null),
                        ),
                      ],
                    ),
                  ] else
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 18),
                      decoration: BoxDecoration(
                        color: const Color(0xFFF8FAFC),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: const Color(0xFFE2E8F0)),
                      ),
                      child: const Row(
                        children: [
                          Icon(Icons.camera_alt_outlined, color: Color(0xFF64748B), size: 22),
                          SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              'Chưa chụp ảnh công tơ. Chạm biểu tượng máy ảnh hoặc thư viện ở góc phải để đính kèm bằng chứng.',
                              style: TextStyle(fontSize: 11.5, color: Color(0xFF64748B)),
                            ),
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _notesController,
                    maxLines: 2,
                    decoration: InputDecoration(
                      labelText: 'Ghi chú hiện trường (tùy chọn)',
                      hintText: 'VD: Đồng hồ mới thay hoặc kiểm tra trực tiếp cùng chủ quầy...',
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Total calculation banner
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              decoration: BoxDecoration(
                color: AppTheme.darkSlate,
                borderRadius: AppTheme.roundedMedium,
              ),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('Ước tính tổng tiền:', style: TextStyle(color: Colors.white70, fontSize: 12)),
                  Text(
                    CurrencyFormatter.formatVnd(_calculatedTotal),
                    style: CurrencyFormatter.tabularStyle(
                      const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.w900),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Submit Button
            SizedBox(
              width: double.infinity,
              height: 48,
              child: ElevatedButton.icon(
                onPressed: _isSubmitting ? null : _submitBill,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.brandEmerald,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedMedium),
                ),
                icon: const Icon(Icons.check_circle_rounded, size: 20),
                label: _isSubmitting
                    ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                    : const Text(
                        'XÁC NHẬN & BAN HÀNH CHO TIỂU THƯƠNG',
                        style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13, letterSpacing: 0.5),
                      ),
              ),
            ),
            const SizedBox(height: 10),

            // Save Offline Draft Button
            SizedBox(
              width: double.infinity,
              height: 44,
              child: OutlinedButton.icon(
                onPressed: _saveDraftLocally,
                style: OutlinedButton.styleFrom(
                  foregroundColor: const Color(0xFFD97706),
                  side: const BorderSide(color: Color(0xFFF59E0B)),
                  shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedMedium),
                ),
                icon: const Icon(Icons.cloud_download_outlined, size: 18),
                label: const Text(
                  'LƯU BẢN NHÁP NGOẠI TUYẾN',
                  style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, letterSpacing: 0.3),
                ),
              ),
            ),
            const SizedBox(height: 20),
          ],
        ],
      ),
    );
  }
}
