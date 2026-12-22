import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../theme/app_theme.dart';

/// Bộ giải mã thông minh các định dạng mã QR trong hệ sinh thái Bến xe Huế.
class QrCodeParser {
  const QrCodeParser._();

  /// Phân tích và trích xuất mã Kiosk từ nội dung quét QR
  static String parseKioskCode(String raw) {
    var text = raw.trim();
    if (text.isEmpty) return '';

    // Định dạng URL: https://benxehue.vn/kiosks/K-01 hoặc /kiosk/K-01
    final uri = Uri.tryParse(text);
    if (uri != null && uri.pathSegments.isNotEmpty) {
      final last = uri.pathSegments.last.trim();
      if (last.isNotEmpty) {
        text = last;
      }
    }

    // Tiền tố hệ thống: KIOSK:K-01, METER:K-01, QR_METER_K-01
    final upper = text.toUpperCase();
    if (upper.startsWith('KIOSK:')) {
      text = text.substring(6).trim();
    } else if (upper.startsWith('METER:')) {
      text = text.substring(6).trim();
    } else if (upper.startsWith('QR_METER_')) {
      text = text.substring(9).trim();
    }

    return text.toUpperCase();
  }

  /// Phân tích và trích xuất biển số xe, mã vé hoặc mã thẻ RFID/VETC
  static String parseVehicleOrTicket(String raw) {
    var text = raw.trim();
    if (text.isEmpty) return '';

    final upper = text.toUpperCase();
    if (upper.startsWith('VEHICLE:')) {
      text = text.substring(8).trim();
    } else if (upper.startsWith('VETC:')) {
      text = text.substring(5).trim();
    } else if (upper.startsWith('RFID:')) {
      text = text.substring(5).trim();
    } else if (upper.startsWith('TICKET:')) {
      text = text.substring(7).trim();
    }

    return text.toUpperCase();
  }
}

/// Màn hình máy ảnh quét mã QR chuyên dụng cho tác nghiệp hiện trường.
class QrScannerScreen extends StatefulWidget {
  const QrScannerScreen({
    super.key,
    this.title = 'Quét Mã QR Bến Xe',
    this.instruction = 'Căn chỉnh mã QR vào giữa khung vuông để quét',
    this.onManualInput,
  });

  final String title;
  final String instruction;
  final ValueChanged<String>? onManualInput;

  /// Phương thức static tiện ích để mở màn hình quét và lấy kết quả
  static Future<String?> scan(
    BuildContext context, {
    String title = 'Quét Mã QR',
    String instruction = 'Căn chỉnh mã QR vào giữa khung vuông để quét',
  }) {
    return Navigator.of(context).push<String>(
      MaterialPageRoute<String>(
        builder: (_) => QrScannerScreen(title: title, instruction: instruction),
      ),
    );
  }

  @override
  State<QrScannerScreen> createState() => _QrScannerScreenState();
}

