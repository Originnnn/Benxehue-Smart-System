import 'dart:typed_data';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

/// Đại diện cho một nét vẽ chữ ký gồm danh sách các tọa độ điểm.
class SignatureStroke {
  SignatureStroke({required this.points, this.color = const Color(0xFF1E3A8A), this.width = 3.0});

  final List<Offset> points;
  final Color color;
  final double width;
}

/// Controller quản lý các nét vẽ của chữ ký điện tử cảm ứng.
class DigitalSignatureController extends ChangeNotifier {
  DigitalSignatureController({
    this.strokeColor = const Color(0xFF1E3A8A),
    this.strokeWidth = 3.0,
  });

  final Color strokeColor;
  final double strokeWidth;

  final List<SignatureStroke> _strokes = [];
  SignatureStroke? _currentStroke;

  List<SignatureStroke> get strokes => List.unmodifiable(_strokes);
  bool get isEmpty => _strokes.isEmpty && (_currentStroke == null || _currentStroke!.points.isEmpty);
  bool get isNotEmpty => !isEmpty;

  void startStroke(Offset point) {
    _currentStroke = SignatureStroke(
      points: [point],
      color: strokeColor,
      width: strokeWidth,
    );
    _strokes.add(_currentStroke!);
    notifyListeners();
  }

  void appendPoint(Offset point) {
    if (_currentStroke != null) {
      _currentStroke!.points.add(point);
      notifyListeners();
    }
  }

  void endStroke() {
    _currentStroke = null;
    notifyListeners();
  }

  void clear() {
    _strokes.clear();
    _currentStroke = null;
    notifyListeners();
  }

  /// Xuất các nét vẽ thành mảng byte PNG để lưu trữ hoặc gửi API.
  Future<Uint8List?> toPngBytes({
    double width = 500,
    double height = 240,
    Color backgroundColor = Colors.white,
    bool includeWatermark = true,
  }) async {
    if (isEmpty) return null;

    final recorder = ui.PictureRecorder();
    final canvas = Canvas(recorder, Rect.fromLTWH(0, 0, width, height));

    // 1. Vẽ nền
    final bgPaint = Paint()..color = backgroundColor;
    canvas.drawRect(Rect.fromLTWH(0, 0, width, height), bgPaint);

    // 2. Vẽ đường kẻ ký tên (Baseline)
    final linePaint = Paint()
      ..color = const Color(0xFFCBD5E1)
      ..strokeWidth = 1.0;
    canvas.drawLine(
      Offset(24, height - 44),
      Offset(width - 24, height - 44),
      linePaint,
    );

    // 3. Vẽ watermark bảo mật mờ
    if (includeWatermark) {
      final textPainter = TextPainter(
        text: const TextSpan(
          text: 'BẾN XE HUẾ • BIÊN BẢN ĐIỆN TỬ E-SIGN',
          style: TextStyle(
            color: Color(0x18000000),
            fontSize: 12,
            fontWeight: FontWeight.w900,
            letterSpacing: 2.0,
          ),
        ),
        textDirection: ui.TextDirection.ltr,
      )..layout();
      textPainter.paint(canvas, Offset((width - textPainter.width) / 2, height - 28));
    }

    // 4. Vẽ các nét chữ ký
    for (final stroke in _strokes) {
      if (stroke.points.isEmpty) continue;

      final paint = Paint()
        ..color = stroke.color
        ..strokeWidth = stroke.width
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round
        ..style = PaintingStyle.stroke;

      if (stroke.points.length == 1) {
        final dotPaint = Paint()
          ..color = stroke.color
          ..style = PaintingStyle.fill;
        canvas.drawCircle(stroke.points.first, stroke.width / 2, dotPaint);
      } else {
        final path = Path();
        path.moveTo(stroke.points.first.dx, stroke.points.first.dy);
        for (int i = 1; i < stroke.points.length; i++) {
          path.lineTo(stroke.points[i].dx, stroke.points[i].dy);
        }
        canvas.drawPath(path, paint);
      }
    }

    final picture = recorder.endRecording();
    final image = await picture.toImage(width.toInt(), height.toInt());
    final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
    return byteData?.buffer.asUint8List();
  }
}

