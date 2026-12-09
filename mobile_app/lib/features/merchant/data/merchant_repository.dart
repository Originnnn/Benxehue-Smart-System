import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_providers.dart';
import '../domain/merchant_models.dart';

final merchantRepositoryProvider = Provider<MerchantRepository>(
  (ref) => MerchantRepository(ref.watch(apiClientProvider)),
);

class MerchantRepository {
  MerchantRepository(this._apiClient);

  final ApiClient _apiClient;

  /// Lấy tổng quan mặt bằng, hợp đồng và tình hình thanh toán của Tiểu thương
  Future<MerchantOverview> fetchOverview() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/merchant/overview',
      );
      final data = ApiClient.unwrapDataMap(response);
      return MerchantOverview.fromJson(data);
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tải được tổng quan Tiểu thương.');
    }
  }

  /// Danh sách hóa đơn điện nước & dịch vụ theo Kiosk
  Future<List<MerchantUtilityBill>> fetchUtilityBills({
    String? status,
    int? kioskId,
    String? billingMonth,
  }) async {
    try {
      final queryParams = <String, dynamic>{
        if (status != null && status.isNotEmpty) 'status': status,
        'kiosk_id': ?kioskId,
        if (billingMonth != null && billingMonth.isNotEmpty) 'billing_month': billingMonth,
      };

      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/merchant/utility-bills',
        queryParameters: queryParams,
      );
      final list = ApiClient.unwrapDataList(response);
      return list.map((e) => MerchantUtilityBill.fromJson(e as Map<String, dynamic>)).toList();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tải được danh sách hóa đơn điện nước.');
    }
  }

  /// Sinh mã VietQR động thanh toán hóa đơn điện nước
  Future<MerchantBillQrResult> generateBillPaymentQr(int billId) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/merchant/utility-bills/$billId/qr',
      );
      final data = ApiClient.unwrapDataMap(response);
      return MerchantBillQrResult.fromJson(data);
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tạo được mã VietQR cho hóa đơn này.');
    }
  }

  /// Danh sách kỳ thanh toán tiền thuê mặt bằng Kiosk
  Future<List<MerchantRentSchedule>> fetchRentSchedules({int? kioskId}) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/merchant/rent-schedules',
        queryParameters: kioskId != null ? <String, dynamic>{'kiosk_id': kioskId} : null,
      );
      final list = ApiClient.unwrapDataList(response);
      return list
          .whereType<Map<String, dynamic>>()
          .map(MerchantRentSchedule.fromJson)
          .toList();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tải được lịch thanh toán tiền thuê.');
    }
  }

  /// Sinh mã VietQR động thanh toán kỳ tiền thuê mặt bằng
  Future<MerchantBillQrResult> generateRentScheduleQr(int scheduleId) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/merchant/rent-schedules/$scheduleId/qr',
      );
      final data = ApiClient.unwrapDataMap(response);
      return MerchantBillQrResult(
        billId: (data['schedule_id'] as num?)?.toInt() ?? scheduleId,
        referenceCode: (data['reference_code'] ?? '').toString(),
        billingMonth: 'Kỳ thuê',
        kioskCode: (data['kiosk_code'] ?? '').toString(),
        kioskName: (data['kiosk_code'] ?? 'Kiosk').toString(),
        status: 'pending',
        totalAmount: (data['total_amount'] as num?)?.toDouble() ?? 0.0,
        vietqr: MerchantVietQrData.fromJson(data['vietqr'] as Map<String, dynamic>? ?? const {}),
      );
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tạo được mã VietQR cho kỳ thanh toán này.');
    }
  }

  /// Gửi yêu cầu gia hạn hợp đồng thuê Kiosk
  Future<String> requestContractRenewal({
    required int contractId,
    int durationMonths = 12,
    String? notes,
  }) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/merchant/contracts/$contractId/renewal-request',
        data: <String, dynamic>{
          'duration_months': durationMonths,
          if (notes != null && notes.trim().isNotEmpty) 'notes': notes.trim(),
        },
      );
      final data = ApiClient.unwrapDataMap(response);
      return (data['message'] ?? 'Đã gửi yêu cầu gia hạn hợp đồng thành công.').toString();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không gửi được yêu cầu gia hạn hợp đồng.');
    }
  }

  /// Chi tiết hóa đơn (điện nước hoặc tiền thuê mặt bằng)
  Future<MerchantInvoiceDetail> fetchInvoiceDetail({
    required String invoiceType,
    required int invoiceId,
  }) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/merchant/invoices/$invoiceType/$invoiceId',
      );
      final data = ApiClient.unwrapDataMap(response);
      return MerchantInvoiceDetail.fromJson(data);
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tải được chi tiết hóa đơn.');
    }
  }

  /// Danh sách biên bản vi phạm của tiểu thương
  Future<List<MerchantViolation>> fetchViolations() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/merchant/violations',
      );
      final list = ApiClient.unwrapDataList(response);
      return list.map((e) => MerchantViolation.fromJson(e as Map<String, dynamic>)).toList();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tải được danh sách vi phạm.');
    }
  }

  /// Gửi phản hồi giải trình và ảnh minh chứng khắc phục vi phạm
  Future<Map<String, dynamic>> submitViolationFeedback({
    required int violationId,
    required String tenantFeedback,
    List<XFile>? feedbackImages,
  }) async {
    try {
      final mapData = <String, dynamic>{
        'tenant_feedback': tenantFeedback,
      };

      if (feedbackImages != null && feedbackImages.isNotEmpty) {
        final multiFiles = <MultipartFile>[];
        for (final img in feedbackImages) {
          final bytes = await img.readAsBytes();
          multiFiles.add(
            MultipartFile.fromBytes(
              bytes,
              filename: img.name.isNotEmpty ? img.name : 'feedback_${DateTime.now().millisecondsSinceEpoch}.jpg',
            ),
          );
        }
        mapData['feedback_images[]'] = multiFiles;
      }

      final formData = FormData.fromMap(mapData);
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/merchant/violations/$violationId/feedback',
        data: formData,
      );

      return ApiClient.unwrapDataMap(response);
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không gửi được phản hồi giải trình.');
    }
  }

  /// Đăng ký FCM Device Token
  Future<void> registerDeviceToken({
    required String fcmToken,
    String platform = 'android',
    String? deviceName,
  }) async {
    try {
      await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/devices/register-token',
        data: {
          'fcm_token': fcmToken,
          'platform': platform,
          'device_name': ?deviceName,
        },
      );
    } catch (e) {
      // Ghi log nhẹ hoặc bỏ qua nếu lỗi mạng, không chặn flow người dùng
    }
  }

  /// Tải về file PDF chứng từ điện tử từ Backend (DomPDF)
  Future<List<int>> downloadInvoicePdfBytes({
    required String invoiceType,
    required int invoiceId,
  }) async {
    try {
      final response = await _apiClient.dio.get<List<int>>(
        '/v1/merchant/invoices/$invoiceType/$invoiceId/pdf',
        options: Options(responseType: ResponseType.bytes),
      );
      final bytes = response.data;
      if (bytes == null || bytes.isEmpty) {
        throw const ApiException('Tệp PDF trả về rỗng.');
      }
      return bytes;
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không tải được file PDF chứng từ.');
    }
  }
}
