part of 'authenticated_home_screen.dart';

extension _AuthenticatedHomeProfileSections on _AuthenticatedHomeScreenState {
  Widget _buildProfileTab(BuildContext context, AuthUser user) {
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text(
          'Hồ Sơ & Cá Nhân',
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
        actions: [
          IconButton(
            tooltip: 'Cấu hình máy chủ',
            onPressed: () => ServerSettingsSheet.show(context),
            icon: const Icon(Icons.dns_outlined, size: 22),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        children: [
          // Profile Card with gradient
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              gradient: AppTheme.headerBannerGradient,
              borderRadius: BorderRadius.circular(AppTheme.radiusCard),
              boxShadow: [
                BoxShadow(
                  color: AppTheme.brandPrimary.withAlpha(26),
                  blurRadius: 10,
                  offset: const Offset(0, 4),
                ),
              ],
            ),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 30,
                  backgroundColor: Colors.white,
                  child: Text(
                    user.name.isNotEmpty
                        ? user.name.substring(0, 1).toUpperCase()
                        : 'U',
                    style: const TextStyle(
                      color: AppTheme.brandPrimary,
                      fontSize: 24,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        user.name,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 18,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        user.email,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 12.5,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.black.withAlpha(70),
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusSmall,
                          ),
                        ),
                        child: Text(
                          user.roleLabel,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Account Details Card
          Card(
            elevation: 0,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
              side: const BorderSide(color: AppTheme.cardBorder),
            ),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Thông tin tài khoản',
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: AppTheme.darkSlate,
                    ),
                  ),
                  const SizedBox(height: 12),
                  _buildProfileInfoRow(
                    Icons.tag,
                    'Mã định danh',
                    'UID-#${user.id.toString().padLeft(4, '0')}',
                  ),
                  const Divider(height: 16, color: AppTheme.slate100),
                  _buildProfileInfoRow(
                    Icons.shield_outlined,
                    'Vai trò hệ thống',
                    user.roleLabel,
                  ),
                  const Divider(height: 16, color: AppTheme.slate100),
                  _buildProfileInfoRow(
                    Icons.credit_card,
                    'Số ví VETC liên kết',
                    '${_wallets.length} ví hoạt động',
                  ),
                  const Divider(height: 16, color: AppTheme.slate100),
                  _buildProfileInfoRow(
                    Icons.check_circle_outline,
                    'Trạng thái',
                    'Đang hoạt động',
                    iconColor: AppTheme.brandEmerald,
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),

          // Quick Settings
          Card(
            elevation: 0,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
              side: const BorderSide(color: AppTheme.cardBorder),
            ),
            child: Column(
              children: [
                ListTile(
                  leading: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimary.withAlpha(20),
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                    child: const Icon(
                      Icons.dns_outlined,
                      color: AppTheme.brandPrimary,
                      size: 20,
                    ),
                  ),
                  title: const Text(
                    'Cấu hình Máy chủ API',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 13.5,
                    ),
                  ),
                  subtitle: Text(
                    EnvConfig.showDevTools
                        ? 'Tùy chỉnh host, port & Ngrok'
                        : 'Tùy chỉnh địa chỉ máy chủ kết nối',
                    style: const TextStyle(
                      fontSize: 11,
                      color: AppTheme.textMuted,
                    ),
                  ),
                  trailing: const Icon(Icons.chevron_right, size: 20),
                  onTap: () => ServerSettingsSheet.show(context),
                ),
                const Divider(height: 1, indent: 56),
                ListTile(
                  leading: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppTheme.brandEmerald.withAlpha(20),
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                    child: const Icon(
                      Icons.lock_reset_outlined,
                      color: AppTheme.brandEmerald,
                      size: 20,
                    ),
                  ),
                  title: const Text(
                    'Đổi mật khẩu tài khoản',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 13.5,
                    ),
                  ),
                  subtitle: const Text(
                    'Cập nhật mật khẩu đăng nhập',
                    style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                  ),
                  trailing: const Icon(Icons.chevron_right, size: 20),
                  onTap: () => _openChangePasswordDialog(context),
                ),
                const Divider(height: 1, indent: 56),
                ListTile(
                  leading: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppTheme.warningText.withAlpha(30),
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                    child: const Icon(
                      Icons.notifications_outlined,
                      color: AppTheme.warningText,
                      size: 20,
                    ),
                  ),
                  title: const Text(
                    'Trung tâm thông báo',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 13.5,
                    ),
                  ),
                  subtitle: const Text(
                    'Quản lý cảnh báo & biến động cước',
                    style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                  ),
                  trailing: const Icon(Icons.chevron_right, size: 20),
                  onTap: () => _navigateToTab('Lịch sử'),
                ),
                const Divider(height: 1, indent: 56),
                ListTile(
                  leading: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimary.withAlpha(25),
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                    child: const Icon(
                      Icons.headset_mic_outlined,
                      color: AppTheme.brandPrimary,
                      size: 20,
                    ),
                  ),
                  title: const Text(
                    'Tổng đài hỗ trợ Bến xe Phía Nam TP. Huế',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 13.5,
                    ),
                  ),
                  subtitle: const Text(
                    '0234.3813.226 | 089.818.7299 (24/7)',
                    style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                  ),
                  trailing: const Icon(
                    Icons.copy,
                    size: 18,
                    color: AppTheme.brandPrimary,
                  ),
                  onTap: () {
                    Clipboard.setData(
                      const ClipboardData(text: '0234.3813.226'),
                    );
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                        content: Text(
                          'Đã sao chép Hotline Bến xe Phía Nam TP. Huế: 0234.3813.226 | 089.818.7299',
                        ),
                      ),
                    );
                  },
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // Logout Button
          SizedBox(
            width: double.infinity,
            height: 48,
            child: OutlinedButton.icon(
              style: OutlinedButton.styleFrom(
                foregroundColor: AppTheme.dangerText,
                side: const BorderSide(color: AppTheme.dangerText, width: 1.2),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                ),
              ),
              onPressed: () => _confirmLogout(context),
              icon: const Icon(Icons.logout, size: 20),
              label: const Text(
                'ĐĂNG XUẤT TÀI KHOẢN',
                style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
              ),
            ),
          ),
          const SizedBox(height: 12),
          const Center(
            child: Text(
              'Bến xe Phía Nam TP. Huế • Phiên bản 1.1.0 (Production)',
              style: TextStyle(color: AppTheme.textMuted, fontSize: 10.5),
            ),
          ),
          const SizedBox(height: 20),
        ],
      ),
    );
  }

  Widget _buildProfileInfoRow(
    IconData icon,
    String label,
    String value, {
    Color? iconColor,
  }) {
    return Row(
      children: [
        Icon(icon, size: 17, color: iconColor ?? AppTheme.textMuted),
        const SizedBox(width: 8),
        Text(
          label,
          style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            value,
            textAlign: TextAlign.end,
            style: const TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w700,
              color: AppTheme.darkSlate,
            ),
            overflow: TextOverflow.ellipsis,
          ),
        ),
      ],
    );
  }

  Future<void> _openChangePasswordDialog(BuildContext context) async {
    final currentCtrl = TextEditingController();
    final nextCtrl = TextEditingController();
    final confirmCtrl = TextEditingController();
    bool isSubmitting = false;
    String? localError;

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Đổi mật khẩu tài khoản'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: currentCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Mật khẩu hiện tại',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: nextCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Mật khẩu mới (tối thiểu 8 ký tự)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: confirmCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Xác nhận mật khẩu mới',
                    border: OutlineInputBorder(),
                  ),
                ),
                if (localError != null) ...[
                  const SizedBox(height: 10),
                  Text(
                    localError!,
                    style: const TextStyle(
                      color: AppTheme.dangerText,
                      fontSize: 12,
                    ),
                  ),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: isSubmitting ? null : () => Navigator.of(ctx).pop(),
              child: const Text('Hủy'),
            ),
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AppTheme.brandPrimary,
              ),
              onPressed: isSubmitting
                  ? null
                  : () async {
                      if (nextCtrl.text.length < 8) {
                        setDialogState(
                          () => localError =
                              'Mật khẩu mới phải từ 8 ký tự trở lên.',
                        );
                        return;
                      }
                      if (nextCtrl.text != confirmCtrl.text) {
                        setDialogState(
                          () => localError = 'Mật khẩu xác nhận không khớp.',
                        );
                        return;
                      }
                      setDialogState(() {
                        isSubmitting = true;
                        localError = null;
                      });
                      try {
                        final msg = await ref
                            .read(authControllerProvider.notifier)
                            .changePassword(
                              currentPassword: currentCtrl.text,
                              password: nextCtrl.text,
                              passwordConfirmation: confirmCtrl.text,
                            );
                        if (!ctx.mounted) return;
                        Navigator.of(ctx).pop();
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text(msg),
                              backgroundColor: AppTheme.brandPrimary,
                            ),
                          );
                        }
                      } catch (e) {
                        setDialogState(() {
                          isSubmitting = false;
                          localError = e is ApiException
                              ? e.message
                              : 'Đổi mật khẩu thất bại.';
                        });
                      }
                    },
              child: Text(isSubmitting ? 'Đang lưu...' : 'Lưu mật khẩu'),
            ),
          ],
        ),
      ),
    );
    currentCtrl.dispose();
    nextCtrl.dispose();
    confirmCtrl.dispose();
  }

  void _confirmLogout(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Xác nhận đăng xuất'),
        content: const Text(
          'Bạn có chắc chắn muốn đăng xuất khỏi phiên làm việc này không?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Hủy'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppTheme.dangerText),
            onPressed: () {
              Navigator.of(ctx).pop();
              ref.read(authControllerProvider.notifier).logout();
            },
            child: const Text('Đăng xuất'),
          ),
        ],
      ),
    );
  }

  Widget _buildProfileHeader(AuthUser user) {
    final String greeting;
    final String badgeLabel;
    final Color badgeBg;
    final Color badgeTextColor;

    if (user.role == 'customer') {
      greeting = 'Xin chào, Tiểu thương';
      badgeLabel = '★ Chủ Kiosk';
      badgeBg = AppTheme.brandPrimaryLight;
      badgeTextColor = AppTheme.brandPrimary;
    } else if (user.role == 'staff') {
      greeting = 'Xin chào, Cán bộ';
      badgeLabel = '★ Điều độ & Vận hành';
      badgeBg = AppTheme.warningBg;
      badgeTextColor = AppTheme.warningText;
    } else if (user.role == 'fleet') {
      greeting = 'Xin chào, Bác tài';
      badgeLabel = '★ Nhà xe / Đội xe';
      badgeBg = AppTheme.brandPrimaryLight;
      badgeTextColor = AppTheme.brandPrimary;
    } else {
      greeting = 'Xin chào, Quản trị viên';
      badgeLabel = '★ Toàn quyền Admin';
      badgeBg = AppTheme.brandPrimaryLight;
      badgeTextColor = AppTheme.brandPrimaryDark;
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppTheme.radiusCard),
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: AppTheme.cardShadow,
      ),
      child: Row(
        children: [
          Stack(
            children: [
              CircleAvatar(
                radius: 24,
                backgroundColor: AppTheme.brandPrimary.withAlpha(20),
                child: Text(
                  user.name.isNotEmpty
                      ? user.name.substring(0, 1).toUpperCase()
                      : 'U',
                  style: const TextStyle(
                    color: AppTheme.brandPrimary,
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              Positioned(
                bottom: 0,
                right: 0,
                child: Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(
                    color: AppTheme.brandEmerald,
                    shape: BoxShape.circle,
                    border: Border.all(color: Colors.white, width: 2),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: 6,
                  runSpacing: 2,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      greeting,
                      style: const TextStyle(
                        fontSize: 11,
                        color: AppTheme.textMuted,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 5,
                        vertical: 1.5,
                      ),
                      decoration: BoxDecoration(
                        color: badgeBg,
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusSmall,
                        ),
                      ),
                      child: Text(
                        badgeLabel,
                        style: TextStyle(
                          color: badgeTextColor,
                          fontSize: 9.5,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  user.name,
                  style: const TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 15,
                    color: AppTheme.darkSlate,
                  ),
                ),
                Text(
                  user.email,
                  style: const TextStyle(
                    fontSize: 11.5,
                    color: AppTheme.textMuted,
                  ),
                ),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: AppTheme.brandPrimary.withAlpha(15),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              user.roleLabel,
              style: const TextStyle(
                color: AppTheme.brandPrimary,
                fontSize: 10,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
