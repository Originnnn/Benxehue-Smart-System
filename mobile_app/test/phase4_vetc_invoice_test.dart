import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:qr_flutter/qr_flutter.dart';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/notifications/notification_deep_link_router.dart';
import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/core/utils/shimmer_loading.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';
import 'package:benxehue_mobile/features/merchant/data/merchant_repository.dart';
import 'package:benxehue_mobile/features/merchant/domain/merchant_models.dart';
import 'package:benxehue_mobile/features/merchant/presentation/invoice_vat_detail_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/data/vetc_repository.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/vietqr_topup_sheet.dart';

// ---------------------------------------------------------------------------
// P4-0.8 (FR-P4-08) — InvoiceVatDetail empty/error states, topup polling
// lifecycle + in-flight guard, topup QR error/retry, can_access_merchant.
// ---------------------------------------------------------------------------

MerchantUtilityBill _bill({int id = 1, String referenceCode = 'UB-P4-001'}) {
  return MerchantUtilityBill.fromJson(<String, dynamic>{
    'id': id,
    'reference_code': referenceCode,
    'billing_month': '2026-12',
    'status': 'pending',
    'total_amount': 500000,
    'kiosk': <String, dynamic>{'code': 'KS-P4-01', 'name': 'Kiosk P4'},
  });
}

MerchantInvoiceDetail _invoiceDetail() {
  return const MerchantInvoiceDetail(
    invoiceCode: 'UB-P4-001',
    issueDate: '05/12/2026',
    dueDate: '12/12/2026',
    status: 'pending',
    kioskCode: 'KS-P4-01',
    kioskName: 'Kiosk P4',
    customerName: 'Tiểu thương P4',
    billingPeriod: '2026-12',
    items: [
      MerchantInvoiceLineItem(
        title: 'Điện năng tiêu thụ',
        detail: '100 - 150 kWh',
        amount: 500000,
      ),
    ],
    totalAmount: 500000,
  );
}

class _FakeMerchantRepository extends Fake implements MerchantRepository {
  _FakeMerchantRepository({
    List<MerchantUtilityBill>? bills,
    this.throwOnDetail = false,
  }) : bills = bills ?? const [];

  List<MerchantUtilityBill> bills;
  bool throwOnDetail;
  int billListCalls = 0;
  int rentListCalls = 0;
  int detailCalls = 0;
  String? lastInvoiceType;
  int? lastInvoiceId;

  @override
  Future<List<MerchantUtilityBill>> fetchUtilityBills({
    String? status,
    int? kioskId,
    String? billingMonth,
  }) async {
    billListCalls++;
    return List<MerchantUtilityBill>.of(bills);
  }

  @override
  Future<List<MerchantRentSchedule>> fetchRentSchedules({int? kioskId}) async {
    rentListCalls++;
    return const [];
  }

  @override
  Future<MerchantInvoiceDetail> fetchInvoiceDetail({
    required String invoiceType,
    required int invoiceId,
  }) async {
    detailCalls++;
    lastInvoiceType = invoiceType;
    lastInvoiceId = invoiceId;
    if (throwOnDetail) {
      throw Exception('Mất kết nối máy chủ');
    }
    return _invoiceDetail();
  }
}

Widget _invoiceHarness(_FakeMerchantRepository repo, Widget screen) {
  return ProviderScope(
    overrides: [merchantRepositoryProvider.overrideWithValue(repo)],
    child: MaterialApp(theme: AppTheme.light, home: screen),
  );
}

const VetcWallet _topupWallet = VetcWallet(
  id: 1,
  walletCode: 'VETC_P4',
  operatorName: 'Nhà xe P4',
  walletType: 'enterprise',
  billingType: 'prepaid',
  billingCycle: 'monthly',
  isPostpaid: false,
  status: 'active',
  balance: 1000000,
  creditLimit: 0,
  usedCredit: 0,
  availableBalance: 1000000,
  minThreshold: 100000,
  creditPercentage: 0,
  transferSyntax: 'NAP VETC_P4',
  vehicleCount: 1,
);

