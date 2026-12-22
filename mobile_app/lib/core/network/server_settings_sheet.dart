import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/env_config.dart';
import '../theme/app_theme.dart';
import 'api_client.dart';
import 'api_providers.dart';

class ServerSettingsSheet extends ConsumerStatefulWidget {
  const ServerSettingsSheet({super.key});

  /// Production builds must only connect over HTTPS unless developer tools
  /// are explicitly enabled at compile time.
  static bool get requiresHttps => EnvConfig.requireHttps;

  /// Validates a custom API server URL. Returns a Vietnamese error message or
  /// null when the URL is acceptable.
  static String? validateServerUrl(
    String? raw, {
    bool? requireHttps,
    Set<String>? allowedHosts,
  }) {
    final value = (raw ?? '').trim();
    if (value.isEmpty) {
      return 'Vui lòng nhập địa chỉ máy chủ.';
    }
    final uri = Uri.tryParse(value);
    if (uri == null || !uri.hasScheme || uri.host.isEmpty) {
      return 'Địa chỉ máy chủ không hợp lệ.';
    }
    final scheme = uri.scheme.toLowerCase();
    final mustHttps = requireHttps ?? ServerSettingsSheet.requiresHttps;
    if (mustHttps && scheme != 'https') {
      return 'Bản phát hành chỉ cho phép kết nối HTTPS bảo mật.';
    }
    if (scheme != 'http' && scheme != 'https') {
      return 'Địa chỉ máy chủ phải bắt đầu bằng http:// hoặc https://.';
    }
    final hosts = (allowedHosts ?? EnvConfig.allowedApiHosts)
        .map((host) => host.toLowerCase())
        .toSet();
    if (!hosts.contains(uri.host.toLowerCase())) {
      return 'Máy chủ không nằm trong danh sách được phép.';
    }
    return null;
  }

  static Future<void> show(BuildContext context) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => const ServerSettingsSheet(),
    );
  }

  @override
  ConsumerState<ServerSettingsSheet> createState() =>
      _ServerSettingsSheetState();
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
    final client = ref.read(apiClientProvider);
    final validationError = ServerSettingsSheet.validateServerUrl(
      url,
      allowedHosts: client.allowedServerHosts,
    );
    if (validationError != null) {
      setState(() {
        _isTesting = false;
        _testSuccess = false;
        _testMessage = validationError;
      });
      return;
    }

    setState(() {
      _isTesting = true;
      _testMessage = null;
    });

    try {
      final res = await client.pingSitemapAt(url);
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
      setState(() {
        _isTesting = false;
        _testSuccess = false;
        _testMessage = e is ApiException
            ? e.message
            : ApiClient.parseError(
                e,
                fallback: 'Không thể kết nối máy chủ.',
              ).message;
      });
    }
  }

  Future<void> _applyAndClose() async {
    final url = _urlController.text.trim();
    final client = ref.read(apiClientProvider);
    final validationError = ServerSettingsSheet.validateServerUrl(
      url,
      allowedHosts: client.allowedServerHosts,
    );
    if (validationError != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(validationError),
          backgroundColor: AppTheme.dangerText,
        ),
      );
      return;
    }

    try {
      final changed = await client.updateBaseUrl(url);
      if (!mounted) return;
      Navigator.of(context).pop();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            changed
                ? 'Đã đổi máy chủ. Vui lòng đăng nhập lại để tiếp tục.'
                : 'Đã cập nhật máy chủ: ${client.currentBaseUrl}',
          ),
          backgroundColor: AppTheme.brandPrimary,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            e is ApiException ? e.message : 'Không thể cập nhật máy chủ.',
          ),
          backgroundColor: AppTheme.dangerText,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(
        bottom: MediaQuery.of(context).viewInsets.bottom,
      ),
      child: Container(
        decoration: const BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.vertical(
            top: Radius.circular(AppTheme.radiusSheet),
          ),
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
                  decoration: BoxDecoration(
                    color: AppTheme.slate300,
                    borderRadius: AppTheme.roundedPill,
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  const Icon(
                    Icons.dns_outlined,
                    color: AppTheme.brandPrimary,
                    size: 24,
                  ),
                  const SizedBox(width: 10),
                  const Expanded(
                    child: Text(
                      'Cấu Hình Máy Chủ Kết Nối',
                      style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 16,
                      ),
                    ),
                  ),
                  IconButton(
                    tooltip: 'Đóng cấu hình máy chủ',
                    icon: const Icon(Icons.close),
                    onPressed: () => Navigator.of(context).pop(),
                  ),
                ],
              ),
              const Divider(height: 16),
              const Text(
                'Địa chỉ API Máy chủ (*)',
                style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
              ),
              const SizedBox(height: 6),
              TextField(
                controller: _urlController,
                decoration: InputDecoration(
                  hintText: ServerSettingsSheet.requiresHttps
                      ? 'https://api.example.vn/api'
                      : 'http://<IP-LAN>:8000/api',
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                  ),
                  filled: true,
                  fillColor: AppTheme.slate50,
                  suffixIcon: IconButton(
                    tooltip: 'Kiểm tra kết nối',
                    icon: _isTesting
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(
                            Icons.network_check,
                            color: AppTheme.brandPrimary,
                          ),
                    onPressed: _isTesting ? null : _testConnection,
                  ),
                ),
              ),
              if (_testMessage != null) ...[
                const SizedBox(height: 8),
                Semantics(
                  liveRegion: true,
                  label: _testMessage,
                  child: Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: _testSuccess
                          ? AppTheme.brandPrimaryLight
                          : AppTheme.dangerBg,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                        color: _testSuccess
                            ? AppTheme.brandPrimary
                            : AppTheme.dangerText,
                      ),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          _testSuccess
                              ? Icons.check_circle
                              : Icons.error_outline,
                          size: 18,
                          color: _testSuccess
                              ? AppTheme.brandPrimary
                              : AppTheme.dangerText,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            _testMessage!,
                            style: AppTheme.tabularNums(
                              TextStyle(
                                fontSize: 12,
                                color: _testSuccess
                                    ? AppTheme.brandPrimary
                                    : AppTheme.dangerText,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 14),
              const Text(
                'Mẫu địa chỉ thông dụng:',
                style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: EnvConfig.visibleServerPresets.map((preset) {
                  return ActionChip(
                    avatar: const Icon(
                      Icons.wifi,
                      size: 16,
                      color: AppTheme.brandPrimary,
                    ),
                    label: Text(
                      preset['label']!,
                      style: const TextStyle(fontSize: 12),
                    ),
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
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusMedium,
                          ),
                        ),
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
                        backgroundColor: AppTheme.brandPrimary,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusMedium,
                          ),
                        ),
                      ),
                      child: const Text(
                        'LƯU VÀ ÁP DỤNG',
                        style: TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.bold,
                        ),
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
