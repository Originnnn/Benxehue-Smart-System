import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/utils/currency_formatter.dart';
import '../data/vetc_repository.dart';
import '../domain/vetc_models.dart';
import 'parking_session_detail_screen.dart';
import 'vietqr_topup_sheet.dart';
import 'widgets/vetc_card_widget.dart';

/// Displays the 3D VETC card, fleet vehicles, transactions, and gate passages.
/// Supports both authenticated Fleet Portal mode and passwordless Public Lookup mode.
class VetcCardScreen extends ConsumerStatefulWidget {
  const VetcCardScreen({
    super.key,
    required this.isAuthenticated,
    this.initialBundle,
    this.lookupKeyword,
    this.walletId,
    this.onBalanceUpdated,
  });

  final bool isAuthenticated;
  final VetcCardBundle? initialBundle;
  final String? lookupKeyword;
  final int? walletId;
  final VoidCallback? onBalanceUpdated;

  @override
  ConsumerState<VetcCardScreen> createState() => _VetcCardScreenState();
}

class _VetcCardScreenState extends ConsumerState<VetcCardScreen> {
  VetcCardBundle? _bundle;
  List<VetcTransaction> _filteredTransactions = const [];
  String _selectedTxType = 'all';
  bool _isLoading = false;
  bool _isLoadingTx = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _bundle = widget.initialBundle;
    if (_bundle != null) {
      _filteredTransactions = _bundle!.recentTransactions;
    } else if (widget.isAuthenticated && widget.walletId != null) {
      Future.microtask(_reloadAll);
    }
  }

  Future<void> _reloadAll() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final repo = ref.read(vetcRepositoryProvider);
      final VetcCardBundle loaded;
      if (widget.isAuthenticated && (widget.walletId != null || _bundle != null)) {
        final targetId = widget.walletId ?? _bundle!.wallet.id;
        loaded = await repo.fetchFleetWalletDetail(targetId);
      } else {
        final key = widget.lookupKeyword ?? _bundle?.matchedVehicle?.plateNumber ?? _bundle?.wallet.walletCode ?? '';
        loaded = await repo.lookupPublic(key);
      }

      if (!mounted) return;
      setState(() {
        _bundle = loaded;
        _filteredTransactions = loaded.recentTransactions;
        _isLoading = false;
      });

      if (widget.isAuthenticated && _selectedTxType != 'all') {
        await _loadTransactionsByType(_selectedTxType);
      }
      widget.onBalanceUpdated?.call();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = e is ApiException ? e.message : 'Không tải được dữ liệu Ví VETC.';
      });
    }
  }

  Future<void> _loadTransactionsByType(String type) async {
    setState(() {
      _selectedTxType = type;
    });

    final bundle = _bundle;
    if (bundle == null) return;

    if (!widget.isAuthenticated) {
      setState(() {
        _filteredTransactions = type == 'all'
            ? bundle.recentTransactions
            : bundle.recentTransactions.where((t) => t.type == type).toList();
      });
      return;
    }

    setState(() => _isLoadingTx = true);
    try {
      final page = await ref.read(vetcRepositoryProvider).fetchFleetTransactions(
            bundle.wallet.id,
            type: type,
          );
      if (!mounted) return;
      setState(() {
        _filteredTransactions = page.items;
        _isLoadingTx = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _isLoadingTx = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e is ApiException ? e.message : 'Lỗi tải giao dịch')),
      );
    }
  }

  void _openTopupSheet() {
    final bundle = _bundle;
    if (bundle == null) return;

    showVietQrTopupSheet(
      context: context,
      wallet: bundle.wallet,
      isAuthenticated: widget.isAuthenticated,
      plateNumber: bundle.matchedVehicle?.plateNumber,
      initialQr: bundle.topupQr,
      onTopupCompleted: _reloadAll,
    );
  }

  @override
  Widget build(BuildContext context) {
    final bundle = _bundle;

    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: Text(
            bundle?.wallet.walletCode ?? 'Thẻ Giao thông VETC',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          actions: [
            if (bundle != null)
              IconButton(
                tooltip: 'Nạp VietQR',
                onPressed: _openTopupSheet,
                icon: const Icon(Icons.qr_code_2, color: AppTheme.vetcGreen),
              ),
            IconButton(
              tooltip: 'Làm mới dữ liệu',
              onPressed: _isLoading ? null : _reloadAll,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        body: _buildBody(bundle),
      ),
    );
  }

  Widget _buildBody(VetcCardBundle? bundle) {
    if (_isLoading && bundle == null) {
      return const Center(child: CircularProgressIndicator());
    }

    if (bundle == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.error_outline, color: AppTheme.dangerRed, size: 48),
              const SizedBox(height: 12),
              Text(
                _errorMessage ?? 'Không có dữ liệu Ví VETC.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: _reloadAll,
                child: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      );
    }

    return NestedScrollView(
      headerSliverBuilder: (context, _) => [
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                VetcCardWidget(
                  wallet: bundle.wallet,
                  matchedPlate: bundle.matchedVehicle?.plateNumber,
                  onTopupTap: _openTopupSheet,
                ),
                const SizedBox(height: 10),
                _buildQuickMetaBanner(bundle),
              ],
            ),
          ),
        ),
        SliverPersistentHeader(
          pinned: true,
          delegate: _StickyTabBarDelegate(
            TabBar(
              labelColor: AppTheme.vetcGreen,
              unselectedLabelColor: const Color(0xFF64748B),
              indicatorColor: AppTheme.vetcGreen,
              tabs: [
                Tab(text: 'Giao dịch (${_filteredTransactions.length})'),
                Tab(text: 'Đội xe (${bundle.vehicles.length})'),
                Tab(text: 'Qua cổng (${bundle.recentPassages.length})'),
              ],
            ),
          ),
        ),
      ],
      body: TabBarView(
        children: [
          _buildTransactionsTab(),
          _buildVehiclesTab(bundle.vehicles),
          _buildPassagesTab(bundle.recentPassages),
        ],
      ),
    );
  }

  Widget _buildQuickMetaBanner(VetcCardBundle bundle) {
    return Row(
      children: [
        Expanded(
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0xFFE2E8F0)),
            ),
            child: Row(
              children: [
                Icon(
                  widget.isAuthenticated ? Icons.verified_user : Icons.visibility_outlined,
                  size: 16,
                  color: widget.isAuthenticated ? AppTheme.vetcGreen : AppTheme.hueBlue,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    widget.isAuthenticated
                        ? 'Đã xác thực Sanctum • Toàn quyền theo dõi đội xe'
                        : 'Chế độ Tra cứu nhanh • Đã ẩn bớt SĐT đại diện',
                    style: const TextStyle(fontSize: 12, color: Color(0xFF475569)),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildTransactionsTab() {
    const filters = <(String, String)>[
      ('all', 'Tất cả'),
      ('auto_topup', 'Nạp VietQR'),
      ('credit_usage', 'Ghi nợ'),
      ('deduct', 'Trừ cước'),
      ('credit_settlement', 'Quyết toán'),
    ];

    return Column(
      children: [
        SizedBox(
          height: 50,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            itemCount: filters.length,
            separatorBuilder: (_, _) => const SizedBox(width: 8),
            itemBuilder: (context, index) {
              final (code, label) = filters[index];
              return ChoiceChip(
                label: Text(label),
                selected: _selectedTxType == code,
                onSelected: (_) => _loadTransactionsByType(code),
              );
            },
          ),
        ),
        if (_isLoadingTx) const LinearProgressIndicator(minHeight: 2),
        Expanded(
          child: _filteredTransactions.isEmpty
              ? const Center(
                  child: Text(
                    'Chưa có giao dịch phù hợp.',
                    style: TextStyle(color: Color(0xFF64748B)),
                  ),
                )
              : RefreshIndicator(
                  onRefresh: _reloadAll,
                  child: ListView.separated(
                    physics: const AlwaysScrollableScrollPhysics(),
                    padding: const EdgeInsets.all(16),
                    itemCount: _filteredTransactions.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 10),
                    itemBuilder: (context, index) {
                      final tx = _filteredTransactions[index];
                      final amountPrefix = tx.isCredit ? '+' : '-';
                      final amountColor = tx.isCredit ? AppTheme.vetcGreen : const Color(0xFFDC2626);

                      return Card(
                        child: ListTile(
                          leading: CircleAvatar(
                            backgroundColor: tx.isCredit
                                ? const Color(0xFFECFDF5)
                                : const Color(0xFFFEF2F2),
                            child: Icon(
                              tx.isCredit ? Icons.south_west : Icons.north_east,
                              color: amountColor,
                              size: 18,
                            ),
                          ),
                          title: Text(
                            tx.typeLabel,
                            style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                          ),
                          subtitle: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              if (tx.description.isNotEmpty)
                                Text(
                                  tx.description,
                                  maxLines: 2,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(fontSize: 12),
                                ),
                              const SizedBox(height: 2),
                              Text(
                                [
                                  if (tx.plateNumber != null) tx.plateNumber!,
                                  tx.createdAtFormatted,
                                ].where((e) => e.isNotEmpty).join(' • '),
                                style: const TextStyle(fontSize: 11, color: Color(0xFF64748B)),
                              ),
                            ],
                          ),
                          trailing: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Text(
                                '$amountPrefix${CurrencyFormatter.formatVnd(tx.amount)}',
                                style: TextStyle(
                                  color: amountColor,
                                  fontWeight: FontWeight.w700,
                                  fontSize: 13,
                                ),
                              ),
                              const SizedBox(height: 2),
                              Text(
                                'Sau GD: ${CurrencyFormatter.formatVnd(tx.balanceAfter)}',
                                style: const TextStyle(fontSize: 10, color: Color(0xFF64748B)),
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                ),
        ),
      ],
    );
  }

  Widget _buildVehiclesTab(List<VetcVehicle> vehicles) {
    if (vehicles.isEmpty) {
      return const Center(
        child: Text(
          'Chưa có phương tiện gắn vào ví này.',
          style: TextStyle(color: Color(0xFF64748B)),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _reloadAll,
      child: ListView.separated(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        itemCount: vehicles.length,
        separatorBuilder: (_, _) => const SizedBox(height: 10),
        itemBuilder: (context, index) {
          final vehicle = vehicles[index];
          final epc = vehicle.rfidTag?.epcCode;
          final shortEpc = (epc != null && epc.length > 14)
              ? '${epc.substring(0, 8)}...${epc.substring(epc.length - 4)}'
              : (epc ?? 'Chưa dán thẻ');

          return Card(
            child: ListTile(
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => ParkingSessionDetailScreen(
                      plateNumber: vehicle.plateNumber,
                      lane: 'Bãi đỗ Bến Xe Huế',
                    ),
                  ),
                );
              },
              leading: CircleAvatar(
                backgroundColor: const Color(0xFFE0F2FE),
                child: const Icon(Icons.directions_bus, color: AppTheme.hueBlue),
              ),
              title: Text(
                vehicle.plateNumber,
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              subtitle: Text(
                'Loại xe: ${vehicle.vehicleType} • RFID: $shortEpc',
                style: const TextStyle(fontSize: 12),
              ),
              trailing: Chip(
                label: Text(
                  vehicle.rfidTag?.tagStatus == 'active' ? 'RFID Active' : 'Chưa kích hoạt',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: vehicle.rfidTag?.tagStatus == 'active'
                        ? const Color(0xFF047857)
                        : const Color(0xFF64748B),
                  ),
                ),
                backgroundColor: vehicle.rfidTag?.tagStatus == 'active'
                    ? const Color(0xFFECFDF5)
                    : const Color(0xFFF1F5F9),
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildPassagesTab(List<VetcPassage> passages) {
    if (passages.isEmpty) {
      return const Center(
        child: Text(
          'Chưa ghi nhận lượt xe ra/vào gần đây.',
          style: TextStyle(color: Color(0xFF64748B)),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _reloadAll,
      child: ListView.separated(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        itemCount: passages.length,
        separatorBuilder: (_, _) => const SizedBox(height: 10),
        itemBuilder: (context, index) {
          final p = passages[index];
          final verified = p.fusionStatus == 'verified';

          return Card(
            child: ListTile(
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => ParkingSessionDetailScreen(
                      sessionId: p.id,
                      plateNumber: p.plateNumber,
                      lane: 'Làn Cổng Ra Vào Bến Xe Huế',
                      checkInTime: p.entryTimeFormatted ?? '--',
                      parkingFee: p.parkingFee,
                      durationMinutes: p.durationMinutes,
                      isActive: p.exitTimeFormatted == null,
                      fusionStatus: p.fusionStatus,
                      paymentStatus: p.paymentStatus,
                    ),
                  ),
                );
              },
              leading: CircleAvatar(
                backgroundColor: verified ? const Color(0xFFECFDF5) : const Color(0xFFFEF3C7),
                child: Icon(
                  verified ? Icons.verified : Icons.camera_alt_outlined,
                  color: verified ? AppTheme.vetcGreen : const Color(0xFFD97706),
                  size: 20,
                ),
              ),
              title: Row(
                children: [
                  Text(
                    p.plateNumber,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: verified ? const Color(0xFFECFDF5) : const Color(0xFFF1F5F9),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      verified ? 'Khớp RFID + AI' : p.fusionStatus,
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w600,
                        color: verified ? const Color(0xFF047857) : const Color(0xFF475569),
                      ),
                    ),
                  ),
                ],
              ),
              subtitle: Text(
                'Vào: ${p.entryTimeFormatted ?? "-"} • Ra: ${p.exitTimeFormatted ?? "Đang trong bến"}',
                style: const TextStyle(fontSize: 12),
              ),
              trailing: Text(
                CurrencyFormatter.formatVnd(p.parkingFee),
                style: const TextStyle(
                  fontWeight: FontWeight.w700,
                  color: Color(0xFF0F172A),
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class _StickyTabBarDelegate extends SliverPersistentHeaderDelegate {
  _StickyTabBarDelegate(this._tabBar);

  final TabBar _tabBar;

  @override
  double get minExtent => _tabBar.preferredSize.height;

  @override
  double get maxExtent => _tabBar.preferredSize.height;

  @override
  Widget build(BuildContext context, double shrinkOffset, bool overlapsContent) {
    return Container(
      color: Colors.white,
      child: _tabBar,
    );
  }

  @override
  bool shouldRebuild(covariant _StickyTabBarDelegate oldDelegate) => oldDelegate._tabBar != _tabBar;
}
