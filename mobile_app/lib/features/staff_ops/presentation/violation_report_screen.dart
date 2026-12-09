import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:intl/intl.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/shimmer_loading.dart';
import '../../auth/application/auth_controller.dart';
import '../data/offline_violation_storage.dart';
import '../data/staff_repository.dart';
import '../domain/offline_violation_draft.dart';
import '../domain/staff_models.dart';
import 'widgets/digital_signature_pad.dart';

class ViolationReportScreen extends ConsumerStatefulWidget {
  const ViolationReportScreen({super.key, this.initialKioskCode});

  final String? initialKioskCode;

  @override
  ConsumerState<ViolationReportScreen> createState() => _ViolationReportScreenState();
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
  String? _errorMessage;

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
              (k) => k.code.toLowerCase() == widget.initialKioskCode!.toLowerCase(),
              orElse: () => res.kiosks.first,
            );
          } else {
            _selectedKiosk = res.kiosks.first;
          }
        }
        if (res.catalogs.isNotEmpty) {
          _selectedCatalog = res.catalogs.first;
          _fineController.text = res.catalogs.first.fineAmount.toStringAsFixed(0);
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
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không mở được thư viện ảnh: $e')),
      );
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
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không mở được máy ảnh: $e')),
      );
    }
  }

  String _getViolatorDisplayName() {
    if (_targetType == 'Kiosk') {
      return _selectedKiosk?.customerName ?? (_selectedKiosk != null ? 'Đại diện ${_selectedKiosk!.name}' : 'Chủ Kiosk');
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
        ? (_selectedKiosk != null ? 'Quầy/Kiosk: ${_selectedKiosk!.name} (${_selectedKiosk!.code})' : null)
        : (_targetType == 'Xe khách' ? 'BKS: ${_vehiclePlateController.text}' : null);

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
        _violatorSignatureTime = DateFormat('HH:mm - dd/MM/yyyy').format(DateTime.now());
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

  Future<void> _openStaffSignaturePad() async {
    HapticFeedback.selectionClick();
    final user = ref.read(authControllerProvider).session?.user;
    final staffName = (user != null && user.name.isNotEmpty) ? user.name : 'Cán bộ trực ca';
    final staffCode = user?.employeeCode ?? (user?.id != null ? 'NV-${user!.id}' : 'NV-CB');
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
        _staffSignatureTime = DateFormat('HH:mm - dd/MM/yyyy').format(DateTime.now());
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
    if (apiTargetType == 'vehicle' && _vehiclePlateController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập biển kiểm soát phương tiện vi phạm.')),
      );
      return;
    }
    if (apiTargetType == 'person' && _violatorNameController.text.trim().isEmpty) {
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
        const SnackBar(content: Text('Vui lòng nhập mô tả chi tiết sự việc vi phạm.')),
      );
      return;
    }

    final fine = double.tryParse(_fineController.text);

    setState(() => _isSubmitting = true);

    try {
      final submissionEvidence = List<XFile>.from(_evidencePhotos);

      // Đóng gói chữ ký người vi phạm nếu có
      if (_violatorSignatureBytes != null) {
        submissionEvidence.add(
          XFile.fromData(
            _violatorSignatureBytes!,
            name: 'chu_ky_nguoi_vi_pham_${DateTime.now().millisecondsSinceEpoch}.png',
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

      final res = await ref.read(staffRepositoryProvider).reportViolation(
            targetType: apiTargetType,
            kioskId: apiTargetType == 'kiosk' ? _selectedKiosk?.id : null,
            vehiclePlate: apiTargetType == 'vehicle' ? _vehiclePlateController.text.trim() : null,
            violatorName: apiTargetType != 'kiosk' ? _violatorNameController.text.trim() : null,
            violationCatalogId: _selectedCatalog!.id,
            description: desc,
            fineAmount: fine,
            evidenceImages: submissionEvidence,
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
              Icon(Icons.warning_amber_rounded, color: AppTheme.brandAmber, size: 28),
              SizedBox(width: 8),
              Text('Đã Lập Biên Bản'),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Mã biên bản: ${res.referenceCode}', style: const TextStyle(fontWeight: FontWeight.bold)),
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
              Text('Mức phạt dự kiến: ${CurrencyFormatter.formatVnd(res.fineAmount)}'),
              Text('Ảnh bằng chứng: ${res.evidenceCount} tệp đính kèm'),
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
                shape: RoundedRectangleBorder(borderRadius: AppTheme.roundedMedium),
              ),
              child: const Text('Hoàn Tất', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      );
    } catch (e) {
      // Nếu mất mạng / lỗi kết nối, tự động lưu vào hàng đợi biên bản ngoại tuyến để auto-sync
      final offlineDraft = OfflineViolationDraft(
        id: 'vio_${DateTime.now().millisecondsSinceEpoch}',
        targetType: apiTargetType,
        kioskId: apiTargetType == 'kiosk' ? _selectedKiosk?.id : null,
        kioskLabel: _selectedKiosk != null ? '${_selectedKiosk!.name} (${_selectedKiosk!.code})' : null,
        vehiclePlate: apiTargetType == 'vehicle' ? _vehiclePlateController.text.trim() : null,
        violatorName: apiTargetType != 'kiosk' ? _violatorNameController.text.trim() : null,
        violationCatalogId: _selectedCatalog!.id,
        catalogTitle: _selectedCatalog!.name,
        description: desc,
        fineAmount: fine ?? 0.0,
        evidencePaths: _evidencePhotos.map((x) => x.path).where((p) => p.isNotEmpty).toList(),
        createdAt: DateTime.now(),
      );
      await ref.read(offlineViolationProvider.notifier).saveDraft(offlineDraft);

      if (!mounted) return;
      setState(() => _isSubmitting = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Không gửi được ngay ($e). Đã lưu nháp ngoại tuyến và sẽ tự đồng bộ khi có mạng!'),
          backgroundColor: const Color(0xFFD97706),
          duration: const Duration(seconds: 4),
        ),
      );
    }
  }

  Future<void> _syncOfflineViolations() async {
    final res = await ref.read(offlineViolationProvider.notifier).syncAll();
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          res.failureCount == 0
              ? 'Đã đồng bộ thành công ${res.successCount} biên bản ngoại tuyến!'
              : 'Đồng bộ ${res.successCount}/${res.totalAttempted} biên bản (${res.failureCount} lỗi).',
        ),
        backgroundColor: res.failureCount == 0 ? const Color(0xFF059669) : const Color(0xFFD97706),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text('Lập Biên Bản Vi Phạm Bến'),
        backgroundColor: Colors.white,
        foregroundColor: const Color(0xFF0B1C30),
        elevation: 0,
        actions: [
          Container(
            margin: const EdgeInsets.only(right: 14, top: 12, bottom: 12),
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
            decoration: BoxDecoration(
              color: AppTheme.slate100,
              borderRadius: AppTheme.roundedSmall,
              border: Border.all(color: AppTheme.slate300),
            ),
            child: Center(
              child: Text(
                'BB-042',
                style: CurrencyFormatter.tabularStyle(
                  const TextStyle(fontWeight: FontWeight.w800, fontSize: 11, color: AppTheme.slate500),
                ),
              ),
            ),
          ),
        ],
      ),
      body: _isLoadingMeta
          ? ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: 3,
              itemBuilder: (context, index) => const AppSkeletonCard(height: 180),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Builder(
                  builder: (context) {
                    final pendingVios = ref.watch(offlineViolationProvider);
                    if (pendingVios.isEmpty) return const SizedBox.shrink();
                    return Container(
                      margin: const EdgeInsets.only(bottom: 12),
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      decoration: BoxDecoration(
                        color: const Color(0xFFFFFBEB),
                        borderRadius: AppTheme.roundedMedium,
                        border: Border.all(color: const Color(0xFFFDE68A)),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.cloud_off, color: Color(0xFFD97706), size: 20),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Có ${pendingVios.length} biên bản lưu nháp ngoại tuyến chờ đồng bộ.',
                              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: Color(0xFF92400E)),
                            ),
                          ),
                          TextButton(
                            onPressed: _syncOfflineViolations,
                            child: const Text('Đồng bộ ngay'),
                          ),
                        ],
                      ),
                    );
                  },
                ),
                if (_errorMessage != null)
                  Container(
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFEF2F2),
                      borderRadius: AppTheme.roundedMedium,
                      border: Border.all(color: const Color(0xFFFECDD3)),
                    ),
                    child: Text(_errorMessage!, style: const TextStyle(color: Color(0xFFB91C1C), fontSize: 12)),
                  ),

                // Target Selector Buttons
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('Đối tượng vi phạm', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: AppTheme.slate600)),
                      const SizedBox(height: 6),
                      Row(
                        children: [
                          _buildTargetTypeButton('Xe khách'),
                          const SizedBox(width: 6),
                          _buildTargetTypeButton('Kiosk'),
                          const SizedBox(width: 6),
                          _buildTargetTypeButton('Cá nhân'),
                        ],
                      ),
                    ],
                  ),
                ),

                // Violator Details Card
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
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
                      if (_targetType == 'Kiosk') ...[
                        const Text('1. Chọn Kiosk vi phạm', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF0F172A))),
                        const SizedBox(height: 6),
                        DropdownButtonFormField<KioskMetaItem>(
                          isExpanded: true,
                          initialValue: _selectedKiosk,
                          decoration: InputDecoration(
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: Color(0xFFCBD5E1))),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                          ),
                          items: (_meta?.kiosks ?? []).map((k) {
                            return DropdownMenuItem(
                              value: k,
                              child: Text('${k.name.isNotEmpty ? k.name : k.code} (${k.floor}) - ${k.customerName ?? "Chưa thuê"}', style: const TextStyle(fontSize: 12)),
                            );
                          }).toList(),
                          onChanged: (val) => setState(() => _selectedKiosk = val),
                        ),
                      ] else if (_targetType == 'Xe khách') ...[
                        const Text('Biển kiểm soát:', style: TextStyle(fontSize: 11, color: Color(0xFF64748B))),
                        const SizedBox(height: 4),
                        TextField(
                          controller: _vehiclePlateController,
                          textCapitalization: TextCapitalization.characters,
                          style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w900, fontFamily: 'monospace', color: Color(0xFF78350F)),
                          decoration: InputDecoration(
                            hintText: 'VD: 75B-018.92',
                            filled: true,
                            fillColor: const Color(0xFFFEF3C7),
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: Color(0xFFFCD34D))),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                          ),
                        ),
                        const SizedBox(height: 8),
                        const Text('Nhà xe / Tài xế:', style: TextStyle(fontSize: 11, color: Color(0xFF64748B))),
                        const SizedBox(height: 4),
                        TextField(
                          controller: _violatorNameController,
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
                          decoration: InputDecoration(
                            hintText: 'VD: Nguyễn Văn A (Nhà xe...)',
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: Color(0xFFCBD5E1))),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                          ),
                        ),
                      ] else ...[
                        const Text('Họ tên cá nhân vi phạm:', style: TextStyle(fontSize: 11, color: Color(0xFF64748B))),
                        const SizedBox(height: 4),
                        TextField(
                          controller: _violatorNameController,
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
                          decoration: InputDecoration(
                            hintText: 'Nhập họ tên hoặc số CCCD người vi phạm',
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: Color(0xFFCBD5E1))),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                          ),
                        ),
                      ],
                      const SizedBox(height: 8),
                      const Text('Vị trí vi phạm:', style: TextStyle(fontSize: 11, color: Color(0xFF64748B))),
                      const SizedBox(height: 4),
                      Text(
                        _targetType == 'Kiosk' ? 'Nhà lồng chính - Bến Phía Nam' : 'Làn đường C2 - Sảnh đón Bến Phía Nam',
                        style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.bold, color: Color(0xFF0F172A)),
                      ),
                    ],
                  ),
                ),

                // Hành vi vi phạm & Mức phạt Card
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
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
                      const Text('2. Hành vi vi phạm & Mức phạt', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF0F172A))),
                      const SizedBox(height: 6),
                      DropdownButtonFormField<ViolationCatalogItem>(
                        isExpanded: true,
                        initialValue: _selectedCatalog,
                        decoration: InputDecoration(
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: Color(0xFFCBD5E1))),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        ),
                        items: (_meta?.catalogs ?? []).map((c) {
                          return DropdownMenuItem(
                            value: c,
                            child: Text('${c.name} (${CurrencyFormatter.formatVnd(c.fineAmount)})', style: const TextStyle(fontSize: 12)),
                          );
                        }).toList(),
                        onChanged: (val) {
                          setState(() {
                            _selectedCatalog = val;
                            if (val != null) {
                              _fineController.text = val.fineAmount.toStringAsFixed(0);
                            }
                          });
                        },
                      ),
                      const SizedBox(height: 8),
                      TextField(
                        controller: _fineController,
                        keyboardType: TextInputType.number,
                        style: CurrencyFormatter.tabularStyle(
                          const TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: AppTheme.brandDanger),
                        ),
                        decoration: InputDecoration(
                          labelText: 'Số tiền phạt quy định (VNĐ)',
                          prefixIcon: const Icon(Icons.gavel, color: AppTheme.brandDanger, size: 18),
                          border: OutlineInputBorder(borderRadius: AppTheme.roundedSmall, borderSide: const BorderSide(color: AppTheme.cardBorder)),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                        ),
                      ),
                    ],
                  ),
                ),

                // Mô tả & Ảnh bằng chứng Card
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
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
                      const Text('3. Mô tả sự việc & Ảnh bằng chứng', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF0F172A))),
                      const SizedBox(height: 6),
                      TextField(
                        controller: _descController,
                        maxLines: 3,
                        style: const TextStyle(fontSize: 12),
                        decoration: InputDecoration(
                          hintText: 'Mô tả chi tiết thời gian, địa điểm, hiện trạng vi phạm trật tự/quy chế bến...',
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: Color(0xFFCBD5E1))),
                          contentPadding: const EdgeInsets.all(10),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          OutlinedButton.icon(
                            onPressed: _takePhoto,
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            icon: const Icon(Icons.camera_alt, size: 16),
                            label: const Text('Chụp ảnh', style: TextStyle(fontSize: 11.5)),
                          ),
                          const SizedBox(width: 8),
                          OutlinedButton.icon(
                            onPressed: _pickPhotos,
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            icon: const Icon(Icons.photo_library, size: 16),
                            label: const Text('Thư viện', style: TextStyle(fontSize: 11.5)),
                          ),
                        ],
                      ),
                      if (_evidencePhotos.isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: _evidencePhotos.asMap().entries.map((entry) {
                            return Chip(
                              avatar: const Icon(Icons.image, size: 14),
                              label: Text(entry.value.name, style: const TextStyle(fontSize: 10.5)),
                              onDeleted: () => setState(() => _evidencePhotos.removeAt(entry.key)),
                            );
                          }).toList(),
                        ),
                      ],
                    ],
                  ),
                ),

                // 4. Digital Signature Pad cho người vi phạm / đại diện
                DigitalSignatureCard(
                  title: '4. Chữ ký Người vi phạm / Đại diện',
                  signerName: _getViolatorDisplayName(),
                  roleLabel: _targetType == 'Kiosk'
                      ? 'Đại diện Kiosk'
                      : (_targetType == 'Xe khách' ? 'Tài xế / Nhà xe' : 'Người vi phạm'),
                  signatureBytes: _violatorSignatureBytes,
                  signedAtText: _violatorSignatureTime,
                  onTapSign: _openViolatorSignaturePad,
                  onTapClear: () => setState(() {
                    _violatorSignatureBytes = null;
                    _violatorSignatureTime = null;
                  }),
                ),

                // 5. Digital signature card cán bộ lập biên bản
                Container(
                  margin: const EdgeInsets.only(bottom: 14),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: const Color(0xFFE2E8F0)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Expanded(
                            child: Text(
                              '5. Cán bộ lập biên bản',
                              style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF0F172A)),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                            decoration: BoxDecoration(
                              color: const Color(0xFFECFDF5),
                              borderRadius: BorderRadius.circular(4),
                            ),
                            child: Text(
                              _staffSignatureBytes != null ? 'Ký cảm ứng ✓' : 'Ký số e-Sign ✓',
                              style: const TextStyle(color: Color(0xFF047857), fontSize: 9.5, fontWeight: FontWeight.bold),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Builder(
                        builder: (context) {
                          final user = ref.watch(authControllerProvider).session?.user;
                          final sName = (user != null && user.name.isNotEmpty) ? user.name : 'Cán bộ trực ca';
                          final sCode = user?.employeeCode ?? (user?.id != null ? 'NV-${user!.id}' : 'NV-CB');
                          final sDept = user?.department ?? 'Đội Trật tự Bến xe Phía Nam TP. Huế';
                          return Text(
                            'Cán bộ: $sName ($sCode • $sDept)',
                            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF475569)),
                          );
                        },
                      ),
                      const SizedBox(height: 8),
                      if (_staffSignatureBytes != null) ...[
                        Container(
                          width: double.infinity,
                          height: 80,
                          padding: const EdgeInsets.all(4),
                          decoration: BoxDecoration(
                            color: const Color(0xFFF8FAFC),
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: const Color(0xFFCBD5E1)),
                          ),
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(6),
                            child: Image.memory(_staffSignatureBytes!, fit: BoxFit.contain),
                          ),
                        ),
                        const SizedBox(height: 6),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'Đã ký: ${_staffSignatureTime ?? ""}',
                              style: const TextStyle(fontSize: 10, color: Color(0xFF047857), fontWeight: FontWeight.bold),
                            ),
                            TextButton.icon(
                              onPressed: _openStaffSignaturePad,
                              icon: const Icon(Icons.edit_outlined, size: 14),
                              label: const Text('Ký lại', style: TextStyle(fontSize: 11)),
                            ),
                          ],
                        ),
                      ] else ...[
                        InkWell(
                          onTap: _openStaffSignaturePad,
                          borderRadius: BorderRadius.circular(8),
                          child: Container(
                            width: double.infinity,
                            height: 44,
                            decoration: BoxDecoration(
                              color: const Color(0xFFF8FAFC),
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(color: const Color(0xFFCBD5E1)),
                            ),
                            child: Padding(
                              padding: const EdgeInsets.symmetric(horizontal: 8),
                              child: Row(
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  const Icon(Icons.verified_user_outlined, size: 16, color: Color(0xFF047857)),
                                  const SizedBox(width: 6),
                                  Expanded(
                                    child: Text(
                                      '[${ref.watch(authControllerProvider).session?.user.name ?? "Cán bộ"} - Chạm để ký tay xác thực]',
                                      textAlign: TextAlign.center,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(
                                        fontFamily: 'monospace',
                                        fontSize: 10.5,
                                        color: Color(0xFF047857),
                                        fontStyle: FontStyle.italic,
                                        fontWeight: FontWeight.bold,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),

                // Submit Button in Rose
                SizedBox(
                  height: 48,
                  child: ElevatedButton.icon(
                    onPressed: _isSubmitting ? null : _submitViolation,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFFDC2626),
                      foregroundColor: Colors.white,
                      elevation: 2,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                    ),
                    icon: const Icon(Icons.send_rounded, size: 18),
                    label: _isSubmitting
                        ? const CircularProgressIndicator(color: Colors.white)
                        : const Text(
                            'BAN HÀNH BIÊN BẢN ĐIỆN TỬ',
                            style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 13, letterSpacing: 0.5),
                          ),
                  ),
                ),
                const SizedBox(height: 24),
              ],
            ),
    );
  }

  Widget _buildTargetTypeButton(String title) {
    final isSelected = _targetType == title;
    return Expanded(
      child: InkWell(
        onTap: () => setState(() => _targetType = title),
        borderRadius: BorderRadius.circular(10),
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 8),
          decoration: BoxDecoration(
            color: isSelected ? const Color(0xFF12A480) : Colors.white,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: isSelected ? const Color(0xFF047857) : const Color(0xFFCBD5E1),
              width: isSelected ? 1.5 : 1,
            ),
          ),
          child: Center(
            child: Text(
              title,
              style: TextStyle(
                fontSize: 12,
                fontWeight: isSelected ? FontWeight.w800 : FontWeight.w600,
                color: isSelected ? Colors.white : const Color(0xFF475569),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
