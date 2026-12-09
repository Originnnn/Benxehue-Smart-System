import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/navigation/navigation_badge_provider.dart';
import '../../../core/network/api_client.dart';
import '../../../core/scanner/qr_scanner_screen.dart';
import '../../../core/network/server_settings_sheet.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../merchant/merchant.dart';
import '../../staff_ops/staff_ops.dart';
import '../../vetc_portal/data/vetc_repository.dart';
import '../../vetc_portal/domain/vetc_models.dart';
import '../../vetc_portal/presentation/notifications_center_screen.dart';
import '../../vetc_portal/presentation/parking_session_detail_screen.dart';
import '../../vetc_portal/presentation/vetc_card_screen.dart';
import '../../vetc_portal/presentation/vietqr_topup_sheet.dart';
import '../application/auth_controller.dart';
import '../domain/auth_models.dart';

/// Main workspace shown after Sanctum sign-in.
/// Aligned with Stitch Screen 2 (VETC & Fleet Dashboard).
class AuthenticatedHomeScreen extends ConsumerStatefulWidget {
  const AuthenticatedHomeScreen({
    super.key,
    required this.session,
  });

  final AuthSession session;

  @override
  ConsumerState<AuthenticatedHomeScreen> createState() => _AuthenticatedHomeScreenState();
}

class _AuthenticatedHomeScreenState extends ConsumerState<AuthenticatedHomeScreen> {
  final TextEditingController _quickLookupController = TextEditingController();
  List<VetcWallet> _wallets = const [];
  List<VetcVehicle> _vehicles = const [];
  List<FleetSession> _sessions = const [];
  bool _isLoadingWallets = false;
  bool _isLookupLoading = false;
  bool _showBalance = true;
  int _currentBottomTab = 0;
  String? _walletError;

  @override
  void initState() {
    super.initState();
    _wallets = widget.session.linkedWallets;
    if (widget.session.capabilities.canAccessVetcFleet) {
      Future.microtask(_loadWallets);
    }
    if (widget.session.capabilities.canAccessMerchant) {
      Future.microtask(() => ref.read(navigationBadgeProvider.notifier).refreshMerchantBadges());
    }
  }

