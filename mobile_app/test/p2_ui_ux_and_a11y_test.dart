import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/network/server_settings_sheet.dart';
import 'package:benxehue_mobile/core/network/api_providers.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/core/utils/enum_labels.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/presentation/welcome_screen.dart';
import 'package:benxehue_mobile/features/merchant/data/merchant_repository.dart';
import 'package:benxehue_mobile/features/merchant/domain/merchant_models.dart';
import 'package:benxehue_mobile/features/merchant/presentation/merchant_hub_screen.dart';
import 'package:benxehue_mobile/features/merchant/presentation/widgets/viet_qr_payment_sheet.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/widgets/digital_signature_pad.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/widgets/vetc_card_widget.dart';

class _StaticAuthController extends AuthController {
  @override
  AuthState build() =>
      const AuthState(isRestoring: false, isLoading: false, session: null);
}

class _P2MerchantRepository extends Fake implements MerchantRepository {
  @override
  Future<MerchantOverview> fetchOverview() async {
    return const MerchantOverview(
      merchant: MerchantProfile(
        id: 1,
        code: 'KH-P2',
        name: 'Tiểu thương P2',
        phone: '0905111222',
        email: 'p2@example.com',
      ),
      summary: MerchantSummary(
        activeKiosksCount: 2,
        unpaidBillsCount: 1,
        unpaidBillsTotal: 500000,
        unpaidRentCount: 1,
        unpaidRentTotal: 3000000,
        activeViolationsCount: 0,
      ),
      kiosks: [
        MerchantKiosk(
          contractId: 1,
          contractCode: 'HD-P2-001',
          contractStatus: 'active',
          totalAmount: 36000000,
          depositAmount: 3000000,
          kioskCode: 'KS-P2-01',
          kioskName: 'Kiosk P2',
          area: 18.5,
          price: 3000000,
          kioskStatus: 'rented',
        ),
      ],
    );
  }

  @override
  Future<List<MerchantUtilityBill>> fetchUtilityBills({
    String? status,
    int? kioskId,
    String? billingMonth,
  }) async => const [];

  @override
  Future<List<MerchantRentSchedule>> fetchRentSchedules({int? kioskId}) async =>
      const [];

  @override
  Future<List<MerchantViolation>> fetchViolations() async => const [];
}

class _MemoryTokenStore implements TokenStore {
  String? _token;
  String? _serverUrl;

  @override
  Future<void> clearToken() async => _token = null;

  @override
  Future<String?> readToken() async => _token;

  @override
  Future<void> writeToken(String token) async => _token = token;

  @override
  Future<String?> readServerUrl() async => _serverUrl;

  @override
  Future<void> writeServerUrl(String url) async => _serverUrl = url;
}