/// CustomPainter vẽ các nét chữ ký theo thời gian thực
class _SignaturePainter extends CustomPainter {
  _SignaturePainter({required this.controller}) : super(repaint: controller);

  final DigitalSignatureController controller;

  @override
  void paint(Canvas canvas, Size size) {
    // Đường baseline mờ
    final baselinePaint = Paint()
      ..color = const Color(0xFFE2E8F0)
      ..strokeWidth = 1.0;
    canvas.drawLine(
      Offset(16, size.height - 36),
      Offset(size.width - 16, size.height - 36),
      baselinePaint,
    );

    // Nét chữ ký
    for (final stroke in controller.strokes) {
      if (stroke.points.isEmpty) continue;

      final paint = Paint()
        ..color = stroke.color
        ..strokeWidth = stroke.width
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round
        ..style = PaintingStyle.stroke;

      if (stroke.points.length == 1) {
        final dotPaint = Paint()
          ..color = stroke.color
          ..style = PaintingStyle.fill;
        canvas.drawCircle(stroke.points.first, stroke.width / 2, dotPaint);
      } else {
        final path = Path();
        path.moveTo(stroke.points.first.dx, stroke.points.first.dy);
        for (int i = 1; i < stroke.points.length; i++) {
          path.lineTo(stroke.points[i].dx, stroke.points[i].dy);
        }
        canvas.drawPath(path, paint);
      }
    }
  }

  @override
  bool shouldRepaint(covariant _SignaturePainter oldDelegate) => true;
}

/// Vùng vẽ cảm ứng chuyên dụng
class DigitalSignatureCanvas extends StatelessWidget {
  const DigitalSignatureCanvas({
    super.key,
    required this.controller,
    this.height = 220,
    this.backgroundColor = Colors.white,
  });

