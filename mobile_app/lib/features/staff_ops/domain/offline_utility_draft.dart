import 'utility_meter_math.dart';

/// Mô hình dữ liệu bản ghi chỉ số công tơ điện nước lưu nháp ngoại tuyến.
class OfflineUtilityDraft {
  const OfflineUtilityDraft({
    required this.id,
    this.idempotencyKey = '',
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
    this.attempts = 0,
    this.nextRetryAt,
    this.retryable = true,
    this.lastStatusCode,
  });

  final String id;
  final String idempotencyKey;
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
  final int attempts;
  final DateTime? nextRetryAt;
  final bool retryable;
  final int? lastStatusCode;

  double get electricityUsage => UtilityMeterMath.usage(
    oldIndex: electricityOldIndex,
    newIndex: electricityNewIndex,
    isMeterReset: isMeterReset,
  );

  double get waterUsage => UtilityMeterMath.usage(
    oldIndex: waterOldIndex,
    newIndex: waterNewIndex,
    isMeterReset: isMeterReset,
  );

  /// Có đủ điều kiện để auto-sync thử lại ở thời điểm [now] không.
  bool isAutoSyncEligibleAt(DateTime now) {
    if (syncStatus == 'synced' || !retryable) return false;
    final next = nextRetryAt;
    return next == null || !next.isAfter(now);
  }

  OfflineUtilityDraft copyWith({
    String? id,
    String? idempotencyKey,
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
    bool clearErrorMessage = false,
    int? attempts,
    DateTime? nextRetryAt,
    bool clearNextRetryAt = false,
    bool? retryable,
    int? lastStatusCode,
    bool clearLastStatusCode = false,
  }) {
    return OfflineUtilityDraft(
      id: id ?? this.id,
      idempotencyKey: idempotencyKey ?? this.idempotencyKey,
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
      errorMessage: clearErrorMessage
          ? null
          : (errorMessage ?? this.errorMessage),
      attempts: attempts ?? this.attempts,
      nextRetryAt: clearNextRetryAt ? null : (nextRetryAt ?? this.nextRetryAt),
      retryable: retryable ?? this.retryable,
      lastStatusCode: clearLastStatusCode
          ? null
          : (lastStatusCode ?? this.lastStatusCode),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'idempotency_key': idempotencyKey,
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
      'attempts': attempts,
      'next_retry_at': nextRetryAt?.toIso8601String(),
      'retryable': retryable,
      'last_status_code': lastStatusCode,
    };
  }

  factory OfflineUtilityDraft.fromJson(Map<String, dynamic> json) {
    return OfflineUtilityDraft(
      id: (json['id'] ?? '').toString(),
      idempotencyKey: (json['idempotency_key'] ?? json['id'] ?? '').toString(),
      contractId: (json['contract_id'] as num?)?.toInt() ?? 0,
      kioskCode: (json['kiosk_code'] ?? '---').toString(),
      kioskName: (json['kiosk_name'] ?? '---').toString(),
      customerName: (json['customer_name'] ?? '---').toString(),
      electricityOldIndex:
          (json['electricity_old_index'] as num?)?.toDouble() ?? 0.0,
      waterOldIndex: (json['water_old_index'] as num?)?.toDouble() ?? 0.0,
      electricityNewIndex:
          (json['electricity_new_index'] as num?)?.toDouble() ?? 0.0,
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
      attempts: (json['attempts'] as num?)?.toInt() ?? 0,
      nextRetryAt: json['next_retry_at'] != null
          ? DateTime.tryParse(json['next_retry_at'].toString())
          : null,
      retryable: json['retryable'] as bool? ?? true,
      lastStatusCode: (json['last_status_code'] as num?)?.toInt(),
    );
  }
}
