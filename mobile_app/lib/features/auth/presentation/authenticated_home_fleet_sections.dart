part of 'authenticated_home_screen.dart';

extension _AuthenticatedHomeFleetSections on _AuthenticatedHomeScreenState {
  Widget _buildLinkedFleetSection() {
    final primaryWallet = _wallets.isNotEmpty ? _wallets.first : null;
    final lowBalance =
        primaryWallet != null &&
        !primaryWallet.isPostpaid &&
        primaryWallet.availableBalance < primaryWallet.minThreshold;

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
          Row(
            children: [
              const Icon(
                Icons.directions_bus_rounded,
                color: AppTheme.brandPrimary,
                size: 20,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Phương tiện liên kết (${_vehicles.length} xe)',
                  style: AppTheme.tabularNums(
                    const TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 13.5,
                      color: AppTheme.darkSlate,
                    ),
                  ),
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
                      const SnackBar(
                        content: Text('Chưa có ví VETC liên kết.'),
                      ),
                    );
                  }
                },
                child: ConstrainedBox(
                  constraints: const BoxConstraints(
                    minWidth: 48,
                    minHeight: 48,
                  ),
                  child: const Center(
                    child: Padding(
                      padding: EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                      child: Text(
                        'Quản lý',
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.bold,
                          color: AppTheme.brandPrimary,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          if (_isLoadingWallets && _vehicles.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 12),
              child: Center(
                child: SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                ),
              ),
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
                        : (hasTag
                              ? 'RFID: ${v.rfidTag!.epcCode}'
                              : 'Chưa gắn thẻ RFID'));
              return Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 10,
                ),
                decoration: BoxDecoration(
                  color: isWarn ? AppTheme.warningBg : AppTheme.slate50,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: isWarn
                        ? AppTheme.warningText.withAlpha(60)
                        : AppTheme.cardBorder,
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 4,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusSmall,
                        ),
                        border: Border.all(color: AppTheme.slate300),
                      ),
                      child: Text(
                        v.plateNumber,
                        style: const TextStyle(
                          fontWeight: FontWeight.w900,
                          fontSize: 13,
                          letterSpacing: 0.5,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            EnumLabels.vehicleType(v.vehicleType).isNotEmpty
                                ? EnumLabels.vehicleType(v.vehicleType)
                                : v.operatorName,
                            style: const TextStyle(
                              fontWeight: FontWeight.w700,
                              fontSize: 12,
                              color: AppTheme.darkSlate,
                            ),
                          ),
                          Text(
                            statusText,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 10.5,
                              fontWeight: isWarn
                                  ? FontWeight.w700
                                  : FontWeight.w500,
                              color: isWarn
                                  ? AppTheme.warningText
                                  : AppTheme.brandPrimary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Icon(
                      isWarn
                          ? Icons.warning_amber_rounded
                          : Icons.check_circle_outline_rounded,
                      color: isWarn
                          ? AppTheme.warningText
                          : AppTheme.brandPrimary,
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
    final primaryWalletCode = _wallets.isNotEmpty
        ? _wallets.first.walletCode
        : '--';

    if (currentSession == null) {
      return Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppTheme.cardBorder),
        ),
        child: Row(
          children: [
            const Icon(
              Icons.local_parking_outlined,
              color: AppTheme.brandPrimary,
              size: 22,
            ),
            const SizedBox(width: 10),
            const Expanded(
              child: Text(
                'Hiện chưa có lượt xe đang đỗ hoặc lịch sử gần đây.',
                style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
              ),
            ),
            TextButton(
              onPressed: _loadWallets,
              child: const Text(
                'Làm mới',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
              ),
            ),
          ],
        ),
      );
    }

