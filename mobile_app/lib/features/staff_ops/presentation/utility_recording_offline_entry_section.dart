part of 'utility_recording_screen.dart';

extension _UtilityOfflineEntryCardSection on _UtilityRecordingScreenState {
  Widget _buildOfflineEntryCard() {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.brandAmber),
        boxShadow: AppTheme.cardShadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Row(
            children: [
              Icon(
                Icons.cloud_off_rounded,
                color: AppTheme.warningText,
                size: 20,
              ),
              SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Chế độ ghi nhận ngoại tuyến',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w900,
                    color: AppTheme.darkSlate,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          const Text(
            'Không tải được thông tin Kiosk từ máy chủ. Nhập chỉ số thực tế và lưu bản nháp; hệ thống sẽ tự xác định hợp đồng khi đồng bộ trở lại.',
            style: TextStyle(
              fontSize: 11.5,
              color: AppTheme.textMuted,
              height: 1.35,
            ),
          ),
          const SizedBox(height: 12),
          TextField(
            key: const ValueKey('offline_elec_new_index_field'),
            controller: _elecNewController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(
              labelText: 'Chỉ số Điện mới (kWh)',
              hintText: 'Nhập số điện mới...',
              suffixText: 'kWh',
              border: OutlineInputBorder(borderRadius: AppTheme.roundedMedium),
            ),
          ),
          const SizedBox(height: 10),
          TextField(
            key: const ValueKey('offline_water_new_index_field'),
            controller: _waterNewController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(
              labelText: 'Chỉ số Nước mới (m³)',
              hintText: 'Nhập số nước mới...',
              suffixText: 'm³',
              border: OutlineInputBorder(borderRadius: AppTheme.roundedMedium),
            ),
          ),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: _isMeterReset ? AppTheme.warningBg : AppTheme.slate50,
              borderRadius: AppTheme.roundedMedium,
              border: Border.all(
                color: _isMeterReset
                    ? AppTheme.brandAmber
                    : AppTheme.cardBorder,
              ),
            ),
            child: Row(
              children: [
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Đồng hồ quay vòng / Thay mới',
                        style: TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.bold,
                          color: AppTheme.darkSlate,
                        ),
                      ),
                      Text(
                        'Bật nếu công tơ vừa thay hoặc quay vòng về 0',
                        style: TextStyle(
                          fontSize: 10.5,
                          color: AppTheme.textMuted,
                        ),
                      ),
                    ],
                  ),
                ),
                Switch.adaptive(
                  key: const ValueKey('offline_meter_reset_switch'),
                  value: _isMeterReset,
                  activeThumbColor: AppTheme.brandAmber,
                  onChanged: (val) =>
                      _updateStateFromPart(() => _isMeterReset = val),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              OutlinedButton.icon(
                onPressed: () => _pickPhoto(ImageSource.camera),
                icon: const Icon(Icons.photo_camera, size: 18),
                label: const Text('Chụp ảnh công tơ'),
              ),
              OutlinedButton.icon(
                onPressed: () => _pickPhoto(ImageSource.gallery),
                icon: const Icon(Icons.photo_library_outlined, size: 18),
                label: const Text('Chọn ảnh'),
              ),
            ],
          ),
          if (_meterPhoto != null) ...[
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
          ],
          const SizedBox(height: 8),
          TextField(
            key: const ValueKey('offline_notes_field'),
            controller: _notesController,
            maxLines: 2,
            decoration: InputDecoration(
              labelText: 'Ghi chú hiện trường (tùy chọn)',
              hintText: 'VD: Đồng hồ mới thay hoặc kiểm tra trực tiếp...',
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(AppTheme.radiusMedium),
              ),
            ),
          ),
          const SizedBox(height: 12),
          ConstrainedBox(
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
        ],
      ),
    );
  }
}
