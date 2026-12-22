import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/navigation/navigation_badge_provider.dart';
import 'package:benxehue_mobile/core/scanner/qr_scanner_screen.dart';
import 'package:benxehue_mobile/core/theme/app_theme.dart';
import 'package:benxehue_mobile/features/merchant/data/merchant_repository.dart';
import 'package:benxehue_mobile/features/merchant/domain/merchant_models.dart';
import 'package:benxehue_mobile/features/merchant/presentation/invoice_vat_detail_screen.dart';
import 'package:benxehue_mobile/features/merchant/presentation/merchant_bills_screen.dart';
import 'package:benxehue_mobile/features/merchant/presentation/merchant_hub_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/gate_emergency_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/staff_kiosk_directory_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/staff_ops_hub_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';

GateMonitorSummary _summary({
  bool camInOnline = true,
  bool camOutOnline = true,
  bool rfidInOnline = true,
  bool rfidOutOnline = true,
  String inBarrier = 'closed',
  String outBarrier = 'open',
}) {
  return GateMonitorSummary(
    serverTime: '2026-12-05 09:30:00',
    laneIn: GateLaneInfo(
      gateType: 'in',
      barrierState: inBarrier,
      detectedPlate: '75B-019.22',
      operatorName: 'Phương Trang',
      vehicleType: 'bus_45',
      fee: 30000,
      paymentStatus: 'paid',
      isRecent: true,
    ),
    laneOut: GateLaneInfo(
      gateType: 'out',
      barrierState: outBarrier,
      detectedPlate: '75A-112.33',
      operatorName: 'Camel Travel',
      vehicleType: 'bus_30',
      fee: 25000,
      paymentStatus: 'paid',
      isRecent: true,
    ),
    recentCount: 8,
    vehiclesInYard: 58,
    todayEntries: 92,
    todayExits: 34,
    rfidInOnline: rfidInOnline,
    rfidOutOnline: rfidOutOnline,
    camInOnline: camInOnline,
    camOutOnline: camOutOnline,
  );
}

class _P1StaffRepository extends Fake implements StaffRepository {
  _P1StaffRepository({
    this.summary,
    this.recentRecords = const {'utility_bills': [], 'violations': []},
  });

  final GateMonitorSummary? summary;
  final Map<String, dynamic> recentRecords;
  int overrideCalls = 0;
  String? lastGateType;
  String? lastAction;
  String? lastReason;

  @override
  Future<GateMonitorSummary> fetchGateMonitorLive() async {
    return summary ?? _summary();
  }

  @override
  Future<Map<String, dynamic>> fetchRecentRecords() async {
    return recentRecords;
  }

  @override
  Future<String> overrideBarrier({
    required String gateType,
    required String action,
    String? reason,
  }) async {
    overrideCalls++;
    lastGateType = gateType;
    lastAction = action;
    lastReason = reason;
    return 'Đã gửi lệnh mở barie $gateType';
  }
}

class _P1MerchantRepository extends Fake implements MerchantRepository {
  _P1MerchantRepository({
    this.overview,
    this.bills = const [],
    this.throwOnQr = false,
  });

  final MerchantOverview? overview;
  final List<MerchantUtilityBill> bills;
  final bool throwOnQr;

  int billQrCalls = 0;
  int rentQrCalls = 0;

  @override
  Future<MerchantOverview> fetchOverview() async {
    return overview!;
  }

  @override
  Future<List<MerchantUtilityBill>> fetchUtilityBills({
    String? status,
    int? kioskId,
    String? billingMonth,
  }) async {
    return bills;
  }

  @override
  Future<List<MerchantRentSchedule>> fetchRentSchedules({int? kioskId}) async {
    return const [];
  }

  @override
  Future<MerchantInvoiceDetail> fetchInvoiceDetail({
    required String invoiceType,
    required int invoiceId,
  }) async {
    return MerchantInvoiceDetail(
      invoiceCode: 'UB-P1-TEST',
      issueDate: '05/12/2026',
      dueDate: '12/12/2026',
      status: 'pending',
      kioskCode: 'KS-P1-01',
      kioskName: 'Kiosk P1',
      customerName: 'Tiểu thương P1',
      billingPeriod: '2026-12',
      items: const [
        MerchantInvoiceLineItem(
          title: 'Điện năng tiêu thụ',
          detail: '100 - 150 kWh',
          amount: 500000,
        ),
      ],
      totalAmount: 500000,
    );
  }

