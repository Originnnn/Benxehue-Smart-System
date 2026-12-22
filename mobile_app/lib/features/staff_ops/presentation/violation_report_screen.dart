import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:intl/intl.dart';

import '../../../core/network/api_client.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/idempotency_key.dart';
import '../../../core/utils/shimmer_loading.dart';
import '../../auth/application/auth_controller.dart';
import '../data/offline_file_helper.dart';
import '../data/offline_violation_storage.dart';
import '../data/staff_repository.dart';
import '../domain/offline_violation_draft.dart';
import '../domain/staff_models.dart';
import 'widgets/digital_signature_pad.dart';
import 'widgets/violation_offline_drafts_sheet.dart';
part 'violation_report_build_sections.dart';

class ViolationReportScreen extends ConsumerStatefulWidget {
  const ViolationReportScreen({super.key, this.initialKioskCode});

  final String? initialKioskCode;

  @override
  ConsumerState<ViolationReportScreen> createState() =>
      _ViolationReportScreenState();
}

class _ViolationReportScreenState extends ConsumerState<ViolationReportScreen> {
  final TextEditingController _descController = TextEditingController();
  final TextEditingController _fineController = TextEditingController();
  final TextEditingController _vehiclePlateController = TextEditingController();
  final TextEditingController _violatorNameController = TextEditingController();

  String _targetType = 'Kiosk';
  ViolationsMetaBundle? _meta;
  bool _isLoadingMeta = false;
  bool _isSubmitting = false;
  void _updateStateFromPart(VoidCallback fn) {
    if (mounted) setState(fn);
  }

  String? _errorMessage;
  String? _submitIdempotencyKey;
  String? _editingDraftId;

  KioskMetaItem? _selectedKiosk;
  ViolationCatalogItem? _selectedCatalog;
  final List<XFile> _evidencePhotos = [];
  Uint8List? _violatorSignatureBytes;
  String? _violatorSignatureTime;
  Uint8List? _staffSignatureBytes;
  String? _staffSignatureTime;