VetcTopupOrder _order(String topupCode, String status) {
  return VetcTopupOrder(
    topupCode: topupCode,
    status: status,
    amount: 500000,
    walletCode: 'VETC_P4',
    walletBalance: status == 'paid' ? 1500000 : 1000000,
    expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 5)),
  );
}

class _TopupRepository extends Fake implements VetcRepository {
  int generateCalls = 0;
  int pollCalls = 0;
  int failGenerateTimes = 0;
  int failPollTimes = 0;
  String? topupCode = 'TOPUP_P4';
  String pollStatus = 'pending';
  Future<VetcTopupOrder> Function(String topupCode)? pollHandler;

  @override
  Future<VietQrPayload> generateTopupQr({
    required bool isAuthenticated,
    int? walletId,
    required String walletCode,
    required int amount,
  }) async {
    generateCalls++;
    if (failGenerateTimes > 0) {
      failGenerateTimes--;
      throw const ApiException('Không khởi tạo được mã VietQR. Vui lòng thử lại.');
    }
    return VietQrPayload(
      bankId: 'VCB',
      bankName: 'Vietcombank',
      accountNo: '9911167799',
      accountName: 'CONG TY CO PHAN BEN XE HUE',
      amount: amount,
      transferSyntax: 'NAP TOPUP_P4',
      qrImageUrl: 'https://img.vietqr.io/image/VCB-9911167799-compact2.png',
      emvCoPayload: '000201TEST',
      topupCode: topupCode,
      expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 5)),
      status: 'pending',
    );
  }

  @override
  Future<VetcTopupOrder> pollTopupOrder(String topupCode) {
    pollCalls++;
    final handler = pollHandler;
    if (handler != null) return handler(topupCode);
    if (failPollTimes > 0) {
      failPollTimes--;
      return Future<VetcTopupOrder>.error(Exception('Mất kết nối máy chủ'));
    }
    return Future<VetcTopupOrder>.value(_order(topupCode, pollStatus));
  }
}

Future<void> _openTopupSheet(WidgetTester tester, _TopupRepository repo) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [vetcRepositoryProvider.overrideWithValue(repo)],
      child: MaterialApp(
        home: Scaffold(
          body: Builder(
            builder: (context) => ElevatedButton(
              onPressed: () => showVietQrTopupSheet(
                context: context,
                wallet: _topupWallet,
                isAuthenticated: true,
                onTopupCompleted: () {},
              ),
              child: const Text('Mở nạp'),
            ),
          ),
        ),
      ),
    ),
  );
  await tester.tap(find.text('Mở nạp'));
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 100));
}

Future<void> _disposeSheet(WidgetTester tester) async {
  await tester.pumpWidget(const SizedBox.shrink());
  await tester.pump();
}

Map<String, dynamic> _capabilityJson(String role) {
  final isAdmin = role == 'admin';
  final isStaff = role == 'staff';
  final isFleet = role == 'fleet';
  return <String, dynamic>{
    'role': role,
    'can_access_vetc_fleet': isAdmin || isStaff || isFleet,
    'can_manage_fleet_wallets': isAdmin || isFleet,
    'can_topup_fleet_wallets': isFleet,
    'can_access_staff_ops': isAdmin || isStaff,
    // Khớp AuthController::buildCapabilities: role:customer,admin.
    'can_access_merchant': role == 'customer' || isAdmin,
    'linked_wallet_count': 0,
    // Cố tình true cho mọi role để bắt lỗi cũ (profile ⇒ merchant).
    'has_customer_profile': true,
  };
}

