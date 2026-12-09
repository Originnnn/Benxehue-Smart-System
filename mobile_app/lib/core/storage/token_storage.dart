import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Abstraction for persisting the Sanctum authentication token & custom server URL.
abstract class TokenStore {
  Future<String?> readToken();
  Future<void> writeToken(String token);
  Future<void> clearToken();

  Future<String?> readServerUrl();
  Future<void> writeServerUrl(String url);
}

/// Secure keystore-backed token storage using `FlutterSecureStorage`.
class SecureTokenStorage implements TokenStore {
  SecureTokenStorage({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const String _tokenKey = 'sanctum_bearer_token';
  static const String _serverUrlKey = 'custom_server_api_url';
  final FlutterSecureStorage _storage;

  @override
  Future<String?> readToken() => _storage.read(key: _tokenKey);

  @override
  Future<void> writeToken(String token) =>
      _storage.write(key: _tokenKey, value: token);

  @override
  Future<void> clearToken() => _storage.delete(key: _tokenKey);

  @override
  Future<String?> readServerUrl() => _storage.read(key: _serverUrlKey);

  @override
  Future<void> writeServerUrl(String url) =>
      _storage.write(key: _serverUrlKey, value: url);
}
