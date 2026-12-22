import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/config/env_config.dart';
import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/network/api_providers.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/core/utils/currency_formatter.dart';
import 'package:benxehue_mobile/features/auth/data/auth_repository.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/vetc_portal/data/vetc_repository.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/widgets/vetc_card_widget.dart';
import 'package:benxehue_mobile/main.dart';

class _InMemoryTokenStore implements TokenStore {
  String? _token;

  @override
  Future<void> clearToken() async => _token = null;

  @override
  Future<String?> readToken() async => _token;

  @override
  Future<void> writeToken(String token) async => _token = token;

  @override
  Future<String?> readServerUrl() async => null;

  @override
  Future<void> writeServerUrl(String url) async {}
}

class _FakeVetcRepository extends VetcRepository {
  _FakeVetcRepository() : super(ApiClient(tokenStore: _InMemoryTokenStore()));

  double _balance = -200000;
  int _latestTxId = 10;
  String _latestTxCode = 'TX_INIT_01';
  double _latestTxAmount = 200000;
  final String _activeTopupCode = 'TOPUP_INITIAL';
  double _activeTopupAmount = 500000;
  String _orderStatus = 'pending';
  DateTime? _orderExpiresAt;

  VetcWallet get _wallet => VetcWallet(
    id: 1,
    walletCode: 'VETC_FUTA_01',
    operatorName: 'Công ty CP Phương Trang',
    walletType: 'enterprise',
    billingType: 'postpaid',
    billingCycle: 'monthly',
    isPostpaid: true,
    status: 'active',
    balance: _balance,
    creditLimit: 50000000,
    usedCredit: _balance < 0 ? _balance.abs() : 0,
    availableBalance: 50000000 + _balance,
    minThreshold: 500000,
    creditPercentage: _balance < 0 ? (_balance.abs() / 50000000) * 100 : 0,
    transferSyntax: 'NAP 75B01234',
    vehicleCount: 1,
  );

  @override
  Future<List<VetcPreset>> fetchPresets() async => const [
    VetcPreset(
      walletCode: 'VETC_FUTA_01',
      operatorName: 'Phương Trang FUTA',
      billingType: 'postpaid',
      samplePlate: '75B01234',
    ),
  ];

  @override
  Future<VetcCardBundle> lookupPublic(
    String keyword, {
    int topupAmount = 500000,
  }) async {
    return VetcCardBundle(
      wallet: _wallet,
      matchedVehicle: const VetcVehicle(
        id: 1,
        plateNumber: '75B01234',
        vehicleType: 'bus_45',
        operatorName: 'Công ty CP Phương Trang',
        isActive: true,
        rfidTag: VetcRfidTag(
          epcCode: 'E2801170000012345678',
          tagStatus: 'active',
        ),
      ),
      vehicles: const [
        VetcVehicle(
          id: 1,
          plateNumber: '75B01234',
          vehicleType: 'bus_45',
          operatorName: 'Công ty CP Phương Trang',
          isActive: true,
          rfidTag: VetcRfidTag(
            epcCode: 'E2801170000012345678',
            tagStatus: 'active',
          ),
        ),
      ],
      recentTransactions: const [
        VetcTransaction(
          id: 10,
          transactionCode: 'TX_INIT_01',
          type: 'credit_usage',
          isCredit: false,
          amount: 200000,
          balanceAfter: -200000,
          description: 'Trừ cước xe 75B01234',
          createdAtFormatted: '10:00 11/11/2026',
          plateNumber: '75B01234',
        ),
      ],
      recentPassages: const [
        VetcPassage(
          id: 1,
          plateNumber: '75B01234',
          parkingFee: 70000,
          fusionStatus: 'verified',
          paymentStatus: 'paid',
          entryTimeFormatted: '08:00 11/11/2026',
          exitTimeFormatted: '09:30 11/11/2026',
        ),
      ],
    );
  }

  @override
  Future<VietQrPayload> generateTopupQr({
    required bool isAuthenticated,
    int? walletId,
    required String walletCode,
    required int amount,
  }) async {
    _activeTopupAmount = amount.toDouble();
    _orderStatus = 'pending';
    _orderExpiresAt = DateTime.now().toUtc().add(const Duration(minutes: 5));
    return VietQrPayload(
      bankId: 'VCB',
      bankName: 'Vietcombank',
      accountNo: '9911167799',
      accountName: 'CONG TY CO PHAN BEN XE HUE',
      amount: amount,
      transferSyntax: 'NAP $_activeTopupCode',
      qrImageUrl: 'https://img.vietqr.io/image/VCB-9911167799-compact2.png',
      emvCoPayload:
          '00020101021238540010A00000072701240006970436011099111677990208QRIBFTTA530370454065000005802VN62160812NAP ${_activeTopupCode}6304ABCD',
      topupCode: _activeTopupCode,
      expiresAt: _orderExpiresAt,
      status: 'pending',
    );
  }