  @override
  Future<MerchantBillQrResult> generateBillPaymentQr(int billId) async {
    billQrCalls++;
    if (throwOnQr) {
      throw Exception('Mất kết nối máy chủ VietQR');
    }
    return _qrResult('UB-P1-TEST', 'BXH DN KS-P1 UB-P1-TEST');
  }

  @override
  Future<MerchantBillQrResult> generateRentScheduleQr(int scheduleId) async {
    rentQrCalls++;
    if (throwOnQr) {
      throw Exception('Mất kết nối máy chủ VietQR');
    }
    return _qrResult('HD-P1-K1', 'BXH DN KS-P1 HD-P1-0001-K$scheduleId');
  }

  MerchantBillQrResult _qrResult(String referenceCode, String syntax) {
    return MerchantBillQrResult(
      billId: 1,
      referenceCode: referenceCode,
      billingMonth: '2026-12',
      kioskCode: 'KS-P1-01',
      kioskName: 'Kiosk P1',
      status: 'pending',
      totalAmount: 500000,
      vietqr: MerchantVietQrData(
        bankId: 'VCB',
        bankBin: '970436',
        bankName: 'Vietcombank',
        accountNo: '0123456789',
        accountName: 'CONG TY CP BEN XE HUE',
        amount: 500000,
        amountFormatted: '500.000 VNĐ',
        transferSyntax: syntax,
        qrImageUrl: 'https://benxehue.test/qr.png',
        emvcoPayload: '00020101021238570010A00000072701270006ABCDEF',
        referenceCode: referenceCode,
      ),
    );
  }
}

MerchantOverview _overview({
  int unpaidBillsCount = 1,
  double unpaidBillsTotal = 500000,
  int unpaidRentCount = 2,
  double unpaidRentTotal = 3000000,
  int activeViolationsCount = 1,
}) {
  return MerchantOverview(
    merchant: const MerchantProfile(
      id: 1,
      code: 'KH-P1',
      name: 'Tiểu thương P1',
      phone: '0905111222',
      email: 'p1@example.com',
    ),
    summary: MerchantSummary(
      activeKiosksCount: 1,
      unpaidBillsCount: unpaidBillsCount,
      unpaidBillsTotal: unpaidBillsTotal,
      unpaidRentCount: unpaidRentCount,
      unpaidRentTotal: unpaidRentTotal,
      activeViolationsCount: activeViolationsCount,
    ),
    kiosks: const [],
  );
}