void _setSmallPhone(WidgetTester tester) {
  tester.view.physicalSize = const Size(320, 568);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

MerchantBillQrResult _qrResult() {
  return MerchantBillQrResult(
    billId: 1,
    referenceCode: 'UB-P2-001',
    billingMonth: '2026-12',
    kioskCode: 'KS-P2-01',
    kioskName: 'Kiosk P2',
    status: 'pending',
    totalAmount: 500000,
    vietqr: const MerchantVietQrData(
      bankId: 'VCB',
      bankBin: '970436',
      bankName: 'Vietcombank',
      accountNo: '0123456789',
      accountName: 'CONG TY CP BEN XE HUE',
      amount: 500000,
      amountFormatted: '500.000 VNĐ',
      transferSyntax: 'BXH DN KS-P2 UB-P2-001',
      qrImageUrl: 'https://benxehue.test/qr.png',
      emvcoPayload: '00020101021238570010A00000072701270006ABCDEF',
      referenceCode: 'UB-P2-001',
    ),
  );
}

VetcWallet _wallet() {
  return const VetcWallet(
    id: 1,
    walletCode: 'VETC_P2_01',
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
}

void main() {
  group('P2 - Offline typography', () {
    test('AppTheme.light uses bundled BeVietnamPro fontFamily', () {
      expect(AppTheme.fontFamily, 'BeVietnamPro');
      final theme = AppTheme.light;
      expect(theme.textTheme.bodyMedium?.fontFamily, 'BeVietnamPro');
      expect(theme.textTheme.bodyLarge?.fontFamily, 'BeVietnamPro');
      expect(theme.textTheme.headlineSmall?.fontFamily, 'BeVietnamPro');
      expect(theme.appBarTheme.titleTextStyle?.fontFamily, 'BeVietnamPro');
      expect(theme.chipTheme.labelStyle?.fontFamily, 'BeVietnamPro');
      final filledTextStyle = theme.filledButtonTheme.style?.textStyle?.resolve(
        const <WidgetState>{},
      );
      expect(filledTextStyle?.fontFamily, 'BeVietnamPro');
    });
  });

  group('P2 - Enum localization helpers', () {
    test('contractStatus maps contract codes to clean Vietnamese', () {
      expect(EnumLabels.contractStatus('active'), 'Đang hiệu lực');
      expect(EnumLabels.contractStatus('expired'), 'Hết hạn');
      expect(EnumLabels.contractStatus('terminated'), 'Đã chấm dứt');
      expect(EnumLabels.contractStatus('pending'), 'Chờ duyệt');
      expect(EnumLabels.contractStatus('custom_code'), 'custom_code');
      expect(EnumLabels.contractStatus(null), '');
    });

    test('kioskStatus maps kiosk codes to clean Vietnamese', () {
      expect(EnumLabels.kioskStatus('rented'), 'Đang thuê');
      expect(EnumLabels.kioskStatus('available'), 'Còn trống');
      expect(EnumLabels.kioskStatus('maintenance'), 'Bảo trì');
      expect(EnumLabels.kioskStatus('unknown'), 'unknown');
    });

    test('vehicleType maps backend vehicle codes to clean Vietnamese', () {
      expect(EnumLabels.vehicleType('bus_45'), 'Xe khách 45 chỗ');
      expect(EnumLabels.vehicleType('bus_29'), 'Xe khách 29 chỗ');
      expect(EnumLabels.vehicleType('bus_16'), 'Xe 16 chỗ');
      expect(EnumLabels.vehicleType('sleeper'), 'Xe giường nằm');
      expect(EnumLabels.vehicleType('truck'), 'Xe tải');
      expect(EnumLabels.vehicleType('car'), 'Xe con');
      expect(EnumLabels.vehicleType('minibus_16'), 'Xe 16 chỗ');
      expect(EnumLabels.vehicleType('coach_29'), 'Xe khách 29 chỗ');
      expect(EnumLabels.vehicleType('sleeper_bus'), 'Xe giường nằm');
      expect(EnumLabels.vehicleType('custom_vehicle'), 'custom_vehicle');
    });

    test('fusionStatus maps AI/RFID codes to clean Vietnamese', () {
      expect(EnumLabels.fusionStatus('verified'), 'Đã đối soát RFID + AI');
      expect(
        EnumLabels.fusionStatus('alpr_only'),
        'Chỉ nhận diện biển số (AI)',
      );
      expect(EnumLabels.fusionStatus('rfid_only'), 'Chỉ quét thẻ RFID');
      expect(EnumLabels.fusionStatus('mismatch'), 'Cảnh báo lệch RFID/AI');
      expect(EnumLabels.fusionStatus('manual'), 'Xử lý thủ công');
      expect(EnumLabels.fusionStatus('raw_fusion'), 'raw_fusion');
    });
  });

  group('P2 - WelcomeScreen cleanup', () {
    testWidgets('removes dead controls, fake hotline, and Sanctum jargon', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(400, 1200);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.reset);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            authControllerProvider.overrideWith(_StaticAuthController.new),
          ],
          child: MaterialApp(
            theme: AppTheme.light,
            home: const WelcomeScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.text('VI | EN'), findsNothing);
      expect(find.text('Ghi nhớ đăng nhập'), findsNothing);
      expect(find.byType(Checkbox), findsNothing);
      expect(find.textContaining('1900 8686'), findsNothing);
      expect(find.textContaining('Sanctum'), findsNothing);
      expect(find.textContaining('0234.3813.226'), findsWidgets);
      expect(find.textContaining('089.818.7299'), findsWidgets);
      expect(find.text('Đăng nhập'), findsOneWidget);
      expect(find.text('Chọn vai trò đăng nhập'), findsNothing);
    });
  });

  group('P2 - Touch targets, bottom sheets and small viewport safety', () {
    testWidgets(
      'MerchantHubScreen buttons are >=48dp at 320x568 without overflow',
      (tester) async {
        _setSmallPhone(tester);

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              merchantRepositoryProvider.overrideWithValue(
                _P2MerchantRepository(),
              ),
            ],
            child: MaterialApp(
              theme: AppTheme.light,
              home: const MerchantHubScreen(),
            ),
          ),
        );
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        final billButton = find.widgetWithText(
          ElevatedButton,
          'Hóa đơn & VietQR',
        );
        final vatButton = find.widgetWithText(ElevatedButton, 'Xem HĐ VAT');
        expect(billButton, findsOneWidget);
        expect(vatButton, findsOneWidget);
        expect(tester.getSize(billButton).height, greaterThanOrEqualTo(48));
        expect(tester.getSize(billButton).width, greaterThanOrEqualTo(48));
        expect(tester.getSize(vatButton).height, greaterThanOrEqualTo(48));
        expect(tester.getSize(vatButton).width, greaterThanOrEqualTo(48));
      },
    );

    testWidgets('VietQrPaymentSheet handles keyboard insets and 48dp actions', (
      tester,
    ) async {
      _setSmallPhone(tester);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            merchantRepositoryProvider.overrideWithValue(
              _P2MerchantRepository(),
            ),
          ],
          child: MaterialApp(
            theme: AppTheme.light,
            home: MediaQuery(
              data: const MediaQueryData(
                size: Size(320, 568),
                viewInsets: EdgeInsets.only(bottom: 240),
              ),
              child: Scaffold(
                body: Align(
                  alignment: Alignment.bottomCenter,
                  child: VietQrPaymentSheet(
                    invoiceType: 'utility',
                    invoiceId: 0,
                    qrResult: _qrResult(),
                  ),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pump();

      expect(tester.takeException(), isNull);
      expect(find.text('Thanh Toán VietQR Napas 247'), findsOneWidget);
      final closeButton = find.byType(IconButton);
      expect(tester.getSize(closeButton).width, greaterThanOrEqualTo(48));
      expect(tester.getSize(closeButton).height, greaterThanOrEqualTo(48));

      final copyAction = find
          .ancestor(
            of: find.byIcon(Icons.copy).first,
            matching: find.byType(InkWell),
          )
          .first;
      expect(tester.getSize(copyAction).width, greaterThanOrEqualTo(48));
      expect(tester.getSize(copyAction).height, greaterThanOrEqualTo(48));

      final confirmButton = find.widgetWithText(
        FilledButton,
        'Đã chuyển khoản • Cập nhật trạng thái',
      );
      expect(tester.getSize(confirmButton).height, greaterThanOrEqualTo(48));
    });

    testWidgets(
      'DigitalSignatureBottomSheet has 48dp actions and zero overflow at 320x568 with keyboard',
      (tester) async {
        _setSmallPhone(tester);
        final controller = DigitalSignatureController();
        addTearDown(controller.dispose);

        await tester.pumpWidget(
          MaterialApp(
            theme: AppTheme.light,
            home: MediaQuery(
              data: const MediaQueryData(
                size: Size(320, 568),
                viewInsets: EdgeInsets.only(bottom: 200),
              ),
              child: Scaffold(
                body: Align(
                  alignment: Alignment.bottomCenter,
                  child: DigitalSignatureBottomSheet(
                    signerName: 'Lê Quốc Bảo',
                    roleTitle: 'Chủ Kiosk',
                    organizationText: 'Kiosk K-01 (Tầng 1)',
                    controller: controller,
                  ),
                ),
              ),
            ),
          ),
        );
        await tester.pump();

        expect(tester.takeException(), isNull);
        expect(find.text('Ký Xác Nhận Biên Bản Điện Tử'), findsOneWidget);
        expect(find.byType(DigitalSignatureCanvas), findsOneWidget);

        final cancelButton = find.widgetWithText(OutlinedButton, 'Hủy bỏ');
        final confirmButton = find.widgetWithText(
          ElevatedButton,
          'Xác Nhận Chữ Ký',
        );
        expect(tester.getSize(cancelButton).height, greaterThanOrEqualTo(48));
        expect(tester.getSize(confirmButton).height, greaterThanOrEqualTo(48));
      },
    );

    testWidgets(
      'DigitalSignatureBottomSheet handles 568x320 landscape without overflow',
      (tester) async {
        tester.view.physicalSize = const Size(568, 320);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.reset);
        final controller = DigitalSignatureController();
        addTearDown(controller.dispose);

        await tester.pumpWidget(
          MaterialApp(
            theme: AppTheme.light,
            home: Scaffold(
              body: Align(
                alignment: Alignment.bottomCenter,
                child: DigitalSignatureBottomSheet(
                  signerName: 'Lê Quốc Bảo',
                  roleTitle: 'Chủ Kiosk',
                  organizationText: 'Kiosk K-01 (Tầng 1)',
                  controller: controller,
                ),
              ),
            ),
          ),
        );
        await tester.pump();

        expect(tester.takeException(), isNull);
        expect(find.text('Ký Xác Nhận Biên Bản Điện Tử'), findsOneWidget);
        expect(find.byType(DigitalSignatureCanvas), findsOneWidget);
      },
    );

    testWidgets('VetcCardWidget copy action is 48dp and renders at 320px', (
      tester,
    ) async {
      _setSmallPhone(tester);

      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.light,
          home: Scaffold(
            body: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: VetcCardWidget(
                wallet: _wallet(),
                matchedPlate: '75B-012.34',
                onTopupTap: () {},
              ),
            ),
          ),
        ),
      );
      await tester.pump();

      expect(tester.takeException(), isNull);
      expect(find.text('CÔNG NỢ B2B TRẢ SAU'), findsOneWidget);
      expect(find.byTooltip('Sao chép cú pháp nạp nhanh'), findsOneWidget);

      final copyAction = find
          .ancestor(of: find.byIcon(Icons.copy), matching: find.byType(InkWell))
          .first;
      expect(tester.getSize(copyAction).width, greaterThanOrEqualTo(48));
      expect(tester.getSize(copyAction).height, greaterThanOrEqualTo(48));
    });
  });

  group('P2 - ServerSettingsSheet URL validation', () {
    test('validateServerUrl enforces HTTPS in production mode', () {
      expect(
        ServerSettingsSheet.validateServerUrl('', requireHttps: true),
        'Vui lòng nhập địa chỉ máy chủ.',
      );
      expect(
        ServerSettingsSheet.validateServerUrl('not a url', requireHttps: true),
        isNotNull,
      );
      expect(
        ServerSettingsSheet.validateServerUrl(
          'http://192.168.1.62:8000/api',
          requireHttps: true,
        ),
        'Bản phát hành chỉ cho phép kết nối HTTPS bảo mật.',
      );
      expect(
        ServerSettingsSheet.validateServerUrl(
          'https://benxehue.cloud/api',
          requireHttps: true,
        ),
        isNull,
      );
      expect(
        ServerSettingsSheet.validateServerUrl(
          'http://192.168.1.62:8000/api',
          requireHttps: false,
          allowedHosts: const {'192.168.1.62'},
        ),
        isNull,
      );
      expect(
        ServerSettingsSheet.validateServerUrl(
          'ftp://benxehue.cloud/api',
          requireHttps: false,
        ),
        'Địa chỉ máy chủ phải bắt đầu bằng http:// hoặc https://.',
      );
    });

    testWidgets(
      'shows validation error instead of connecting to invalid scheme',
      (tester) async {
        _setSmallPhone(tester);

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              tokenStoreProvider.overrideWithValue(_MemoryTokenStore()),
            ],
            child: MaterialApp(
              theme: AppTheme.light,
              home: const Scaffold(body: ServerSettingsSheet()),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await tester.enterText(
          find.byType(TextField),
          'ftp://insecure.example',
        );
        await tester.ensureVisible(find.text('Kiểm tra'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Kiểm tra'));
        await tester.pump();

        expect(tester.takeException(), isNull);
        expect(
          find.text('Địa chỉ máy chủ phải bắt đầu bằng http:// hoặc https://.'),
          findsOneWidget,
        );

        await tester.ensureVisible(find.text('LƯU VÀ ÁP DỤNG'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('LƯU VÀ ÁP DỤNG'));
        await tester.pump();
        expect(
          find.text('Địa chỉ máy chủ phải bắt đầu bằng http:// hoặc https://.'),
          findsWidgets,
        );
      },
    );
  });
}