    final session = currentSession;
    final durationLabel = session.durationMinutes != null
        ? ' • ${session.durationMinutes} phút'
        : '';

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.cardBorder),
        boxShadow: AppTheme.cardShadow,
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
                        color: session.isActive
                            ? AppTheme.brandEmerald
                            : AppTheme.slate500,
                        shape: BoxShape.circle,
                      ),
                    ),
                    const SizedBox(width: 6),
                    Flexible(
                      child: Text(
                        session.isActive
                            ? 'Phương tiện đang đỗ trong bến'
                            : 'Phiên ra/vào bến gần nhất',
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: AppTheme.darkSlate,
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
                  color: AppTheme.brandPrimaryLight,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                ),
                child: Text(
                  session.lane.toUpperCase(),
                  style: const TextStyle(
                    color: AppTheme.brandPrimary,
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
                        color: AppTheme.brandPrimary,
                        fontWeight: FontWeight.w900,
                        fontSize: 17,
                        letterSpacing: 0.5,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      'Bến xe Phía Nam • Vào: ${session.entryTimeFormatted ?? "--"}$durationLabel',
                      style: const TextStyle(
                        color: AppTheme.textMuted,
                        fontSize: 11,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  const Text(
                    'Phí dịch vụ xe ra vào bến',
                    style: TextStyle(color: AppTheme.textMuted, fontSize: 10.5),
                  ),
                  Text(
                    '${CurrencyFormatter.formatVnd(session.parkingFee.round()).replaceAll(' VNĐ', '')} đ',
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        color: AppTheme.dangerText,
                        fontSize: 14,
                        fontWeight: FontWeight.w800,
                      ),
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
              border: Border(top: BorderSide(color: AppTheme.slate100)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Row(
                    children: [
                      const Icon(
                        Icons.check_circle_rounded,
                        size: 15,
                        color: AppTheme.brandEmerald,
                      ),
                      const SizedBox(width: 5),
                      Flexible(
                        child: Text(
                          session.paymentStatus == 'paid'
                              ? 'Đã quyết toán VETC'
                              : 'Đối soát: ${EnumLabels.fusionStatus(session.fusionStatus)}',
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            color: AppTheme.brandPrimary,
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
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(
                      minWidth: 48,
                      minHeight: 48,
                    ),
                    child: const Center(
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            'Chi tiết & ANPR',
                            style: TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.brandPrimary,
                            ),
                          ),
                          Icon(
                            Icons.chevron_right,
                            size: 16,
                            color: AppTheme.brandPrimary,
                          ),
                        ],
                      ),
                    ),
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
        child: Center(
          child: CircularProgressIndicator(color: AppTheme.brandPrimary),
        ),
      );
    }

    if (_walletError != null) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Text(
            _walletError!,
            style: const TextStyle(color: AppTheme.dangerText),
          ),
        ),
      );
    }

    if (_wallets.isEmpty) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Text(
            'Tài khoản này chưa được gán Ví VETC trực tiếp. Vui lòng dùng tra cứu nhanh bên dưới.',
          ),
        ),
      );
    }

    final primaryWallet = _wallets.first;

    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: AppTheme.vetcCardGradient,
        borderRadius: BorderRadius.circular(AppTheme.radiusCard),
        boxShadow: [
          BoxShadow(
            color: AppTheme.brandPrimary.withAlpha(51),
            blurRadius: 16,
            offset: const Offset(0, 8),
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
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: AppTheme.brandAmber,
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusPill,
                          ),
                        ),
                        child: const Text(
                          'SMART PASS',
                          style: TextStyle(
                            color: AppTheme.darkSlate,
                            fontSize: 9.5,
                            fontWeight: FontWeight.w900,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          primaryWallet.operatorName,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.bold,
                            fontSize: 13,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              IconButton(
                tooltip: _showBalance ? 'Ẩn số dư ví' : 'Hiện số dư ví',
                constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
                icon: Icon(
                  _showBalance
                      ? Icons.visibility_outlined
                      : Icons.visibility_off_outlined,
                  color: Colors.white,
                  size: 20,
                ),
                onPressed: () =>
                    _updateStateFromPart(() => _showBalance = !_showBalance),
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
                    colors: [
                      Color(0xFFFFD700),
                      AppTheme.brandAmber,
                      AppTheme.warningText,
                    ],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                  border: Border.all(color: AppTheme.warningText, width: 0.8),
                ),
                child: Center(
                  child: Container(
                    width: 24,
                    height: 16,
                    decoration: BoxDecoration(
                      border: Border.all(
                        color: AppTheme.warningText,
                        width: 0.6,
                      ),
                      borderRadius: BorderRadius.circular(AppTheme.radiusSmall),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              const Icon(
                Icons.contactless_outlined,
                color: Colors.white,
                size: 20,
              ),
            ],
          ),
          const SizedBox(height: 12),
          const Text(
            'SỐ DƯ KHẢ DỤNG VÍ VETC',
            style: TextStyle(
              color: Colors.white,
              fontSize: 10,
              letterSpacing: 0.8,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            _showBalance
                ? CurrencyFormatter.formatVnd(primaryWallet.availableBalance)
                : '•••••••• đ',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: AppTheme.tabularNums(
              const TextStyle(
                color: Colors.white,
                fontSize: 26,
                fontWeight: FontWeight.w900,
                letterSpacing: 1,
              ),
            ),
          ),
          const SizedBox(height: 4),
          Text(
            'Mã ví: ${primaryWallet.walletCode} • ${primaryWallet.isPostpaid ? "Công nợ B2B" : "Trả trước"} • ${primaryWallet.vehicleCount} phương tiện',
            style: const TextStyle(color: Colors.white, fontSize: 11),
          ),
          const SizedBox(height: 16),

          // Quick actions row on VETC card
          Row(
            children: [
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.brandAmber,
                    foregroundColor: AppTheme.darkSlate,
                    padding: const EdgeInsets.symmetric(vertical: 11),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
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
                  label: const Text(
                    'Nạp VietQR',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.black.withAlpha(70),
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
                  label: const Text(
                    'Mã QR qua trạm',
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

  Widget _buildQuickToolsGrid() {
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          _buildQuickToolItem(
            icon: Icons.account_balance_wallet,
            color: AppTheme.brandEmerald,
            bgColor: AppTheme.brandPrimaryLight,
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
            color: AppTheme.brandPrimary,
            bgColor: AppTheme.brandPrimaryLight,
            label: 'Quét cổng',
            onTap: _scanVehicleOrTicketQr,
          ),
          const SizedBox(width: 8),
          _buildQuickToolItem(
            icon: Icons.history,
            color: AppTheme.brandPrimary,
            bgColor: AppTheme.brandPrimaryLight,
            label: 'Lịch sử bến',
            onTap: () => _navigateToTab('Lịch sử'),
          ),
          const SizedBox(width: 8),
          _buildQuickToolItem(
            icon: Icons.directions_bus,
            color: AppTheme.warningText,
            bgColor: AppTheme.warningBg,
            label: 'Đội xe',
            onTap: () {
              if (_wallets.isEmpty) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text(
                      'Chưa có ví đội xe để mở danh sách phương tiện.',
                    ),
                  ),
                );
                return;
              }
              Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => VetcCardScreen(
                    isAuthenticated: true,
                    walletId: _wallets.first.id,
                    onBalanceUpdated: _loadWallets,
                  ),
                ),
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
      child: Semantics(
        button: true,
        label: label,
        excludeSemantics: true,
        onTap: onTap,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(16),
          child: Container(
            constraints: const BoxConstraints(minHeight: 48),
            padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 4),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: AppTheme.cardBorder),
              boxShadow: AppTheme.cardShadow,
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
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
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
      ),
    );
  }
}
