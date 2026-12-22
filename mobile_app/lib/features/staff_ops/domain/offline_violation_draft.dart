/// Mô hình lưu nháp biên bản vi phạm ngoại tuyến khi cán bộ tác nghiệp ở khu vực mất sóng.
class OfflineViolationDraft {
  const OfflineViolationDraft({
    required this.id,
    this.idempotencyKey = '',
    required this.targetType,
    required this.violationCatalogId,
    required this.catalogTitle,
    required this.description,
    this.fineAmount,
    required this.createdAt,
    this.kioskId,
    this.kioskLabel,
    this.vehiclePlate,
    this.violatorName,
    this.evidencePaths = const [],
    this.violatorSignaturePath,
    this.staffSignaturePath,
    this.syncStatus = 'pending',
    this.errorMessage,
    this.attempts = 0,
    this.nextRetryAt,
    this.retryable = true,
    this.lastStatusCode,
  });

  final String id;
  final String idempotencyKey;
  final String targetType; // 'kiosk' | 'vehicle' | 'person'
  final int? kioskId;
  final String? kioskLabel;
  final String? vehiclePlate;
  final String? violatorName;
  final int violationCatalogId;
  final String catalogTitle;
  final String description;

  /// null = người dùng để trống ô tiền → server dùng mức phạt catalog.
  /// Không bao giờ tự quy về 0.0.
  final double? fineAmount;
  final List<String> evidencePaths;
  final String? violatorSignaturePath;
  final String? staffSignaturePath;
  final DateTime createdAt;
  final String syncStatus; // 'pending' | 'failed' | 'synced'
  final String? errorMessage;
  final int attempts;
  final DateTime? nextRetryAt;
  final bool retryable;
  final int? lastStatusCode;

  OfflineViolationDraft copyWith({
    String? idempotencyKey,
    List<String>? evidencePaths,
    String? violatorSignaturePath,
    String? staffSignaturePath,
    String? syncStatus,
    String? errorMessage,
    bool clearErrorMessage = false,
    double? fineAmount,
    int? attempts,
    DateTime? nextRetryAt,
    bool clearNextRetryAt = false,
    bool? retryable,
    int? lastStatusCode,
    bool clearLastStatusCode = false,
  }) {
    return OfflineViolationDraft(
      id: id,
      idempotencyKey: idempotencyKey ?? this.idempotencyKey,
      targetType: targetType,
      kioskId: kioskId,
      kioskLabel: kioskLabel,
      vehiclePlate: vehiclePlate,
      violatorName: violatorName,
      violationCatalogId: violationCatalogId,
      catalogTitle: catalogTitle,
      description: description,
      fineAmount: fineAmount ?? this.fineAmount,
      evidencePaths: evidencePaths ?? this.evidencePaths,
      violatorSignaturePath:
          violatorSignaturePath ?? this.violatorSignaturePath,
      staffSignaturePath: staffSignaturePath ?? this.staffSignaturePath,
      createdAt: createdAt,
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

  /// Có đủ điều kiện để auto-sync thử lại ở thời điểm [now] không.
  bool isAutoSyncEligibleAt(DateTime now) {
    if (syncStatus == 'synced' || !retryable) return false;
    final next = nextRetryAt;
    return next == null || !next.isAfter(now);
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'idempotency_key': idempotencyKey,
    'target_type': targetType,
    'kiosk_id': kioskId,
    'kiosk_label': kioskLabel,
    'vehicle_plate': vehiclePlate,
    'violator_name': violatorName,
    'violation_catalog_id': violationCatalogId,
    'catalog_title': catalogTitle,
    'description': description,
    if (fineAmount != null) 'fine_amount': fineAmount,
    'evidence_paths': evidencePaths,
    'violator_signature_path': violatorSignaturePath,
    'staff_signature_path': staffSignaturePath,
    'created_at': createdAt.toIso8601String(),
    'sync_status': syncStatus,
    'error_message': errorMessage,
    'attempts': attempts,
    'next_retry_at': nextRetryAt?.toIso8601String(),
    'retryable': retryable,
    'last_status_code': lastStatusCode,
  };

  factory OfflineViolationDraft.fromJson(Map<String, dynamic> json) {
    final rawPaths = json['evidence_paths'] as List? ?? const [];
    final rawFine = json['fine_amount'];
    double? parsedFine;
    if (rawFine is num) {
      parsedFine = rawFine.toDouble();
    } else if (rawFine is String) {
      parsedFine = double.tryParse(rawFine);
    }
    // Legacy 0.0 nghĩa là ô tiền trống — không tự hiểu là người dùng nhập 0.
    if (parsedFine != null && parsedFine <= 0) parsedFine = null;
    return OfflineViolationDraft(
      id: (json['id'] ?? '').toString(),
      idempotencyKey: (json['idempotency_key'] ?? json['id'] ?? '').toString(),
      targetType: (json['target_type'] ?? 'kiosk').toString(),
      kioskId: (json['kiosk_id'] as num?)?.toInt(),
      kioskLabel: json['kiosk_label']?.toString(),
      vehiclePlate: json['vehicle_plate']?.toString(),
      violatorName: json['violator_name']?.toString(),
      violationCatalogId: (json['violation_catalog_id'] as num?)?.toInt() ?? 0,
      catalogTitle: (json['catalog_title'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
      fineAmount: parsedFine,
      evidencePaths: rawPaths.map((e) => e.toString()).toList(),
      violatorSignaturePath: json['violator_signature_path']?.toString(),
      staffSignaturePath: json['staff_signature_path']?.toString(),
      createdAt:
          DateTime.tryParse((json['created_at'] ?? '').toString()) ??
          DateTime.now(),
      syncStatus: (json['sync_status'] ?? 'pending').toString(),
      errorMessage: json['error_message']?.toString(),
      attempts: (json['attempts'] as num?)?.toInt() ?? 0,
      nextRetryAt: json['next_retry_at'] != null
          ? DateTime.tryParse(json['next_retry_at'].toString())
          : null,
      retryable: json['retryable'] as bool? ?? true,
      lastStatusCode: (json['last_status_code'] as num?)?.toInt(),
    );
  }
}
