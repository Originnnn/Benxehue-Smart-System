import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/config/env_config.dart';
import '../../../core/navigation/navigation_badge_provider.dart';
import '../../../core/network/api_client.dart';
import '../../../core/scanner/qr_scanner_screen.dart';
import '../../../core/network/server_settings_sheet.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/enum_labels.dart';
import '../../merchant/merchant.dart';
import '../../staff_ops/staff_ops.dart';
import '../../vetc_portal/data/vetc_repository.dart';
import '../../vetc_portal/domain/vetc_models.dart';
import '../../vetc_portal/presentation/admin_fleet_wallets_screen.dart';
import '../../vetc_portal/presentation/notifications_center_screen.dart';
import '../../vetc_portal/presentation/parking_session_detail_screen.dart';
import '../../vetc_portal/presentation/vetc_card_screen.dart';
import '../../vetc_portal/presentation/vietqr_topup_sheet.dart';
import '../application/auth_controller.dart';
import '../domain/auth_models.dart';
part 'authenticated_home_fleet_sections.dart';
part 'authenticated_home_profile_sections.dart';

/// Main workspace shown after account sign-in.
/// Aligned with Stitch Screen 2 (VETC & Fleet Dashboard).
class AuthenticatedHomeScreen extends ConsumerStatefulWidget {
  const AuthenticatedHomeScreen({super.key, required this.session});

  final AuthSession session;

  @override
  ConsumerState<AuthenticatedHomeScreen> createState() =>
      _AuthenticatedHomeScreenState();
}

