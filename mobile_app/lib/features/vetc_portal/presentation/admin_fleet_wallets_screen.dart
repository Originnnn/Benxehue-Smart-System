import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/vetc_repository.dart';
import '../domain/vetc_models.dart';
import 'vetc_card_screen.dart';

/// Danh sách ví VETC cho admin: chọn nhà xe trước khi xem, không tự lấy ví đầu tiên
/// làm ví cá nhân. Admin chỉ xem, không tạo QR nạp tiền.
class AdminFleetWalletsScreen extends ConsumerStatefulWidget {
  const AdminFleetWalletsScreen({super.key});

  @override
  ConsumerState<AdminFleetWalletsScreen> createState() =>
      _AdminFleetWalletsScreenState();
}

class _AdminFleetWalletsScreenState
    extends ConsumerState<AdminFleetWalletsScreen> {
  List<VetcWallet>? _wallets;
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadWallets);
  }

  Future<void> _loadWallets() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final wallets = await ref
          .read(vetcRepositoryProvider)
          .fetchFleetWallets();
      if (!mounted) return;
      setState(() {
        _wallets = wallets;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = e.toString();
      });
    }
  }

  Future<void> _openWallet(VetcWallet wallet) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => VetcCardScreen(
          isAuthenticated: true,
          walletId: wallet.id,
          onBalanceUpdated: _loadWallets,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Quản trị Ví VETC'),
        actions: [
          IconButton(
            tooltip: 'Làm mới danh sách ví',
            onPressed: _isLoading ? null : _loadWallets,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_isLoading && _wallets == null) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.error_outline,
                size: 48,
                color: AppTheme.dangerText,
              ),
              const SizedBox(height: 12),
              Text(
                'Không tải được danh sách ví VETC: $_errorMessage',
                textAlign: TextAlign.center,
                style: const TextStyle(color: AppTheme.dangerText),
              ),
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: _loadWallets,
                icon: const Icon(Icons.refresh),
                label: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      );
    }
    final wallets = _wallets ?? const <VetcWallet>[];
    if (wallets.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text('Chưa có ví VETC nào trong hệ thống.'),
        ),
      );
    }
    return RefreshIndicator(
      color: AppTheme.brandPrimary,
      onRefresh: _loadWallets,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            margin: const EdgeInsets.only(bottom: 12),
            decoration: BoxDecoration(
              color: AppTheme.brandPrimaryLight,
              borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              border: Border.all(color: AppTheme.brandPrimary.withAlpha(80)),
            ),
            child: const Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.admin_panel_settings_outlined,
                  color: AppTheme.brandPrimaryDark,
                ),
                SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Chế độ quản trị: chọn một nhà xe để xem ví. Admin chỉ xem, không tạo QR nạp tiền thay nhà xe.',
                    style: TextStyle(
                      fontSize: 12,
                      color: AppTheme.brandPrimaryDark,
                    ),
                  ),
                ),
              ],
            ),
          ),
          for (final wallet in wallets)
            Card(
              margin: const EdgeInsets.only(bottom: 10),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              ),
              child: InkWell(
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                onTap: () => _openWallet(wallet),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    children: [
                      const CircleAvatar(
                        backgroundColor: AppTheme.brandPrimaryLight,
                        child: Icon(
                          Icons.account_balance_wallet_outlined,
                          color: AppTheme.brandPrimary,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              wallet.operatorName.isEmpty
                                  ? 'Nhà xe chưa đặt tên'
                                  : wallet.operatorName,
                              style: const TextStyle(
                                fontWeight: FontWeight.w800,
                                fontSize: 14,
                              ),
                            ),
                            const SizedBox(height: 3),
                            Text(
                              'Mã ví: ${wallet.walletCode}',
                              style: const TextStyle(
                                fontSize: 12,
                                color: AppTheme.slate600,
                              ),
                            ),
                            Text(
                              'Chủ ví: ${wallet.ownerName?.isNotEmpty == true ? wallet.ownerName : 'Chưa rõ'}',
                              style: const TextStyle(
                                fontSize: 12,
                                color: AppTheme.slate600,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              CurrencyFormatter.formatVnd(wallet.balance),
                              style: AppTheme.tabularNums(
                                const TextStyle(
                                  fontWeight: FontWeight.bold,
                                  color: AppTheme.brandPrimaryDark,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      const Icon(Icons.chevron_right),
                    ],
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
