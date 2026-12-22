part of 'utility_recording_screen.dart';

extension _UtilityRecordingBuildSection on _UtilityRecordingScreenState {
  Widget _buildUtilityPage(BuildContext context) {
    final utilityQueue = ref.watch(offlineUtilityQueueProvider);
    final offlineDrafts = utilityQueue.drafts;
    final offlineReadError = utilityQueue.readError;
    final pendingCount = offlineDrafts
        .where((d) => d.syncStatus != 'synced')
        .length;

    return Scaffold(
      backgroundColor: AppTheme.surfaceBg,
      appBar: AppBar(
        title: const Text('Ghi Chỉ Số Điện Nước'),
        backgroundColor: Colors.white,
        foregroundColor: AppTheme.darkSlate,
        elevation: 0,
        actions: [
          Stack(
            alignment: Alignment.center,
            children: [
              IconButton(
                constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
                padding: const EdgeInsets.all(12),
                tooltip: offlineReadError != null
                    ? 'Lỗi đọc hàng đợi ngoại tuyến'
                    : 'Hàng đợi ngoại tuyến ($pendingCount)',
                icon: Icon(
                  offlineReadError != null
                      ? Icons.error_outline_rounded
                      : Icons.cloud_queue_rounded,
                  color: offlineReadError != null
                      ? AppTheme.dangerText
                      : pendingCount > 0
                      ? AppTheme.warningText
                      : AppTheme.textMuted,
                ),
                onPressed: () => OfflineDraftsSheet.show(
                  context,
                  onSelectDraft: _populateFromDraft,
                ),
              ),
              if (pendingCount > 0)
                Positioned(
                  right: 6,
                  top: 8,
                  child: Container(
                    padding: const EdgeInsets.all(4),
                    decoration: const BoxDecoration(
                      color: AppTheme.dangerText,
                      shape: BoxShape.circle,
                    ),
                    constraints: const BoxConstraints(
                      minWidth: 16,
                      minHeight: 16,
                    ),
                    child: Text(
                      '$pendingCount',
                      textAlign: TextAlign.center,
                      style: AppTheme.tabularNums(
                        const TextStyle(
                          color: Colors.white,
                          fontSize: 9.5,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ),
                ),
            ],
          ),
          IconButton(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            padding: const EdgeInsets.all(12),
            tooltip: 'Quét QR đồng hồ',
            icon: const Icon(
              Icons.qr_code_scanner,
              color: AppTheme.brandEmerald,
            ),
            onPressed: _scanMeterQr,
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (offlineReadError != null)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              decoration: BoxDecoration(
                color: AppTheme.dangerBg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.dangerText.withAlpha(60)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(
                        Icons.error_outline,
                        color: AppTheme.dangerText,
                        size: 22,
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Không đọc được hàng đợi ngoại tuyến',
                          style: AppTheme.tabularNums(
                            const TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 12,
                              color: AppTheme.dangerText,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    offlineReadError.message,
                    style: const TextStyle(
                      fontSize: 11,
                      color: AppTheme.dangerText,
                    ),
                  ),
                  Align(
                    alignment: Alignment.centerRight,
                    child: TextButton.icon(
                      onPressed: () => ref
                          .read(offlineUtilityQueueProvider.notifier)
                          .reload(),
                      icon: const Icon(Icons.refresh_rounded, size: 16),
                      label: const Text('Thử lại'),
                    ),
                  ),
                ],
              ),
            ),
          if (pendingCount > 0)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              decoration: BoxDecoration(
                color: AppTheme.warningBg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.warningText.withAlpha(60)),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.cloud_off_rounded,
                    color: AppTheme.warningText,
                    size: 22,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Có $pendingCount bản ghi ngoại tuyến chờ đồng bộ',
                          style: AppTheme.tabularNums(
                            const TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 12,
                              color: AppTheme.warningText,
                            ),
                          ),
                        ),
                        const Text(
                          'Chạm để xem chi tiết hoặc gửi dữ liệu lên máy chủ',
                          style: TextStyle(
                            fontSize: 11,
                            color: AppTheme.warningText,
                          ),
                        ),
                      ],
                    ),
                  ),
                  ElevatedButton(
                    onPressed: () => OfflineDraftsSheet.show(
                      context,
                      onSelectDraft: _populateFromDraft,
                    ),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.warningText,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 6,
                      ),
                      minimumSize: const Size(48, 48),
                      tapTargetSize: MaterialTapTargetSize.padded,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(8),
                      ),
                    ),
                    child: const Text(
                      'Xem',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ],
              ),
            ),

          // Khối tìm kiếm Kiosk
          Container(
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
                const Text(
                  '1. Tra cứu Kiosk / Đồng hồ',
                  style: TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 14,
                    color: AppTheme.darkSlate,
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _kioskCodeController,
                        textCapitalization: TextCapitalization.characters,
                        decoration: InputDecoration(
                          hintText: 'Nhập mã Kiosk (VD: KS-101)...',
                          prefixIcon: const Icon(
                            Icons.storefront_outlined,
                            size: 20,
                          ),
                          suffixIcon: IconButton(
                            tooltip: 'Quét mã QR',
                            icon: const Icon(
                              Icons.qr_code_scanner,
                              color: AppTheme.brandEmerald,
                              size: 20,
                            ),
                            onPressed: _scanMeterQr,
                          ),
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(12),
                            borderSide: const BorderSide(
                              color: AppTheme.slate300,
                            ),
                          ),
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 12,
                            vertical: 10,
                          ),
                        ),
                        onSubmitted: (_) => _lookupKiosk(),
                      ),
                    ),
                    const SizedBox(width: 8),
                    ElevatedButton(
                      onPressed: _isLoadingPreview ? null : _lookupKiosk,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.brandPrimary,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 12,
                        ),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                      child: _isLoadingPreview
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Text(
                              'Tra cứu',
                              style: TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 13,
                              ),
                            ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),

          if (_errorMessage != null)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppTheme.dangerBg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.dangerText.withAlpha(60)),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.error_outline,
                    color: AppTheme.dangerText,
                    size: 20,
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      _errorMessage!,
                      style: const TextStyle(
                        color: AppTheme.dangerText,
                        fontSize: 12,
                      ),
                    ),
                  ),
                ],
              ),
            ),

          if (_preview == null && _errorMessage != null)
            _buildOfflineEntryCard(),

          if (_preview != null) ...[
            // Kiosk header card matching Prototype Screen 12
            Container(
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
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Flexible(
                        child: Text(
                          'Kiosk cần chốt số:',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.textMuted,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: AppTheme.warningBg,
                          borderRadius: BorderRadius.circular(
                            AppTheme.radiusSmall,
                          ),
                          border: Border.all(
                            color: AppTheme.warningText.withAlpha(60),
                          ),
                        ),
                        child: Text(
                          'Chưa chốt T${DateTime.now().month}',
                          style: const TextStyle(
                            color: AppTheme.warningText,
                            fontSize: 9.5,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${_preview!.kioskName} (${_preview!.kioskCode})',
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w900,
                      color: AppTheme.brandPrimary,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Chủ hộ: ${_preview!.customerName} (${_preview!.customerPhone}) • ${_preview!.floor}',
                    style: const TextStyle(
                      fontSize: 11,
                      color: AppTheme.textMuted,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Electricity input card
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: AppTheme.roundedCard,
                border: Border.all(color: AppTheme.cardBorder),
                boxShadow: AppTheme.cardShadow,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Row(
                          children: [
                            const Icon(
                              Icons.bolt,
                              size: 18,
                              color: AppTheme.warningText,
                            ),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                'Đồng Hồ Điện (kWh) - ${_preview!.kioskCode}',
                                style: const TextStyle(
                                  fontWeight: FontWeight.w800,
                                  fontSize: 13,
                                  color: AppTheme.darkSlate,
                                ),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'Số cũ: ${_preview!.electricityOldIndex.toStringAsFixed(1)}',
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            fontSize: 11,
                            color: AppTheme.slate500,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _elecNewController,
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w900,
                        color: AppTheme.darkSlate,
                      ),
                    ),
                    decoration: InputDecoration(
                      labelText: 'Chỉ số Điện mới (kWh)',
                      hintText: 'Nhập số điện mới...',
                      suffixText: 'kWh',
                      suffixStyle: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: AppTheme.textMuted,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: AppTheme.roundedMedium,
                        borderSide: const BorderSide(
                          color: AppTheme.cardBorder,
                        ),
                      ),
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 10,
                      ),
                    ),
                    onChanged: (_) => _updateStateFromPart(() {}),
                  ),
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 8,
                    ),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimaryLight,
                      borderRadius: AppTheme.roundedSmall,
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Tiêu thụ: ${((double.tryParse(_elecNewController.text) ?? _preview!.electricityOldIndex) - _preview!.electricityOldIndex).clamp(0.0, 999999.0).toStringAsFixed(1)} kWh',
                          style: AppTheme.tabularNums(
                            const TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.brandPrimary,
                            ),
                          ),
                        ),
                        Text(
                          CurrencyFormatter.formatVnd(
                            ((double.tryParse(_elecNewController.text) ??
                                            _preview!.electricityOldIndex) -
                                        _preview!.electricityOldIndex)
                                    .clamp(0.0, 999999.0) *
                                _preview!.electricityRate,
                          ),
                          style: AppTheme.tabularNums(
                            const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w900,
                              color: AppTheme.brandPrimaryDark,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Water input card
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: AppTheme.roundedCard,
                border: Border.all(color: AppTheme.cardBorder),
                boxShadow: AppTheme.cardShadow,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Row(
                          children: [
                            const Icon(
                              Icons.water_drop,
                              size: 18,
                              color: AppTheme.brandPrimary,
                            ),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                'Đồng Hồ Nước (m³) - ${_preview!.kioskCode}',
                                style: const TextStyle(
                                  fontWeight: FontWeight.w800,
                                  fontSize: 13,
                                  color: AppTheme.darkSlate,
                                ),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        'Số cũ: ${_preview!.waterOldIndex.toStringAsFixed(1)}',
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            fontSize: 11,
                            color: AppTheme.slate500,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _waterNewController,
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    style: AppTheme.tabularNums(
                      const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w900,
                        color: AppTheme.darkSlate,
                      ),
                    ),
                    decoration: InputDecoration(
                      labelText: 'Chỉ số Nước mới (m³)',
                      hintText: 'Nhập số nước mới...',
                      suffixText: 'm³',
                      suffixStyle: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: AppTheme.textMuted,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: AppTheme.roundedMedium,
                        borderSide: const BorderSide(
                          color: AppTheme.cardBorder,
                        ),
                      ),
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 10,
                      ),
                    ),
                    onChanged: (_) => _updateStateFromPart(() {}),
                  ),
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 8,
                    ),
                    decoration: BoxDecoration(
                      color: AppTheme.brandPrimaryLight,
                      borderRadius: AppTheme.roundedSmall,
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Tiêu thụ: ${((double.tryParse(_waterNewController.text) ?? _preview!.waterOldIndex) - _preview!.waterOldIndex).clamp(0.0, 999999.0).toStringAsFixed(1)} m³',
                          style: AppTheme.tabularNums(
                            TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.brandPrimaryDark,
                            ),
                          ),
                        ),
                        Text(
                          CurrencyFormatter.formatVnd(
                            ((double.tryParse(_waterNewController.text) ??
                                            _preview!.waterOldIndex) -
                                        _preview!.waterOldIndex)
                                    .clamp(0.0, 999999.0) *
                                _preview!.waterRate,
                          ),
                          style: AppTheme.tabularNums(
                            TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w900,
                              color: AppTheme.brandPrimaryDark,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Meter reset toggle card
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              decoration: BoxDecoration(
                color: _isMeterReset ? AppTheme.warningBg : Colors.white,
                borderRadius: AppTheme.roundedCard,
                border: Border.all(
                  color: _isMeterReset
                      ? AppTheme.brandAmber
                      : AppTheme.cardBorder,
                ),
                boxShadow: AppTheme.cardShadow,
              ),
              child: MergeSemantics(
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Đồng hồ quay vòng / Thay mới',
                            style: TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.darkSlate,
                            ),
                          ),
                          const SizedBox(height: 2),
                          const Text(
                            'Bật nếu công tơ cơ vượt 9999 quay về 0 hoặc Kiosk vừa thay mới',
                            style: TextStyle(
                              fontSize: 11,
                              color: AppTheme.textMuted,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    Switch.adaptive(
                      value: _isMeterReset,
                      activeThumbColor: AppTheme.brandAmber,
                      onChanged: (val) =>
                          _updateStateFromPart(() => _isMeterReset = val),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),

            // Real Meter Photo Capture & Notes Card
            Container(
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
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Expanded(
                        child: Text(
                          'ẢNH CHỤP CÔNG TƠ ĐỐI CHỨNG',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w800,
                            color: AppTheme.slate600,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
                      Row(
                        children: [
                          IconButton(
                            icon: const Icon(
                              Icons.photo_camera,
                              size: 20,
                              color: AppTheme.brandEmerald,
                            ),
                            tooltip: 'Chụp ảnh công tơ',
                            onPressed: () => _pickPhoto(ImageSource.camera),
                          ),
                          IconButton(
                            icon: const Icon(
                              Icons.photo_library,
                              size: 20,
                              color: AppTheme.textMuted,
                            ),
                            tooltip: 'Chọn ảnh từ thư viện',
                            onPressed: () => _pickPhoto(ImageSource.gallery),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  if (_meterPhoto != null) ...[
                    ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: FutureBuilder<Uint8List>(
                        future:
                            _meterPhotoBytesFuture ??
                            _meterPhoto!.readAsBytes(),
                        builder: (context, snapshot) {
                          if (snapshot.hasError) {
                            return Container(
                              height: 140,
                              color: AppTheme.slate100,
                              alignment: Alignment.center,
                              child: const Text(
                                'Không đọc được ảnh công tơ đã lưu.',
                                style: TextStyle(
                                  fontSize: 11.5,
                                  color: AppTheme.textMuted,
                                ),
                              ),
                            );
                          }
                          if (!snapshot.hasData) {
                            return Container(
                              height: 140,
                              color: AppTheme.slate100,
                              child: const Center(
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              ),
                            );
                          }
                          return Image.memory(
                            snapshot.data!,
                            width: double.infinity,
                            height: 150,
                            fit: BoxFit.cover,
                          );
                        },
                      ),
                    ),
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        const Icon(
                          Icons.check_circle,
                          color: AppTheme.brandEmerald,
                          size: 14,
                        ),
                        const SizedBox(width: 4),
                        Expanded(
                          child: Text(
                            'Đã đính kèm ảnh thực địa: ${_meterPhoto!.name}',
                            style: const TextStyle(
                              fontSize: 11,
                              color: AppTheme.brandPrimary,
                              fontWeight: FontWeight.bold,
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.close, size: 16),
                          tooltip: 'Xóa ảnh công tơ đã chụp',
                          onPressed: () =>
                              _updateStateFromPart(() => _setMeterPhoto(null)),
                        ),
                      ],
                    ),
                  ] else
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 18,
                      ),
                      decoration: BoxDecoration(
                        color: AppTheme.slate50,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: AppTheme.cardBorder),
                      ),
                      child: const Row(
                        children: [
                          Icon(
                            Icons.camera_alt_outlined,
                            color: AppTheme.textMuted,
                            size: 22,
                          ),
                          SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              'Chưa chụp ảnh công tơ. Chạm biểu tượng máy ảnh hoặc thư viện ở góc phải để đính kèm bằng chứng.',
                              style: TextStyle(
                                fontSize: 11.5,
                                color: AppTheme.textMuted,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _notesController,
                    maxLines: 2,
                    decoration: InputDecoration(
                      labelText: 'Ghi chú hiện trường (tùy chọn)',
                      hintText:
                          'VD: Đồng hồ mới thay hoặc kiểm tra trực tiếp cùng chủ quầy...',
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusMedium,
                        ),
                      ),
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 10,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Total calculation banner
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              decoration: BoxDecoration(
                color: AppTheme.darkSlate,
                borderRadius: AppTheme.roundedMedium,
              ),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Expanded(
                    child: Text(
                      'Ước tính tổng tiền:',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        color: AppTheme.textMutedOnDark,
                        fontSize: 12,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Flexible(
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      alignment: Alignment.centerRight,
                      child: Text(
                        CurrencyFormatter.formatVnd(_calculatedTotal),
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            color: Colors.white,
                            fontSize: 16,
                            fontWeight: FontWeight.w900,
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Submit Button
            SizedBox(
              width: double.infinity,
              height: 48,
              child: ElevatedButton.icon(
                onPressed: _isSubmitting ? null : _submitBill,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.brandPrimary,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: AppTheme.roundedMedium,
                  ),
                ),
                icon: const Icon(Icons.check_circle_rounded, size: 20),
                label: _isSubmitting
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(
                          color: Colors.white,
                          strokeWidth: 2,
                        ),
                      )
                    : const Text(
                        'XÁC NHẬN & BAN HÀNH CHO TIỂU THƯƠNG',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontWeight: FontWeight.w900,
                          fontSize: 13,
                          letterSpacing: 0.5,
                        ),
                      ),
              ),
            ),
            const SizedBox(height: 10),

            // Save Offline Draft Button
            SizedBox(
              width: double.infinity,
              child: ConstrainedBox(
                constraints: const BoxConstraints(minHeight: 48),
                child: OutlinedButton.icon(
                  onPressed: _saveDraftLocally,
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppTheme.warningText,
                    side: const BorderSide(color: AppTheme.brandAmber),
                    shape: RoundedRectangleBorder(
                      borderRadius: AppTheme.roundedMedium,
                    ),
                  ),
                  icon: const Icon(Icons.cloud_download_outlined, size: 18),
                  label: const Text(
                    'LƯU BẢN NHÁP NGOẠI TUYẾN',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 12.5,
                      letterSpacing: 0.3,
                    ),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 20),
          ],
        ],
      ),
    );
  }
}