class _AuthenticatedHomeScreenState
    extends ConsumerState<AuthenticatedHomeScreen> {
  final TextEditingController _quickLookupController = TextEditingController();
  List<VetcWallet> _wallets = const [];
  List<VetcVehicle> _vehicles = const [];
  List<FleetSession> _sessions = const [];
  bool _isLoadingWallets = false;
  bool _isLookupLoading = false;
  bool _showBalance = true;
  int _currentBottomTab = 0;
  String? _walletError;

  bool get _canLoadFleetWallets =>
      widget.session.capabilities.canManageFleetWallets &&
      widget.session.capabilities.canTopupFleetWallets;

  void _updateStateFromPart(VoidCallback fn) {
    if (mounted) setState(fn);
  }

  @override
  void initState() {
    super.initState();
    _wallets = widget.session.linkedWallets;
    if (_canLoadFleetWallets) {
      Future.microtask(_loadWallets);
    }
    if (widget.session.capabilities.canAccessMerchant) {
      Future.microtask(
        () =>
            ref.read(navigationBadgeProvider.notifier).refreshMerchantBadges(),
      );
    }
  }

  @override
  void didUpdateWidget(covariant AuthenticatedHomeScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.session.user.id != widget.session.user.id ||
        oldWidget.session.linkedWallets.length !=
            widget.session.linkedWallets.length) {
      setState(() {
        _wallets = widget.session.linkedWallets;
      });
      if (_canLoadFleetWallets) {
        Future.microtask(_loadWallets);
      }
      if (widget.session.capabilities.canAccessMerchant) {
        Future.microtask(
          () => ref
              .read(navigationBadgeProvider.notifier)
              .refreshMerchantBadges(),
        );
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
        _walletError = e is ApiException
            ? e.message
            : 'Không tải được danh sách Ví VETC.';
      });
    }
  }

  Future<void> _scanVehicleOrTicketQr() async {
    HapticFeedback.selectionClick();
    final raw = await QrScannerScreen.scan(
      context,
      title: 'Quét Thẻ Xe / Vé Khách',
      instruction:
          'Căn chỉnh mã QR vé xe hoặc thẻ RFID/VETC vào giữa khung hình',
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
        const SnackBar(
          content: Text('Nhập tối thiểu 3 ký tự (biển số hoặc mã ví).'),
        ),
      );
      return;
    }

    setState(() => _isLookupLoading = true);
    try {
      final bundle = await ref
          .read(vetcRepositoryProvider)
          .lookupPublic(keyword);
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
        SnackBar(
          content: Text(
            e is ApiException ? e.message : 'Không tìm thấy Ví VETC.',
          ),
        ),
      );
    }
  }

  void _navigateToTab(String label) {
    final navTabs = _buildNavTabs(
      widget.session.capabilities,
      ref.read(navigationBadgeProvider),
    );
    final targetIndex = navTabs.indexWhere((t) => t.label == label);
    if (targetIndex != -1 && mounted) {
      setState(() => _currentBottomTab = targetIndex);
    }
  }

  List<_NavTabItem> _buildNavTabs(
    AuthCapabilities caps,
    NavigationBadgeState badgeState,
  ) {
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
              label: Text(
                '${badgeState.merchantPendingCount}',
                style: AppTheme.tabularNums(const TextStyle(fontSize: 9)),
              ),
              backgroundColor: AppTheme.dangerText,
              child: const Icon(Icons.storefront_outlined),
            ),
            activeIcon: Badge(
              isLabelVisible: badgeState.merchantPendingCount > 0,
              label: Text(
                '${badgeState.merchantPendingCount}',
                style: AppTheme.tabularNums(const TextStyle(fontSize: 9)),
              ),
              backgroundColor: AppTheme.dangerText,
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
              label: Text(
                '${badgeState.staffOpsPendingCount}',
                style: AppTheme.tabularNums(const TextStyle(fontSize: 9)),
              ),
              backgroundColor: AppTheme.brandAmber,
              textColor: AppTheme.darkSlate,
              child: const Icon(Icons.engineering_outlined),
            ),
            activeIcon: Badge(
              isLabelVisible: badgeState.staffOpsPendingCount > 0,
              label: Text(
                '${badgeState.staffOpsPendingCount}',
                style: AppTheme.tabularNums(const TextStyle(fontSize: 9)),
              ),
              backgroundColor: AppTheme.brandAmber,
              textColor: AppTheme.darkSlate,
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
            label: Text(
              '${badgeState.unreadNotificationsCount}',
              style: AppTheme.tabularNums(const TextStyle(fontSize: 9)),
            ),
            backgroundColor: AppTheme.dangerText,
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
          unselectedItemColor: AppTheme.textMuted,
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

  Widget _buildHomeTab(
    BuildContext context,
    AuthUser user,
    AuthCapabilities caps,
    NavigationBadgeState badgeState,
  ) {
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text(
          'Bến xe Huế Portal',
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
        actions: [
          if (caps.canAccessVetcFleet)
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
              label: Text(
                '${badgeState.unreadNotificationsCount}',
                style: AppTheme.tabularNums(const TextStyle(fontSize: 9)),
              ),
              backgroundColor: AppTheme.dangerText,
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
            icon: const Icon(
              Icons.logout,
              color: AppTheme.dangerText,
              size: 22,
            ),
          ),
        ],
      ),
      body: RefreshIndicator(
        color: AppTheme.brandPrimary,
        onRefresh: _canLoadFleetWallets ? _loadWallets : () async {},
        child: ListView(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          children: [
            _buildProfileHeader(user),
            const SizedBox(height: 16),

            // Các phân hệ hiển thị theo capability do backend cấp (không so role thô).
            if (caps.canManageFleetWallets && caps.canTopupFleetWallets) ...[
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
            ] else if (caps.canManageFleetWallets) ...[
              _buildAdminFleetWalletManagementEntry(),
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

            // Tra cứu VETC chỉ dành cho vai trò có quyền truy cập phân hệ Fleet.
            if (caps.canAccessVetcFleet) ...[
              _buildQuickPublicLookupCard(),
              const SizedBox(height: 24),
            ] else
              const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildHistoryTab() {
    return const NotificationsCenterScreen();
  }

  Widget _buildAdminFleetWalletManagementEntry() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppTheme.radiusCard),
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: AppTheme.cardShadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(
                Icons.admin_panel_settings_outlined,
                color: AppTheme.brandPrimaryDark,
              ),
              SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Quản trị Ví VETC theo nhà xe',
                  style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          const Text(
            'Chọn nhà xe để xem ví. Tài khoản quản trị chỉ được xem, không tạo QR nạp tiền thay nhà xe.',
            style: TextStyle(fontSize: 12, color: AppTheme.slate600),
          ),
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const AdminFleetWalletsScreen(),
                  ),
                );
              },
              icon: const Icon(Icons.format_list_bulleted),
              label: const Text('Chọn nhà xe / ví để xem'),
            ),
          ),
        ],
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
        boxShadow: AppTheme.cardShadow,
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
                  borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                ),
                child: const Icon(
                  Icons.engineering_outlined,
                  color: AppTheme.warningText,
                  size: 24,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Bảng Tác Nghiệp Hiện Trường (${user.roleLabel})',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 15,
                        color: AppTheme.darkSlate,
                      ),
                    ),
                    const Text(
                      'Chốt điện nước • Mở Barie khẩn • Lập biên bản',
                      style: TextStyle(
                        fontSize: 11.5,
                        color: AppTheme.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          SizedBox(
            width: double.infinity,
            height: 48,
            child: FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: AppTheme.brandAmber,
                foregroundColor: Colors.black87,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              onPressed: () => _navigateToTab('Vận hành'),
              icon: const Icon(Icons.dashboard_outlined, size: 18),
              label: const Text(
                'MỞ BẢN ĐIỀU KHIỂN TÁC NGHIỆP',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w800),
              ),
            ),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(
                      vertical: 9,
                      horizontal: 4,
                    ),
                    minimumSize: const Size(0, 48),
                    side: const BorderSide(color: AppTheme.cardBorder),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const StaffKioskDirectoryScreen(),
                      ),
                    );
                  },
                  icon: Icon(
                    Icons.storefront_outlined,
                    size: 15,
                    color: AppTheme.brandPrimary,
                  ),
                  label: const Text(
                    'Mặt Bằng',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.darkSlate,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(
                      vertical: 9,
                      horizontal: 4,
                    ),
                    minimumSize: const Size(0, 48),
                    side: const BorderSide(color: AppTheme.cardBorder),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const UtilityRecordingScreen(),
                      ),
                    );
                  },
                  icon: const Icon(
                    Icons.speed,
                    size: 15,
                    color: AppTheme.warningText,
                  ),
                  label: const Text(
                    'Điện Nước',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.darkSlate,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(
                      vertical: 9,
                      horizontal: 4,
                    ),
                    minimumSize: const Size(0, 48),
                    side: const BorderSide(color: AppTheme.cardBorder),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const GateEmergencyScreen(),
                      ),
                    );
                  },
                  icon: Icon(
                    Icons.sensors,
                    size: 15,
                    color: AppTheme.brandPrimary,
                  ),
                  label: const Text(
                    'Cổng Barie',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.darkSlate,
                    ),
                  ),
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
        boxShadow: AppTheme.cardShadow,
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
                  borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                ),
                child: const Icon(
                  Icons.storefront_outlined,
                  color: AppTheme.brandEmerald,
                  size: 24,
                ),
              ),
              const SizedBox(width: 12),
              const Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Quản Lý Kiosk Tiểu Thương',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 15,
                        color: AppTheme.darkSlate,
                      ),
                    ),
                    Text(
                      'Mặt bằng thuê • Hóa đơn VAT • Điện nước kỳ này',
                      style: TextStyle(
                        fontSize: 11.5,
                        color: AppTheme.textMuted,
                      ),
                    ),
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
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                  ),
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const InvoiceVatDetailScreen(),
                      ),
                    );
                  },
                  icon: const Icon(
                    Icons.receipt_long,
                    size: 16,
                    color: AppTheme.brandPrimary,
                  ),
                  label: const Text(
                    'Xem Hóa Đơn VAT',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.darkSlate,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: FilledButton.icon(
                  style: FilledButton.styleFrom(
                    backgroundColor: AppTheme.brandPrimary,
                    padding: const EdgeInsets.symmetric(vertical: 11),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(
                        AppTheme.radiusMedium,
                      ),
                    ),
                  ),
                  onPressed: () => _navigateToTab('Kiosk'),
                  icon: const Icon(Icons.arrow_forward, size: 16),
                  label: const Text(
                    'Vào Phân Hệ',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
                  ),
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
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: AppTheme.darkSlate,
              ),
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
                        icon: const Icon(
                          Icons.qr_code_scanner,
                          color: AppTheme.brandPrimary,
                          size: 20,
                        ),
                        onPressed: _scanVehicleOrTicketQr,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: AppTheme.brandPrimary,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 14,
                    ),
                  ),
                  onPressed: _isLookupLoading ? null : _openPublicLookup,
                  child: _isLookupLoading
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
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