  @override
  Future<VetcTopupOrder> pollTopupOrder(String topupCode) async {
    return VetcTopupOrder(
      topupCode: topupCode,
      status: _orderStatus,
      amount: _activeTopupAmount,
      walletCode: 'VETC_FUTA_01',
      walletBalance: _balance,
      walletAvailableBalance: 50000000 + _balance,
      expiresAt: _orderExpiresAt,
      paidAt: _orderStatus == 'paid' ? DateTime.now().toUtc() : null,
    );
  }

  @override
  Future<List<VetcWallet>> fetchFleetWallets() async => [_wallet];

  @override
  Future<List<VetcVehicle>> fetchFleetVehicles({int? walletId}) async => const [
    VetcVehicle(
      id: 1,
      plateNumber: '75B01234',
      vehicleType: 'bus_45',
      operatorName: 'Công ty CP Phương Trang',
      isActive: true,
      rfidTag: VetcRfidTag(
        epcCode: 'E2801170000012345678',
        tagStatus: 'active',
      ),
    ),
  ];

  @override
  Future<List<FleetSession>> fetchFleetSessions({
    int? walletId,
    bool activeOnly = false,
  }) async => const [
    FleetSession(
      id: 1,
      sessionUuid: 'sess-001',
      plateNumber: '75B01234',
      vehicleType: 'bus_45',
      operatorName: 'Công ty CP Phương Trang',
      isActive: true,
      parkingFee: 25000,
      paymentStatus: 'unpaid',
      fusionStatus: 'matched',
      entryTimeFormatted: '08:00 11/11/2026',
      durationMinutes: 135,
      lane: 'Làn B3',
    ),
  ];

  @override
  Future<VetcCardBundle> fetchFleetWalletDetail(
    int walletId, {
    int topupAmount = 500000,
  }) {
    return lookupPublic('VETC_FUTA_01', topupAmount: topupAmount);
  }

  @override
  Future<VetcTransactionPage> fetchFleetTransactions(
    int walletId, {
    String? type,
    String? plateNumber,
    int page = 1,
    int perPage = 20,
  }) async {
    return const VetcTransactionPage(
      items: [
        VetcTransaction(
          id: 11,
          transactionCode: 'TX_TOPUP_01',
          type: 'auto_topup',
          isCredit: true,
          amount: 500000,
          balanceAfter: 300000,
          description: 'Nạp VietQR tự động',
          createdAtFormatted: '12:00 11/11/2026',
        ),
      ],
      currentPage: 1,
      lastPage: 1,
      total: 1,
    );
  }

  @override
  Future<VetcWalletStatus> pollWalletStatus(String walletCode) async {
    return VetcWalletStatus(
      walletCode: walletCode,
      operatorName: 'Công ty CP Phương Trang',
      billingType: 'postpaid',
      isPostpaid: true,
      balance: _balance,
      creditLimit: 50000000,
      usedCredit: _balance < 0 ? _balance.abs() : 0,
      availableBalance: 50000000 + _balance,
      creditPercentage: 0.4,
      latestTransactionId: _latestTxId,
      latestTransactionCode: _latestTxCode,
      latestTransactionAmount: _latestTxAmount,
    );
  }

  @override
  Future<String> simulateBankTransfer({
    required String content,
    required int amount,
  }) async {
    _balance += amount;
    _latestTxId += 1;
    _latestTxCode = 'TX_TOPUP_01';
    _latestTxAmount = amount.toDouble();
    _orderStatus = 'paid';
    return 'Đã nạp thành công $amount vào ví.';
  }
}

class _FakeAuthRepository extends AuthRepository {
  _FakeAuthRepository(this._tokenStore, this._vetcRepo)
    : super(
        apiClient: ApiClient(tokenStore: _tokenStore),
        tokenStore: _tokenStore,
      );

  final TokenStore _tokenStore;
  final _FakeVetcRepository _vetcRepo;

