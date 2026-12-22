import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_providers.dart';
import '../domain/staff_models.dart';

final staffRepositoryProvider = Provider<StaffRepository>(
  (ref) => StaffRepository(ref.watch(apiClientProvider)),
);

class StaffRepository {
  StaffRepository(this._apiClient);

  final ApiClient _apiClient;

  /// Lấy thông tin Kiosk, Hợp đồng và Chỉ số kỳ trước để preview
  Future<UtilityPreviewBundle> fetchUtilityPreview(String kioskCode) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/staff/kiosks/${Uri.encodeComponent(kioskCode.trim())}/utility-preview',
      );
      final data = ApiClient.unwrapDataMap(response);
      return UtilityPreviewBundle.fromJson(data);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được thông tin Kiosk $kioskCode.',
      );
    }
  }

  /// Gửi chỉ số điện nước mới và ảnh công tơ
  Future<UtilityBillSubmissionResult> recordUtilityBill({
    required int contractId,
    required double electricityNewIndex,
    required double waterNewIndex,
    String? billingMonth,
    bool isMeterReset = false,
    String? notes,
    XFile? meterPhoto,
    String? idempotencyKey,
  }) async {
    try {
      final mapData = <String, dynamic>{
        'contract_id': contractId,
        'electricity_new_index': electricityNewIndex,
        'water_new_index': waterNewIndex,
        'is_meter_reset': isMeterReset ? 1 : 0,
        if (billingMonth != null && billingMonth.isNotEmpty)
          'billing_month': billingMonth,
        if (notes != null && notes.isNotEmpty) 'notes': notes,
        if (idempotencyKey != null && idempotencyKey.isNotEmpty)
          'idempotency_key': idempotencyKey,
      };

      if (meterPhoto != null) {
        final bytes = await meterPhoto.readAsBytes();
        mapData['meter_photo'] = MultipartFile.fromBytes(
          bytes,
          filename: meterPhoto.name.isNotEmpty
              ? meterPhoto.name
              : 'meter_photo.jpg',
        );
      }

      final formData = FormData.fromMap(mapData);
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/staff/utility-bills',
        data: formData,
      );

      final data = ApiClient.unwrapDataMap(response);
      return UtilityBillSubmissionResult.fromJson(data);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không lưu được chỉ số điện nước.',
      );
    }
  }

  /// Lấy danh mục vi phạm & danh sách Kiosk
  Future<ViolationsMetaBundle> fetchViolationsMeta() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/staff/violations/meta',
      );
      final data = ApiClient.unwrapDataMap(response);
      return ViolationsMetaBundle.fromJson(data);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được danh mục vi phạm.',
      );
    }
  }

  /// Lập biên bản vi phạm Kiosk/Xe/Cá nhân kèm nhiều ảnh hiện trường
  Future<ViolationSubmissionResult> reportViolation({
    String targetType = 'kiosk',
    int? kioskId,
    String? vehiclePlate,
    String? violatorName,
    required int violationCatalogId,
    required String description,
    String? title,
    double? fineAmount,
    List<XFile> evidenceImages = const [],
    String? idempotencyKey,
  }) async {
    try {
      final mapData = <String, dynamic>{
        'target_type': targetType,
        'kiosk_id': ?kioskId,
        if (vehiclePlate != null && vehiclePlate.trim().isNotEmpty)
          'vehicle_plate': vehiclePlate.trim(),
        if (violatorName != null && violatorName.trim().isNotEmpty)
          'violator_name': violatorName.trim(),
        'violation_catalog_id': violationCatalogId,
        'description': description,
        if (title != null && title.isNotEmpty) 'title': title,
        if (fineAmount != null && fineAmount > 0) 'fine_amount': fineAmount,
        if (idempotencyKey != null && idempotencyKey.isNotEmpty)
          'idempotency_key': idempotencyKey,
      };

      if (evidenceImages.isNotEmpty) {
        final List<MultipartFile> files = [];
        for (final img in evidenceImages) {
          final bytes = await img.readAsBytes();
          files.add(
            MultipartFile.fromBytes(
              bytes,
              filename: img.name.isNotEmpty ? img.name : 'evidence.jpg',
            ),
          );
        }
        mapData['evidence_images'] = files;
      }

      final formData = FormData.fromMap(mapData);
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/staff/violations',
        data: formData,
      );

      final data = ApiClient.unwrapDataMap(response);
      return ViolationSubmissionResult.fromJson(data);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không lập được biên bản vi phạm.',
      );
    }
  }

  /// Lấy dữ liệu giám sát cổng thời gian thực
  Future<GateMonitorSummary> fetchGateMonitorLive() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/staff/gate-monitor/live',
      );
      final body = response.data;
      if (body is! Map<String, dynamic>) {
        throw const ApiException('Phản hồi từ cổng bến không hợp lệ.');
      }
      return GateMonitorSummary.fromJson(body);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được dữ liệu giám sát cổng.',
      );
    }
  }

  /// Mở / Đóng Barie khẩn cấp
  Future<String> overrideBarrier({
    required String gateType,
    required String action,
    String? reason,
  }) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/staff/gate-monitor/barrier-override',
        data: <String, dynamic>{
          'gate_type': gateType,
          'action': action,
          if (reason != null && reason.isNotEmpty) 'reason': reason,
        },
      );
      final body = response.data;
      if (body is Map<String, dynamic> && body['message'] is String) {
        return body['message'] as String;
      }
      return 'Đã kích hoạt lệnh can thiệp barie thành công.';
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không thực hiện được lệnh can thiệp barie.',
      );
    }
  }

  /// Lấy danh bạ và giám sát hiện trạng Mặt bằng Kiosk bến bãi
  Future<StaffKioskDirectoryBundle> fetchKiosksDirectory({
    String? floor,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String, dynamic>{
        if (floor != null && floor.isNotEmpty && floor != 'all') 'floor': floor,
        if (status != null && status.isNotEmpty && status != 'all')
          'status': status,
        if (search != null && search.trim().isNotEmpty) 'search': search.trim(),
      };

      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/staff/kiosks',
        queryParameters: queryParams,
      );

      final body = response.data;
      if (body is! Map<String, dynamic>) {
        throw const ApiException('Dữ liệu danh bạ Kiosk không hợp lệ.');
      }
      return StaffKioskDirectoryBundle.fromJson(body);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được danh bạ mặt bằng Kiosk.',
      );
    }
  }

  /// Lấy danh sách chốt số điện nước & biên bản vi phạm gần đây
  Future<Map<String, dynamic>> fetchRecentRecords() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/staff/recent-records',
      );
      return ApiClient.unwrapDataMap(response);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được nhật ký tác nghiệp.',
      );
    }
  }
}
