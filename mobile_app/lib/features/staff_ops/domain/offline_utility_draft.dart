/// Mô hình dữ liệu bản ghi chỉ số công tơ điện nước lưu nháp ngoại tuyến.
class OfflineUtilityDraft {
  const OfflineUtilityDraft({
    required this.id,
    required this.contractId,
    required this.kioskCode,
    required this.kioskName,
    required this.customerName,
    required this.electricityOldIndex,
    required this.waterOldIndex,
    required this.electricityNewIndex,
    required this.waterNewIndex,
    this.billingMonth,
    this.isMeterReset = false,
    this.notes,
    this.photoPath,
    required this.recordedAt,
    this.syncStatus = 'pending',
    this.errorMessage,
  });

  final String id;
  final int contractId;
  final String kioskCode;
  final String kioskName;
  final String customerName;
  final double electricityOldIndex;
  final double waterOldIndex;
  final double electricityNewIndex;
  final double waterNewIndex;
  final String? billingMonth;
  final bool isMeterReset;
  final String? notes;
  final String? photoPath;
  final DateTime recordedAt;

  /// 'pending', 'synced', 'failed'
  final String syncStatus;
  final String? errorMessage;

  double get electricityUsage =>
      (isMeterReset || electricityNewIndex >= electricityOldIndex)
          ? (electricityNewIndex - electricityOldIndex).clamp(0.0, 999999.0)
          : 0.0;

  double get waterUsage =>
      (isMeterReset || waterNewIndex >= waterOldIndex)
          ? (waterNewIndex - waterOldIndex).clamp(0.0, 999999.0)
          : 0.0;

  OfflineUtilityDraft copyWith({
    String? id,
    int? contractId,
    String? kioskCode,
    String? kioskName,
    String? customerName,
    double? electricityOldIndex,
    double? waterOldIndex,
    double? electricityNewIndex,
    double? waterNewIndex,
    String? billingMonth,
    bool? isMeterReset,
    String? notes,
    String? photoPath,
    DateTime? recordedAt,
    String? syncStatus,
    String? errorMessage,
  }) {
    return OfflineUtilityDraft(
      id: id ?? this.id,
      contractId: contractId ?? this.contractId,
      kioskCode: kioskCode ?? this.kioskCode,
      kioskName: kioskName ?? this.kioskName,
      customerName: customerName ?? this.customerName,
      electricityOldIndex: electricityOldIndex ?? this.electricityOldIndex,
      waterOldIndex: waterOldIndex ?? this.waterOldIndex,
      electricityNewIndex: electricityNewIndex ?? this.electricityNewIndex,
      waterNewIndex: waterNewIndex ?? this.waterNewIndex,
      billingMonth: billingMonth ?? this.billingMonth,
      isMeterReset: isMeterReset ?? this.isMeterReset,
      notes: notes ?? this.notes,
      photoPath: photoPath ?? this.photoPath,
      recordedAt: recordedAt ?? this.recordedAt,
      syncStatus: syncStatus ?? this.syncStatus,
      errorMessage: errorMessage ?? this.errorMessage,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'contract_id': contractId,
      'kiosk_code': kioskCode,
      'kiosk_name': kioskName,
      'customer_name': customerName,
      'electricity_old_index': electricityOldIndex,
      'water_old_index': waterOldIndex,
      'electricity_new_index': electricityNewIndex,
      'water_new_index': waterNewIndex,
      'billing_month': billingMonth,
      'is_meter_reset': isMeterReset,
      'notes': notes,
      'photo_path': photoPath,
      'recorded_at': recordedAt.toIso8601String(),
      'sync_status': syncStatus,
      'error_message': errorMessage,
    };
  }

  factory OfflineUtilityDraft.fromJson(Map<String, dynamic> json) {
    return OfflineUtilityDraft(
      id: (json['id'] ?? '').toString(),
      contractId: (json['contract_id'] as num?)?.toInt() ?? 0,
      kioskCode: (json['kiosk_code'] ?? '---').toString(),
      kioskName: (json['kiosk_name'] ?? '---').toString(),
      customerName: (json['customer_name'] ?? '---').toString(),
      electricityOldIndex: (json['electricity_old_index'] as num?)?.toDouble() ?? 0.0,
      waterOldIndex: (json['water_old_index'] as num?)?.toDouble() ?? 0.0,
      electricityNewIndex: (json['electricity_new_index'] as num?)?.toDouble() ?? 0.0,
      waterNewIndex: (json['water_new_index'] as num?)?.toDouble() ?? 0.0,
      billingMonth: json['billing_month'] as String?,
      isMeterReset: json['is_meter_reset'] as bool? ?? false,
      notes: json['notes'] as String?,
      photoPath: json['photo_path'] as String?,
      recordedAt: json['recorded_at'] != null
          ? DateTime.tryParse(json['recorded_at'].toString()) ?? DateTime.now()
          : DateTime.now(),
      syncStatus: (json['sync_status'] ?? 'pending').toString(),
      errorMessage: json['error_message'] as String?,
    );
  }
}
