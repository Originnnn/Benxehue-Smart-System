import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_providers.dart';
import '../domain/vetc_models.dart';

final vetcRepositoryProvider = Provider<VetcRepository>(
  (ref) => VetcRepository(ref.watch(apiClientProvider)),
);

class VetcTransactionPage {
  const VetcTransactionPage({
    required this.items,
    required this.currentPage,
    required this.lastPage,
    required this.total,
  });

  final List<VetcTransaction> items;
  final int currentPage;
  final int lastPage;
  final int total;
}

class VetcRepository {
  VetcRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<VetcPreset>> fetchPresets() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/public/vetc/presets',
      );
      final data = ApiClient.unwrapDataMap(response);
      final list = data['presets'] as List? ?? const [];
      return list
          .whereType<Map<String, dynamic>>()
          .map(VetcPreset.fromJson)
          .toList();
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được danh sách gợi ý.',
      );
    }
  }

  Future<VetcCardBundle> lookupPublic(
    String keyword, {
    int topupAmount = 500000,
  }) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/public/vetc/lookup',
        queryParameters: <String, dynamic>{
          'keyword': keyword.trim(),
          'topup_amount': topupAmount,
        },
      );
      return VetcCardBundle.fromJson(ApiClient.unwrapDataMap(response));
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tìm thấy Ví VETC phù hợp.',
      );
    }
  }

  Future<List<VetcWallet>> fetchFleetWallets() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/fleet/wallets',
      );
      final data = ApiClient.unwrapDataMap(response);
      final list = data['wallets'] as List? ?? const [];
      return list
          .whereType<Map<String, dynamic>>()
          .map(VetcWallet.fromJson)
          .toList();
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được danh sách Ví VETC.',
      );
    }
  }

  Future<List<VetcVehicle>> fetchFleetVehicles({int? walletId}) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/fleet/vehicles',
        queryParameters: walletId != null
            ? <String, dynamic>{'wallet_id': walletId}
            : null,
      );
      final data = ApiClient.unwrapDataMap(response);
      final list = data['items'] as List? ?? const [];
      return list
          .whereType<Map<String, dynamic>>()
          .map(VetcVehicle.fromJson)
          .toList();
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được danh sách phương tiện.',
      );
    }
  }

  Future<List<FleetSession>> fetchFleetSessions({
    int? walletId,
    bool activeOnly = false,
  }) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/fleet/sessions',
        queryParameters: <String, dynamic>{
          'wallet_id': ?walletId,
          if (activeOnly) 'active_only': true,
        },
      );
      final data = ApiClient.unwrapDataMap(response);
      final list = data['items'] as List? ?? const [];
      return list
          .whereType<Map<String, dynamic>>()
          .map(FleetSession.fromJson)
          .toList();
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được danh sách phiên ra vào bến.',
      );
    }
  }

  Future<VetcCardBundle> fetchFleetWalletDetail(
    int walletId, {
    int topupAmount = 500000,
  }) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/fleet/wallets/$walletId',
        queryParameters: <String, dynamic>{'topup_amount': topupAmount},
      );
      return VetcCardBundle.fromJson(ApiClient.unwrapDataMap(response));
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được chi tiết Ví VETC.',
      );
    }
  }

  Future<VetcTransactionPage> fetchFleetTransactions(
    int walletId, {
    String? type,
    String? plateNumber,
    int page = 1,
    int perPage = 20,
  }) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/fleet/wallets/$walletId/transactions',
        queryParameters: <String, dynamic>{
          'page': page,
          'per_page': perPage,
          if (type != null && type.isNotEmpty && type != 'all') 'type': type,
          if (plateNumber != null && plateNumber.isNotEmpty)
            'plate_number': plateNumber,
        },
      );
      final data = ApiClient.unwrapDataMap(response);
      final itemsRaw = data['items'] as List? ?? const [];
      final pagination =
          data['pagination'] as Map<String, dynamic>? ?? const {};

      return VetcTransactionPage(
        items: itemsRaw
            .whereType<Map<String, dynamic>>()
            .map(VetcTransaction.fromJson)
            .toList(),
        currentPage: (pagination['current_page'] as num?)?.toInt() ?? 1,
        lastPage: (pagination['last_page'] as num?)?.toInt() ?? 1,
        total: (pagination['total'] as num?)?.toInt() ?? itemsRaw.length,
      );
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được lịch sử giao dịch.',
      );
    }
  }

  Future<VietQrPayload> generateTopupQr({
    required bool isAuthenticated,
    int? walletId,
    required String walletCode,
    required int amount,
  }) async {
    try {
      if (isAuthenticated && walletId != null && walletId > 0) {
        final response = await _apiClient.dio.post<Map<String, dynamic>>(
          '/v1/fleet/wallets/$walletId/topup-qr',
          data: <String, dynamic>{'amount': amount},
        );
        return VietQrPayload.fromJson(ApiClient.unwrapDataMap(response));
      }

      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/public/vetc/topup-qr',
        data: <String, dynamic>{'wallet_code': walletCode, 'amount': amount},
      );
      return VietQrPayload.fromJson(ApiClient.unwrapDataMap(response));
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không khởi tạo được mã VietQR.');
    }
  }

  Future<VetcTopupOrder> pollTopupOrder(String topupCode) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/fleet/topup-orders/${Uri.encodeComponent(topupCode)}',
      );
      return VetcTopupOrder.fromJson(ApiClient.unwrapDataMap(response));
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không kiểm tra được trạng thái đơn nạp.',
      );
    }
  }

  Future<VetcWalletStatus> pollWalletStatus(String walletCode) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/payment/wallet-status',
        queryParameters: <String, dynamic>{'wallet_code': walletCode},
      );
      final body = response.data;
      if (body is! Map<String, dynamic> || body['success'] != true) {
        throw const ApiException('Không cập nhật được số dư ví.');
      }
      return VetcWalletStatus.fromJson(body);
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không kiểm tra được trạng thái ví.',
      );
    }
  }

  Future<String> simulateBankTransfer({
    required String content,
    required int amount,
  }) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/payment/simulate-transfer',
        data: <String, dynamic>{'content': content, 'amount': amount},
      );
      final body = response.data;
      if (body is! Map<String, dynamic> || body['success'] != true) {
        final msg = body is Map<String, dynamic>
            ? body['message'] as String?
            : null;
        throw ApiException(msg ?? 'Giả lập chuyển khoản thất bại.');
      }
      return (body['message'] ?? 'Đã ghi nhận giao dịch ngân hàng thành công.')
          .toString();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Lỗi khi giả lập tiền về.');
    }
  }

  Future<FleetSession> fetchSessionDetail(int sessionId) async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/fleet/sessions/$sessionId',
      );
      return FleetSession.fromJson(ApiClient.unwrapDataMap(response));
    } catch (e) {
      throw ApiClient.parseError(
        e,
        fallback: 'Không tải được chi tiết phiên đỗ xe.',
      );
    }
  }

  Future<String> reportSessionIssue(
    int sessionId, {
    required String issueType,
    String? description,
  }) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/fleet/sessions/$sessionId/issue',
        data: <String, dynamic>{
          'issue_type': issueType,
          if (description != null && description.trim().isNotEmpty)
            'description': description.trim(),
        },
      );
      final data = ApiClient.unwrapDataMap(response);
      final body = response.data;
      return (data['message'] ??
              (body is Map<String, dynamic> ? body['message'] : null) ??
              'Đã gửi yêu cầu hỗ trợ tới Trực ban Cổng.')
          .toString();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không gửi được yêu cầu hỗ trợ.');
    }
  }
}
