import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/config/env_config.dart';
import '../../../core/network/api_client.dart';
import '../../../core/network/server_settings_sheet.dart';
import '../../../core/theme/app_theme.dart';
import '../../vetc_portal/data/vetc_repository.dart';
import '../../vetc_portal/domain/vetc_models.dart';
import '../../vetc_portal/presentation/vetc_card_screen.dart';
import '../application/auth_controller.dart';

/// Entry screen providing both passwordless VETC lookup and Sanctum account sign-in.
/// Aligned with Stitch Screen 1 (Welcome & Multi-role Login).
class WelcomeScreen extends ConsumerStatefulWidget {
  const WelcomeScreen({super.key});

  @override
  ConsumerState<WelcomeScreen> createState() => _WelcomeScreenState();
}

class _WelcomeScreenState extends ConsumerState<WelcomeScreen> {
  final TextEditingController _lookupController = TextEditingController();
  final TextEditingController _identifierController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();

  bool _isLookupLoading = false;
  bool _obscurePassword = true;
  String? _lookupError;
  int _selectedRoleTab = 0; // 0: VETC Fleet, 1: Merchant, 2: Staff Ops

  List<VetcPreset> _presets = const [
    VetcPreset(walletCode: 'VETC_FUTA_01', operatorName: 'Phương Trang FUTA', samplePlate: '75B01234', billingType: 'postpaid'),
    VetcPreset(walletCode: 'VETC_TQD_02', operatorName: 'Tân Quang Dũng', samplePlate: '43A99211', billingType: 'prepaid'),
    VetcPreset(walletCode: 'VETC_HTX_03', operatorName: 'HTX Vận tải Huế', samplePlate: '75E00345', billingType: 'postpaid'),
  ];

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadPresets);
  }

  @override
  void dispose() {
    _lookupController.dispose();
    _identifierController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _loadPresets() async {
    try {
      final fetched = await ref.read(vetcRepositoryProvider).fetchPresets();
      if (!mounted || fetched.isEmpty) return;
      setState(() => _presets = fetched);
    } catch (_) {
      // Keep built-in fallback chips cleanly if server is offline during launch.
    }
  }

  Future<void> _performPublicLookup([String? presetKeyword]) async {
    final keyword = (presetKeyword ?? _lookupController.text).trim();
    if (keyword.length < 3) {
      setState(() => _lookupError = 'Vui lòng nhập tối thiểu 3 ký tự (Biển số hoặc Mã ví).');
      return;
    }

    _lookupController.text = keyword;
    setState(() {
      _isLookupLoading = true;
      _lookupError = null;
    });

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
      setState(() {
        _isLookupLoading = false;
        _lookupError = e is ApiException ? e.message : 'Không tra cứu được thông tin VETC.';
      });
    }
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

    await ref.read(authControllerProvider.notifier).login(
          identifier: identifier,
          password: password,
        );
  }

  void _applyRolePreset(int tabIndex) {
    setState(() {
      _selectedRoleTab = tabIndex;
    });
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
            _buildPublicLookupCard(),
            const SizedBox(height: 16),
            _buildLoginCard(authState),
            const SizedBox(height: 16),
            _buildHotlineCard(),
            const SizedBox(height: 20),
            Center(
              child: Text(
                'Bến Xe Huế © 2026 • Nền tảng Giao thông & Kiosk Điện tử',
                style: TextStyle(color: Colors.grey.shade500, fontSize: 11),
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
        color: const Color(0xFFECFDF5),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFA7F3D0)),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: AppTheme.brandEmerald.withAlpha(30),
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(Icons.phone_in_talk, color: Color(0xFF047857), size: 20),
          ),
          const SizedBox(width: 10),
          const Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Tổng đài hỗ trợ 24/7: 1900 8686',
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF065F46)),
                ),
                Text(
                  'Bến xe Phía Nam & Phía Bắc Huế',
                  style: TextStyle(fontSize: 11, color: Color(0xFF047857)),
                ),
              ],
            ),
          ),
          FilledButton.tonal(
            style: FilledButton.styleFrom(
              backgroundColor: Colors.white,
              foregroundColor: const Color(0xFF047857),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(8),
                side: const BorderSide(color: Color(0xFFA7F3D0)),
              ),
            ),
            onPressed: () {
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Đang kết nối tổng đài 1900 8686...')),
              );
            },
            child: const Text('Gọi', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12)),
          ),
        ],
      ),
    );
  }

  Widget _buildHeaderBanner() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Top status & language bar (Unboxed)
        Row(
          children: [
            Flexible(
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: const Color(0xFFECFDF5),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: const Color(0xFFA7F3D0)),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      width: 7,
                      height: 7,
                      decoration: const BoxDecoration(
                        color: Color(0xFF10B981),
                        shape: BoxShape.circle,
                      ),
                    ),
                    const SizedBox(width: 6),
                    const Flexible(
                      child: Text(
                        'Máy chủ Bến Xe: Trực tuyến',
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          color: Color(0xFF047857),
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(width: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3.5),
              decoration: BoxDecoration(
                color: const Color(0xFFF1F5F9),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Text(
                'VI | EN',
                style: TextStyle(
                  fontSize: 10.5,
                  fontWeight: FontWeight.w700,
                  color: Color(0xFF64748B),
                ),
              ),
            ),
            const SizedBox(width: 4),
            IconButton(
              visualDensity: VisualDensity.compact,
              padding: EdgeInsets.zero,
              constraints: const BoxConstraints(minWidth: 28, minHeight: 28),
              tooltip: 'Cấu hình máy chủ',
              icon: const Icon(Icons.settings_suggest_outlined, color: AppTheme.brandPrimary, size: 20),
              onPressed: () => ServerSettingsSheet.show(context),
            ),
          ],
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
                  colors: [AppTheme.brandPrimary, Color(0xFF12A480)],
                  begin: Alignment.bottomLeft,
                  end: Alignment.topRight,
                ),
                borderRadius: BorderRadius.circular(16),
                boxShadow: const [
                  BoxShadow(
                    color: Color(0x3312A480),
                    blurRadius: 10,
                    offset: Offset(0, 4),
                  ),
                ],
              ),
              child: const Icon(Icons.directions_bus_rounded, color: Colors.white, size: 26),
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
                            color: Color(0xFF0B1C30),
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                            letterSpacing: 0.2,
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1.5),
                        decoration: BoxDecoration(
                          color: const Color(0xFF12A480).withAlpha(35),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: const Text(
                          'VETC',
                          style: TextStyle(
                            color: Color(0xFF006C53),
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
                      color: Color(0xFF64748B),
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

  Widget _buildPublicLookupCard() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE2E8F0)),
        boxShadow: const [
          BoxShadow(
            color: Color(0x080B1C30),
            blurRadius: 6,
            offset: Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const Expanded(
                child: Row(
                  children: [
                    Icon(Icons.search_rounded, color: Color(0xFF12A480), size: 18),
                    SizedBox(width: 6),
                    Flexible(
                      child: Text(
                        'Tra cứu nhanh phí bến',
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: Color(0xFF1E293B),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: const Color(0xFFFFFBEB),
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(color: const Color(0xFFFDE68A)),
                ),
                child: const Text(
                  'Không cần login',
                  style: TextStyle(
                    color: Color(0xFFB45309),
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          // Search row
          Row(
            children: [
              Expanded(
                child: SizedBox(
                  height: 42,
                  child: TextField(
                    controller: _lookupController,
                    textInputAction: TextInputAction.search,
                    onSubmitted: (_) => _performPublicLookup(),
                    style: const TextStyle(fontSize: 12.5),
                    decoration: InputDecoration(
                      hintText: 'Biển số (VD: 75B-018.92) hoặc Ví',
                      hintStyle: TextStyle(color: Colors.grey.shade400, fontSize: 12),
                      filled: true,
                      fillColor: const Color(0xFFF8FAFC),
                      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: const BorderSide(color: Color(0xFFE2E8F0)),
                      ),
                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: const BorderSide(color: Color(0xFFE2E8F0)),
                      ),
                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: const BorderSide(color: Color(0xFF12A480)),
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              SizedBox(
                height: 42,
                child: FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: const Color(0xFF12A480),
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 14),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  ),
                  onPressed: _isLookupLoading ? null : () => _performPublicLookup(),
                  child: _isLookupLoading
                      ? const SizedBox(
                          width: 14,
                          height: 14,
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                        )
                      : const Text('Tra cứu', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12)),
                ),
              ),
            ],
          ),
          if (_lookupError != null) ...[
            const SizedBox(height: 6),
            Text(_lookupError!, style: const TextStyle(color: AppTheme.brandDanger, fontSize: 11)),
          ],
          const SizedBox(height: 8),
          // Suggestion chips
          Row(
            children: [
              const Text(
                'GỢI Ý:',
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w800,
                  color: Color(0xFF94A3B8),
                  letterSpacing: 0.5,
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      ..._presets.map((preset) {
                        final chipLabel = preset.samplePlate != null
                            ? '${preset.walletCode} (${preset.samplePlate})'
                            : preset.walletCode;
                        final chipKey = preset.samplePlate ?? preset.walletCode;
                        return Padding(
                          padding: const EdgeInsets.only(right: 6),
                          child: InkWell(
                            onTap: _isLookupLoading ? null : () => _performPublicLookup(chipKey),
                            borderRadius: BorderRadius.circular(6),
                            child: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                              decoration: BoxDecoration(
                                color: const Color(0xFFF1F5F9),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                chipLabel,
                                style: const TextStyle(
                                  fontSize: 10.5,
                                  fontWeight: FontWeight.w600,
                                  fontFamily: 'monospace',
                                  color: Color(0xFF334155),
                                ),
                              ),
                            ),
                          ),
                        );
                      }),
                      Padding(
                        padding: const EdgeInsets.only(right: 6),
                        child: InkWell(
                          onTap: _isLookupLoading ? null : () => _performPublicLookup('75B-018.92'),
                          borderRadius: BorderRadius.circular(6),
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                            decoration: BoxDecoration(
                              color: const Color(0xFFF1F5F9),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: const Text(
                              '75B-018.92',
                              style: TextStyle(
                                fontSize: 10.5,
                                fontWeight: FontWeight.w600,
                                fontFamily: 'monospace',
                                color: Color(0xFF334155),
                              ),
                            ),
                          ),
                        ),
                      ),
                      Padding(
                        padding: const EdgeInsets.only(right: 6),
                        child: InkWell(
                          onTap: _isLookupLoading ? null : () => _performPublicLookup('VETC_FUTA_01'),
                          borderRadius: BorderRadius.circular(6),
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                            decoration: BoxDecoration(
                              color: const Color(0xFFF1F5F9),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: const Text(
                              'Ví VETC',
                              style: TextStyle(
                                fontSize: 10.5,
                                fontWeight: FontWeight.w600,
                                fontFamily: 'monospace',
                                color: Color(0xFF334155),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          // Action button "Xem Thẻ VETC & Nạp VietQR"
          SizedBox(
            height: 38,
            child: OutlinedButton.icon(
              style: OutlinedButton.styleFrom(
                foregroundColor: const Color(0xFF006C53),
                side: const BorderSide(color: Color(0xFFA7F3D0)),
                backgroundColor: const Color(0xFFECFDF5),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
              onPressed: _isLookupLoading ? null : () => _performPublicLookup(),
              icon: const Icon(Icons.qr_code_2_rounded, size: 16, color: Color(0xFF006C53)),
              label: const Text(
                'Xem Thẻ VETC & Nạp VietQR',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
              ),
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
        // Role Selector Label & Segmented Container
        const Text(
          'CHỌN VAI TRÒ ĐĂNG NHẬP',
          style: TextStyle(
            fontSize: 11,
            fontWeight: FontWeight.w700,
            color: Color(0xFF64748B),
            letterSpacing: 0.6,
          ),
        ),
        const SizedBox(height: 6),
        Container(
          decoration: BoxDecoration(
            color: const Color(0xFFE2E8F0).withAlpha(160),
            borderRadius: BorderRadius.circular(12),
          ),
          padding: const EdgeInsets.all(3),
          child: Row(
            children: [
              _buildSegmentedTab(0, 'Tài xế / Khách', Icons.directions_bus_outlined),
              _buildSegmentedTab(1, 'Tiểu thương', Icons.storefront_outlined),
              _buildSegmentedTab(2, 'Vận hành', Icons.shield_outlined),
            ],
          ),
        ),
        const SizedBox(height: 12),

        // Login Card
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: const Color(0xFFE2E8F0)),
            boxShadow: const [
              BoxShadow(
                color: Color(0x080B1C30),
                blurRadius: 6,
                offset: Offset(0, 2),
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Username / Phone input
              const Text(
                'Tài khoản / SĐT',
                style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: Color(0xFF334155)),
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
                  hintStyle: TextStyle(color: Colors.grey.shade400, fontSize: 12),
                  filled: true,
                  fillColor: const Color(0xFFF8FAFC),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                  prefixIcon: const Icon(Icons.person_outline, size: 20, color: Color(0xFF94A3B8)),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: Color(0xFFE2E8F0)),
                  ),
                  enabledBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: Color(0xFFE2E8F0)),
                  ),
                  focusedBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: Color(0xFF12A480)),
                  ),
                  suffixIcon: _identifierController.text.isNotEmpty
                      ? IconButton(
                          icon: const Icon(Icons.clear, size: 18),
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
                style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: Color(0xFF334155)),
              ),
              const SizedBox(height: 4),
              TextField(
                key: const ValueKey('login_password_field'),
                controller: _passwordController,
                obscureText: _obscurePassword,
                onSubmitted: (_) => _performLogin(),
                onChanged: (_) => ref.read(authControllerProvider.notifier).clearError(),
                style: const TextStyle(fontSize: 13),
                decoration: InputDecoration(
                  hintText: 'Nhập mật khẩu',
                  hintStyle: TextStyle(color: Colors.grey.shade400, fontSize: 12),
                  filled: true,
                  fillColor: const Color(0xFFF8FAFC),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                  prefixIcon: const Icon(Icons.lock_outline, size: 20, color: Color(0xFF94A3B8)),
                  suffixIcon: IconButton(
                    onPressed: () => setState(() => _obscurePassword = !_obscurePassword),
                    icon: Icon(_obscurePassword ? Icons.visibility : Icons.visibility_off, size: 20, color: const Color(0xFF94A3B8)),
                  ),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: Color(0xFFE2E8F0)),
                  ),
                  enabledBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: Color(0xFFE2E8F0)),
                  ),
                  focusedBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: Color(0xFF12A480)),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              // Remember me & Forgot password
              Row(
                children: [
                  Expanded(
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        SizedBox(
                          width: 20,
                          height: 20,
                          child: Checkbox(
                            value: true,
                            onChanged: (_) {},
                            activeColor: const Color(0xFF12A480),
                            materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                          ),
                        ),
                        const SizedBox(width: 4),
                        const Flexible(
                          child: Text(
                            'Ghi nhớ đăng nhập',
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(fontSize: 11.5, color: Color(0xFF475569)),
                          ),
                        ),
                      ],
                    ),
                  ),
                  InkWell(
                    onTap: () {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Vui lòng liên hệ tổng đài 1900 8686 để cấp lại mật khẩu.')),
                      );
                    },
                    child: const Text(
                      'Quên mật khẩu?',
                      style: TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF12A480),
                      ),
                    ),
                  ),
                ],
              ),
              if (authState.errorMessage != null) ...[
                const SizedBox(height: 10),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppTheme.brandDanger.withAlpha(20),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.warning_amber_rounded, color: AppTheme.brandDanger, size: 18),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          authState.errorMessage!,
                          style: const TextStyle(color: AppTheme.brandDanger, fontSize: 12),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              if (EnvConfig.enableDevTools) ...[
                const SizedBox(height: 10),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  children: [
                    OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        minimumSize: Size.zero,
                        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      ),
                      onPressed: () {
                        _identifierController.text = 'futa@local.com';
                        _passwordController.text = 'password123';
                        setState(() {});
                      },
                      child: const Text('Điền Demo Nhà xe FUTA', style: TextStyle(fontSize: 11)),
                    ),
                    OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        minimumSize: Size.zero,
                        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      ),
                      onPressed: () {
                        _identifierController.text = 'staff01@local.com';
                        _passwordController.text = 'password123';
                        setState(() {});
                      },
                      child: const Text('Điền Demo Nhân viên', style: TextStyle(fontSize: 11)),
                    ),
                    OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        minimumSize: Size.zero,
                        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      ),
                      onPressed: () {
                        _identifierController.text = 'merchant01@local.com';
                        _passwordController.text = 'password123';
                        setState(() {});
                      },
                      child: const Text('Điền Demo Tiểu thương', style: TextStyle(fontSize: 11)),
                    ),
                  ],
                ),
              ],
              const SizedBox(height: 14),
              // Primary Login Button
              FilledButton(
                style: FilledButton.styleFrom(
                  backgroundColor: const Color(0xFF12A480),
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 13),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  elevation: 2,
                  shadowColor: const Color(0x3312A480),
                ),
                onPressed: authState.isLoading ? null : _performLogin,
                child: authState.isLoading
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                      )
                    : const Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text('Đăng nhập Sanctum', style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold)),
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

  Widget _buildSegmentedTab(int index, String label, IconData icon) {
    final isSelected = _selectedRoleTab == index;
    return Expanded(
      child: GestureDetector(
        onTap: () => _applyRolePreset(index),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 200),
          padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 2),
          decoration: BoxDecoration(
            color: isSelected ? Colors.white : Colors.transparent,
            borderRadius: BorderRadius.circular(10),
            boxShadow: isSelected
                ? const [
                    BoxShadow(color: Color(0x12000000), blurRadius: 4, offset: Offset(0, 1)),
                  ]
                : null,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                icon,
                size: 18,
                color: isSelected ? const Color(0xFF006C53) : const Color(0xFF64748B),
              ),
              const SizedBox(height: 2),
              Text(
                label,
                textAlign: TextAlign.center,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  color: isSelected ? const Color(0xFF006C53) : const Color(0xFF64748B),
                  fontWeight: isSelected ? FontWeight.w800 : FontWeight.w600,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
