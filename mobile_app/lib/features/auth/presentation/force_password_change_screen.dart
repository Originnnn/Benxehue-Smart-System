import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/theme/app_theme.dart';
import '../application/auth_controller.dart';

/// Chặn người dùng có mật khẩu khởi tạo (`must_change_password`) trước khi
/// vào màn hình chính. Backend chỉ cho gọi auth/me, auth/logout và
/// auth/change-password khi cờ này còn bật.
class ForcePasswordChangeScreen extends ConsumerStatefulWidget {
  const ForcePasswordChangeScreen({super.key});

  @override
  ConsumerState<ForcePasswordChangeScreen> createState() =>
      _ForcePasswordChangeScreenState();
}

class _ForcePasswordChangeScreenState
    extends ConsumerState<ForcePasswordChangeScreen> {
  final TextEditingController _currentController = TextEditingController();
  final TextEditingController _newController = TextEditingController();
  final TextEditingController _confirmController = TextEditingController();
  bool _obscureCurrent = true;
  bool _obscureNew = true;
  bool _obscureConfirm = true;
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _currentController.dispose();
    _newController.dispose();
    _confirmController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    FocusScope.of(context).unfocus();
    final current = _currentController.text;
    final next = _newController.text;
    final confirm = _confirmController.text;

    String? error;
    if (current.isEmpty) {
      error = 'Vui lòng nhập mật khẩu hiện tại.';
    } else if (next.length < 8) {
      error = 'Mật khẩu mới phải từ 8 ký tự trở lên.';
    } else if (!RegExp(r'[A-Za-z]').hasMatch(next) ||
        !RegExp(r'[0-9]').hasMatch(next)) {
      error = 'Mật khẩu mới phải có ít nhất một chữ cái và một chữ số.';
    } else if (next == current) {
      error = 'Mật khẩu mới phải khác mật khẩu hiện tại.';
    } else if (confirm != next) {
      error = 'Mật khẩu xác nhận không khớp.';
    }
    if (error != null) {
      setState(() => _error = error);
      return;
    }

    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await ref
          .read(authControllerProvider.notifier)
          .changePassword(
            currentPassword: current,
            password: next,
            passwordConfirmation: confirm,
          );
      if (!mounted) return;
      setState(() => _saving = false);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _saving = false;
        _error = e is ApiException
            ? e.message
            : 'Đổi mật khẩu thất bại. Vui lòng thử lại.';
      });
    }
  }

  Widget _passwordField({
    required TextEditingController controller,
    required String label,
    required bool obscure,
    required VoidCallback onToggle,
    required TextInputAction action,
    String? hint,
    ValueChanged<String>? onSubmitted,
  }) {
    return TextField(
      controller: controller,
      obscureText: obscure,
      textInputAction: action,
      autofillHints: const [AutofillHints.password],
      onSubmitted: onSubmitted,
      decoration: InputDecoration(
        labelText: label,
        hintText: hint,
        filled: true,
        fillColor: AppTheme.slate50,
        border: OutlineInputBorder(
          borderRadius: AppTheme.roundedMedium,
          borderSide: const BorderSide(color: AppTheme.cardBorder),
        ),
        suffixIcon: IconButton(
          tooltip: obscure ? 'Hiện mật khẩu' : 'Ẩn mật khẩu',
          onPressed: _saving ? null : onToggle,
          icon: Icon(
            obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined,
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      child: Scaffold(
        backgroundColor: AppTheme.surfaceBg,
        appBar: AppBar(
          automaticallyImplyLeading: false,
          title: const Text('Đổi mật khẩu bắt buộc'),
        ),
        body: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: AppTheme.warningBg,
                    borderRadius: AppTheme.roundedCard,
                    border: Border.all(
                      color: AppTheme.brandAmber.withAlpha(120),
                    ),
                  ),
                  child: const Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(
                        Icons.lock_reset_rounded,
                        color: AppTheme.warningText,
                      ),
                      SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Tài khoản của bạn đang dùng mật khẩu khởi tạo. '
                          'Vui lòng đặt mật khẩu mới trước khi tiếp tục sử dụng ứng dụng.',
                          style: TextStyle(
                            color: AppTheme.darkSlate,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                _passwordField(
                  controller: _currentController,
                  label: 'Mật khẩu hiện tại',
                  obscure: _obscureCurrent,
                  onToggle: () =>
                      setState(() => _obscureCurrent = !_obscureCurrent),
                  action: TextInputAction.next,
                ),
                const SizedBox(height: 12),
                _passwordField(
                  controller: _newController,
                  label: 'Mật khẩu mới',
                  hint: 'Tối thiểu 8 ký tự, gồm chữ cái và chữ số',
                  obscure: _obscureNew,
                  onToggle: () => setState(() => _obscureNew = !_obscureNew),
                  action: TextInputAction.next,
                ),
                const SizedBox(height: 12),
                _passwordField(
                  controller: _confirmController,
                  label: 'Xác nhận mật khẩu mới',
                  obscure: _obscureConfirm,
                  onToggle: () =>
                      setState(() => _obscureConfirm = !_obscureConfirm),
                  action: TextInputAction.done,
                  onSubmitted: (_) => _saving ? null : _submit(),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: AppTheme.dangerBg,
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      _error!,
                      style: const TextStyle(
                        color: AppTheme.dangerText,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ],
                const SizedBox(height: 16),
                FilledButton(
                  key: const ValueKey('force_password_submit'),
                  onPressed: _saving ? null : _submit,
                  style: FilledButton.styleFrom(
                    minimumSize: const Size.fromHeight(48),
                    backgroundColor: AppTheme.brandPrimary,
                  ),
                  child: _saving
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Text('Đổi mật khẩu và tiếp tục'),
                ),
                const SizedBox(height: 8),
                TextButton(
                  onPressed: _saving
                      ? null
                      : () =>
                            ref.read(authControllerProvider.notifier).logout(),
                  child: const Text('Đăng xuất'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