  final DigitalSignatureController controller;
  final double height;
  final Color backgroundColor;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: height,
      width: double.infinity,
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFCBD5E1), width: 1.5),
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(10),
        child: Stack(
          fit: StackFit.expand,
          children: [
            // Gợi ý khi chưa có nét vẽ (không bắt cảm ứng)
            IgnorePointer(
              child: ListenableBuilder(
                listenable: controller,
                builder: (context, _) {
                  if (controller.isNotEmpty) return const SizedBox.shrink();
                  return const Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.edit_outlined, size: 28, color: Color(0xFF94A3B8)),
                        SizedBox(height: 6),
                        Text(
                          'Ký tên vào vùng này bằng ngón tay hoặc bút cảm ứng',
                          style: TextStyle(
                            color: Color(0xFF94A3B8),
                            fontSize: 12,
                            fontStyle: FontStyle.italic,
                          ),
                        ),
                      ],
                    ),
                  );
                },
              ),
            ),

            // GestureDetector bắt nét vẽ phủ kín toàn bộ canvas
            Positioned.fill(
              child: GestureDetector(
                behavior: HitTestBehavior.opaque,
                onPanStart: (details) => controller.startStroke(details.localPosition),
                onPanUpdate: (details) => controller.appendPoint(details.localPosition),
                onPanEnd: (_) => controller.endStroke(),
                child: CustomPaint(
                  painter: _SignaturePainter(controller: controller),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Modal Bottom Sheet ký tên điện tử cảm ứng
class DigitalSignatureBottomSheet extends StatefulWidget {
  const DigitalSignatureBottomSheet({
    super.key,
    required this.signerName,
    required this.roleTitle,
    this.organizationText,
    this.controller,
  });

  final String signerName;
  final String roleTitle;
  final String? organizationText;
  final DigitalSignatureController? controller;

  static Future<Uint8List?> show(
    BuildContext context, {
    required String signerName,
    required String roleTitle,
    String? organizationText,
    DigitalSignatureController? controller,
  }) {
    return showModalBottomSheet<Uint8List>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => DigitalSignatureBottomSheet(
        signerName: signerName,
        roleTitle: roleTitle,
        organizationText: organizationText,
        controller: controller,
      ),
    );
  }

  @override
  State<DigitalSignatureBottomSheet> createState() => _DigitalSignatureBottomSheetState();
}

class _DigitalSignatureBottomSheetState extends State<DigitalSignatureBottomSheet> {
  late final DigitalSignatureController _controller;
  bool _ownsController = false;
  bool _isExporting = false;

  @override
  void initState() {
    super.initState();
    if (widget.controller != null) {
      _controller = widget.controller!;
      _ownsController = false;
    } else {
      _controller = DigitalSignatureController();
      _ownsController = true;
    }
  }

  @override
  void dispose() {
    if (_ownsController) {
      _controller.dispose();
    }
    super.dispose();
  }

  Future<void> _handleConfirm() async {
    if (_controller.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng ký tên vào khung trước khi xác nhận.')),
      );
      return;
    }

    setState(() => _isExporting = true);
    final bytes = await _controller.toPngBytes();
    if (!mounted) return;
    setState(() => _isExporting = false);

    Navigator.of(context).pop(bytes);
  }

  @override
  Widget build(BuildContext context) {
    final nowStr = DateFormat('HH:mm - dd/MM/yyyy').format(DateTime.now());

    return Container(
      padding: EdgeInsets.only(
        top: 16,
        left: 18,
        right: 18,
        bottom: MediaQuery.of(context).viewInsets.bottom + 24,
      ),
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Thanh kéo modal
          Center(
            child: Container(
              width: 44,
              height: 5,
              decoration: BoxDecoration(
                color: const Color(0xFFCBD5E1),
                borderRadius: BorderRadius.circular(10),
              ),
            ),
          ),
          const SizedBox(height: 14),

          // Header
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: const Color(0xFFEFF6FF),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(Icons.draw_rounded, color: Color(0xFF1D4ED8), size: 24),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Ký Xác Nhận Biên Bản Điện Tử',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w800,
                        color: Color(0xFF0F172A),
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${widget.roleTitle}: ${widget.signerName}',
                      style: const TextStyle(
                        fontSize: 12.5,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF475569),
                      ),
                    ),
                  ],
                ),
              ),
              IconButton(
                icon: const Icon(Icons.close_rounded, color: Color(0xFF64748B)),
                onPressed: () => Navigator.of(context).pop(),
              ),
            ],
          ),
          if (widget.organizationText != null) ...[
            const SizedBox(height: 4),
            Text(
              widget.organizationText!,
              style: const TextStyle(fontSize: 11.5, color: Color(0xFF64748B)),
            ),
          ],
          const SizedBox(height: 12),

          // Khung vẽ chữ ký
          DigitalSignatureCanvas(
            controller: _controller,
            height: 220,
          ),
          const SizedBox(height: 10),

          // Thông tin thời gian & Nút Xóa
          Row(
            children: [
              Expanded(
                child: Row(
                  children: [
                    const Icon(Icons.access_time_rounded, size: 14, color: Color(0xFF64748B)),
                    const SizedBox(width: 4),
                    Flexible(
                      child: Text(
                        'Thời điểm: $nowStr',
                        style: const TextStyle(fontSize: 11, color: Color(0xFF64748B)),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              TextButton.icon(
                onPressed: () => _controller.clear(),
                icon: const Icon(Icons.refresh_rounded, size: 16, color: Color(0xFFDC2626)),
                label: const Text(
                  'Xóa nét ký',
                  style: TextStyle(fontSize: 12, color: Color(0xFFDC2626), fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Nút bấm hành động
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: () => Navigator.of(context).pop(),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    side: const BorderSide(color: Color(0xFFCBD5E1)),
                  ),
                  child: const Text('Hủy bỏ', style: TextStyle(color: Color(0xFF475569), fontWeight: FontWeight.bold)),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 2,
                child: ElevatedButton.icon(
                  onPressed: _isExporting ? null : _handleConfirm,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF1D4ED8),
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  ),
                  icon: _isExporting
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                        )
                      : const Icon(Icons.check_circle_outline, size: 18),
                  label: const Text(
                    'Xác Nhận Chữ Ký',
                    style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Thẻ hiển thị trạng thái và preview chữ ký điện tử
class DigitalSignatureCard extends StatelessWidget {
  const DigitalSignatureCard({
    super.key,
    required this.title,
    required this.signerName,
    required this.roleLabel,
    this.signatureBytes,
    required this.onTapSign,
    this.onTapClear,
    this.signedAtText,
    this.isOptional = false,
  });

  final String title;
  final String signerName;
  final String roleLabel;
  final Uint8List? signatureBytes;
  final VoidCallback onTapSign;
  final VoidCallback? onTapClear;
  final String? signedAtText;
  final bool isOptional;

  bool get hasSignature => signatureBytes != null && signatureBytes!.isNotEmpty;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: hasSignature ? const Color(0xFF10B981) : const Color(0xFFCBD5E1),
          width: hasSignature ? 1.5 : 1,
        ),
        boxShadow: const [
          BoxShadow(color: Color(0x060B1C30), blurRadius: 4, offset: Offset(0, 1)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF0F172A)),
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: hasSignature ? const Color(0xFFECFDF5) : const Color(0xFFF1F5F9),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  hasSignature ? 'Đã ký cảm ứng ✓' : (isOptional ? 'Không bắt buộc' : 'Chờ ký tên'),
                  style: TextStyle(
                    color: hasSignature ? const Color(0xFF047857) : const Color(0xFF64748B),
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            '$roleLabel: $signerName',
            style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: Color(0xFF475569)),
          ),
          const SizedBox(height: 10),

          if (!hasSignature) ...[
            InkWell(
              onTap: onTapSign,
              borderRadius: BorderRadius.circular(10),
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
                decoration: BoxDecoration(
                  color: const Color(0xFFF8FAFC),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: const Color(0xFFCBD5E1), style: BorderStyle.solid),
                ),
                child: const Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.draw_rounded, color: Color(0xFF2563EB), size: 30),
                    SizedBox(height: 6),
                    Text(
                      'CHẠM ĐỂ MỞ BẢNG KÝ TÊN CẢM ỨNG',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w800,
                        color: Color(0xFF1D4ED8),
                        letterSpacing: 0.3,
                      ),
                    ),
                    SizedBox(height: 2),
                    Text(
                      'Người vi phạm hoặc đại diện Kiosk ký xác nhận tại hiện trường',
                      style: TextStyle(fontSize: 10.5, color: Color(0xFF64748B)),
                      textAlign: TextAlign.center,
                    ),
                  ],
                ),
              ),
            ),
          ] else ...[
            Container(
              width: double.infinity,
              height: 100,
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: const Color(0xFFF8FAFC),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFE2E8F0)),
              ),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(6),
                child: Image.memory(
                  signatureBytes!,
                  fit: BoxFit.contain,
                ),
              ),
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                if (signedAtText != null)
                  Text(
                    'Đã ghi nhận: $signedAtText',
                    style: const TextStyle(fontSize: 10.5, color: Color(0xFF047857), fontWeight: FontWeight.w600),
                  )
                else
                  const SizedBox.shrink(),
                Row(
                  children: [
                    TextButton.icon(
                      onPressed: onTapSign,
                      icon: const Icon(Icons.edit_outlined, size: 14),
                      label: const Text('Ký lại', style: TextStyle(fontSize: 11)),
                    ),
                    if (onTapClear != null)
                      TextButton.icon(
                        onPressed: onTapClear,
                        icon: const Icon(Icons.delete_outline, size: 14, color: Color(0xFFDC2626)),
                        label: const Text('Xóa', style: TextStyle(fontSize: 11, color: Color(0xFFDC2626))),
                      ),
                  ],
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}
