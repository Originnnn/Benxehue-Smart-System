import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/config/env_config.dart';
import '../../../core/network/server_settings_sheet.dart';
import '../../../core/theme/app_theme.dart';
import '../application/auth_controller.dart';

/// Entry screen for account sign-in across all Bến xe Huế roles.
/// Aligned with Stitch Screen 1 (Welcome & Multi-role Login).
class WelcomeScreen extends ConsumerStatefulWidget {
  const WelcomeScreen({super.key});

  @override
  ConsumerState<WelcomeScreen> createState() => _WelcomeScreenState();
}

class _WelcomeScreenState extends ConsumerState<WelcomeScreen> {
  final TextEditingController _identifierController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();

  bool _obscurePassword = true;

  @override
  void dispose() {
    _identifierController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _performLogin() async {
    FocusScope.of(context).unfocus();
    final identifier = _identifierController.text.trim();
    final password = _passwordController.text;

    if (identifier.isEmpty || password.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập Email/SĐT và Mật khẩu.')),
      );
      return;
    }

    await ref
        .read(authControllerProvider.notifier)
        .login(identifier: identifier, password: password);
  }

  Future<void> _callSupportHotline() async {
    const hotlineDisplay = '0234.3813.226 | 089.818.7299';
    final uri = Uri(scheme: 'tel', path: '02343813226');
    try {
      if (await canLaunchUrl(uri)) {
        final launched = await launchUrl(
          uri,
          mode: LaunchMode.externalApplication,
        );
        if (launched) return;
      }
    } catch (_) {
      // Devices without a dialer fall back to copying the hotline.
    }
    await Clipboard.setData(const ClipboardData(text: hotlineDisplay));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text(
          'Không mở được ứng dụng gọi điện. Đã sao chép tổng đài Bến xe Huế: $hotlineDisplay',
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);

    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          children: [
            _buildHeaderBanner(),
            const SizedBox(height: 16),
            _buildLoginRequiredBanner(),
            if (authState.sessionUnverified) ...[
              const SizedBox(height: 16),
              _buildSessionUnverifiedBanner(),
            ],
            const SizedBox(height: 16),
            _buildLoginCard(authState),
            const SizedBox(height: 16),
            _buildHotlineCard(),
            const SizedBox(height: 20),
            Center(
              child: Text(
                'Bến Xe Huế © 2026 • Nền tảng Giao thông & Kiosk Điện tử',
                style: TextStyle(color: AppTheme.textMuted, fontSize: 11),
              ),
            ),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }

  Widget _buildHotlineCard() {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.brandPrimaryLight,
        borderRadius: AppTheme.roundedCard,
        border: Border.all(color: AppTheme.brandEmerald.withAlpha(70)),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: AppTheme.brandEmerald.withAlpha(30),
              borderRadius: AppTheme.roundedMedium,
            ),
            child: const Icon(
              Icons.phone_in_talk,
              color: AppTheme.brandPrimary,
              size: 20,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Tổng đài hỗ trợ 24/7: 0234.3813.226 | 089.818.7299',
                  style: AppTheme.tabularNums(
                    const TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 12.5,
                      color: AppTheme.brandPrimaryDark,
                    ),
                  ),
                ),
                const Text(
                  'Bến xe Phía Nam & Phía Bắc Huế',
                  style: TextStyle(fontSize: 11, color: AppTheme.brandPrimary),
                ),
              ],
            ),
          ),
          FilledButton.tonal(
            style: FilledButton.styleFrom(
              backgroundColor: Colors.white,
              foregroundColor: AppTheme.brandPrimary,
              minimumSize: const Size(48, 48),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              shape: RoundedRectangleBorder(
                borderRadius: AppTheme.roundedSmall,
                side: BorderSide(color: AppTheme.brandEmerald.withAlpha(70)),
              ),
            ),
            onPressed: _callSupportHotline,
            child: const Text(
              'Gọi',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildHeaderBanner() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Top server configuration action (status/language pills removed).
        Align(
          alignment: Alignment.centerRight,
          child: IconButton(
            visualDensity: VisualDensity.compact,
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            tooltip: 'Cấu hình máy chủ',
            icon: const Icon(
              Icons.settings_suggest_outlined,
              color: AppTheme.brandPrimary,
              size: 20,
            ),
            onPressed: () => ServerSettingsSheet.show(context),
          ),
        ),
        const SizedBox(height: 12),
        // Logo & Title row
        Row(
          children: [
            Container(
              width: 48,
              height: 48,
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  colors: [AppTheme.brandPrimary, AppTheme.brandEmerald],
                  begin: Alignment.bottomLeft,
                  end: Alignment.topRight,
                ),
                borderRadius: AppTheme.roundedCard,
                boxShadow: [
                  BoxShadow(
                    color: AppTheme.brandEmerald.withAlpha(51),
                    blurRadius: 10,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: const Icon(
                Icons.directions_bus_rounded,
                color: Colors.white,
                size: 26,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Flexible(
                        child: Text(
                          'BẾN XE HUẾ VETC',
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            color: AppTheme.darkSlate,
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                            letterSpacing: 0.2,
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 5,
                          vertical: 1.5,
                        ),
                        decoration: BoxDecoration(
                          color: AppTheme.brandEmerald.withAlpha(35),
                          borderRadius: AppTheme.roundedSmall,
                        ),
                        child: const Text(
                          'VETC',
                          style: TextStyle(
                            color: AppTheme.brandPrimary,
                            fontSize: 10,
                            fontWeight: FontWeight.w900,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  const Text(
                    'Kết nối thông suốt - Hành trình an tâm',
                    style: TextStyle(
                      color: AppTheme.textMuted,
                      fontSize: 11.5,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildLoginRequiredBanner() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.brandPrimaryLight,
        borderRadius: AppTheme.roundedCard,
        border: Border.all(color: AppTheme.brandEmerald.withAlpha(70)),
        boxShadow: AppTheme.cardShadow,
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: AppTheme.brandEmerald.withAlpha(30),
              borderRadius: AppTheme.roundedMedium,
            ),
            child: const Icon(
              Icons.lock_outline_rounded,
              color: AppTheme.brandPrimary,
              size: 20,
            ),
          ),
          const SizedBox(width: 10),
          const Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Đăng nhập để tra cứu VETC & tác nghiệp bến',
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 13,
                    color: AppTheme.brandPrimaryDark,
                  ),
                ),
                SizedBox(height: 3),
                Text(
                  'Nhà xe VETC, Tiểu thương Kiosk và Cán bộ Bến xe vui lòng đăng nhập bằng tài khoản được cấp để sử dụng chức năng tra cứu và quản lý.',
                  style: TextStyle(
                    fontSize: 11.5,
                    color: AppTheme.brandPrimary,
                    height: 1.35,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLoginCard(AuthState authState) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Login Card
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: AppTheme.roundedCard,
            border: Border.all(color: AppTheme.cardBorder),
            boxShadow: AppTheme.cardShadow,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Username / Phone input
              const Text(
                'Tài khoản / SĐT',
                style: TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  color: AppTheme.slate700,
                ),
              ),
              const SizedBox(height: 4),
              TextField(
                key: const ValueKey('login_identifier_field'),
                controller: _identifierController,
                keyboardType: TextInputType.emailAddress,
                style: const TextStyle(fontSize: 13),
                onChanged: (_) {
                  setState(() {});
                  ref.read(authControllerProvider.notifier).clearError();
                },
                decoration: InputDecoration(
                  hintText: 'Nhập email hoặc số điện thoại',
                  hintStyle: const TextStyle(
                    color: AppTheme.textMuted,
                    fontSize: 12,
                  ),
                  filled: true,
                  fillColor: AppTheme.slate50,
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 10,
                  ),
                  prefixIcon: const Icon(
                    Icons.person_outline,
                    size: 20,
                    color: AppTheme.textMuted,
                  ),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: AppTheme.cardBorder),
                  ),
                  enabledBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: AppTheme.cardBorder),
                  ),
                  focusedBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(
                      color: AppTheme.brandPrimary,
                      width: 1.8,
                    ),
                  ),
                  suffixIcon: _identifierController.text.isNotEmpty
                      ? IconButton(
                          icon: const Icon(Icons.clear, size: 18),
                          tooltip: 'Xóa tài khoản đã nhập',
                          onPressed: () {
                            _identifierController.clear();
                            setState(() {});
                          },
                        )
                      : null,
                ),
              ),
              const SizedBox(height: 12),
              // Password input
              const Text(
                'Mật khẩu',
                style: TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  color: AppTheme.slate700,
                ),
              ),
              const SizedBox(height: 4),
              TextField(
                key: const ValueKey('login_password_field'),
                controller: _passwordController,
                obscureText: _obscurePassword,
                onSubmitted: (_) => _performLogin(),
                onChanged: (_) =>
                    ref.read(authControllerProvider.notifier).clearError(),
                style: const TextStyle(fontSize: 13),
                decoration: InputDecoration(
                  hintText: 'Nhập mật khẩu',
                  hintStyle: const TextStyle(
                    color: AppTheme.textMuted,
                    fontSize: 12,
                  ),
                  filled: true,
                  fillColor: AppTheme.slate50,
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 10,
                  ),
                  prefixIcon: const Icon(
                    Icons.lock_outline,
                    size: 20,
                    color: AppTheme.textMuted,
                  ),
                  suffixIcon: IconButton(
                    tooltip: _obscurePassword ? 'Hiện mật khẩu' : 'Ẩn mật khẩu',
                    onPressed: () =>
                        setState(() => _obscurePassword = !_obscurePassword),
                    icon: Icon(
                      _obscurePassword
                          ? Icons.visibility
                          : Icons.visibility_off,
                      size: 20,
                      color: AppTheme.textMuted,
                    ),
                  ),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: AppTheme.cardBorder),
                  ),
                  enabledBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: AppTheme.cardBorder),
                  ),
                  focusedBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(
                      color: AppTheme.brandPrimary,
                      width: 1.8,
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              // Forgot password action
              Align(
                alignment: Alignment.centerRight,
                child: ConstrainedBox(
                  constraints: const BoxConstraints(
                    minWidth: 48,
                    minHeight: 48,
                  ),
                  child: InkWell(
                    onTap: () {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text(
                            'Vui lòng liên hệ tổng đài Bến xe Huế 0234.3813.226 | 089.818.7299 để cấp lại mật khẩu.',
                          ),
                        ),
                      );
                    },
                    child: const Center(
                      child: Text(
                        'Quên mật khẩu?',
                        style: TextStyle(
                          fontSize: 11.5,
                          fontWeight: FontWeight.w600,
                          color: AppTheme.brandPrimary,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
              if (authState.errorMessage != null) ...[
                const SizedBox(height: 10),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppTheme.dangerBg,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.warning_amber_rounded,
                        color: AppTheme.dangerText,
                        size: 18,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          authState.errorMessage!,
                          style: const TextStyle(
                            color: AppTheme.dangerText,
                            fontSize: 12,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              if (EnvConfig.showDevTools) ...[
                const SizedBox(height: 10),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  children: [
                    OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        minimumSize: const Size(48, 48),
                      ),
                      onPressed: () {
                        _identifierController.text = 'futa@local.com';
                        _passwordController.text = 'password123';
                        setState(() {});
                      },
                      child: const Text(
                        'Điền Demo Nhà xe FUTA',
                        style: TextStyle(fontSize: 11),
                      ),
                    ),
                    OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        minimumSize: const Size(48, 48),
                      ),
                      onPressed: () {
                        _identifierController.text = 'staff01@local.com';
                        _passwordController.text = 'password123';
                        setState(() {});
                      },
                      child: const Text(
                        'Điền Demo Nhân viên',
                        style: TextStyle(fontSize: 11),
                      ),
                    ),
                    OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        minimumSize: const Size(48, 48),
                      ),
                      onPressed: () {
                        _identifierController.text = 'merchant01@local.com';
                        _passwordController.text = 'password123';
                        setState(() {});
                      },
                      child: const Text(
                        'Điền Demo Tiểu thương',
                        style: TextStyle(fontSize: 11),
                      ),
                    ),
                  ],
                ),
              ],
              const SizedBox(height: 14),
              // Primary Login Button
              FilledButton(
                style: FilledButton.styleFrom(
                  backgroundColor: AppTheme.brandPrimary,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 13),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                  elevation: 2,
                  shadowColor: AppTheme.brandEmerald.withAlpha(51),
                ),
                onPressed: authState.isLoading ? null : _performLogin,
                child: authState.isLoading
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(
                            'Đăng nhập',
                            style: TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          SizedBox(width: 6),
                          Icon(Icons.arrow_forward_rounded, size: 16),
                        ],
                      ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  /// Cảnh báo khi restoreSession gặp lỗi mạng/5xx: token vẫn được giữ lại,
  /// không coi là đăng xuất — cho người dùng Thử lại thay vì phải nhập lại.
  Widget _buildSessionUnverifiedBanner() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.dangerBg,
        borderRadius: AppTheme.roundedCard,
        border: Border.all(color: AppTheme.dangerText.withAlpha(70)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                Icons.cloud_off_rounded,
                color: AppTheme.dangerText,
                size: 20,
              ),
              SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Không thể xác minh phiên đăng nhập',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                        color: AppTheme.dangerText,
                      ),
                    ),
                    SizedBox(height: 3),
                    Text(
                      'Phiên đăng nhập vẫn được giữ lại. Kiểm tra kết nối mạng rồi thử lại.',
                      style: TextStyle(
                        fontSize: 11.5,
                        color: AppTheme.dangerText,
                        height: 1.35,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              key: const ValueKey('session_unverified_retry_button'),
              onPressed: () =>
                  ref.read(authControllerProvider.notifier).restoreSession(),
              icon: const Icon(Icons.refresh_rounded, size: 18),
              label: const Text('Thử lại'),
              style: OutlinedButton.styleFrom(
                foregroundColor: AppTheme.dangerText,
                minimumSize: const Size(48, 48),
                side: BorderSide(color: AppTheme.dangerText.withAlpha(90)),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
