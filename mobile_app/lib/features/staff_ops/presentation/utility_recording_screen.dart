import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/network/api_client.dart';
import '../../../core/scanner/qr_scanner_screen.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/idempotency_key.dart';
import '../data/offline_utility_storage.dart';
import '../data/offline_file_helper.dart';
import '../data/staff_repository.dart';
import '../domain/offline_utility_draft.dart';
import '../domain/staff_models.dart';
import '../domain/utility_meter_math.dart';
import 'widgets/offline_drafts_sheet.dart';
part 'utility_recording_offline_entry_section.dart';
part 'utility_recording_build_sections.dart';

class UtilityRecordingScreen extends ConsumerStatefulWidget {
  const UtilityRecordingScreen({super.key, this.initialKioskCode});

  final String? initialKioskCode;

  @override
  ConsumerState<UtilityRecordingScreen> createState() =>
      _UtilityRecordingScreenState();
}

class _UtilityRecordingScreenState
    extends ConsumerState<UtilityRecordingScreen> {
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
  Future<Uint8List>? _meterPhotoBytesFuture;
  String? _meterPhotoStoredPath;
  String? _submitIdempotencyKey;
  String? _editingDraftId;

  final ImagePicker _picker = ImagePicker();

  void _updateStateFromPart(VoidCallback fn) {
    if (mounted) setState(fn);
  }

  @override
  void initState() {
    super.initState();
    if (widget.initialKioskCode != null &&
        widget.initialKioskCode!.isNotEmpty) {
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
      instruction:
          'Căn chỉnh mã QR dán trên công tơ điện/nước để nhận diện Kiosk',
    );

    if (raw != null && raw.trim().isNotEmpty && mounted) {
      final code = QrCodeParser.parseKioskCode(raw);
      setState(() {
        _kioskCodeController.text = code;
      });
      _lookupKiosk();
    }
  }

  Future<void> _lookupKiosk({bool preserveInputs = false}) async {
    final code = _kioskCodeController.text.trim();
    if (code.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Vui lòng nhập mã Kiosk (Ví dụ: KS-101, K-01).'),
        ),
      );
      return;
    }

    setState(() {
      _isLoadingPreview = true;
      _errorMessage = null;
      _preview = null;
    });

    try {
      final result = await ref
          .read(staffRepositoryProvider)
          .fetchUtilityPreview(code);
      if (!mounted) return;
      setState(() {
        _preview = result;
        _isLoadingPreview = false;
        if (!preserveInputs) {
          _elecNewController.text = result.electricityOldIndex.toStringAsFixed(
            1,
          );
          _waterNewController.text = result.waterOldIndex.toStringAsFixed(1);
        }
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
        setState(() {
          _meterPhotoStoredPath = null;
          _setMeterPhoto(picked);
        });
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Không mở được máy ảnh: $e')));
    }
  }

  double get _calculatedTotal {
    if (_preview == null) return 0.0;
    final elecNew =
        double.tryParse(_elecNewController.text) ??
        _preview!.electricityOldIndex;
    final waterNew =
        double.tryParse(_waterNewController.text) ?? _preview!.waterOldIndex;

    final elecUsage = UtilityMeterMath.usage(
      oldIndex: _preview!.electricityOldIndex,
      newIndex: elecNew,
      isMeterReset: _isMeterReset,
      cycleMax: _preview!.electricityMaxIndex,
    );
    final waterUsage = UtilityMeterMath.usage(
      oldIndex: _preview!.waterOldIndex,
      newIndex: waterNew,
      isMeterReset: _isMeterReset,
      cycleMax: _preview!.waterMaxIndex,
    );

    return (elecUsage * _preview!.electricityRate) +
        (waterUsage * _preview!.waterRate) +
        _preview!.serviceFee;
  }

  void _setMeterPhoto(XFile? photo) {
    _meterPhoto = photo;
    _meterPhotoBytesFuture = photo?.readAsBytes();
    if (photo == null) _meterPhotoStoredPath = null;
  }

  Future<void> _submitBill() async {
    if (_preview == null) return;

    final elecNew = double.tryParse(_elecNewController.text);
    final waterNew = double.tryParse(_waterNewController.text);

    if (elecNew == null || waterNew == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Vui lòng nhập chỉ số điện và nước hợp lệ.'),
        ),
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
                Icon(
                  Icons.warning_amber_rounded,
                  color: AppTheme.warningText,
                  size: 26,
                ),
                SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Cảnh Báo Giảm Chỉ Số',
                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                  ),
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
                child: const Text(
                  'Đúng: Đã Thay/Quay Vòng',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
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
    final elecDiff = UtilityMeterMath.usage(
      oldIndex: _preview!.electricityOldIndex,
      newIndex: elecNew,
      isMeterReset: _isMeterReset,
      cycleMax: _preview!.electricityMaxIndex,
    );
    final waterDiff = UtilityMeterMath.usage(
      oldIndex: _preview!.waterOldIndex,
      newIndex: waterNew,
      isMeterReset: _isMeterReset,
      cycleMax: _preview!.waterMaxIndex,
    );

    if (elecDiff > 500 || waterDiff > 50) {
      final confirmSurge = await showDialog<bool>(
        context: context,
        barrierDismissible: false,
        builder: (ctx) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedCard),
          title: const Row(
            children: [
              Icon(
                Icons.trending_up_rounded,
                color: AppTheme.dangerText,
                size: 26,
              ),
              SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Cảnh Báo Tiêu Thụ Đột Biến',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          content: Text(
            'Lượng tiêu thụ kỳ này tăng vọt bất thường:\n'
            '${elecDiff > 500 ? "• Điện tiêu thụ: +${elecDiff.toStringAsFixed(1)} kWh (${CurrencyFormatter.formatVnd(elecDiff * _preview!.electricityRate)})\n" : ""}'
            '${waterDiff > 50 ? "• Nước tiêu thụ: +${waterDiff.toStringAsFixed(1)} m³ (${CurrencyFormatter.formatVnd(waterDiff * _preview!.waterRate)})\n" : ""}'
            '\nVui lòng đối chiếu kỹ với ảnh chụp công tơ để tránh nhầm số trước khi phát hành hóa đơn.',
            style: AppTheme.tabularNums(
              const TextStyle(fontSize: 13, height: 1.4),
            ),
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
              child: const Text(
                'Xác Nhận Số Liệu Đúng',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
            ),
          ],
        ),
      );

      if (confirmSurge != true) {
        return;
      }
    }

    final idempotencyKey = _submitIdempotencyKey ??=
        generateClientIdempotencyKey(prefix: 'utility');

    setState(() => _isSubmitting = true);

    try {
      final res = await ref
          .read(staffRepositoryProvider)
          .recordUtilityBill(
            contractId: _preview!.contractId,
            electricityNewIndex: elecNew,
            waterNewIndex: waterNew,
            isMeterReset: _isMeterReset,
            notes: _notesController.text.trim(),
            meterPhoto: _meterPhoto,
            idempotencyKey: idempotencyKey,
          );

      if (!mounted) return;
      setState(() => _isSubmitting = false);
      HapticFeedback.heavyImpact();

      final editedId = _editingDraftId;
      if (editedId != null) {
        _editingDraftId = null;
        try {
          await ref
              .read(offlineUtilityQueueProvider.notifier)
              .deleteDraft(editedId);
        } on OfflineDraftReadException catch (e) {
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(
                  'Đã gửi thành công nhưng chưa xoá được bản nháp cũ: ${e.message}',
                ),
              ),
            );
          }
        }
      }

      if (!mounted) return;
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
              Text(
                'Mã hóa đơn: ${res.referenceCode}',
                style: const TextStyle(fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 4),
              Text('Kiosk: ${res.kioskCode ?? _preview!.kioskCode}'),
              Text('Khách thuê: ${res.customerName ?? _preview!.customerName}'),
              Text(
                'Tổng thành tiền: ${CurrencyFormatter.formatVnd(res.totalAmount)}',
                style: AppTheme.tabularNums(const TextStyle(fontSize: 13)),
              ),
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
                shape: RoundedRectangleBorder(
                  borderRadius: AppTheme.roundedMedium,
                ),
              ),
              child: const Text(
                'Hoàn Tất',
                style: TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ),
          ],
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSubmitting = false);

      if (e is! ApiException || !e.isRetryableNetworkError) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              e is ApiException
                  ? e.message
                  : 'Không lưu được chỉ số điện nước. Vui lòng thử lại.',
            ),
            backgroundColor: AppTheme.dangerText,
          ),
        );
        return;
      }

      final shouldSaveOffline = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedCard),
          title: const Row(
            children: [
              Icon(
                Icons.wifi_off_rounded,
                color: AppTheme.warningText,
                size: 26,
              ),
              SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Mất Kết Nối Máy Chủ',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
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
                backgroundColor: AppTheme.warningText,
                foregroundColor: Colors.white,
              ),
            ),
          ],
        ),
      );

      if (shouldSaveOffline == true && mounted) {
        await _saveDraftLocally(idempotencyKey: idempotencyKey);
      } else if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Lỗi: $e'),
            backgroundColor: AppTheme.dangerText,
          ),
        );
      }
    }
  }

  void _populateFromDraft(OfflineUtilityDraft draft) {
    _editingDraftId = draft.id;
    _submitIdempotencyKey = draft.idempotencyKey.isNotEmpty
        ? draft.idempotencyKey
        : null;
    setState(() {
      _kioskCodeController.text = draft.kioskCode;
      _elecNewController.text = draft.electricityNewIndex.toStringAsFixed(1);
      _waterNewController.text = draft.waterNewIndex.toStringAsFixed(1);
      _notesController.text = draft.notes ?? '';
      _isMeterReset = draft.isMeterReset;
      if (draft.photoPath != null && draft.photoPath!.isNotEmpty) {
        final storedPhoto = OfflineFileHelper.xfileFromStoredPath(
          draft.photoPath,
        );
        _setMeterPhoto(storedPhoto);
        _meterPhotoStoredPath = storedPhoto != null ? draft.photoPath : null;
      } else {
        _setMeterPhoto(null);
        _meterPhotoStoredPath = null;
      }
    });
    _lookupKiosk(preserveInputs: true);
  }

  Future<void> _saveDraftLocally({String? idempotencyKey}) async {
    final kioskCode = _kioskCodeController.text.trim();
    if (kioskCode.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Vui lòng nhập hoặc tra cứu mã Kiosk trước khi lưu nháp.',
          ),
        ),
      );
      return;
    }

    final elecNew = double.tryParse(_elecNewController.text);
    final waterNew = double.tryParse(_waterNewController.text);

    if (elecNew == null || waterNew == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Vui lòng nhập chỉ số điện và nước hợp lệ trước khi lưu.',
          ),
        ),
      );
      return;
    }

    final draft = OfflineUtilityDraft(
      id: _editingDraftId ?? DateTime.now().millisecondsSinceEpoch.toString(),
      idempotencyKey:
          idempotencyKey ?? generateClientIdempotencyKey(prefix: 'utility'),
      contractId: _preview?.contractId ?? 0,
      kioskCode: _preview?.kioskCode ?? kioskCode,
      kioskName: _preview?.kioskName ?? 'Kiosk $kioskCode',
      customerName: _preview?.customerName ?? 'Chưa xác định',
      electricityOldIndex: _preview?.electricityOldIndex ?? 0.0,
      waterOldIndex: _preview?.waterOldIndex ?? 0.0,
      electricityNewIndex: elecNew,
      waterNewIndex: waterNew,
      billingMonth:
          '${DateTime.now().year}-${DateTime.now().month.toString().padLeft(2, '0')}',
      isMeterReset: _isMeterReset,
      notes: _notesController.text.trim().isEmpty
          ? null
          : _notesController.text.trim(),
      photoPath:
          _meterPhotoStoredPath ??
          ((_meterPhoto?.path.isNotEmpty ?? false) ? _meterPhoto!.path : null),
      recordedAt: DateTime.now(),
      syncStatus: 'pending',
    );

    try {
      await ref.read(offlineUtilityQueueProvider.notifier).saveDraft(draft);
    } on OfflineDraftReadException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: AppTheme.dangerText,
          content: Text('Không lưu được bản nháp: ${e.message}'),
        ),
      );
      return;
    }
    _editingDraftId = draft.id;
    HapticFeedback.lightImpact();

    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        backgroundColor: AppTheme.warningText,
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
  Widget build(BuildContext context) => _buildUtilityPage(context);
}
