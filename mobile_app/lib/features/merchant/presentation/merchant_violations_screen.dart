import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/theme/app_theme.dart';
import '../data/merchant_repository.dart';
import '../domain/merchant_models.dart';

class MerchantViolationsScreen extends ConsumerStatefulWidget {
  const MerchantViolationsScreen({super.key});

  @override
  ConsumerState<MerchantViolationsScreen> createState() => _MerchantViolationsScreenState();
}

class _MerchantViolationsScreenState extends ConsumerState<MerchantViolationsScreen> {
  bool _isLoading = true;
  String? _errorMessage;
  List<MerchantViolation> _violations = const [];

  @override
  void initState() {
    super.initState();
    _loadViolations();
  }

  Future<void> _loadViolations() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final list = await ref.read(merchantRepositoryProvider).fetchViolations();
      if (!mounted) return;
      setState(() {
        _violations = list;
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

  void _openFeedbackSheet(MerchantViolation violation) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => _ViolationFeedbackSheet(
        violation: violation,
        onFeedbackSuccess: _loadViolations,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text('Biên Bản Vi Phạm & Giải Trình'),
        actions: [
          IconButton(
            tooltip: 'Làm mới',
            icon: const Icon(Icons.refresh),
            onPressed: _loadViolations,
          ),
        ],
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.error_outline, size: 48, color: AppTheme.dangerRed),
              const SizedBox(height: 12),
              Text(_errorMessage!, textAlign: TextAlign.center, style: const TextStyle(color: AppTheme.dangerRed)),
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: _loadViolations,
                icon: const Icon(Icons.refresh),
                label: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      );
    }

