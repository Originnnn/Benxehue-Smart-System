part of 'violation_report_screen.dart';

extension _ViolationReportBuildSections on _ViolationReportScreenState {
  Widget _buildViolationReadErrorBanner(OfflineDraftReadException error) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.dangerBg,
        borderRadius: AppTheme.roundedMedium,
        border: Border.all(color: AppTheme.dangerText.withAlpha(70)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.error_outline,
                color: AppTheme.dangerText,
                size: 20,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Không đọc được hàng đợi biên bản vi phạm',
                  style: AppTheme.tabularNums(
                    const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                      color: AppTheme.dangerText,
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            error.message,
            style: const TextStyle(fontSize: 11, color: AppTheme.dangerText),
          ),
          Align(
            alignment: Alignment.centerRight,
            child: TextButton.icon(
              onPressed: () =>
                  ref.read(offlineViolationQueueProvider.notifier).reload(),
              icon: const Icon(Icons.refresh_rounded, size: 16),
              label: const Text('Thử lại'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildViolationPage(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.slate50,
      appBar: AppBar(
        title: const Text('Lập Biên Bản Vi Phạm Bến'),
        backgroundColor: Colors.white,
        foregroundColor: AppTheme.darkSlate,
        elevation: 0,
        actions: [
          Container(
            margin: const EdgeInsets.only(right: 14, top: 12, bottom: 12),
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
            decoration: BoxDecoration(
              color: AppTheme.slate100,
              borderRadius: AppTheme.roundedSmall,
              border: Border.all(color: AppTheme.slate300),
            ),
            child: Center(
              child: Text(
                'Biên bản mới',
                style: AppTheme.tabularNums(
                  const TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 11,
                    color: AppTheme.slate500,
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
      body: _isLoadingMeta
          ? ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: 3,
              itemBuilder: (context, index) =>
                  const AppSkeletonCard(height: 180),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Builder(
                  builder: (context) {
                    final violationQueue = ref.watch(
                      offlineViolationQueueProvider,
                    );
                    final violationReadError = violationQueue.readError;
                    final pendingVios = violationQueue.drafts;
                    if (violationReadError != null) {
                      return _buildViolationReadErrorBanner(
                        violationReadError,
                      );
                    }
                    if (pendingVios.isEmpty) return const SizedBox.shrink();
                    return Container(
                      margin: const EdgeInsets.only(bottom: 12),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 10,
                      ),
                      decoration: BoxDecoration(
                        color: AppTheme.warningBg,
                        borderRadius: AppTheme.roundedMedium,
                        border: Border.all(color: AppTheme.brandAmber),
                      ),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.cloud_off,
                            color: AppTheme.warningText,
                            size: 20,
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Có ${pendingVios.length} biên bản lưu nháp ngoại tuyến chờ đồng bộ.',
                              style: AppTheme.tabularNums(
                                const TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w700,
                                  color: AppTheme.warningText,
                                ),
                              ),
                            ),
                          ),
                          TextButton(
                            onPressed: () =>
                                ViolationOfflineDraftsSheet.show(
                                  context,
                                  onSelectDraft: _populateFromViolationDraft,
                                ),
                            child: const Text('Xem'),
                          ),
                          TextButton(
                            onPressed: _syncOfflineViolations,
                            child: const Text('Đồng bộ ngay'),
                          ),
                        ],
                      ),
                    );
                  },
                ),
                if (_errorMessage != null)
                  Container(
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: AppTheme.dangerBg,
                      borderRadius: AppTheme.roundedMedium,
                      border: Border.all(
                        color: AppTheme.dangerText.withAlpha(70),
                      ),
                    ),
                    child: Text(
                      _errorMessage!,
                      style: const TextStyle(
                        color: AppTheme.dangerText,
                        fontSize: 12,
                      ),
                    ),
                  ),

                // Target Selector Buttons
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Đối tượng vi phạm',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 12,
                          color: AppTheme.slate600,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Row(
                        children: [
                          _buildTargetTypeButton('Xe khách'),
                          const SizedBox(width: 6),
                          _buildTargetTypeButton('Kiosk'),
                          const SizedBox(width: 6),
                          _buildTargetTypeButton('Cá nhân'),
                        ],
                      ),
                    ],
                  ),
                ),

                // Violator Details Card
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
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
                      if (_targetType == 'Kiosk') ...[
                        const Text(
                          '1. Chọn Kiosk vi phạm',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 12,
                            color: AppTheme.darkSlate,
                          ),
                        ),
                        const SizedBox(height: 6),
                        DropdownButtonFormField<KioskMetaItem>(
                          isExpanded: true,
                          initialValue: _selectedKiosk,
                          decoration: InputDecoration(
                            border: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusMedium,
                              ),
                              borderSide: const BorderSide(
                                color: AppTheme.slate300,
                              ),
                            ),
                            contentPadding: const EdgeInsets.symmetric(
                              horizontal: 12,
                              vertical: 10,
                            ),
                          ),
                          items: (_meta?.kiosks ?? []).map((k) {
                            return DropdownMenuItem(
                              value: k,
                              child: Text(
                                '${k.name.isNotEmpty ? k.name : k.code} (${k.floor}) - ${k.customerName ?? "Chưa thuê"}',
                                style: const TextStyle(fontSize: 12),
                              ),
                            );
                          }).toList(),
                          onChanged: (val) =>
                              _updateStateFromPart(() => _selectedKiosk = val),
                        ),
                      ] else if (_targetType == 'Xe khách') ...[
                        const Text(
                          'Biển kiểm soát:',
                          style: TextStyle(
                            fontSize: 11,
                            color: AppTheme.textMuted,
                          ),
                        ),
                        const SizedBox(height: 4),
                        TextField(
                          controller: _vehiclePlateController,
                          textCapitalization: TextCapitalization.characters,
                          style: const TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w900,
                            color: AppTheme.warningText,
                          ),
                          decoration: InputDecoration(
                            hintText: 'VD: 75B-018.92',
                            filled: true,
                            fillColor: AppTheme.warningBg,
                            border: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusMedium,
                              ),
                              borderSide: const BorderSide(
                                color: AppTheme.brandAmber,
                              ),
                            ),
                            contentPadding: const EdgeInsets.symmetric(
                              horizontal: 12,
                              vertical: 8,
                            ),
                          ),
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          'Nhà xe / Tài xế:',
                          style: TextStyle(
                            fontSize: 11,
                            color: AppTheme.textMuted,
                          ),
                        ),
                        const SizedBox(height: 4),
                        TextField(
                          controller: _violatorNameController,
                          style: const TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                          ),
                          decoration: InputDecoration(
                            hintText: 'VD: Nguyễn Văn A (Nhà xe...)',
                            border: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusMedium,
                              ),
                              borderSide: const BorderSide(
                                color: AppTheme.slate300,
                              ),
                            ),
                            contentPadding: const EdgeInsets.symmetric(
                              horizontal: 12,
                              vertical: 8,
                            ),
                          ),
                        ),
                      ] else ...[
                        const Text(
                          'Họ tên cá nhân vi phạm:',
                          style: TextStyle(
                            fontSize: 11,
                            color: AppTheme.textMuted,
                          ),
                        ),
                        const SizedBox(height: 4),
                        TextField(
                          controller: _violatorNameController,
                          style: const TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                          ),
                          decoration: InputDecoration(
                            hintText: 'Nhập họ tên hoặc số CCCD người vi phạm',
                            border: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusMedium,
                              ),
                              borderSide: const BorderSide(
                                color: AppTheme.slate300,
                              ),
                            ),
                            contentPadding: const EdgeInsets.symmetric(
                              horizontal: 12,
                              vertical: 8,
                            ),
                          ),
                        ),
                      ],
                      if (_targetType == 'Kiosk' &&
                          (_selectedKiosk?.floor.trim().isNotEmpty ??
                              false)) ...[
                        const SizedBox(height: 8),
                        Text(
                          'Khu vực: ${_selectedKiosk!.floor.trim()}',
                          style: const TextStyle(
                            fontSize: 11.5,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.darkSlate,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),

                // Hành vi vi phạm & Mức phạt Card
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.slate200),
                    boxShadow: AppTheme.cardShadow,
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        '2. Hành vi vi phạm & Mức phạt',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 12,
                          color: AppTheme.darkSlate,
                        ),
                      ),
                      const SizedBox(height: 6),
                      DropdownButtonFormField<ViolationCatalogItem>(
                        isExpanded: true,
                        initialValue: _selectedCatalog,
                        decoration: InputDecoration(
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(
                              AppTheme.radiusMedium,
                            ),
                            borderSide: const BorderSide(
                              color: AppTheme.slate300,
                            ),
                          ),
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 12,
                            vertical: 10,
                          ),
                        ),
                        items: (_meta?.catalogs ?? []).map((c) {
                          return DropdownMenuItem(
                            value: c,
                            child: Text(
                              '${c.name} (${CurrencyFormatter.formatVnd(c.fineAmount)})',
                              style: AppTheme.tabularNums(
                                const TextStyle(fontSize: 12),
                              ),
                            ),
                          );
                        }).toList(),
                        onChanged: (val) {
                          _updateStateFromPart(() {
                            _selectedCatalog = val;
                            if (val != null) {
                              _fineController.text = val.fineAmount
                                  .toStringAsFixed(0);
                            }
                          });
                        },
                      ),
                      const SizedBox(height: 8),
                      TextField(
                        controller: _fineController,
                        keyboardType: TextInputType.number,
                        style: AppTheme.tabularNums(
                          const TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w900,
                            color: AppTheme.dangerText,
                          ),
                        ),
                        decoration: InputDecoration(
                          labelText: 'Số tiền phạt quy định (VNĐ)',
                          prefixIcon: const Icon(
                            Icons.gavel,
                            color: AppTheme.dangerText,
                            size: 18,
                          ),
                          border: OutlineInputBorder(
                            borderRadius: AppTheme.roundedSmall,
                            borderSide: const BorderSide(
                              color: AppTheme.cardBorder,
                            ),
                          ),
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 12,
                            vertical: 8,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),

                // Mô tả & Ảnh bằng chứng Card
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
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
                      const Text(
                        '3. Mô tả sự việc & Ảnh bằng chứng',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 12,
                          color: AppTheme.darkSlate,
                        ),
                      ),
                      const SizedBox(height: 6),
                      TextField(
                        controller: _descController,
                        maxLines: 3,
                        style: const TextStyle(fontSize: 12),
                        decoration: InputDecoration(
                          hintText:
                              'Mô tả chi tiết thời gian, địa điểm, hiện trạng vi phạm trật tự/quy chế bến...',
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(
                              AppTheme.radiusMedium,
                            ),
                            borderSide: const BorderSide(
                              color: AppTheme.slate300,
                            ),
                          ),
                          contentPadding: const EdgeInsets.all(10),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          OutlinedButton.icon(
                            onPressed: _takePhoto,
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 12,
                                vertical: 8,
                              ),
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(8),
                              ),
                            ),
                            icon: const Icon(Icons.camera_alt, size: 16),
                            label: const Text(
                              'Chụp ảnh',
                              style: TextStyle(fontSize: 11.5),
                            ),
                          ),
                          const SizedBox(width: 8),
                          OutlinedButton.icon(
                            onPressed: _pickPhotos,
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 12,
                                vertical: 8,
                              ),
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(8),
                              ),
                            ),
                            icon: const Icon(Icons.photo_library, size: 16),
                            label: const Text(
                              'Thư viện',
                              style: TextStyle(fontSize: 11.5),
                            ),
                          ),
                        ],
                      ),
                      if (_evidencePhotos.isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: _evidencePhotos.asMap().entries.map((
                            entry,
                          ) {
                            return Chip(
                              avatar: const Icon(Icons.image, size: 14),
                              label: Text(
                                entry.value.name,
                                style: const TextStyle(fontSize: 10.5),
                              ),
                              onDeleted: () => _updateStateFromPart(
                                () => _evidencePhotos.removeAt(entry.key),
                              ),
                            );
                          }).toList(),
                        ),
                      ],
                    ],
                  ),
                ),

                // 4. Digital Signature Pad cho người vi phạm / đại diện
                DigitalSignatureCard(
                  title: '4. Chữ ký Người vi phạm / Đại diện',
                  signerName: _getViolatorDisplayName(),
                  roleLabel: _targetType == 'Kiosk'
                      ? 'Đại diện Kiosk'
                      : (_targetType == 'Xe khách'
                            ? 'Tài xế / Nhà xe'
                            : 'Người vi phạm'),
                  signatureBytes: _violatorSignatureBytes,
                  signedAtText: _violatorSignatureTime,
                  onTapSign: _openViolatorSignaturePad,
                  onTapClear: () => _updateStateFromPart(() {
                    _violatorSignatureBytes = null;
                    _violatorSignatureTime = null;
                  }),
                ),

                // 5. Digital signature card cán bộ lập biên bản
                Container(
                  margin: const EdgeInsets.only(bottom: 14),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
                    border: Border.all(color: AppTheme.slate200),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Expanded(
                            child: Text(
                              '5. Cán bộ lập biên bản',
                              style: TextStyle(
                                fontWeight: FontWeight.w800,
                                fontSize: 12,
                                color: AppTheme.darkSlate,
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
                              color: AppTheme.brandPrimaryLight,
                              borderRadius: BorderRadius.circular(
                                AppTheme.radiusSmall,
                              ),
                            ),
                            child: Text(
                              _staffSignatureBytes != null
                                  ? 'Ký cảm ứng ✓'
                                  : 'Ký số e-Sign ✓',
                              style: const TextStyle(
                                color: AppTheme.brandPrimaryDark,
                                fontSize: 9.5,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Builder(
                        builder: (context) {
                          final user = ref
                              .watch(authControllerProvider)
                              .session
                              ?.user;
                          final sName = (user != null && user.name.isNotEmpty)
                              ? user.name
                              : 'Cán bộ trực ca';
                          final sCode =
                              user?.employeeCode ??
                              (user?.id != null ? 'NV-${user!.id}' : '--');
                          final sDept =
                              user?.department ??
                              'Đội Trật tự Bến xe Phía Nam TP. Huế';
                          return Text(
                            'Cán bộ: $sName ($sCode • $sDept)',
                            style: const TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.slate600,
                            ),
                          );
                        },
                      ),
                      const SizedBox(height: 8),
                      if (_staffSignatureBytes != null) ...[
                        Container(
                          width: double.infinity,
                          height: 80,
                          padding: const EdgeInsets.all(4),
                          decoration: BoxDecoration(
                            color: AppTheme.slate50,
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: AppTheme.slate300),
                          ),
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(
                              AppTheme.radiusSmall,
                            ),
                            child: Image.memory(
                              _staffSignatureBytes!,
                              fit: BoxFit.contain,
                            ),
                          ),
                        ),
                        const SizedBox(height: 6),
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                'Đã ký: ${_staffSignatureTime ?? ""}',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 10,
                                  color: AppTheme.brandPrimaryDark,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                            TextButton.icon(
                              onPressed: _openStaffSignaturePad,
                              icon: const Icon(Icons.edit_outlined, size: 14),
                              label: const Text(
                                'Ký lại',
                                style: TextStyle(fontSize: 11),
                              ),
                            ),
                          ],
                        ),
                      ] else ...[
                        Semantics(
                          button: true,
                          label: 'Ký tay xác thực của cán bộ lập biên bản',
                          child: InkWell(
                            onTap: _openStaffSignaturePad,
                            borderRadius: BorderRadius.circular(8),
                            child: Container(
                              width: double.infinity,
                              height: 48,
                              decoration: BoxDecoration(
                                color: AppTheme.slate50,
                                borderRadius: BorderRadius.circular(8),
                                border: Border.all(color: AppTheme.slate300),
                              ),
                              child: Padding(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 8,
                                ),
                                child: Row(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    const Icon(
                                      Icons.verified_user_outlined,
                                      size: 16,
                                      color: AppTheme.brandPrimaryDark,
                                    ),
                                    const SizedBox(width: 6),
                                    Expanded(
                                      child: Text(
                                        '[${ref.watch(authControllerProvider).session?.user.name ?? "Cán bộ"} - Chạm để ký tay xác thực]',
                                        textAlign: TextAlign.center,
                                        overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(
                                          fontSize: 10.5,
                                          color: AppTheme.brandPrimaryDark,
                                          fontStyle: FontStyle.italic,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),

                // Submit Button in Rose
                SizedBox(
                  height: 48,
                  child: ElevatedButton.icon(
                    onPressed: _isSubmitting ? null : _submitViolation,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.dangerText,
                      foregroundColor: Colors.white,
                      elevation: 2,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(
                          AppTheme.radiusMedium,
                        ),
                      ),
                    ),
                    icon: const Icon(Icons.send_rounded, size: 18),
                    label: _isSubmitting
                        ? const CircularProgressIndicator(color: Colors.white)
                        : const Text(
                            'BAN HÀNH BIÊN BẢN ĐIỆN TỬ',
                            style: TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.w900,
                              fontSize: 13,
                              letterSpacing: 0.5,
                            ),
                          ),
                  ),
                ),
                const SizedBox(height: 24),
              ],
            ),
    );
  }
}
