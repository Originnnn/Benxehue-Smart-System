import 'package:benxehue_mobile/core/config/env_config.dart';
import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:flutter_test/flutter_test.dart';

class _MemoryTokenStore implements TokenStore {
  String? token;
  String? serverUrl;
  @override
  Future<String?> readToken() async => token;
  @override
  Future<void> writeToken(String value) async => token = value;
  @override
  Future<void> clearToken() async => token = null;
  @override
  Future<String?> readServerUrl() async => serverUrl;
  @override
  Future<void> writeServerUrl(String url) async => serverUrl = url;
}

void main() {
  group(
    'P0 - release endpoint configuration without DEV_TOOLS or hard-coded LAN IP',
    () {
      test(
        'default allowlist and presets come only from build-time configuration',
        () {
          final baseHost = Uri.parse(EnvConfig.apiBaseUrl).host.toLowerCase();
          expect(baseHost, isNotEmpty);
          expect(EnvConfig.allowedApiHosts, contains(baseHost));

          for (final retired in const [
            '192.168.1.62',
            '10.253.232.175',
            '10.0.2.2',
            '127.0.0.1',
          ]) {
            expect(EnvConfig.allowedApiHosts, isNot(contains(retired)));
          }

          final presets = EnvConfig.visibleServerPresets;
          expect(presets, isNotEmpty);
          for (final preset in presets) {
            final uri = Uri.parse(preset['url']!);
            expect(EnvConfig.allowedApiHosts, contains(uri.host.toLowerCase()));
            expect(preset['url'], isNot(contains('192.168.')));
          }
        },
      );

      test(
        'allowed server URL must be HTTPS when requireHttps is enforced',
        () {
          final client = ApiClient(
            tokenStore: _MemoryTokenStore(),
            baseUrl: 'https://api.example.vn/api',
            allowedServerHosts: const {'api.example.vn'},
          );

          expect(
            client.isAllowedBaseUrl(
              'https://api.example.vn/api',
              requireHttps: true,
            ),
            isTrue,
          );
          expect(
            client.isAllowedBaseUrl(
              'http://api.example.vn/api',
              requireHttps: true,
            ),
            isFalse,
          );
          expect(
            client.isAllowedBaseUrl(
              'ftp://api.example.vn/api',
              requireHttps: false,
            ),
            isFalse,
          );
          expect(
            client.isAllowedBaseUrl(
              'http://api.example.vn/api',
              requireHttps: false,
            ),
            isTrue,
          );
          expect(
            client.isAllowedBaseUrl(
              'https://not-allowed.example.vn/api',
              requireHttps: true,
            ),
            isFalse,
          );
        },
      );
    },
  );
}