void main() {
  group('P4-0.8 InvoiceVatDetail empty/error states', () {
    testWidgets('empty invoice list shows empty state, not a 0 VND invoice', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final repo = _FakeMerchantRepository();
      await tester.pumpWidget(
        _invoiceHarness(repo, const InvoiceVatDetailScreen()),
      );
      await tester.pumpAndSettle();

      expect(find.text('Chưa có hóa đơn nào'), findsOneWidget);
      expect(find.text('Tải lại'), findsOneWidget);
      // Không được hiển thị hóa đơn 0đ giả.
      expect(find.text('0 VNĐ'), findsNothing);
      expect(find.textContaining('Số HĐ: --'), findsNothing);
      expect(find.text('TỔNG TIỀN THANH TOÁN'), findsNothing);
      expect(find.textContaining('Khoản thu mặt bằng'), findsNothing);
      expect(repo.billListCalls, 1);
      expect(repo.rentListCalls, 1);
      expect(repo.detailCalls, 0);
    });

    testWidgets('empty state retry loads invoice when server data appears', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final repo = _FakeMerchantRepository();
      await tester.pumpWidget(
        _invoiceHarness(repo, const InvoiceVatDetailScreen()),
      );
      await tester.pumpAndSettle();
      expect(find.text('Chưa có hóa đơn nào'), findsOneWidget);

      repo.bills = [_bill()];
      await tester.tap(find.text('Tải lại'));
      await tester.pumpAndSettle();

      expect(find.text('Số HĐ: UB-P4-001'), findsOneWidget);
      expect(find.text('Chưa có hóa đơn nào'), findsNothing);
      expect(repo.detailCalls, 1);
      expect(repo.lastInvoiceType, 'utility');
      expect(repo.lastInvoiceId, 1);
    });

    testWidgets(
      'deep link missing invoice id shows missing-info error and never list.first',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final repo = _FakeMerchantRepository(bills: [_bill()]);
        await tester.pumpWidget(
          _invoiceHarness(
            repo,
            const InvoiceVatDetailScreen(invoiceType: 'utility'),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Thiếu thông tin chứng từ'), findsOneWidget);
        expect(find.text('0 VNĐ'), findsNothing);
        expect(find.text('TỔNG TIỀN THANH TOÁN'), findsNothing);
        expect(find.textContaining('Số HĐ:'), findsNothing);
        // Không fallback sang danh sách rồi lấy list.first.
        expect(repo.billListCalls, 0);
        expect(repo.rentListCalls, 0);
        expect(repo.detailCalls, 0);
      },
    );

    testWidgets(
      'notification payload without bill_id opens missing-info error, not list.first',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final resolved = NotificationDeepLinkRouter.resolveTargetScreen({
          'type': 'utility_bill_issued',
        });
        expect(resolved, isA<InvoiceVatDetailScreen>());
        final screen = resolved as InvoiceVatDetailScreen;
        expect(screen.invoiceId, isNull);

        final repo = _FakeMerchantRepository(bills: [_bill()]);
        await tester.pumpWidget(_invoiceHarness(repo, screen));
        await tester.pumpAndSettle();

        expect(find.text('Thiếu thông tin chứng từ'), findsOneWidget);
        expect(find.text('TỔNG TIỀN THANH TOÁN'), findsNothing);
        expect(find.text('0 VNĐ'), findsNothing);
        expect(repo.billListCalls, 0);
        expect(repo.detailCalls, 0);
      },
    );

    testWidgets('deep link zero or partial invoice id is rejected as missing info', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final repo = _FakeMerchantRepository(bills: [_bill()]);
      for (final screen in const [
        InvoiceVatDetailScreen(invoiceType: 'rent', invoiceId: 0),
        InvoiceVatDetailScreen(invoiceId: 7),
      ]) {
        await tester.pumpWidget(_invoiceHarness(repo, screen));
        await tester.pumpAndSettle();
        expect(find.text('Thiếu thông tin chứng từ'), findsOneWidget);
        expect(find.text('0 VNĐ'), findsNothing);
      }
      expect(repo.billListCalls, 0);
      expect(repo.detailCalls, 0);
    });

    testWidgets('detail fetch error shows retry state and retry recovers', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      final repo = _FakeMerchantRepository(throwOnDetail: true);
      await tester.pumpWidget(
        _invoiceHarness(
          repo,
          const InvoiceVatDetailScreen(invoiceType: 'utility', invoiceId: 55),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Không tải được chi tiết hóa đơn'), findsOneWidget);
      expect(find.text('Thử lại'), findsOneWidget);
      expect(find.text('TỔNG TIỀN THANH TOÁN'), findsNothing);
      expect(find.text('0 VNĐ'), findsNothing);

      repo.throwOnDetail = false;
      await tester.tap(find.text('Thử lại'));
      await tester.pumpAndSettle();

      expect(find.text('Số HĐ: UB-P4-001'), findsOneWidget);
      expect(find.text('Không tải được chi tiết hóa đơn'), findsNothing);
      expect(repo.detailCalls, 2);
    });
  });

  group('P4-0.8 Topup polling lifecycle and in-flight guard', () {
    testWidgets('polling pauses on inactive/paused and resumes immediately on resumed', (
      tester,
    ) async {
      final repo = _TopupRepository();
      await _openTopupSheet(tester, repo);
      final initial = repo.pollCalls;
      expect(initial, 1);

      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      await tester.pump();
      await tester.pump(const Duration(seconds: 3));
      expect(repo.pollCalls, initial, reason: 'inactive phải tạm dừng poll');

      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
      await tester.pump();
      await tester.pump(const Duration(seconds: 6));
      expect(repo.pollCalls, initial, reason: 'paused phải tạm dừng poll');

      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pump();
      expect(repo.pollCalls, initial + 1, reason: 'resume phải poll ngay');

      await tester.pump(const Duration(milliseconds: 2600));
      expect(repo.pollCalls, initial + 2);

      await _disposeSheet(tester);
      final afterDispose = repo.pollCalls;
      await tester.pump(const Duration(seconds: 4));
      expect(repo.pollCalls, afterDispose, reason: 'dispose phải dừng poll');
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    });

    testWidgets('in-flight poll guard blocks duplicates across timer ticks and resume', (
      tester,
    ) async {
      final repo = _TopupRepository();
      final completers = <Completer<VetcTopupOrder>>[];
      repo.pollHandler = (code) {
        final completer = Completer<VetcTopupOrder>();
        completers.add(completer);
        return completer.future;
      };

      await _openTopupSheet(tester, repo);
      expect(repo.pollCalls, 1);
      expect(completers.length, 1);

      await tester.pump(const Duration(milliseconds: 2600));
      expect(
        repo.pollCalls,
        1,
        reason: 'tick khi request cũ còn in-flight phải bị bỏ qua',
      );

      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
      await tester.pump();
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pump();
      expect(
        repo.pollCalls,
        1,
        reason: 'resume khi đang in-flight không được tạo request trùng',
      );

      completers.first.complete(_order('TOPUP_P4', 'pending'));
      await tester.pump();
      expect(repo.pollCalls, 1);

      await tester.pump(const Duration(milliseconds: 2600));
      expect(repo.pollCalls, 2);

      completers.last.complete(_order('TOPUP_P4', 'pending'));
      await tester.pump();

      await _disposeSheet(tester);
    });

    testWidgets('three consecutive poll failures show error, keep retrying and recover', (
      tester,
    ) async {
      final repo = _TopupRepository()..failPollTimes = 3;
      await _openTopupSheet(tester, repo);
      expect(repo.pollCalls, 1);

      await tester.pump(const Duration(milliseconds: 2600));
      await tester.pump(const Duration(milliseconds: 2600));
      await tester.pump();
      expect(repo.pollCalls, 3);
      expect(
        find.text('Chưa kiểm tra được trạng thái đơn nạp. Đang thử lại...'),
        findsOneWidget,
      );
      expect(find.byType(QrImageView), findsOneWidget);
      expect(find.byType(AppShimmer), findsNothing);
      expect(find.text('Nạp quỹ VietQR thành công!'), findsNothing);

      // Tiếp tục retry: lần poll thứ 4 thành công và xóa banner lỗi.
      await tester.pump(const Duration(milliseconds: 2600));
      await tester.pump();
      expect(repo.pollCalls, 4);
      expect(
        find.text('Chưa kiểm tra được trạng thái đơn nạp. Đang thử lại...'),
        findsNothing,
      );
      expect(find.byType(QrImageView), findsOneWidget);

      await _disposeSheet(tester);
    });
  });

  group('P4-0.8 Topup QR error state', () {
    testWidgets('QR generation failure shows retryable error, not endless shimmer', (
      tester,
    ) async {
      final repo = _TopupRepository()..failGenerateTimes = 1;
      await _openTopupSheet(tester, repo);
      await tester.pump();

      expect(find.byType(AppShimmer), findsNothing);
      expect(find.text('Không tạo được mã VietQR'), findsOneWidget);
      expect(find.text('Thử lại'), findsOneWidget);
      expect(
        find.textContaining('Không khởi tạo được mã VietQR'),
        findsOneWidget,
      );
      expect(find.byType(QrImageView), findsNothing);
      expect(repo.generateCalls, 1);
      expect(repo.pollCalls, 0);

      await tester.ensureVisible(find.text('Thử lại'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Thử lại'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(repo.generateCalls, 2);
      expect(find.byType(QrImageView), findsOneWidget);
      expect(find.text('Không tạo được mã VietQR'), findsNothing);
      expect(repo.pollCalls, greaterThanOrEqualTo(1));

      await _disposeSheet(tester);
    });

    testWidgets('QR response without topup_code is a retryable error, not shimmer', (
      tester,
    ) async {
      final repo = _TopupRepository()..topupCode = '';
      await _openTopupSheet(tester, repo);
      await tester.pump();

      expect(find.byType(AppShimmer), findsNothing);
      expect(find.text('Thử lại'), findsOneWidget);
      expect(find.textContaining('chưa trả về mã đơn nạp'), findsOneWidget);
      expect(find.byType(QrImageView), findsNothing);
      expect(repo.pollCalls, 0);

      repo.topupCode = 'TOPUP_P4';
      await tester.ensureVisible(find.text('Thử lại'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Thử lại'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.byType(QrImageView), findsOneWidget);
      expect(repo.generateCalls, 2);

      await _disposeSheet(tester);
    });
  });

  group('P4-0.8 can_access_merchant capability matches role middleware', () {
    testWidgets('staff/fleet with customer profile still get no merchant (Kiosk) tab', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      for (final role in ['staff', 'fleet']) {
        final caps = AuthCapabilities.fromJson(_capabilityJson(role));
        expect(caps.canAccessMerchant, isFalse, reason: role);
        expect(caps.hasCustomerProfile, isTrue, reason: role);
        final session = AuthSession(
          user: AuthUser(
            id: 20,
            name: 'Tài khoản $role',
            email: '$role@benxehue.vn',
            role: role,
          ),
          capabilities: caps,
          linkedWallets: const [],
        );
        await tester.pumpWidget(
          ProviderScope(
            child: MaterialApp(
              home: AuthenticatedHomeScreen(
                key: ValueKey<String>(role),
                session: session,
              ),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 300));

        final nav = tester.widget<BottomNavigationBar>(
          find.byType(BottomNavigationBar),
        );
        expect(nav.items.length, role == 'staff' ? 4 : 3, reason: role);
        expect(find.text('Kiosk'), findsNothing, reason: role);
        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
      }
    });

    testWidgets('customer/admin capability grants merchant (Kiosk) tab', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);

      for (final role in ['customer', 'admin']) {
        final caps = AuthCapabilities.fromJson(_capabilityJson(role));
        expect(caps.canAccessMerchant, isTrue, reason: role);
        final session = AuthSession(
          user: AuthUser(
            id: 21,
            name: 'Tài khoản $role',
            email: '$role@benxehue.vn',
            role: role,
          ),
          capabilities: caps,
          linkedWallets: const [],
        );
        await tester.pumpWidget(
          ProviderScope(
            child: MaterialApp(
              home: AuthenticatedHomeScreen(
                key: ValueKey<String>(role),
                session: session,
              ),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 300));

        final nav = tester.widget<BottomNavigationBar>(
          find.byType(BottomNavigationBar),
        );
        expect(nav.items.length, role == 'customer' ? 4 : 5, reason: role);
        expect(find.text('Kiosk'), findsOneWidget, reason: role);
        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
      }
    });
  });
}