    if (_violations.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.verified_user_outlined, size: 64, color: AppTheme.vetcGreen),
              SizedBox(height: 12),
              Text(
                'Quầy Kiosk của bạn tuân thủ nội quy rất tốt!\nKhông có biên bản vi phạm nào được ghi nhận.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 15, color: Color(0xFF475569), height: 1.4),
              ),
            ],
          ),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadViolations,
      child: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: _violations.length,
        itemBuilder: (context, index) {
          final item = _violations[index];
          return _buildViolationCard(item);
        },
      ),
    );
  }

  Widget _buildViolationCard(MerchantViolation v) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: const Color(0xFFFECDD3)), // subtle rose border
        boxShadow: const [
          BoxShadow(color: Color(0x060B1C30), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('SỐ BIÊN BẢN VI PHẠM', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.bold, color: Color(0xFF94A3B8))),
                    const SizedBox(height: 1),
                    Text(
                      v.referenceCode,
                      style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 14, color: Color(0xFFBE123C), fontFamily: 'monospace'),
                    ),
                  ],
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: const Color(0xFFFFE4E6),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(color: const Color(0xFFFDA4AF)),
                  ),
                  child: Text(
                    'PHẠT ${v.fineAmountFormatted}',
                    style: const TextStyle(color: Color(0xFF9F1239), fontSize: 10.5, fontWeight: FontWeight.w900),
                  ),
                ),
              ],
            ),
            const Divider(height: 20),

            // Official details table
            _buildSpecRow('Đơn vị lập:', 'Ban Quản lý Bến xe Phía Nam TP. Huế'),
            const SizedBox(height: 4),
            _buildSpecRow('Danh mục lỗi:', v.catalogName),
            const SizedBox(height: 4),
            _buildSpecRow('Thời gian lập:', v.createdAt ?? '--'),
            const SizedBox(height: 4),
            _buildSpecRow('Đối tượng vi phạm:', '${v.kioskCode.isNotEmpty ? v.kioskCode : "Hiện trường"} (${v.kioskName})'),
            const SizedBox(height: 10),

            // Hành vi vi phạm box
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: const Color(0xFFFFF1F2),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFFECDD3)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Hành vi vi phạm:', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF9F1239))),
                  const SizedBox(height: 2),
                  Text(
                    v.description,
                    style: const TextStyle(fontSize: 11, color: Color(0xFF881337), height: 1.3),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),

            // Bằng chứng hiện trường BQL (Ảnh thực tế từ API)
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: const Color(0xFFF8FAFC),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFE2E8F0)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('BẰNG CHỨNG HIỆN TRƯỜNG BQL', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.bold, color: Color(0xFF64748B))),
                      Text('${v.evidenceUrls.length} ảnh', style: const TextStyle(fontSize: 9.5, color: Color(0xFF64748B), fontFamily: 'monospace')),
                    ],
                  ),
                  const SizedBox(height: 8),
                  if (v.evidenceUrls.isEmpty)
                    const Text(
                      'Không có ảnh hiện trường đính kèm.',
                      style: TextStyle(fontSize: 11, color: Color(0xFF94A3B8)),
                    )
                  else
                    SizedBox(
                      height: 86,
                      child: ListView.separated(
                        scrollDirection: Axis.horizontal,
                        itemCount: v.evidenceUrls.length,
                        separatorBuilder: (_, _) => const SizedBox(width: 8),
                        itemBuilder: (context, idx) {
                          final url = v.evidenceUrls[idx];
                          return ClipRRect(
                            borderRadius: BorderRadius.circular(8),
                            child: Image.network(
                              url,
                              width: 110,
                              height: 86,
                              fit: BoxFit.cover,
                              errorBuilder: (_, _, _) => Container(
                                width: 110,
                                height: 86,
                                color: const Color(0xFFE2E8F0),
                                child: const Icon(Icons.broken_image_outlined, color: Color(0xFF64748B)),
                              ),
                            ),
                          );
                        },
                      ),
                    ),
                ],
              ),
            ),

            // Phản hồi giải trình đã gửi (nếu có)
            if (v.tenantFeedback != null && v.tenantFeedback!.isNotEmpty) ...[
              const SizedBox(height: 10),
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: const Color(0xFFECFDF5),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: const Color(0xFFA7F3D0)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.check_circle, size: 14, color: Color(0xFF059669)),
                        const SizedBox(width: 4),
                        const Text('Giải trình đã gửi:', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF065F46))),
                        const Spacer(),
                        if (v.feedbackSubmittedAt != null)
                          Text(v.feedbackSubmittedAt!, style: const TextStyle(fontSize: 9.5, color: Color(0xFF047857))),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(v.tenantFeedback!, style: const TextStyle(fontSize: 11, color: Color(0xFF064E3B))),
                  ],
                ),
              ),
            ],

            // Action button
            if (v.canSubmitFeedback) ...[
              const SizedBox(height: 12),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton.icon(
                  onPressed: () => _openFeedbackSheet(v),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF12A480),
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 11),
                    elevation: 1,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  ),
                  icon: const Icon(Icons.send_rounded, size: 16),
                  label: const Text('Gửi Giải Trình & Minh Chứng Khắc Phục', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 11.5)),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildSpecRow(String label, String value) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: const TextStyle(fontSize: 11, color: Color(0xFF64748B))),
        Text(value, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: Color(0xFF0F172A))),
      ],
    );
  }
}

class _ViolationFeedbackSheet extends ConsumerStatefulWidget {
  const _ViolationFeedbackSheet({
    required this.violation,
    required this.onFeedbackSuccess,
  });

  final MerchantViolation violation;
  final VoidCallback onFeedbackSuccess;

  @override
  ConsumerState<_ViolationFeedbackSheet> createState() => _ViolationFeedbackSheetState();
}

class _ViolationFeedbackSheetState extends ConsumerState<_ViolationFeedbackSheet> {
  final TextEditingController _feedbackController = TextEditingController();
  final ImagePicker _picker = ImagePicker();
  final List<XFile> _selectedImages = [];
  bool _isSubmitting = false;

  @override
  void dispose() {
    _feedbackController.dispose();
    super.dispose();
  }

  Future<void> _pickImages(ImageSource source) async {
    try {
      if (source == ImageSource.camera) {
        final photo = await _picker.pickImage(source: ImageSource.camera, maxWidth: 1200, imageQuality: 80);
        if (photo != null) {
          setState(() => _selectedImages.add(photo));
        }
      } else {
        final photos = await _picker.pickMultiImage(maxWidth: 1200, imageQuality: 80);
        if (photos.isNotEmpty) {
          setState(() => _selectedImages.addAll(photos));
        }
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Lỗi chọn ảnh: $e')),
      );
    }
  }