void main() {
  group('P1 - StaffOpsHub contract, honesty and UX', () {
    testWidgets(
      'parses billing_period/billing_month and created_at_formatted/created_at, shows honest hardware status and no AI OCR copy',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final repo = _P1StaffRepository(
          summary: _summary(camInOnline: false, camOutOnline: true),
          recentRecords: const {
            'utility_bills': [
              {
                'id': 1,
                'reference_code': 'UB-P1-01',
                'kiosk_code': 'KS-001',
                'billing_period': '2026-11',
                'total_amount': 350000,
                'status': 'pending',
              },
              {
                'id': 2,
                'reference_code': 'UB-P1-02',
                'kiosk_code': 'KS-002',
                'billing_month': '2026-10',
                'total_amount': 250000,
                'status': 'paid',
              },
            ],
            'violations': [
              {
                'id': 1,
                'reference_code': 'BB-P1-01',
                'kiosk_code': 'Hiện trường',
                'title': 'Lấn chiếm lối đi',
                'status': 'pending',
                'created_at_formatted': '09:30 05/12/2026',
              },
              {
                'id': 2,
                'reference_code': 'BB-P1-02',
                'kiosk_code': 'KS-002',
                'title': 'Đỗ xe sai làn',
                'status': 'resolved',
                'created_at': '10:15 04/12/2026',
              },
            ],
          },
        );

        await tester.pumpWidget(
          ProviderScope(
            overrides: [staffRepositoryProvider.overrideWithValue(repo)],
            child: const MaterialApp(home: StaffOpsHubScreen()),
          ),
        );
        await tester.pumpAndSettle();

        // Honest 2 barriers + 2 camera feeds telemetry
        expect(find.text('TRẠNG THÁI HỆ THỐNG CỔNG & CAMERA'), findsOneWidget);
        expect(find.text('Barrier Vào'), findsOneWidget);
        expect(find.text('Barrier Ra'), findsOneWidget);
        expect(find.text('Camera Làn Vào'), findsOneWidget);
        expect(find.text('Camera Làn Ra'), findsOneWidget);
        expect(find.text('Mất kết nối'), findsOneWidget);
        expect(find.text('Trực tuyến'), findsOneWidget);
        expect(find.text('Vào 1'), findsNothing);
        expect(find.text('Ra A'), findsNothing);

        // Truthful utility card copy (no unimplemented AI OCR promise)
        expect(find.textContaining('AI OCR'), findsNothing);
        expect(
          find.textContaining('Chụp ảnh đối chứng công tơ'),
          findsOneWidget,
        );

        final historyButton = find.text('Nhật ký chốt số & biên bản ca trực');
        await tester.scrollUntilVisible(
          historyButton,
          250,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(historyButton);
        await tester.pumpAndSettle();

        expect(find.textContaining('KS-001 • 2026-11'), findsOneWidget);
        expect(find.textContaining('KS-002 • 2026-10'), findsOneWidget);
        expect(
          find.textContaining('Hiện trường • 09:30 05/12/2026'),
          findsOneWidget,
        );
        expect(find.textContaining('KS-002 • 10:15 04/12/2026'), findsOneWidget);
      },
    );
  });

  group('P1 - Merchant rent debt, combined total card and badges', () {
    testWidgets(
      'MerchantHubScreen total due card sums unpaidBillsTotal + unpaidRentTotal with breakdown and badge count includes unpaidRentCount',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final container = ProviderContainer(
          overrides: [
            merchantRepositoryProvider.overrideWithValue(
              _P1MerchantRepository(overview: _overview()),
            ),
          ],
        );
        addTearDown(container.dispose);

        await tester.pumpWidget(
          UncontrolledProviderScope(
            container: container,
            child: const MaterialApp(home: MerchantHubScreen()),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('3.500.000 VNĐ'), findsOneWidget);
        expect(find.text('Điện nước: 500.000 VNĐ'), findsOneWidget);
        expect(find.text('Mặt bằng: 3.000.000 VNĐ'), findsOneWidget);
        expect(
          container.read(navigationBadgeProvider).merchantPendingCount,
          4, // 1 unpaid bill + 2 unpaid rent + 1 active violation
        );
      },
    );

    test('NavigationBadgeNotifier.refreshMerchantBadges includes unpaidRentCount', () async {
      final container = ProviderContainer(
        overrides: [
          merchantRepositoryProvider.overrideWithValue(
            _P1MerchantRepository(overview: _overview()),
          ),
        ],
      );
      addTearDown(container.dispose);

      await container.read(navigationBadgeProvider.notifier).refreshMerchantBadges();

      expect(
        container.read(navigationBadgeProvider).merchantPendingCount,
        4,
      );
    });
  });

  group('P1 - Merchant bills month formatting and honest due date', () {
    test('formatBillingMonthShort handles YYYY-MM, MM/YYYY and safe fallback', () {
      expect(formatBillingMonthShort('2026-12'), 'T12');
      expect(formatBillingMonthShort('12/2026'), 'T12');
      expect(formatBillingMonthShort('2026-01'), 'T1');
      expect(formatBillingMonthShort(''), '--');
      expect(formatBillingMonthShort('not-a-period'), '--');
    });

    testWidgets(
      'renders T12 badge for 2026-12 and Chưa có hạn instead of hardcoded 20/11',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final bills = [
          MerchantUtilityBill.fromJson({
            'id': 1,
            'reference_code': 'UB-P1-202612-001',
            'billing_month': '2026-12',
            'due_date': null,
            'status': 'pending',
            'is_overdue': false,
            'electricity_old_index': 100,
            'electricity_new_index': 150,
            'electricity_usage': 50,
            'electricity_rate': 3500,
            'electricity_amount': 175000,
            'water_old_index': 10,
            'water_new_index': 15,
            'water_usage': 5,
            'water_rate': 18000,
            'water_amount': 90000,
            'service_fee': 100000,
            'other_fee': 0,
            'total_amount': 365000,
            'total_amount_formatted': '365.000 VNĐ',
            'kiosk': {'id': 1, 'code': 'KS-P1', 'name': 'Kiosk P1'},
          }),
          MerchantUtilityBill.fromJson({
            'id': 2,
            'reference_code': 'UB-P1-202612-002',
            'billing_month': '2026-12',
            'due_date': null,
            'status': 'paid',
            'is_overdue': false,
            'electricity_old_index': 50,
            'electricity_new_index': 100,
            'electricity_usage': 50,
            'electricity_rate': 3500,
            'electricity_amount': 175000,
            'water_old_index': 5,
            'water_new_index': 10,
            'water_usage': 5,
            'water_rate': 18000,
            'water_amount': 90000,
            'service_fee': 100000,
            'other_fee': 0,
            'total_amount': 365000,
            'total_amount_formatted': '365.000 VNĐ',
            'kiosk': {'id': 1, 'code': 'KS-P1', 'name': 'Kiosk P1'},
          }),
        ];

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              merchantRepositoryProvider.overrideWithValue(
                _P1MerchantRepository(bills: bills),
              ),
            ],
            child: const MaterialApp(home: MerchantBillsScreen()),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('T12'), findsOneWidget);
        expect(find.text('HẠN: Chưa có hạn'), findsOneWidget);
        expect(find.textContaining('20/11'), findsNothing);
      },
    );
  });

  group('P1 - GateEmergencyScreen honest lanes and reason continuity', () {
    testWidgets(
      'renders only 2 real lanes with online status and sends Step 2 selected reason to override call',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final repo = _P1StaffRepository(
          summary: _summary(
            rfidInOnline: true,
            camInOnline: false,
            rfidOutOnline: true,
            camOutOnline: true,
          ),
        );

        await tester.pumpWidget(
          ProviderScope(
            overrides: [staffRepositoryProvider.overrideWithValue(repo)],
            child: const MaterialApp(home: GateEmergencyScreen()),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Làn Vào (Cổng IN)'), findsOneWidget);
        expect(find.text('Làn Ra (Cổng OUT)'), findsOneWidget);
        expect(find.text('Cổng Vào 1'), findsNothing);
        expect(find.text('Cổng Vào 2'), findsNothing);
        expect(find.text('Cổng Ra A'), findsNothing);
        expect(find.text('Cổng Ra B'), findsNothing);
        expect(find.text('Mất kết nối thiết bị'), findsOneWidget);
        expect(find.text('Trực tuyến · Barie mở'), findsOneWidget);

        // Choose the IN lane so we verify gate_type mapping too.
        await tester.tap(find.text('Làn Vào (Cổng IN)'));
        await tester.pump();

        // Open Step 2 reason dropdown and choose another clean reason.
        final reasonDropdown = find.byType(DropdownButtonFormField<String>).first;
        await tester.tap(reasonDropdown);
        await tester.pumpAndSettle();
        await tester.tap(find.text('Phương tiện chết máy tại cổng').last);
        await tester.pumpAndSettle();

        await tester.tap(find.text('XÁC NHẬN MỞ BARRIER CƯỠNG BỨC'));
        await tester.pumpAndSettle();

        expect(
          find.text('Mở Barie Làn Vào (Cổng IN) Khẩn Cấp'),
          findsOneWidget,
        );
        expect(find.text('Phương tiện chết máy tại cổng'), findsWidgets);
        expect(find.textContaining('🚑'), findsNothing);

        await tester.tap(find.text('XÁC NHẬN MỞ'));
        await tester.pumpAndSettle();

        expect(repo.overrideCalls, 1);
        expect(repo.lastGateType, 'in');
        expect(repo.lastAction, 'open');
        expect(repo.lastReason, 'Phương tiện chết máy tại cổng');

        // Dispose screen to cancel the 3s polling timer cleanly.
        await tester.pumpWidget(const SizedBox.shrink());
      },
    );
  });

  group('P1 - Invoice VAT real VietQR payment sheet', () {
    testWidgets(
      'utility invoice calls generateBillPaymentQr and shows VietQR sheet',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final repo = _P1MerchantRepository();
        await tester.pumpWidget(
          ProviderScope(
            overrides: [merchantRepositoryProvider.overrideWithValue(repo)],
            child: MaterialApp(
              theme: AppTheme.light,
              home: const InvoiceVatDetailScreen(
                invoiceType: 'utility',
                invoiceId: 55,
                invoiceNumber: 'UB-P1-001',
                lookupCode: 'EINV-UB-P1-001',
                issueDate: '05/12/2026',
                dueDate: '12/12/2026',
                kioskCode: 'KS-P1-01 - Kiosk P1',
                totalAmount: 500000,
                isPaid: false,
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final payBtn = find.text('Thanh toán VietQR Ngay');
        await tester.scrollUntilVisible(payBtn, 200);
        await tester.ensureVisible(payBtn);
        await tester.pumpAndSettle();
        await tester.tap(payBtn);
        await tester.pumpAndSettle();

        expect(repo.billQrCalls, 1);
        expect(repo.rentQrCalls, 0);
        expect(find.text('Thanh Toán VietQR Napas 247'), findsOneWidget);
        expect(find.text('500.000 VNĐ'), findsWidgets);
        expect(find.textContaining('0123456789'), findsOneWidget);
        expect(
          find.text('BXH DN KS-P1 UB-P1-TEST'),
          findsOneWidget,
        );

        await tester.tap(find.byTooltip('Đóng bảng thanh toán VietQR'));
        await tester.pumpAndSettle();
      },
    );

    testWidgets(
      'rent invoice calls generateRentScheduleQr and shows VietQR sheet',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final repo = _P1MerchantRepository();
        await tester.pumpWidget(
          ProviderScope(
            overrides: [merchantRepositoryProvider.overrideWithValue(repo)],
            child: MaterialApp(
              theme: AppTheme.light,
              home: const InvoiceVatDetailScreen(
                invoiceType: 'rent',
                invoiceId: 77,
                invoiceNumber: 'HD-P1-K77',
                lookupCode: 'RENT-77',
                issueDate: '05/12/2026',
                dueDate: '05/12/2026',
                kioskCode: 'KS-P1-01 - Kiosk P1',
                totalAmount: 1000000,
                isPaid: false,
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final payBtn = find.text('Thanh toán VietQR Ngay');
        await tester.scrollUntilVisible(payBtn, 200);
        await tester.ensureVisible(payBtn);
        await tester.pumpAndSettle();
        await tester.tap(payBtn);
        await tester.pumpAndSettle();

        expect(repo.rentQrCalls, 1);
        expect(repo.billQrCalls, 0);
        expect(find.text('Thanh Toán VietQR Napas 247'), findsOneWidget);
        expect(find.text('BXH DN KS-P1 HD-P1-0001-K77'), findsOneWidget);

        await tester.tap(find.byTooltip('Đóng bảng thanh toán VietQR'));
        await tester.pumpAndSettle();
      },
    );

    testWidgets(
      'shows clear error SnackBar when VietQR API fails',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final failingRepo = _P1MerchantRepository(throwOnQr: true);
        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              merchantRepositoryProvider.overrideWithValue(failingRepo),
            ],
            child: MaterialApp(
              theme: AppTheme.light,
              home: const InvoiceVatDetailScreen(
                invoiceType: 'utility',
                invoiceId: 55,
                invoiceNumber: 'UB-P1-001',
                isPaid: false,
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        final failingPayBtn = find.text('Thanh toán VietQR Ngay');
        await tester.scrollUntilVisible(failingPayBtn, 200);
        await tester.ensureVisible(failingPayBtn);
        await tester.pumpAndSettle();
        await tester.tap(failingPayBtn);
        await tester.pumpAndSettle();

        expect(failingRepo.billQrCalls, 1);
        expect(find.textContaining('Không tạo được mã VietQR'), findsOneWidget);
      },
    );
  });

  group('P1 - StaffKioskDirectory dynamic floors and billing period', () {
    testWidgets(
      'renders dynamic floors from availableFloors and actual billing_period',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        final repo = _P1KioskDirectoryRepository(
          const StaffKioskDirectoryBundle(
            summary: StaffKioskDirectorySummary(
              totalKiosks: 2,
              occupiedKiosks: 1,
              availableKiosks: 1,
              maintenanceKiosks: 0,
              availableFloors: ['Tầng 3', 'Khu A', 'Tầng 3'],
              billingPeriod: '2026-09',
            ),
            kiosks: [
              StaffKioskItem(
                id: 1,
                code: 'KS-P1-03',
                name: 'Quầy Tầng 3',
                floor: 'Tầng 3',
                area: 22,
                status: 'occupied',
                rentalType: 'Kiosk',
                isOccupied: true,
                customerName: 'Chủ quầy P1',
                customerPhone: '0905111222',
                isBilledThisMonth: true,
                thisMonthBillAmount: 350000,
              ),
            ],
          ),
        );

        await tester.pumpWidget(
          ProviderScope(
            overrides: [staffRepositoryProvider.overrideWithValue(repo)],
            child: const MaterialApp(home: StaffKioskDirectoryScreen()),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Tầng 3'), findsWidgets);
        expect(find.text('Khu A'), findsOneWidget);
        expect(find.text('Tầng 1'), findsNothing);
        expect(find.text('Tầng 2'), findsNothing);
        expect(find.text('Ngoài trời'), findsNothing);
        expect(
          find.text('Đã chốt T9/2026 (350.000 VNĐ)'),
          findsOneWidget,
        );
      },
    );
  });

  group('P1 - QrScannerScreen landscape, controller disposal and manual callback', () {
    testWidgets(
      'renders cleanly in landscape without overflow and invokes onManualInput',
      (tester) async {
        tester.view.physicalSize = const Size(2400, 1080);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        String? manualValue;
        await tester.pumpWidget(
          MaterialApp(
            home: QrScannerScreen(
              onManualInput: (value) => manualValue = value,
            ),
          ),
        );
        await tester.pump();

        expect(tester.takeException(), isNull);
        expect(find.text('Nhập mã bằng bàn phím'), findsOneWidget);

        await tester.tap(find.text('Nhập mã bằng bàn phím'));
        await tester.pumpAndSettle();
        await tester.enterText(find.byType(TextField), 'KS-P1-777');
        await tester.tap(find.text('Xác nhận'));
        await tester.pumpAndSettle();

        expect(manualValue, 'KS-P1-777');
        expect(find.text('Nhập Mã Thủ Công'), findsNothing);
      },
    );
  });

  group('P1 - VETC wallet status model compatibility', () {
    test('parses present and omitted optional fields cleanly', () {
      final present = VetcWalletStatus.fromJson({
        'wallet': {
          'wallet_code': 'VETC_P1',
          'operator_name': 'Nhà xe P1',
          'billing_type': 'postpaid',
          'is_postpaid': true,
          'balance': -150000,
          'credit_limit': 20000000,
          'used_credit': 150000,
          'available_balance': 19850000,
          'credit_percentage': 0.8,
        },
        'latest_transaction': {
          'id': 9,
          'transaction_code': 'TX_P1',
          'amount': 70000,
        },
      });
      expect(present.operatorName, 'Nhà xe P1');
      expect(present.creditLimit, 20000000);
      expect(present.latestTransactionCode, 'TX_P1');
      expect(present.latestTransactionAmount, 70000);

      final omitted = VetcWalletStatus.fromJson({
        'wallet': {
          'wallet_code': 'VETC_P1_MIN',
          'balance': 100000,
        },
      });
      expect(omitted.operatorName, '');
      expect(omitted.creditLimit, 0);
      expect(omitted.latestTransactionId, isNull);
      expect(omitted.latestTransactionCode, isNull);
      expect(omitted.latestTransactionAmount, isNull);
    });
  });
}

class _P1KioskDirectoryRepository extends Fake implements StaffRepository {
  _P1KioskDirectoryRepository(this.bundle);

  final StaffKioskDirectoryBundle bundle;

  @override
  Future<StaffKioskDirectoryBundle> fetchKiosksDirectory({
    String? floor,
    String? status,
    String? search,
  }) async {
    return bundle;
  }
}