  AuthSession _buildSession() => AuthSession(
    user: const AuthUser(
      id: 1,
      name: 'Đại diện Nhà xe FUTA',
      email: 'futa@local.com',
      phone: '0905111222',
      role: 'fleet',
    ),
    capabilities: const AuthCapabilities(
      role: 'fleet',
      canAccessVetcFleet: true,
      canAccessStaffOps: false,
      canAccessMerchant: false,
      linkedWalletCount: 1,
      hasCustomerProfile: false,
    ),
    linkedWallets: [_vetcRepo._wallet],
  );

  @override
  Future<AuthSession?> restoreSession() async => null;

  @override
  Future<AuthSession> login({
    required String identifier,
    required String password,
    String deviceName = 'benxehue_mobile',
  }) async {
    await _tokenStore.writeToken('fake-token');
    return _buildSession();
  }

  @override
  Future<AuthSession> fetchMe() async => _buildSession();

  @override
  Future<void> logout() async {
    await _tokenStore.clearToken();
  }
}

void main() {
  test('EnvConfig and CurrencyFormatter work with Vietnamese formatting', () {
    expect(EnvConfig.apiBaseUrl, 'https://benxehue.cloud/api');
    expect(EnvConfig.enableDevTools, isFalse);
    expect(EnvConfig.showDevTools, isFalse);
    expect(CurrencyFormatter.formatVnd(2150000), '2.150.000 VNĐ');
  });

  test('VetcWallet parses postpaid decimal strings and numbers safely', () {
    final wallet = VetcWallet.fromJson(const {
      'id': 1,
      'wallet_code': 'VETC_FUTA_01',
      'operator_name': 'Phương Trang',
      'wallet_type': 'enterprise',
      'billing_type': 'postpaid',
      'billing_cycle': 'monthly',
      'is_postpaid': true,
      'status': 'active',
      'balance': '-180000.00',
      'credit_limit': 50000000,
      'used_credit': 180000,
      'available_balance': 49820000,
      'min_threshold': 500000,
      'credit_percentage': 0.4,
      'transfer_syntax': 'NAP VETC_FUTA_01',
      'vehicle_count': 8,
    });

    expect(wallet.isPostpaid, isTrue);
    expect(wallet.usedCredit, 180000.0);
    expect(wallet.availableBalance, 49820000.0);
    expect(wallet.vehicleCount, 8);
  });

  testWidgets(
    'Authenticated Fleet login -> VETC Card -> VietQR sheet flow works and Welcome requires login',
    (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final tokenStore = _InMemoryTokenStore();
      final vetcRepo = _FakeVetcRepository();
      final authRepo = _FakeAuthRepository(tokenStore, vetcRepo);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            tokenStoreProvider.overrideWithValue(tokenStore),
            vetcRepositoryProvider.overrideWithValue(vetcRepo),
            authRepositoryProvider.overrideWithValue(authRepo),
          ],
          child: const BenXeHueApp(),
        ),
      );
      await tester.pumpAndSettle();

      // Welcome screen must no longer expose unauthenticated VETC lookup.
      expect(find.text('Không cần login'), findsNothing);
      expect(find.text('Tra cứu nhanh phí bến'), findsNothing);
      expect(
        find.textContaining('Nhà xe VETC, Tiểu thương Kiosk và Cán bộ Bến xe'),
        findsOneWidget,
      );

      final identifierField = find.byKey(
        const ValueKey('login_identifier_field'),
      );
      await tester.scrollUntilVisible(
        identifierField,
        150.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.enterText(identifierField, 'futa@local.com');
      await tester.enterText(
        find.byKey(const ValueKey('login_password_field')),
        'test-password',
      );
      await tester.pump();

      final loginBtn = find.text('Đăng nhập');
      await tester.scrollUntilVisible(
        loginBtn,
        150.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(loginBtn);
      await tester.pumpAndSettle();

      expect(find.text('Bến xe Huế Portal'), findsOneWidget);
      await tester.tap(find.text('Công ty CP Phương Trang'));
      await tester.pumpAndSettle();

      expect(find.text('CÔNG NỢ B2B TRẢ SAU'), findsOneWidget);
      expect(find.text('200.000 VNĐ'), findsOneWidget);

      await tester.tap(
        find.descendant(
          of: find.byType(VetcCardWidget),
          matching: find.text('Nạp VietQR'),
        ),
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 500));

      expect(
        find.textContaining('Nạp quỹ VietQR • VETC_FUTA_01'),
        findsOneWidget,
      );
      expect(
        find.text('Hệ thống đang tự động kiểm tra trạng thái đơn nạp...'),
        findsOneWidget,
      );

      if (EnvConfig.enableDevTools) {
        final simButton = find.text('⚡ Test Giả lập tiền về (Dev)');
        await tester.scrollUntilVisible(
          simButton,
          150.0,
          scrollable: find.byType(Scrollable).last,
        );
        await tester.pump(const Duration(milliseconds: 100));
        await tester.tap(simButton);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 500));

        expect(find.text('Nạp quỹ VietQR thành công!'), findsOneWidget);
        expect(
          find.textContaining('Số dư hiện tại: 300.000 VNĐ'),
          findsOneWidget,
        );
        expect(find.text('300.000 VNĐ'), findsOneWidget);

        await tester.pump(const Duration(milliseconds: 2000));
        await tester.pumpAndSettle();
      } else {
        expect(find.text('⚡ Test Giả lập tiền về (Dev)'), findsNothing);
      }
    },
  );

  testWidgets(
    'Account login -> AuthenticatedHome -> Fleet VETC Card -> Logout flow works',
    (WidgetTester tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final tokenStore = _InMemoryTokenStore();
      final vetcRepo = _FakeVetcRepository();
      final authRepo = _FakeAuthRepository(tokenStore, vetcRepo);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            tokenStoreProvider.overrideWithValue(tokenStore),
            vetcRepositoryProvider.overrideWithValue(vetcRepo),
            authRepositoryProvider.overrideWithValue(authRepo),
          ],
          child: const BenXeHueApp(),
        ),
      );
      await tester.pumpAndSettle();

      // Đảm bảo bản mặc định không lộ nút demo hay nút sinh trắc học giả lập
      expect(find.text('Đăng nhập nhanh bằng Sinh trắc học'), findsNothing);
      expect(find.text('Điền Demo Nhà xe FUTA'), findsNothing);

      final identifierField = find.byKey(
        const ValueKey('login_identifier_field'),
      );
      await tester.scrollUntilVisible(
        identifierField,
        150.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.enterText(identifierField, 'futa@local.com');
      await tester.enterText(
        find.byKey(const ValueKey('login_password_field')),
        'test-password',
      );
      await tester.pump();

      final loginBtn = find.text('Đăng nhập');
      await tester.scrollUntilVisible(
        loginBtn,
        150.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(loginBtn);
      await tester.pumpAndSettle();

      expect(find.text('Bến xe Huế Portal'), findsOneWidget);
      expect(find.text('Đại diện Nhà xe FUTA'), findsOneWidget);

      await tester.tap(find.text('Công ty CP Phương Trang'));
      await tester.pumpAndSettle();

      expect(find.textContaining('Đã xác thực'), findsOneWidget);

      await tester.pageBack();
      await tester.pumpAndSettle();

      await tester.tap(find.byTooltip('Đăng xuất'));
      await tester.pumpAndSettle();

      expect(find.text('BẾN XE HUẾ VETC'), findsOneWidget);
    },
  );

  testWidgets(
    'VetcCardWidget renders postpaid credit progress and transfer syntax',
    (WidgetTester tester) async {
      const wallet = VetcWallet(
        id: 1,
        walletCode: 'VETC_FUTA_01',
        operatorName: 'Công ty CP Phương Trang',
        walletType: 'enterprise',
        billingType: 'postpaid',
        billingCycle: 'monthly',
        isPostpaid: true,
        status: 'active',
        balance: -1500000,
        creditLimit: 50000000,
        usedCredit: 1500000,
        availableBalance: 48500000,
        minThreshold: 500000,
        creditPercentage: 3.0,
        transferSyntax: 'NAP 75B01234',
        vehicleCount: 8,
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Padding(
              padding: const EdgeInsets.all(16),
              child: VetcCardWidget(
                wallet: wallet,
                matchedPlate: '75B-012.34',
                onTopupTap: () {},
              ),
            ),
          ),
        ),
      );

      expect(find.text('CÔNG NỢ B2B TRẢ SAU'), findsOneWidget);
      expect(find.text('Công ty CP Phương Trang'), findsOneWidget);
      expect(find.text('1.500.000 VNĐ'), findsOneWidget);
      expect(find.text('Cú pháp nạp nhanh: NAP 75B01234'), findsOneWidget);
      expect(find.text('Nạp VietQR'), findsOneWidget);
    },
  );
}