  Future<void> _submit() async {
    final text = _feedbackController.text.trim();
    if (text.length < 5) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập nội dung giải trình tối thiểu 5 ký tự.')),
      );
      return;
    }

    setState(() => _isSubmitting = true);

    try {
      await ref.read(merchantRepositoryProvider).submitViolationFeedback(
            violationId: widget.violation.id,
            tenantFeedback: text,
            feedbackImages: _selectedImages,
          );

      if (!mounted) return;
      Navigator.of(context).pop();
      widget.onFeedbackSuccess();

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Đã gửi giải trình thành công. BQL sẽ rà soát và phản hồi sớm.'),
          backgroundColor: AppTheme.vetcGreen,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSubmitting = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Lỗi: $e'), backgroundColor: AppTheme.dangerRed),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: Container(
        decoration: const BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        padding: const EdgeInsets.all(20),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(color: Colors.grey.shade300, borderRadius: BorderRadius.circular(2)),
                ),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  const Icon(Icons.rate_review_outlined, color: AppTheme.hueBlue, size: 24),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'Giải Trình Biên Bản: ${widget.violation.referenceCode}',
                      style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                    ),
                  ),
                  IconButton(icon: const Icon(Icons.close), onPressed: () => Navigator.of(context).pop()),
                ],
              ),
              const Divider(height: 16),
              const Text(
                'Nội dung phản hồi / Giải trình khắc phục (*)',
                style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
              ),
              const SizedBox(height: 6),
              TextField(
                controller: _feedbackController,
                maxLines: 4,
                decoration: InputDecoration(
                  hintText: 'Mô tả chi tiết phương án và kết quả khắc phục vi phạm...',
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                  filled: true,
                  fillColor: const Color(0xFFF8FAFC),
                ),
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  const Text('Ảnh chụp minh chứng', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                  const Spacer(),
                  IconButton(
                    tooltip: 'Chụp ảnh',
                    icon: const Icon(Icons.camera_alt, color: AppTheme.hueBlue),
                    onPressed: () => _pickImages(ImageSource.camera),
                  ),
                  IconButton(
                    tooltip: 'Thư viện ảnh',
                    icon: const Icon(Icons.photo_library, color: AppTheme.hueBlue),
                    onPressed: () => _pickImages(ImageSource.gallery),
                  ),
                ],
              ),
              if (_selectedImages.isNotEmpty) ...[
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: List.generate(_selectedImages.length, (i) {
                    return Stack(
                      children: [
                        ClipRRect(
                          borderRadius: BorderRadius.circular(8),
                          child: SizedBox(
                            width: 64,
                            height: 64,
                            child: FutureBuilder<Uint8List>(
                              future: _selectedImages[i].readAsBytes(),
                              builder: (context, snapshot) {
                                if (!snapshot.hasData) {
                                  return Container(
                                    color: Colors.grey.shade200,
                                    child: const Center(child: CircularProgressIndicator(strokeWidth: 1.5)),
                                  );
                                }
                                return Image.memory(snapshot.data!, fit: BoxFit.cover);
                              },
                            ),
                          ),
                        ),
                        Positioned(
                          right: -4,
                          top: -4,
                          child: InkWell(
                            onTap: () => setState(() => _selectedImages.removeAt(i)),
                            child: const CircleAvatar(
                              radius: 10,
                              backgroundColor: Colors.red,
                              child: Icon(Icons.close, size: 12, color: Colors.white),
                            ),
                          ),
                        ),
                      ],
                    );
                  }),
                ),
              ],
              const SizedBox(height: 20),
              SizedBox(
                width: double.infinity,
                height: 46,
                child: ElevatedButton(
                  onPressed: _isSubmitting ? null : _submit,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.hueBlue,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  child: _isSubmitting
                      ? const SizedBox(
                          width: 20,
                          height: 20,
                          child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2),
                        )
                      : const Text(
                          'GỬI GIẢI TRÌNH CHO BAN QUẢN LÝ',
                          style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 14),
                        ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