  @override
  void didUpdateWidget(covariant AuthenticatedHomeScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.session.user.id != widget.session.user.id ||
        oldWidget.session.linkedWallets.length != widget.session.linkedWallets.length) {
      setState(() {
        _wallets = widget.session.linkedWallets;
      });
      if (widget.session.capabilities.canAccessVetcFleet) {
        Future.microtask(_loadWallets);
      }
      if (widget.session.capabilities.canAccessMerchant) {
        Future.microtask(() => ref.read(navigationBadgeProvider.notifier).refreshMerchantBadges());
      }
    }
  }

  @override
  void dispose() {
    _quickLookupController.dispose();
    super.dispose();
  }

  Future<void> _loadWallets() async {
    setState(() {
      _isLoadingWallets = true;
      _walletError = null;
    });

    try {
      final repo = ref.read(vetcRepositoryProvider);
      final fetched = await repo.fetchFleetWallets();
      List<VetcVehicle> fetchedVehicles = const [];
      List<FleetSession> fetchedSessions = const [];
      try {
        fetchedVehicles = await repo.fetchFleetVehicles();
      } catch (_) {}
      try {
        fetchedSessions = await repo.fetchFleetSessions();
      } catch (_) {}

      if (!mounted) return;
      setState(() {
        _wallets = fetched;
        _vehicles = fetchedVehicles;
        _sessions = fetchedSessions;
        _isLoadingWallets = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoadingWallets = false;
        _walletError = e is ApiException ? e.message : 'Không tải được danh sách Ví VETC.';
      });
    }
  }

  Future<void> _scanVehicleOrTicketQr() async {
    HapticFeedback.selectionClick();
    final raw = await QrScannerScreen.scan(
      context,
      title: 'Quét Thẻ Xe / Vé Khách',
      instruction: 'Căn chỉnh mã QR vé xe hoặc thẻ RFID/VETC vào giữa khung hình',
    );

    if (raw != null && raw.trim().isNotEmpty && mounted) {
      final code = QrCodeParser.parseVehicleOrTicket(raw);
      setState(() => _quickLookupController.text = code);
      _openPublicLookup();
    }
  }

  Future<void> _openPublicLookup() async {
    final keyword = _quickLookupController.text.trim();
    if (keyword.length < 3) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Nhập tối thiểu 3 ký tự (biển số hoặc mã ví).')),
      );
      return;
    }

    setState(() => _isLookupLoading = true);
    try {
      final bundle = await ref.read(vetcRepositoryProvider).lookupPublic(keyword);
      if (!mounted) return;
      setState(() => _isLookupLoading = false);

      await Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => VetcCardScreen(
            isAuthenticated: false,
            initialBundle: bundle,
            lookupKeyword: keyword,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isLookupLoading = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e is ApiException ? e.message : 'Không tìm thấy Ví VETC.')),
      );
    }
  }

  void _navigateToTab(String label) {
    final navTabs = _buildNavTabs(widget.session.capabilities, ref.read(navigationBadgeProvider));
    final targetIndex = navTabs.indexWhere((t) => t.label == label);
    if (targetIndex != -1 && mounted) {
      setState(() => _currentBottomTab = targetIndex);
    }
  }

  List<_NavTabItem> _buildNavTabs(AuthCapabilities caps, NavigationBadgeState badgeState) {
    final tabs = <_NavTabItem>[
      _NavTabItem(
        label: 'Trang chủ',
        barItem: const BottomNavigationBarItem(
          icon: Icon(Icons.home_filled),
          label: 'Trang chủ',
        ),
        screen: _buildHomeTab(context, widget.session.user, caps, badgeState),
      ),
    ];

    if (caps.canAccessMerchant) {
      tabs.add(
        _NavTabItem(
          label: 'Kiosk',
          barItem: BottomNavigationBarItem(
            icon: Badge(
              isLabelVisible: badgeState.merchantPendingCount > 0,
              label: Text('${badgeState.merchantPendingCount}'),
              backgroundColor: AppTheme.brandDanger,
              child: const Icon(Icons.storefront_outlined),
            ),
            activeIcon: Badge(
              isLabelVisible: badgeState.merchantPendingCount > 0,
              label: Text('${badgeState.merchantPendingCount}'),
              backgroundColor: AppTheme.brandDanger,
              child: const Icon(Icons.storefront),
            ),
            label: 'Kiosk',
          ),
          screen: const MerchantHubScreen(),
        ),
      );
    }

    if (caps.canAccessStaffOps) {
      tabs.add(
        _NavTabItem(
          label: 'Vận hành',
          barItem: BottomNavigationBarItem(
            icon: Badge(
              isLabelVisible: badgeState.staffOpsPendingCount > 0,
              label: Text('${badgeState.staffOpsPendingCount}'),
              backgroundColor: AppTheme.brandAmber,
              child: const Icon(Icons.engineering_outlined),
            ),
            activeIcon: Badge(
              isLabelVisible: badgeState.staffOpsPendingCount > 0,
              label: Text('${badgeState.staffOpsPendingCount}'),
              backgroundColor: AppTheme.brandAmber,
              child: const Icon(Icons.engineering),
            ),
            label: 'Vận hành',
          ),
          screen: const StaffOpsHubScreen(),
        ),
      );
    }

    tabs.add(
      _NavTabItem(
        label: 'Lịch sử',
        barItem: BottomNavigationBarItem(
          icon: Badge(
            isLabelVisible: badgeState.unreadNotificationsCount > 0,
            label: Text('${badgeState.unreadNotificationsCount}'),
            backgroundColor: AppTheme.brandDanger,
            child: const Icon(Icons.history_rounded),
          ),
          label: 'Lịch sử',
        ),
        screen: _buildHistoryTab(),
      ),
    );

    tabs.add(
      _NavTabItem(
        label: 'Cá nhân',
        barItem: const BottomNavigationBarItem(
          icon: Icon(Icons.person_outline_rounded),
          activeIcon: Icon(Icons.person),
          label: 'Cá nhân',
        ),
        screen: _buildProfileTab(context, widget.session.user),
      ),
    );

    return tabs;
  }

  @override
  Widget build(BuildContext context) {
    final caps = widget.session.capabilities;
    final badgeState = ref.watch(navigationBadgeProvider);
    final navTabs = _buildNavTabs(caps, badgeState);
    final activeIndex = _currentBottomTab.clamp(0, navTabs.length - 1);

    return PopScope(
      canPop: activeIndex == 0,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop && mounted) {
          setState(() => _currentBottomTab = 0);
        }
      },
      child: Scaffold(
        backgroundColor: AppTheme.surfaceBg,
        bottomNavigationBar: BottomNavigationBar(
          currentIndex: activeIndex,
          onTap: (index) {
            setState(() => _currentBottomTab = index);
          },
          type: BottomNavigationBarType.fixed,
          selectedItemColor: AppTheme.brandPrimary,
          unselectedItemColor: const Color(0xFF94A3B8),
          selectedFontSize: 11,
          unselectedFontSize: 11,
          items: navTabs.map((t) => t.barItem).toList(),
        ),
        body: IndexedStack(
          index: activeIndex,
          children: navTabs.map((t) => t.screen).toList(),
        ),
      ),
    );
  }

  Widget _buildHomeTab(BuildContext context, AuthUser user, AuthCapabilities caps, NavigationBadgeState badgeState) {
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text(
          'Bến xe Huế Portal',
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
        actions: [
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Quét QR máy ảnh',
            icon: const Icon(Icons.qr_code_scanner, size: 22),
            onPressed: _scanVehicleOrTicketQr,
          ),
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Thông báo',
            icon: Badge(
              isLabelVisible: badgeState.unreadNotificationsCount > 0,
              label: Text('${badgeState.unreadNotificationsCount}'),
              backgroundColor: AppTheme.brandDanger,
              child: const Icon(Icons.notifications_outlined, size: 24),
            ),
            onPressed: () => _navigateToTab('Lịch sử'),
          ),
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Cấu hình máy chủ',
            onPressed: () => ServerSettingsSheet.show(context),
            icon: const Icon(Icons.dns_outlined, size: 22),
          ),
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Đăng xuất',
            onPressed: () => ref.read(authControllerProvider.notifier).logout(),
            icon: const Icon(Icons.logout, color: AppTheme.brandDanger, size: 22),
          ),
        ],
      ),
      body: RefreshIndicator(
        color: AppTheme.brandPrimary,
        onRefresh: caps.canAccessVetcFleet ? _loadWallets : () async {},
        child: ListView(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          children: [
            _buildProfileHeader(user),
            const SizedBox(height: 16),

            // 1. Phân hệ Dành riêng cho Tiểu thương (customer)
            if (user.role == 'customer') ...[
              _buildMerchantCard(context),
              const SizedBox(height: 16),
            ]
            // 2. Phân hệ Dành riêng cho Cán bộ vận hành (staff)
            else if (user.role == 'staff') ...[
              _buildStaffOpsCard(context, user),
              const SizedBox(height: 16),
            ]
            // 3. Phân hệ Dành riêng cho Doanh nghiệp Vận tải / Nhà xe (fleet)
            else if (user.role == 'fleet') ...[
              _buildActiveParkingCard(),
              const SizedBox(height: 16),
              if (caps.canAccessVetcFleet) ...[
                _buildVetcFleetSection(),
                const SizedBox(height: 12),
                _buildQuickToolsGrid(),
                const SizedBox(height: 16),
                _buildLinkedFleetSection(),
                const SizedBox(height: 16),
              ],
            ]
            // 4. Phân hệ Quản trị viên (admin) hoặc các vai trò kết hợp
            else ...[
              _buildActiveParkingCard(),
              const SizedBox(height: 16),
              if (caps.canAccessVetcFleet) ...[
                _buildVetcFleetSection(),
                const SizedBox(height: 12),
                _buildQuickToolsGrid(),
                const SizedBox(height: 16),
                _buildLinkedFleetSection(),
                const SizedBox(height: 16),
              ],
              if (caps.canAccessStaffOps) ...[
                _buildStaffOpsCard(context, user),
                const SizedBox(height: 16),
              ],
              if (caps.canAccessMerchant) ...[
                _buildMerchantCard(context),
                const SizedBox(height: 16),
              ],
            ],

            // Quick lookup luôn khả dụng ở cuối trang
            _buildQuickPublicLookupCard(),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildHistoryTab() {
    if (_wallets.isNotEmpty) {
      return VetcCardScreen(
        isAuthenticated: true,
        walletId: _wallets.first.id,
        onBalanceUpdated: _loadWallets,
      );
    }
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Lịch Sử & Hoạt Động Bến'),
      ),
      body: Column(
        children: [
          Container(
            margin: const EdgeInsets.all(12),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.blue.shade50,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: Colors.blue.shade200),
            ),
            child: Row(
              children: [
                Icon(Icons.info_outline, color: Colors.blue.shade700, size: 20),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Tài khoản chưa liên kết thẻ VETC trực tiếp. Danh sách thông báo cước và lịch sử hệ thống được cập nhật thời gian thực dưới đây.',
                    style: TextStyle(color: Colors.blue.shade900, fontSize: 11.5),
                  ),
                ),
              ],
            ),
          ),
          const Expanded(child: NotificationsCenterScreen()),
        ],
      ),
    );
  }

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
              borderRadius: BorderRadius.circular(20),
              boxShadow: const [
                BoxShadow(color: Color(0x1A006C53), blurRadius: 10, offset: Offset(0, 4)),
              ],
            ),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 30,
                  backgroundColor: Colors.white,
                  child: Text(
                    user.name.isNotEmpty ? user.name.substring(0, 1).toUpperCase() : 'U',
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
                          color: Colors.white70,
                          fontSize: 12.5,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: Colors.white.withAlpha(40),
                          borderRadius: BorderRadius.circular(6),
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
                  _buildProfileInfoRow(Icons.tag, 'Mã định danh', 'UID-#${user.id.toString().padLeft(4, '0')}'),
                  const Divider(height: 16, color: Color(0xFFF1F5F9)),
                  _buildProfileInfoRow(Icons.shield_outlined, 'Vai trò hệ thống', user.role.toUpperCase()),
                  const Divider(height: 16, color: Color(0xFFF1F5F9)),
                  _buildProfileInfoRow(Icons.credit_card, 'Số ví VETC liên kết', '${_wallets.length} ví hoạt động'),
                  const Divider(height: 16, color: Color(0xFFF1F5F9)),
                  _buildProfileInfoRow(Icons.check_circle_outline, 'Trạng thái', 'Đang hoạt động (Sanctum)', iconColor: const Color(0xFF10B981)),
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
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.dns_outlined, color: AppTheme.brandPrimary, size: 20),
                  ),
                  title: const Text('Cấu hình Máy chủ API', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                  subtitle: const Text('Tùy chỉnh host, port & Ngrok', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                  trailing: const Icon(Icons.chevron_right, size: 20),
                  onTap: () => ServerSettingsSheet.show(context),
                ),
                const Divider(height: 1, indent: 56),
                ListTile(
                  leading: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppTheme.brandEmerald.withAlpha(20),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.lock_reset_outlined, color: AppTheme.brandEmerald, size: 20),
                  ),
                  title: const Text('Đổi mật khẩu tài khoản', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                  subtitle: const Text('Cập nhật mật khẩu đăng nhập Sanctum', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                  trailing: const Icon(Icons.chevron_right, size: 20),
                  onTap: () => _openChangePasswordDialog(context),
                ),
                const Divider(height: 1, indent: 56),
                ListTile(
                  leading: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: Colors.amber.withAlpha(30),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.notifications_outlined, color: Colors.amber, size: 20),
                  ),
                  title: const Text('Trung tâm thông báo', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                  subtitle: const Text('Quản lý cảnh báo & biến động cước', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                  trailing: const Icon(Icons.chevron_right, size: 20),
                  onTap: () => _navigateToTab('Lịch sử'),
                ),
                const Divider(height: 1, indent: 56),
                ListTile(
                  leading: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: Colors.blue.withAlpha(25),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.headset_mic_outlined, color: Colors.blue, size: 20),
                  ),
                  title: const Text('Tổng đài hỗ trợ Bến xe Phía Nam TP. Huế', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                  subtitle: const Text('0234.3813.226 | 089.818.7299 (24/7)', style: TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                  trailing: const Icon(Icons.copy, size: 18, color: Colors.blue),
                  onTap: () {
                    Clipboard.setData(const ClipboardData(text: '0234.3813.226'));
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('Đã sao chép Hotline Bến xe Phía Nam TP. Huế: 0234.3813.226 | 089.818.7299')),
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
                foregroundColor: AppTheme.brandDanger,
                side: const BorderSide(color: AppTheme.brandDanger, width: 1.2),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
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
              style: TextStyle(color: Color(0xFF94A3B8), fontSize: 10.5),
            ),
          ),
          const SizedBox(height: 20),
        ],
      ),
    );
  }

  Widget _buildProfileInfoRow(IconData icon, String label, String value, {Color? iconColor}) {
    return Row(
      children: [
        Icon(icon, size: 17, color: iconColor ?? AppTheme.textMuted),
        const SizedBox(width: 8),
        Text(label, style: const TextStyle(fontSize: 12, color: AppTheme.textMuted)),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            value,
            textAlign: TextAlign.end,
            style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700, color: AppTheme.darkSlate),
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
                  Text(localError!, style: const TextStyle(color: AppTheme.brandDanger, fontSize: 12)),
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
              style: FilledButton.styleFrom(backgroundColor: AppTheme.brandPrimary),
              onPressed: isSubmitting
                  ? null
                  : () async {
                      if (nextCtrl.text.length < 8) {
                        setDialogState(() => localError = 'Mật khẩu mới phải từ 8 ký tự trở lên.');
                        return;
                      }
                      if (nextCtrl.text != confirmCtrl.text) {
                        setDialogState(() => localError = 'Mật khẩu xác nhận không khớp.');
                        return;
                      }
                      setDialogState(() {
                        isSubmitting = true;
                        localError = null;
                      });
                      try {
                        final msg = await ref.read(authControllerProvider.notifier).changePassword(
                              currentPassword: currentCtrl.text,
                              password: nextCtrl.text,
                              passwordConfirmation: confirmCtrl.text,
                            );
                        if (!ctx.mounted) return;
                        Navigator.of(ctx).pop();
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text(msg), backgroundColor: AppTheme.brandEmerald),
                          );
                        }
                      } catch (e) {
                        setDialogState(() {
                          isSubmitting = false;
                          localError = e is ApiException ? e.message : 'Đổi mật khẩu thất bại.';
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
        content: const Text('Bạn có chắc chắn muốn đăng xuất khỏi phiên làm việc này không?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Hủy'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppTheme.brandDanger),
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
      badgeBg = const Color(0xFFD1FAE5);
      badgeTextColor = const Color(0xFF047857);
    } else if (user.role == 'staff') {
      greeting = 'Xin chào, Cán bộ';
      badgeLabel = '★ Điều độ & Vận hành';
      badgeBg = const Color(0xFFFEF3C7);
      badgeTextColor = const Color(0xFFD97706);
    } else if (user.role == 'fleet') {
      greeting = 'Xin chào, Bác tài';
      badgeLabel = '★ Nhà xe / Đội xe';
      badgeBg = const Color(0xFFDBEAFE);
      badgeTextColor = const Color(0xFF1D4ED8);
    } else {
      greeting = 'Xin chào, Quản trị viên';
      badgeLabel = '★ Toàn quyền Admin';
      badgeBg = const Color(0xFFF3E8FF);
      badgeTextColor = const Color(0xFF7E22CE);
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: const [
          BoxShadow(color: Color(0x06000000), blurRadius: 8, offset: Offset(0, 2)),
        ],
      ),
      child: Row(
        children: [
          Stack(
            children: [
              CircleAvatar(
                radius: 24,
                backgroundColor: AppTheme.brandPrimary.withAlpha(20),
                child: Text(
                  user.name.isNotEmpty ? user.name.substring(0, 1).toUpperCase() : 'U',
                  style: const TextStyle(color: AppTheme.brandPrimary, fontSize: 18, fontWeight: FontWeight.bold),
                ),
              ),
              Positioned(
                bottom: 0,
                right: 0,
                child: Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(
                    color: const Color(0xFF10B981),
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
                      style: const TextStyle(fontSize: 11, color: AppTheme.textMuted, fontWeight: FontWeight.w500),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1.5),
                      decoration: BoxDecoration(
                        color: badgeBg,
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: Text(
                        badgeLabel,
                        style: TextStyle(color: badgeTextColor, fontSize: 9.5, fontWeight: FontWeight.bold),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  user.name,
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: AppTheme.darkSlate),
                ),
                Text(
                  user.email,
                  style: const TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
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
              style: const TextStyle(color: AppTheme.brandPrimary, fontSize: 10, fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLinkedFleetSection() {
    final primaryWallet = _wallets.isNotEmpty ? _wallets.first : null;
    final lowBalance = primaryWallet != null &&
        !primaryWallet.isPostpaid &&
        primaryWallet.availableBalance < primaryWallet.minThreshold;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: const [
          BoxShadow(color: Color(0x06000000), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.directions_bus_rounded, color: AppTheme.brandPrimary, size: 20),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Phương tiện liên kết (${_vehicles.length} xe)',
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13.5, color: AppTheme.darkSlate),
                ),
              ),
              InkWell(
                onTap: () {
                  if (primaryWallet != null) {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => VetcCardScreen(
                          isAuthenticated: true,
                          walletId: primaryWallet.id,
                          onBalanceUpdated: _loadWallets,
                        ),
                      ),
                    );
                  } else {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('Chưa có ví VETC liên kết.')),
                    );
                  }
                },
                child: const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                  child: Text('Quản lý', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.brandPrimary)),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          if (_isLoadingWallets && _vehicles.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 12),
              child: Center(child: SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))),
            )
          else if (_vehicles.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text(
                'Chưa có phương tiện liên kết hoặc dữ liệu đang đồng bộ.',
                style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
              ),
            )
          else
            ..._vehicles.take(5).map((v) {
              final hasTag = v.rfidTag != null && v.rfidTag!.epcCode.isNotEmpty;
              final isWarn = !v.isActive || lowBalance || !hasTag;
              final statusText = !v.isActive
                  ? 'Đang tạm khóa thẻ xe'
                  : (lowBalance
                      ? 'Cần nạp thêm tiền ví VETC'
                      : (hasTag ? 'RFID: ${v.rfidTag!.epcCode}' : 'Chưa gắn thẻ RFID'));
              return Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                decoration: BoxDecoration(
                  color: isWarn ? const Color(0xFFFFFBEB) : const Color(0xFFF8FAFC),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: isWarn ? const Color(0xFFFDE68A) : const Color(0xFFE2E8F0),
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(6),
                        border: Border.all(color: Colors.black26),
                      ),
                      child: Text(
                        v.plateNumber,
                        style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, letterSpacing: 0.5),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            v.vehicleType.isNotEmpty ? v.vehicleType : v.operatorName,
                            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: AppTheme.darkSlate),
                          ),
                          Text(
                            statusText,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 10.5,
                              fontWeight: isWarn ? FontWeight.w700 : FontWeight.w500,
                              color: isWarn ? const Color(0xFFD97706) : const Color(0xFF059669),
                            ),
                          ),
                        ],
                      ),
                    ),
                    Icon(
                      isWarn ? Icons.warning_amber_rounded : Icons.check_circle_outline_rounded,
                      color: isWarn ? const Color(0xFFD97706) : const Color(0xFF059669),
                      size: 18,
                    ),
                  ],
                ),
              );
            }),
        ],
      ),
    );
  }

  Widget _buildActiveParkingCard() {
    final activeMatches = _sessions.where((s) => s.isActive);
    final FleetSession? currentSession = activeMatches.isNotEmpty
        ? activeMatches.first
        : (_sessions.isNotEmpty ? _sessions.first : null);
    final primaryWalletCode = _wallets.isNotEmpty ? _wallets.first.walletCode : '--';

    if (currentSession == null) {
      return Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: const Color(0xFFE2E8F0)),
        ),
        child: Row(
          children: [
            const Icon(Icons.local_parking_outlined, color: AppTheme.brandPrimary, size: 22),
            const SizedBox(width: 10),
            const Expanded(
              child: Text(
                'Hiện chưa có lượt xe đang đỗ hoặc lịch sử gần đây.',
                style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
              ),
            ),
            TextButton(
              onPressed: _loadWallets,
              child: const Text('Làm mới', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      );
    }

    final session = currentSession;
    final durationLabel = session.durationMinutes != null ? ' • ${session.durationMinutes} phút' : '';

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE2E8F0)),
        boxShadow: const [
          BoxShadow(color: Color(0x060B1C30), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Row(
                  children: [
                    Container(
                      width: 8,
                      height: 8,
                      decoration: BoxDecoration(
                        color: session.isActive ? const Color(0xFF10B981) : Colors.blueGrey,
                        shape: BoxShape.circle,
                      ),
                    ),
                    const SizedBox(width: 6),
                    Flexible(
                      child: Text(
                        session.isActive ? 'Phương tiện đang đỗ trong bến' : 'Phiên ra/vào bến gần nhất',
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: Color(0xFF1E293B),
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: const Color(0xFFECFDF5),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  session.lane.toUpperCase(),
                  style: const TextStyle(
                    color: Color(0xFF047857),
                    fontSize: 10,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      session.plateNumber,
                      style: const TextStyle(
                        color: Color(0xFF006C53),
                        fontWeight: FontWeight.w900,
                        fontSize: 17,
                        letterSpacing: 0.5,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      'Bến xe Phía Nam • Vào: ${session.entryTimeFormatted ?? "--"}$durationLabel',
                      style: TextStyle(color: Colors.grey.shade600, fontSize: 11),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  const Text('Phí lưu bến', style: TextStyle(color: Color(0xFF94A3B8), fontSize: 10.5)),
                  Text(
                    '${CurrencyFormatter.formatVnd(session.parkingFee.round()).replaceAll(' VNĐ', '')} đ',
                    style: const TextStyle(
                      color: Color(0xFFE11D48),
                      fontSize: 14,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.only(top: 8),
            decoration: const BoxDecoration(
              border: Border(top: BorderSide(color: Color(0xFFF1F5F9))),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Row(
                    children: [
                      const Icon(Icons.check_circle_rounded, size: 15, color: Color(0xFF10B981)),
                      const SizedBox(width: 5),
                      Flexible(
                        child: Text(
                          session.paymentStatus == 'paid' ? 'Đã quyết toán VETC' : 'Đối soát: ${session.fusionStatus.toUpperCase()}',
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            color: Color(0xFF059669),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 6),
                InkWell(
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => ParkingSessionDetailScreen(
                          session: session,
                          walletCode: primaryWalletCode,
                        ),
                      ),
                    );
                  },
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        'Chi tiết & ANPR',
                        style: TextStyle(
                          fontSize: 11.5,
                          fontWeight: FontWeight.bold,
                          color: Color(0xFF12A480),
                        ),
                      ),
                      Icon(Icons.chevron_right, size: 16, color: Color(0xFF12A480)),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildVetcFleetSection() {
    if (_isLoadingWallets && _wallets.isEmpty) {
      return const Padding(
        padding: EdgeInsets.all(24),
        child: Center(child: CircularProgressIndicator(color: AppTheme.brandPrimary)),
      );
    }

    if (_walletError != null) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Text(_walletError!, style: const TextStyle(color: AppTheme.brandDanger)),
        ),
      );
    }

    if (_wallets.isEmpty) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Text('Tài khoản này chưa được gán Ví VETC trực tiếp. Vui lòng dùng tra cứu nhanh bên dưới.'),
        ),
      );
    }

    final primaryWallet = _wallets.first;

    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF004D3C), Color(0xFF006C53), Color(0xFF12A480)],
          begin: Alignment.bottomLeft,
          end: Alignment.topRight,
        ),
        borderRadius: BorderRadius.circular(22),
        boxShadow: const [
          BoxShadow(
            color: Color(0x33006C53),
            blurRadius: 16,
            offset: Offset(0, 8),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: InkWell(
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => VetcCardScreen(
                          isAuthenticated: true,
                          walletId: primaryWallet.id,
                          onBalanceUpdated: _loadWallets,
                        ),
                      ),
                    );
                  },
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: const Color(0xFFFBBF24),
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: const Text(
                          'SMART PASS',
                          style: TextStyle(color: Color(0xFF451A03), fontSize: 9.5, fontWeight: FontWeight.w900, letterSpacing: 0.5),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          primaryWallet.operatorName,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 13),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              IconButton(
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints(),
                icon: Icon(
                  _showBalance ? Icons.visibility_outlined : Icons.visibility_off_outlined,
                  color: Colors.white70,
                  size: 20,
                ),
                onPressed: () => setState(() => _showBalance = !_showBalance),
              ),
            ],
          ),
          const SizedBox(height: 12),
          // SIM chip & Contactless wave icon
          Row(
            children: [
              Container(
                width: 36,
                height: 26,
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [Color(0xFFFFD700), Color(0xFFF59E0B), Color(0xFFD97706)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(5),
                  border: Border.all(color: const Color(0xFFB45309), width: 0.8),
                ),
                child: Center(
                  child: Container(
                    width: 24,
                    height: 16,
                    decoration: BoxDecoration(
                      border: Border.all(color: const Color(0xFF78350F), width: 0.6),
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              const Icon(Icons.contactless_outlined, color: Colors.white70, size: 20),
            ],
          ),
          const SizedBox(height: 12),
          const Text('SỐ DƯ KHẢ DỤNG VÍ VETC', style: TextStyle(color: Colors.white60, fontSize: 10, letterSpacing: 0.8)),
          const SizedBox(height: 2),
          Text(
            _showBalance ? CurrencyFormatter.formatVnd(primaryWallet.availableBalance) : '•••••••• đ',
            style: const TextStyle(color: Colors.white, fontSize: 26, fontWeight: FontWeight.w900, letterSpacing: 1),
          ),
          const SizedBox(height: 4),
          Text(
            'Mã ví: ${primaryWallet.walletCode} • ${primaryWallet.isPostpaid ? "Công nợ B2B" : "Trả trước"} • ${primaryWallet.vehicleCount} phương tiện',
            style: const TextStyle(color: Colors.white70, fontSize: 11),
          ),
          const SizedBox(height: 16),

          // Quick actions row on VETC card
          Row(
            children: [
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFFFBBF24),
                    foregroundColor: const Color(0xFF451A03),
                    padding: const EdgeInsets.symmetric(vertical: 11),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    elevation: 2,
                  ),
                  onPressed: () {
                    showVietQrTopupSheet(
                      context: context,
                      wallet: primaryWallet,
                      isAuthenticated: true,
                      onTopupCompleted: _loadWallets,
                    );
                  },
                  icon: const Icon(Icons.qr_code_2_rounded, size: 18),
                  label: const Text('Nạp VietQR', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800)),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.white.withAlpha(45),
                    foregroundColor: Colors.white,
                    elevation: 0,
                    padding: const EdgeInsets.symmetric(vertical: 11),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                      side: const BorderSide(color: Colors.white38),
                    ),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => VetcCardScreen(
                          isAuthenticated: true,
                          walletId: primaryWallet.id,
                          onBalanceUpdated: _loadWallets,
                        ),
                      ),
                    );
                  },
                  icon: const Icon(Icons.fullscreen_rounded, size: 18),
                  label: const Text('Mã QR qua trạm', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildQuickToolsGrid() {
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          _buildQuickToolItem(
            icon: Icons.account_balance_wallet,
            color: const Color(0xFF10B981),
            bgColor: const Color(0xFFECFDF5),
            label: 'Nạp ví',
            onTap: () {
              if (_wallets.isNotEmpty) {
                showVietQrTopupSheet(
                  context: context,
                  wallet: _wallets.first,
                  isAuthenticated: true,
                  onTopupCompleted: _loadWallets,
                );
              } else {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Vui lòng chọn ví cần nạp')),
                );
              }
            },
          ),
          const SizedBox(width: 8),
          _buildQuickToolItem(
            icon: Icons.qr_code_scanner,
            color: const Color(0xFF3B82F6),
            bgColor: const Color(0xFFEFF6FF),
            label: 'Quét cổng',
            onTap: () {
              if (_wallets.isNotEmpty) {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => VetcCardScreen(
                      isAuthenticated: true,
                      walletId: _wallets.first.id,
                      onBalanceUpdated: _loadWallets,
                    ),
                  ),
                );
              }
            },
          ),
          const SizedBox(width: 8),
          _buildQuickToolItem(
            icon: Icons.history,
            color: const Color(0xFF8B5CF6),
            bgColor: const Color(0xFFF5F3FF),
            label: 'Lịch sử bến',
            onTap: () => _navigateToTab('Lịch sử'),
          ),
          const SizedBox(width: 8),
          _buildQuickToolItem(
            icon: Icons.directions_bus,
            color: const Color(0xFFF59E0B),
            bgColor: const Color(0xFFFFFBEB),
            label: 'Đội xe',
            onTap: () {
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Đội xe gồm 3 xe đã liên kết hoạt động tốt!')),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildQuickToolItem({
    required IconData icon,
    required Color color,
    required Color bgColor,
    required String label,
    required VoidCallback onTap,
  }) {
    return Expanded(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 4),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: AppTheme.cardBorder),
            boxShadow: const [
              BoxShadow(color: Color(0x06000000), blurRadius: 4, offset: Offset(0, 1)),
            ],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: bgColor,
                  shape: BoxShape.circle,
                ),
                child: Icon(icon, color: color, size: 20),
              ),
              const SizedBox(height: 6),
              Text(
                label,
                style: const TextStyle(
                  fontSize: 11,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.darkSlate,
                ),
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildStaffOpsCard(BuildContext context, AuthUser user) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.brandAmber.withAlpha(120)),
        boxShadow: const [
          BoxShadow(color: Color(0x06000000), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppTheme.brandAmber.withAlpha(30),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(Icons.engineering_outlined, color: AppTheme.brandAmber, size: 24),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Bảng Tác Nghiệp Hiện Trường (${user.roleLabel})',
                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15, color: AppTheme.darkSlate),
                    ),
                    const Text('Chốt điện nước OCR • Mở Barie khẩn • Lập biên bản', style: TextStyle(fontSize: 11.5, color: AppTheme.textMuted)),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          SizedBox(
            width: double.infinity,
            height: 44,
            child: FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: AppTheme.brandAmber,
                foregroundColor: Colors.black87,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
              onPressed: () => _navigateToTab('Vận hành'),
              icon: const Icon(Icons.dashboard_outlined, size: 18),
              label: const Text('MỞ BẢN ĐIỀU KHIỂN TÁC NGHIỆP', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w800)),
            ),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 4),
                    side: const BorderSide(color: AppTheme.cardBorder),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const StaffKioskDirectoryScreen()),
                    );
                  },
                  icon: const Icon(Icons.storefront_outlined, size: 15, color: Color(0xFF0284C7)),
                  label: const Text('Mặt Bằng', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.darkSlate)),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 4),
                    side: const BorderSide(color: AppTheme.cardBorder),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const UtilityRecordingScreen()),
                    );
                  },
                  icon: const Icon(Icons.speed, size: 15, color: AppTheme.brandAmber),
                  label: const Text('Điện Nước', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.darkSlate)),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 4),
                    side: const BorderSide(color: AppTheme.cardBorder),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const GateEmergencyScreen()),
                    );
                  },
                  icon: const Icon(Icons.sensors, size: 15, color: Color(0xFF3B82F6)),
                  label: const Text('Cổng Barie', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.darkSlate)),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildMerchantCard(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.brandEmerald.withAlpha(120)),
        boxShadow: const [
          BoxShadow(color: Color(0x06000000), blurRadius: 6, offset: Offset(0, 2)),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppTheme.brandEmerald.withAlpha(30),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(Icons.storefront_outlined, color: AppTheme.brandEmerald, size: 24),
              ),
              const SizedBox(width: 12),
              const Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Quản Lý Kiosk Tiểu Thương',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15, color: AppTheme.darkSlate),
                    ),
                    Text('Mặt bằng thuê • Hóa đơn VAT • Điện nước kỳ này', style: TextStyle(fontSize: 11.5, color: AppTheme.textMuted)),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 11),
                    side: const BorderSide(color: AppTheme.cardBorder),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const InvoiceVatDetailScreen()),
                    );
                  },
                  icon: const Icon(Icons.receipt_long, size: 16, color: AppTheme.brandPrimary),
                  label: const Text('Xem Hóa Đơn VAT', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.darkSlate)),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: FilledButton.icon(
                  style: FilledButton.styleFrom(
                    backgroundColor: AppTheme.brandPrimary,
                    padding: const EdgeInsets.symmetric(vertical: 11),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  onPressed: () => _navigateToTab('Kiosk'),
                  icon: const Icon(Icons.arrow_forward, size: 16),
                  label: const Text('Vào Phân Hệ', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildQuickPublicLookupCard() {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: AppTheme.cardBorder),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Tra cứu nhanh Thẻ / Phương tiện khác',
              style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: AppTheme.darkSlate),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _quickLookupController,
                    textInputAction: TextInputAction.search,
                    onSubmitted: (_) => _openPublicLookup(),
                    decoration: InputDecoration(
                      hintText: 'Biển số (VD: 75B-018.92)...',
                      isDense: true,
                      suffixIcon: IconButton(
                        tooltip: 'Quét mã QR vé / thẻ xe',
                        icon: const Icon(Icons.qr_code_scanner, color: AppTheme.brandPrimary, size: 20),
                        onPressed: _scanVehicleOrTicketQr,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: AppTheme.brandPrimary,
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                  ),
                  onPressed: _isLookupLoading ? null : _openPublicLookup,
                  child: _isLookupLoading
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                        )
                      : const Text('Tra cứu'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _NavTabItem {
  final String label;
  final BottomNavigationBarItem barItem;
  final Widget screen;

  const _NavTabItem({
    required this.label,
    required this.barItem,
    required this.screen,
  });
}
