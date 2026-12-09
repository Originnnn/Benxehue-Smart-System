/// Mô hình lưu nháp biên bản vi phạm ngoại tuyến khi cán bộ tác nghiệp ở khu vực mất sóng.
class OfflineViolationDraft {
  const OfflineViolationDraft({
    required this.id,
    required this.targetType,
    required this.violationCatalogId,
    required this.catalogTitle,
    required this.description,
    required this.fineAmount,
    required this.createdAt,
    this.kioskId,
    this.kioskLabel,
    this.vehiclePlate,
    this.violatorName,
    this.evidencePaths = const [],
    this.syncStatus = 'pending',
    this.errorMessage,
  });

  final String id;
  final String targetType; // 'kiosk' | 'vehicle' | 'person'
  final int? kioskId;
  final String? kioskLabel;
  final String? vehiclePlate;
  final String? violatorName;
  final int violationCatalogId;
  final String catalogTitle;
  final String description;
  final double fineAmount;
  final List<String> evidencePaths;
  final DateTime createdAt;
  final String syncStatus; // 'pending' | 'failed' | 'synced'
  final String? errorMessage;

  OfflineViolationDraft copyWith({
    List<String>? evidencePaths,
    String? syncStatus,
    String? errorMessage,
  }) {
    return OfflineViolationDraft(
      id: id,
      targetType: targetType,
      kioskId: kioskId,
      kioskLabel: kioskLabel,
      vehiclePlate: vehiclePlate,
      violatorName: violatorName,
      violationCatalogId: violationCatalogId,
      catalogTitle: catalogTitle,
      description: description,
      fineAmount: fineAmount,
      evidencePaths: evidencePaths ?? this.evidencePaths,
      createdAt: createdAt,
      syncStatus: syncStatus ?? this.syncStatus,
      errorMessage: errorMessage ?? this.errorMessage,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'target_type': targetType,
        'kiosk_id': kioskId,
        'kiosk_label': kioskLabel,
        'vehicle_plate': vehiclePlate,
        'violator_name': violatorName,
        'violation_catalog_id': violationCatalogId,
        'catalog_title': catalogTitle,
        'description': description,
        'fine_amount': fineAmount,
        'evidence_paths': evidencePaths,
        'created_at': createdAt.toIso8601String(),
        'sync_status': syncStatus,
        'error_message': errorMessage,
      };

  factory OfflineViolationDraft.fromJson(Map<String, dynamic> json) {
    final rawPaths = json['evidence_paths'] as List? ?? const [];
    return OfflineViolationDraft(
      id: (json['id'] ?? '').toString(),
      targetType: (json['target_type'] ?? 'kiosk').toString(),
      kioskId: (json['kiosk_id'] as num?)?.toInt(),
      kioskLabel: json['kiosk_label']?.toString(),
      vehiclePlate: json['vehicle_plate']?.toString(),
      violatorName: json['violator_name']?.toString(),
      violationCatalogId: (json['violation_catalog_id'] as num?)?.toInt() ?? 0,
      catalogTitle: (json['catalog_title'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
      fineAmount: (json['fine_amount'] as num?)?.toDouble() ?? 0.0,
      evidencePaths: rawPaths.map((e) => e.toString()).toList(),
      createdAt: DateTime.tryParse((json['created_at'] ?? '').toString()) ?? DateTime.now(),
      syncStatus: (json['sync_status'] ?? 'pending').toString(),
      errorMessage: json['error_message']?.toString(),
    );
  }
}
