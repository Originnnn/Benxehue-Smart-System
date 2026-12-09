import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/env_config.dart';
import '../theme/app_theme.dart';
import 'api_providers.dart';

class ServerSettingsSheet extends ConsumerStatefulWidget {
  const ServerSettingsSheet({super.key});

  static Future<void> show(BuildContext context) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => const ServerSettingsSheet(),
    );
  }

  @override
  ConsumerState<ServerSettingsSheet> createState() => _ServerSettingsSheetState();
}

class _ServerSettingsSheetState extends ConsumerState<ServerSettingsSheet> {
  late final TextEditingController _urlController;
  bool _isTesting = false;
  String? _testMessage;
  bool _testSuccess = false;

  @override
  void initState() {
    super.initState();
    final client = ref.read(apiClientProvider);
    _urlController = TextEditingController(text: client.currentBaseUrl);
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  Future<void> _testConnection() async {
    FocusScope.of(context).unfocus();
    final url = _urlController.text.trim();
    if (url.isEmpty) return;

    setState(() {
      _isTesting = true;
      _testMessage = null;
    });

    final client = ref.read(apiClientProvider);
    final previousUrl = client.currentBaseUrl;

    try {
      await client.updateBaseUrl(url);
      final res = await client.pingSitemap();
      if (!mounted) return;
      setState(() {
        _isTesting = false;
        _testSuccess = res.success;
        _testMessage = res.success
            ? 'Kết nối máy chủ thành công (Sơ đồ: ${res.kioskCount} kiosk).'
            : 'Máy chủ phản hồi nhưng dữ liệu không hợp lệ.';
      });
    } catch (e) {
      if (!mounted) return;
      // Khôi phục URL cũ nếu test lỗi
      await client.updateBaseUrl(previousUrl);
      setState(() {
        _isTesting = false;
        _testSuccess = false;
        _testMessage = 'Không thể kết nối: $e';
      });
    }
  }

  Future<void> _applyAndClose() async {
    final url = _urlController.text.trim();
    if (url.isEmpty) return;

    final client = ref.read(apiClientProvider);
    await client.updateBaseUrl(url);

    if (!mounted) return;
    Navigator.of(context).pop();
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Đã cập nhật máy chủ: ${client.currentBaseUrl}'),
        backgroundColor: AppTheme.vetcGreen,
      ),
    );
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
                  const Icon(Icons.dns_outlined, color: AppTheme.hueBlue, size: 24),
                  const SizedBox(width: 10),
                  const Expanded(
                    child: Text(
                      'Cấu Hình Máy Chủ Kết Nối',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                    ),
                  ),
                  IconButton(icon: const Icon(Icons.close), onPressed: () => Navigator.of(context).pop()),
                ],
              ),
              const Divider(height: 16),
              const Text(
                'Địa chỉ API Máy chủ Laravel Backend (*)',
                style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
              ),
              const SizedBox(height: 6),
              TextField(
                controller: _urlController,
                decoration: InputDecoration(
                  hintText: 'http://192.168.1.62:8000/api',
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                  filled: true,
                  fillColor: const Color(0xFFF8FAFC),
                  suffixIcon: IconButton(
                    tooltip: 'Kiểm tra kết nối',
                    icon: _isTesting
                        ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.network_check, color: AppTheme.hueBlue),
                    onPressed: _isTesting ? null : _testConnection,
                  ),
                ),
              ),
              if (_testMessage != null) ...[
                const SizedBox(height: 8),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: _testSuccess ? const Color(0xFFECFDF5) : const Color(0xFFFEF2F2),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: _testSuccess ? AppTheme.vetcGreen : AppTheme.dangerRed),
                  ),
                  child: Row(
                    children: [
                      Icon(
                        _testSuccess ? Icons.check_circle : Icons.error_outline,
                        size: 18,
                        color: _testSuccess ? AppTheme.vetcGreen : AppTheme.dangerRed,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          _testMessage!,
                          style: TextStyle(
                            fontSize: 12,
                            color: _testSuccess ? AppTheme.vetcGreen : AppTheme.dangerRed,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 14),
              const Text('Mẫu địa chỉ thông dụng:', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: EnvConfig.visibleServerPresets.map((preset) {
                  return ActionChip(
                    avatar: const Icon(Icons.wifi, size: 16, color: AppTheme.hueBlue),
                    label: Text(preset['label']!, style: const TextStyle(fontSize: 12)),
                    onPressed: () {
                      _urlController.text = preset['url']!;
                      _testConnection();
                    },
                  );
                }).toList(),
              ),
              const SizedBox(height: 20),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _isTesting ? null : _testConnection,
                      style: OutlinedButton.styleFrom(
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      child: const Text('Kiểm tra'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 2,
                    child: ElevatedButton(
                      onPressed: _applyAndClose,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.hueBlue,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      child: const Text(
                        'LƯU VÀ ÁP DỤNG',
                        style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