class _QrScannerScreenState extends State<QrScannerScreen>
    with WidgetsBindingObserver {
  late final MobileScannerController _controller;
  bool _isProcessing = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _controller = MobileScannerController(
      detectionSpeed: DetectionSpeed.normal,
      facing: CameraFacing.back,
      torchEnabled: false,
    );
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    super.didChangeAppLifecycleState(state);
    if (!_controller.value.hasCameraPermission) return;

    if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.paused) {
      _controller.stop();
    } else if (state == AppLifecycleState.resumed) {
      _controller.start();
    }
  }

  void _handleBarcodeDetect(BarcodeCapture capture) {
    if (_isProcessing) return;

    final barcodes = capture.barcodes;
    if (barcodes.isEmpty) return;

    final rawValue = barcodes.first.rawValue;
    if (rawValue == null || rawValue.trim().isEmpty) return;

    setState(() => _isProcessing = true);
    HapticFeedback.mediumImpact();
    _controller.stop();

    Navigator.of(context).pop(rawValue.trim());
  }

  Future<void> _showManualInputDialog() async {
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) => const _ManualInputDialog(),
    );

    if (result != null && result.isNotEmpty && mounted) {
      _controller.stop();
      widget.onManualInput?.call(result);
      Navigator.of(context).pop(result);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        title: Text(widget.title),
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        elevation: 0,
        actions: [
          IconButton(
            tooltip: 'Đổi Camera',
            icon: const Icon(Icons.cameraswitch_outlined, color: Colors.white),
            onPressed: () => _controller.switchCamera(),
          ),
          IconButton(
            tooltip: 'Bật/Tắt Đèn Flash',
            icon: ValueListenableBuilder<MobileScannerState>(
              valueListenable: _controller,
              builder: (context, state, _) {
                final isOn = state.torchState == TorchState.on;
                return Icon(
                  isOn ? Icons.flash_on_rounded : Icons.flash_off_rounded,
                  color: isOn ? Colors.amberAccent : Colors.white,
                );
              },
            ),
            onPressed: () => _controller.toggleTorch(),
          ),
        ],
      ),
      body: LayoutBuilder(
        builder: (context, constraints) {
          final shortestSide = math.min(
            constraints.maxWidth,
            constraints.maxHeight,
          );
          final scanWindowSize = (shortestSide * 0.68)
              .clamp(180.0, 320.0)
              .toDouble();
          return Stack(
            fit: StackFit.expand,
            children: [
          // 1. Luồng Camera Scanner
          Semantics(
            label: 'Camera quét mã QR. ${widget.instruction}',
            child: MobileScanner(
              controller: _controller,
              onDetect: _handleBarcodeDetect,
              errorBuilder: (context, error) {
                return Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.videocam_off_outlined,
                          color: Colors.redAccent,
                          size: 56,
                        ),
                        const SizedBox(height: 12),
                        const Text(
                          'Không mở được Camera',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Vui lòng cấp quyền truy cập Camera trong Cài đặt hoặc dùng tính năng nhập mã thủ công.\n(${error.errorDetails?.message ?? "Lỗi thiết bị"})',
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 12,
                          ),
                        ),
                        const SizedBox(height: 16),
                        ElevatedButton.icon(
                          onPressed: _showManualInputDialog,
                          icon: const Icon(Icons.keyboard),
                          label: const Text('Nhập mã thủ công'),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: AppTheme.brandPrimary,
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),

          // 2. Lớp phủ khung ngắm (Cutout Scan Overlay)
          _ScanOverlay(scanSize: scanWindowSize),

          // 3. Khung viền 4 góc vuông bo cong phong cách hiện đại
          Center(
            child: SizedBox(
              width: scanWindowSize,
              height: scanWindowSize,
              child: CustomPaint(
                painter: _CornerBorderPainter(color: AppTheme.brandEmerald),
              ),
            ),
          ),

          // 4. Hướng dẫn & Nút điều khiển phía dưới
          Positioned(
            left: 20,
            right: 20,
            bottom: 40,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Semantics(
                  liveRegion: true,
                  label: widget.instruction,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 8,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.black.withAlpha(180),
                      borderRadius: BorderRadius.circular(AppTheme.radiusPill),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.qr_code_scanner,
                          color: AppTheme.brandEmerald,
                          size: 18,
                        ),
                        const SizedBox(width: 8),
                        Flexible(
                          child: Text(
                            widget.instruction,
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                            ),
                            textAlign: TextAlign.center,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  onPressed: _showManualInputDialog,
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.white,
                    side: const BorderSide(color: Colors.white),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 20,
                      vertical: 12,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(AppTheme.radiusPill),
                    ),
                    backgroundColor: Colors.black.withAlpha(120),
                  ),
                  icon: const Icon(Icons.keyboard_outlined, size: 18),
                  label: const Text(
                    'Nhập mã bằng bàn phím',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
                  ),
                ),
              ],
            ),
          ),
            ],
          );
        },
      ),
    );
  }
}

/// Dialog nhập mã thủ công tự quản lý vòng đời TextEditingController.
class _ManualInputDialog extends StatefulWidget {
  const _ManualInputDialog();

