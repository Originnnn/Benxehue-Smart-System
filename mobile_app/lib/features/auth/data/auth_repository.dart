import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_providers.dart';
import '../../../core/storage/token_storage.dart';
import '../../vetc_portal/domain/vetc_models.dart';
import '../domain/auth_models.dart';

final authRepositoryProvider = Provider<AuthRepository>(
  (ref) => AuthRepository(
    apiClient: ref.watch(apiClientProvider),
    tokenStore: ref.watch(tokenStoreProvider),
  ),
);

class AuthRepository {
  AuthRepository({required this._apiClient, required this._tokenStore});

  final ApiClient _apiClient;
  final TokenStore _tokenStore;

  Future<AuthSession> login({
    required String identifier,
    required String password,
    String deviceName = 'benxehue_mobile',
  }) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/auth/login',
        data: <String, dynamic>{
          'identifier': identifier.trim(),
          'password': password,
          'device_name': deviceName,
        },
      );
      final data = ApiClient.unwrapDataMap(response);
      final token = (data['token'] ?? '').toString();
      if (token.isEmpty) {
        throw const ApiException('Máy chủ không trả về token đăng nhập.');
      }

      await _tokenStore.writeToken(token);
      return await fetchMe();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Đăng nhập thất bại.');
    }
  }

  Future<AuthSession> fetchMe() async {
    try {
      final response = await _apiClient.dio.get<Map<String, dynamic>>(
        '/v1/auth/me',
      );
      final data = ApiClient.unwrapDataMap(response);
      final userJson = data['user'] as Map<String, dynamic>? ?? const {};
      final capsJson =
          data['capabilities'] as Map<String, dynamic>? ?? const {};
      final walletsList = data['linked_wallets'] as List? ?? const [];

      return AuthSession(
        user: AuthUser.fromJson(userJson),
        capabilities: AuthCapabilities.fromJson(capsJson),
        linkedWallets: walletsList
            .whereType<Map<String, dynamic>>()
            .map(VetcWallet.fromJson)
            .toList(),
      );
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Phiên đăng nhập không hợp lệ.');
    }
  }

  Future<AuthSession?> restoreSession() async {
    final token = await _tokenStore.readToken();
    if (token == null || token.isEmpty) {
      return null;
    }

    try {
      return await fetchMe();
    } on ApiException catch (error) {
      // Chỉ token hết hạn (401) mới bị xoá. Lỗi mạng/5xx phải giữ token để
      // người dùng có thể khôi phục phiên khi có mạng trở lại.
      if (error.statusCode == 401) {
        await _tokenStore.clearToken();
        return null;
      }
      rethrow;
    } catch (error) {
      throw ApiClient.parseError(
        error,
        fallback: 'Không thể kiểm tra phiên đăng nhập. Vui lòng thử lại.',
      );
    }
  }

  Future<void> logout() async {
    try {
      await _apiClient.dio.post<Map<String, dynamic>>('/v1/auth/logout');
    } catch (_) {
      // Always wipe local token even if server session already expired.
    } finally {
      await _tokenStore.clearToken();
    }
  }

  Future<String> changePassword({
    required String currentPassword,
    required String password,
    required String passwordConfirmation,
  }) async {
    try {
      final response = await _apiClient.dio.post<Map<String, dynamic>>(
        '/v1/auth/change-password',
        data: <String, dynamic>{
          'current_password': currentPassword,
          'password': password,
          'password_confirmation': passwordConfirmation,
        },
      );
      final data = ApiClient.unwrapDataMap(response);
      return (data['message'] ?? 'Đổi mật khẩu thành công.').toString();
    } catch (e) {
      throw ApiClient.parseError(e, fallback: 'Không thể đổi mật khẩu.');
    }
  }
}