  final ImagePicker _picker = ImagePicker();

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadMeta);
  }

  @override
  void dispose() {
    _descController.dispose();
    _fineController.dispose();
    _vehiclePlateController.dispose();
    _violatorNameController.dispose();
    super.dispose();
  }

  Future<void> _loadMeta() async {
    setState(() {
      _isLoadingMeta = true;
      _errorMessage = null;
    });

    try {
      final res = await ref.read(staffRepositoryProvider).fetchViolationsMeta();
      if (!mounted) return;
      setState(() {
        _meta = res;
        _isLoadingMeta = false;
        if (res.kiosks.isNotEmpty) {
          if (widget.initialKioskCode != null) {
            _selectedKiosk = res.kiosks.firstWhere(
              (k) =>
                  k.code.toLowerCase() ==
                  widget.initialKioskCode!.toLowerCase(),
              orElse: () => res.kiosks.first,
            );
          } else {
            _selectedKiosk = res.kiosks.first;
          }
        }
        if (res.catalogs.isNotEmpty) {
          _selectedCatalog = res.catalogs.first;
          _fineController.text = res.catalogs.first.fineAmount.toStringAsFixed(
            0,
          );
        }
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoadingMeta = false;
        _errorMessage = e.toString();
      });
    }
  }

  Future<void> _pickPhotos() async {
    HapticFeedback.selectionClick();
    try {
      final picked = await _picker.pickMultiImage(
        maxWidth: 1600,
        maxHeight: 1200,
        imageQuality: 85,
      );
      if (picked.isNotEmpty && mounted) {
        setState(() => _evidencePhotos.addAll(picked));
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Không mở được thư viện ảnh: $e')));
    }
  }

  Future<void> _takePhoto() async {
    HapticFeedback.selectionClick();
    try {
      final picked = await _picker.pickImage(
        source: ImageSource.camera,
        maxWidth: 1600,
        maxHeight: 1200,
        imageQuality: 85,
      );
      if (picked != null && mounted) {
        setState(() => _evidencePhotos.add(picked));
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Không mở được máy ảnh: $e')));
    }
  }

  String _getViolatorDisplayName() {
    if (_targetType == 'Kiosk') {
      return _selectedKiosk?.customerName ??
          (_selectedKiosk != null
              ? 'Đại diện ${_selectedKiosk!.name}'
              : 'Chủ Kiosk');
    } else if (_targetType == 'Xe khách') {
      return _violatorNameController.text.isNotEmpty
          ? _violatorNameController.text
          : 'Tài xế xe ${_vehiclePlateController.text}';
    } else {
      return _violatorNameController.text.isNotEmpty
          ? _violatorNameController.text
          : 'Cá nhân vi phạm';
    }
  }

  Future<void> _openViolatorSignaturePad() async {
    HapticFeedback.selectionClick();
    final signer = _getViolatorDisplayName();
    final org = _targetType == 'Kiosk'
        ? (_selectedKiosk != null
              ? 'Quầy/Kiosk: ${_selectedKiosk!.name} (${_selectedKiosk!.code})'
              : null)
        : (_targetType == 'Xe khách'
              ? 'BKS: ${_vehiclePlateController.text}'
              : null);

    final bytes = await DigitalSignatureBottomSheet.show(
      context,
      signerName: signer,
      roleTitle: 'Người Vi Phạm / Đại Diện',
      organizationText: org,
    );

    if (bytes != null && mounted) {
      HapticFeedback.mediumImpact();
      setState(() {
        _violatorSignatureBytes = bytes;
        _violatorSignatureTime = DateFormat(
          'HH:mm - dd/MM/yyyy',
        ).format(DateTime.now());
      });
    }
  }

  String _mappedTargetType() {
    switch (_targetType) {
      case 'Xe khách':
        return 'vehicle';
      case 'Cá nhân':
        return 'person';
      default:
        return 'kiosk';
    }
  }

  /// Ô tiền trống (hoặc giá trị không dương) → null để server dùng catalog.
  double? _parseFineAmount() {
    final raw = _fineController.text.trim();
    if (raw.isEmpty) return null;
    final parsed = double.tryParse(raw);
    if (parsed == null || parsed <= 0) return null;
    return parsed;
  }

  Uint8List? _signatureBytesFromPath(String? path) {
    if (path == null || path.isEmpty) return null;
    try {
      return OfflineFileHelper.readDecryptedBytes(path);
    } catch (_) {
      return null;
    }
  }

  /// Nạp một biên bản nháp vào form để sửa (giữ nguyên id/idempotency key).
  void _populateFromViolationDraft(OfflineViolationDraft draft) {
    final label = switch (draft.targetType) {
      'vehicle' => 'Xe khách',
      'person' => 'Cá nhân',
      _ => 'Kiosk',
    };
    setState(() {
      _targetType = label;
      _editingDraftId = draft.id;
      _submitIdempotencyKey =
          draft.idempotencyKey.isNotEmpty ? draft.idempotencyKey : null;
      _descController.text = draft.description;
      _fineController.text = draft.fineAmount != null
          ? draft.fineAmount!.toStringAsFixed(0)
          : '';
      _vehiclePlateController.text = draft.vehiclePlate ?? '';
      _violatorNameController.text = draft.violatorName ?? '';
      final meta = _meta;
      if (meta != null) {
        if (draft.kioskId != null && meta.kiosks.isNotEmpty) {
          final kioskId = draft.kioskId;
          _selectedKiosk = meta.kiosks.firstWhere(
            (k) => k.id == kioskId,
            orElse: () => meta.kiosks.first,
          );
        }
        if (meta.catalogs.isNotEmpty) {
          _selectedCatalog = meta.catalogs.firstWhere(
            (c) => c.id == draft.violationCatalogId,
            orElse: () => meta.catalogs.first,
          );
        }
      }
      _evidencePhotos
        ..clear()
        ..addAll(
          draft.evidencePaths
              .map(OfflineFileHelper.xfileFromStoredPath)
              .whereType<XFile>(),
        );
      _violatorSignatureBytes = _signatureBytesFromPath(
        draft.violatorSignaturePath,
      );
      _violatorSignatureTime = _violatorSignatureBytes != null
          ? 'Nạp từ bản nháp'
          : null;
      _staffSignatureBytes = _signatureBytesFromPath(
        draft.staffSignaturePath,
      );
      _staffSignatureTime = _staffSignatureBytes != null
          ? 'Nạp từ bản nháp'
          : null;
    });
  }

  Future<void> _openStaffSignaturePad() async {
    HapticFeedback.selectionClick();
    final user = ref.read(authControllerProvider).session?.user;
    final staffName = (user != null && user.name.isNotEmpty)
        ? user.name
        : 'Cán bộ trực ca';
    final staffCode =
        user?.employeeCode ?? (user?.id != null ? 'NV-${user!.id}' : '--');
    final bytes = await DigitalSignatureBottomSheet.show(
      context,
      signerName: staffName,
      roleTitle: 'Cán Bộ Lập Biên Bản',
      organizationText: 'Mã nhân viên: $staffCode • Bến xe Phía Nam TP. Huế',
    );

    if (bytes != null && mounted) {
      HapticFeedback.mediumImpact();
      setState(() {
        _staffSignatureBytes = bytes;
        _staffSignatureTime = DateFormat(
          'HH:mm - dd/MM/yyyy',
        ).format(DateTime.now());
      });
    }
  }

  Future<void> _submitViolation() async {
    final apiTargetType = _mappedTargetType();
    if (apiTargetType == 'kiosk' && _selectedKiosk == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng chọn Kiosk vi phạm.')),
      );
      return;
    }
    if (apiTargetType == 'vehicle' &&
        _vehiclePlateController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Vui lòng nhập biển kiểm soát phương tiện vi phạm.'),
        ),
      );
      return;
    }
    if (apiTargetType == 'person' &&
        _violatorNameController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập họ tên cá nhân vi phạm.')),
      );
      return;
    }
    if (_selectedCatalog == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng chọn danh mục lỗi vi phạm.')),
      );
      return;
    }

    final desc = _descController.text.trim();
    if (desc.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Vui lòng nhập mô tả chi tiết sự việc vi phạm.'),
        ),
      );
      return;
    }

    final fine = _parseFineAmount();

    final idempotencyKey = _submitIdempotencyKey ??=
        generateClientIdempotencyKey(prefix: 'violation');

    setState(() => _isSubmitting = true);

    try {
      final submissionEvidence = List<XFile>.from(_evidencePhotos);

      // Đóng gói chữ ký người vi phạm nếu có
      if (_violatorSignatureBytes != null) {
        submissionEvidence.add(
          XFile.fromData(
            _violatorSignatureBytes!,
            name:
                'chu_ky_nguoi_vi_pham_${DateTime.now().millisecondsSinceEpoch}.png',
            mimeType: 'image/png',
          ),
        );
      }

      // Đóng gói chữ ký cán bộ nếu có
      if (_staffSignatureBytes != null) {
        submissionEvidence.add(
          XFile.fromData(
            _staffSignatureBytes!,
            name: 'chu_ky_can_bo_${DateTime.now().millisecondsSinceEpoch}.png',
            mimeType: 'image/png',
          ),
        );
      }

      final res = await ref
          .read(staffRepositoryProvider)
          .reportViolation(
            targetType: apiTargetType,
            kioskId: apiTargetType == 'kiosk' ? _selectedKiosk?.id : null,
            vehiclePlate: apiTargetType == 'vehicle'
                ? _vehiclePlateController.text.trim()
                : null,
            violatorName: apiTargetType != 'kiosk'
                ? _violatorNameController.text.trim()
                : null,
            violationCatalogId: _selectedCatalog!.id,
            description: desc,
            fineAmount: fine,
            evidenceImages: submissionEvidence,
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
              .read(offlineViolationQueueProvider.notifier)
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
          scrollable: true,
          shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedCard),
          title: const Row(
            children: [
              Icon(
                Icons.warning_amber_rounded,
                color: AppTheme.warningText,
                size: 28,
              ),
              SizedBox(width: 8),
              Expanded(child: Text('Đã Lập Biên Bản')),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Mã biên bản: ${res.referenceCode}',
                style: const TextStyle(fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 4),
              if (apiTargetType == 'kiosk')
                Text(
                  'Kiosk: ${_selectedKiosk != null ? '${_selectedKiosk!.name} (${_selectedKiosk!.code})' : 'Chưa xác định'}',
                )
              else if (apiTargetType == 'vehicle')
                Text('Phương tiện: ${_vehiclePlateController.text.trim()}')
              else
                Text('Cá nhân: ${_violatorNameController.text.trim()}'),
              Text('Hành vi: ${res.title}'),
              Text(
                'Mức phạt dự kiến: ${CurrencyFormatter.formatVnd(res.fineAmount)}',
                style: AppTheme.tabularNums(const TextStyle()),
              ),
              Text(
                'Ảnh bằng chứng: ${res.evidenceCount} tệp đính kèm',
                style: AppTheme.tabularNums(const TextStyle()),
              ),
              const SizedBox(height: 12),
              const Text(
                'Biên bản đã được chuyển tới Ban Quản lý Bến xe Huế và gửi cảnh báo tới khách thuê quầy.',
                style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
              ),
            ],
          ),
          actions: [
            ElevatedButton(
              onPressed: () {
                Navigator.of(context).pop();
                Navigator.of(context).pop();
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
      if (e is! ApiException || !e.isRetryableNetworkError) {
        if (!mounted) return;
        setState(() => _isSubmitting = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              e is ApiException
                  ? e.message
                  : 'Không lập được biên bản vi phạm. Vui lòng thử lại.',
            ),
            backgroundColor: AppTheme.dangerText,
          ),
        );
        return;
      }
      // Nếu mất mạng / lỗi kết nối, tự động lưu vào hàng đợi biên bản ngoại tuyến để auto-sync
      final draftTimestamp = DateTime.now().millisecondsSinceEpoch;
      String? violatorSignaturePath;
      if (_violatorSignatureBytes != null) {
        violatorSignaturePath = await OfflineFileHelper.persistBytesToDocuments(
          _violatorSignatureBytes!,
          filename: 'chu_ky_nguoi_vi_pham_$draftTimestamp.png',
          subfolder: 'offline_violations',
        );
      }
      String? staffSignaturePath;
      if (_staffSignatureBytes != null) {
        staffSignaturePath = await OfflineFileHelper.persistBytesToDocuments(
          _staffSignatureBytes!,
          filename: 'chu_ky_can_bo_$draftTimestamp.png',
          subfolder: 'offline_violations',
        );
      }
      final offlineDraft = OfflineViolationDraft(
        id: _editingDraftId ?? 'vio_$draftTimestamp',
        idempotencyKey: idempotencyKey,
        targetType: apiTargetType,
        kioskId: apiTargetType == 'kiosk' ? _selectedKiosk?.id : null,
        kioskLabel: _selectedKiosk != null
            ? '${_selectedKiosk!.name} (${_selectedKiosk!.code})'
            : null,
        vehiclePlate: apiTargetType == 'vehicle'
            ? _vehiclePlateController.text.trim()
            : null,
        violatorName: apiTargetType != 'kiosk'
            ? _violatorNameController.text.trim()
            : null,
        violationCatalogId: _selectedCatalog!.id,
        catalogTitle: _selectedCatalog!.name,
        description: desc,
        fineAmount: fine,
        evidencePaths: _evidencePhotos
            .map((x) => x.path)
            .where((p) => p.isNotEmpty)
            .toList(),
        violatorSignaturePath: violatorSignaturePath,
        staffSignaturePath: staffSignaturePath,
        createdAt: DateTime.now(),
      );
      try {
        await ref
            .read(offlineViolationQueueProvider.notifier)
            .saveDraft(offlineDraft);
      } on OfflineDraftReadException catch (saveError) {
        if (!mounted) return;
        setState(() => _isSubmitting = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: AppTheme.dangerText,
            content: Text('Không lưu được bản nháp: ${saveError.message}'),
          ),
        );
        return;
      }
      _editingDraftId = offlineDraft.id;

      if (!mounted) return;
      setState(() => _isSubmitting = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Không gửi được ngay ($e). Đã lưu nháp ngoại tuyến và sẽ tự đồng bộ khi có mạng!',
          ),
          backgroundColor: AppTheme.warningText,
          duration: const Duration(seconds: 4),
        ),
      );
    }
  }

  Future<void> _syncOfflineViolations() async {
    final OfflineViolationSyncResult res;
    try {
      res = await ref
          .read(offlineViolationQueueProvider.notifier)
          .syncAll(force: true);
    } on OfflineDraftReadException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: AppTheme.dangerText,
          content: Text('Không đọc được hàng đợi: ${e.message}'),
        ),
      );
      return;
    }
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          res.failureCount == 0
              ? 'Đã đồng bộ thành công ${res.successCount} biên bản ngoại tuyến!'
              : 'Đồng bộ ${res.successCount}/${res.totalAttempted} biên bản (${res.failureCount} lỗi).',
        ),
        backgroundColor: res.failureCount == 0
            ? AppTheme.brandPrimary
            : AppTheme.warningText,
      ),
    );
  }

  @override
  @override
  Widget build(BuildContext context) => _buildViolationPage(context);

  Widget _buildTargetTypeButton(String title) {
    final isSelected = _targetType == title;
    return Expanded(
      child: Semantics(
        button: true,
        selected: isSelected,
        label: 'Chọn đối tượng $title',
        child: InkWell(
          onTap: () => setState(() => _targetType = title),
          borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
          child: Container(
            constraints: const BoxConstraints(minHeight: 48),
            padding: const EdgeInsets.symmetric(vertical: 8),
            decoration: BoxDecoration(
              color: isSelected ? AppTheme.brandPrimary : Colors.white,
              borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              border: Border.all(
                color: isSelected
                    ? AppTheme.brandPrimaryDark
                    : AppTheme.slate300,
                width: isSelected ? 1.5 : 1,
              ),
            ),
            child: Center(
              child: Text(
                title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: isSelected ? FontWeight.w800 : FontWeight.w600,
                  color: isSelected ? Colors.white : AppTheme.slate600,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