  @override
  State<_ManualInputDialog> createState() => _ManualInputDialogState();
}

class _ManualInputDialogState extends State<_ManualInputDialog> {
  final TextEditingController _textController = TextEditingController();

  @override
  void dispose() {
    _textController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      scrollable: true,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      title: const Row(
        children: [
          Icon(
            Icons.keyboard_outlined,
            color: AppTheme.brandPrimary,
            size: 24,
          ),
          SizedBox(width: 8),
          Text(
            'Nhập Mã Thủ Công',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
          ),
        ],
      ),
      content: TextField(
        controller: _textController,
        autofocus: true,
        textCapitalization: TextCapitalization.characters,
        decoration: InputDecoration(
          hintText: 'Ví dụ: K-01, 75B-018.92...',
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(AppTheme.radiusMedium)),
          contentPadding: const EdgeInsets.symmetric(
            horizontal: 12,
            vertical: 10,
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Hủy'),
        ),
        ElevatedButton(
          onPressed: () {
            final code = _textController.text.trim();
            if (code.isNotEmpty) {
              Navigator.of(context).pop(code);
            }
          },
          style: ElevatedButton.styleFrom(
            backgroundColor: AppTheme.brandPrimary,
            foregroundColor: Colors.white,
          ),
          child: const Text('Xác nhận'),
        ),
      ],
    );
  }
}

/// Lớp phủ màu đen bán trong suốt có lỗ cắt trong suốt ở giữa
class _ScanOverlay extends StatelessWidget {
  const _ScanOverlay({required this.scanSize});

  final double scanSize;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        return CustomPaint(
          size: Size(constraints.maxWidth, constraints.maxHeight),
          painter: _OverlayPainter(scanSize: scanSize),
        );
      },
    );
  }
}

class _OverlayPainter extends CustomPainter {
  _OverlayPainter({required this.scanSize});

  final double scanSize;

  @override
  void paint(Canvas canvas, Size size) {
    final backgroundPaint = Paint()..color = Colors.black.withAlpha(150);

    final center = Offset(size.width / 2, size.height / 2);
    final scanRect = Rect.fromCenter(
      center: center,
      width: scanSize,
      height: scanSize,
    );

    // Vẽ vùng đen có cắt lỗ tròn/bo góc ở giữa
    final backgroundPath = Path()
      ..addRect(Rect.fromLTWH(0, 0, size.width, size.height));
    final cutoutPath = Path()
      ..addRRect(RRect.fromRectAndRadius(scanRect, const Radius.circular(AppTheme.radiusSheet)));

    final overlayPath = Path.combine(
      PathOperation.difference,
      backgroundPath,
      cutoutPath,
    );
    canvas.drawPath(overlayPath, backgroundPaint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Vẽ 4 góc định vị của khung quét QR
class _CornerBorderPainter extends CustomPainter {
  _CornerBorderPainter({required this.color});

  final Color color;
  static const double strokeWidth = 4.0;
  static const double cornerLength = 28.0;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..strokeWidth = strokeWidth
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;

    final w = size.width;
    final h = size.height;

    // Góc trên bên trái
    canvas.drawLine(Offset(0, cornerLength), Offset.zero, paint);
    canvas.drawLine(Offset.zero, Offset(cornerLength, 0), paint);

    // Góc trên bên phải
    canvas.drawLine(Offset(w - cornerLength, 0), Offset(w, 0), paint);
    canvas.drawLine(Offset(w, 0), Offset(w, cornerLength), paint);

    // Góc dưới bên trái
    canvas.drawLine(Offset(0, h - cornerLength), Offset(0, h), paint);
    canvas.drawLine(Offset(0, h), Offset(cornerLength, h), paint);

    // Góc dưới bên phải
    canvas.drawLine(Offset(w - cornerLength, h), Offset(w, h), paint);
    canvas.drawLine(Offset(w, h), Offset(w, h - cornerLength), paint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
