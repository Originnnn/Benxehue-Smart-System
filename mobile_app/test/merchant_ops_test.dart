import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/storage/token_storage.dart';
import 'package:benxehue_mobile/features/merchant/merchant.dart';

class _InMemoryTokenStore implements TokenStore {
  @override
  Future<void> clearToken() async {}
  @override
  Future<String?> readToken() async => 'test_token';
  @override
  Future<void> writeToken(String token) async {}
  @override
  Future<String?> readServerUrl() async => null;
  @override
  Future<void> writeServerUrl(String url) async {}
}

class _FakeMerchantRepository extends MerchantRepository {
  _FakeMerchantRepository() : super(ApiClient(tokenStore: _InMemoryTokenStore()));

  @override
  Future<List<MerchantUtilityBill>> fetchUtilityBills({
    String? status,
    int? kioskId,
    String? billingMonth,
  }) async {
    return [];
  }

  @override
  Future<List<MerchantRentSchedule>> fetchRentSchedules({int? kioskId}) async {
    return [];
  }

  @override
  Future<MerchantOverview> fetchOverview() async {
    return const MerchantOverview(
      merchant: MerchantProfile(
        id: 1,
        code: 'KH-0001',
        name: 'Nguyễn Văn An',
        phone: '0935123456',
        email: 'an@huebus.com',
      ),
      summary: MerchantSummary(
        activeKiosksCount: 1,
        unpaidBillsCount: 1,
        unpaidBillsTotal: 1086000.0,
        activeViolationsCount: 0,
      ),
      kiosks: [
        MerchantKiosk(
          contractId: 1,
          contractCode: 'HD-2026-0001',
          contractStatus: 'active',
          totalAmount: 69600000.0,
          depositAmount: 11600000.0,
          kioskCode: 'MB-0017',
          kioskName: 'Kiosk MB-0017',
          area: 17.5,
          price: 5800000.0,
        ),
      ],
    );
  }

  @override
  Future<List<MerchantViolation>> fetchViolations() async {
    return [];
  }
}

void main() {
  group('Merchant Domain Models JSON Parsing', () {
    test('MerchantOverview parses correctly', () {
      final json = {
        'merchant': {
          'id': 1,
          'code': 'KH-0001',
          'name': 'Nguyễn Văn An',
          'phone': '0935123456',
          'email': 'an@huebus.com',
          'address': 'Bến xe Huế',
        },
        'summary': {
          'active_kiosks_count': 2,
          'unpaid_bills_count': 1,
          'unpaid_bills_total': 1086000.0,
          'active_violations_count': 0,
        },
        'kiosks': [
          {
            'contract_id': 10,
            'contract_code': 'HD-2026-0001',
            'start_date': '2026-06-01',
            'end_date': '2027-06-01',
            'contract_status': 'active',
            'total_amount': 69600000.0,
            'deposit_amount': 11600000.0,
            'kiosk_id': 9,
            'kiosk_code': 'MB-0017',
            'kiosk_name': 'Kiosk MB-0017',
            'area': 17.5,
            'price': 5800000.0,
            'kiosk_status': 'rented',
          }
        ],
      };

      final overview = MerchantOverview.fromJson(json);

      expect(overview.merchant.name, 'Nguyễn Văn An');
      expect(overview.summary.activeKiosksCount, 2);
      expect(overview.summary.unpaidBillsTotal, 1086000.0);
      expect(overview.kiosks.length, 1);
      expect(overview.kiosks.first.kioskCode, 'MB-0017');
    });

    test('MerchantUtilityBill parses correctly', () {
      final json = {
        'id': 5,
        'reference_code': 'UB-202611-0001',
        'billing_month': '2026-11',
        'status': 'pending',
        'is_overdue': false,
        'electricity_old_index': 1350,
        'electricity_new_index': 1530,
        'electricity_usage': 180,
        'electricity_rate': 3500,
        'electricity_amount': 630000,
        'water_old_index': 95,
        'water_new_index': 112,
        'water_usage': 17,
        'water_rate': 18000,
        'water_amount': 306000,
        'service_fee': 150000,
        'other_fee': 0,
        'total_amount': 1086000,
        'total_amount_formatted': '1.086.000 VNĐ',
        'kiosk': {
          'id': 9,
          'code': 'MB-0017',
          'name': 'Kiosk MB-0017',
        },
      };

      final bill = MerchantUtilityBill.fromJson(json);

      expect(bill.id, 5);
      expect(bill.referenceCode, 'UB-202611-0001');
      expect(bill.isPaid, false);
      expect(bill.totalAmount, 1086000.0);
      expect(bill.kioskCode, 'MB-0017');
    });

    test('MerchantViolation parses correctly', () {
      final json = {
        'id': 3,
        'reference_code': 'VP-2026-0001',
        'title': 'Lấn chiếm lối đi',
        'description': 'Để bảng quảng cáo ngoài ranh giới',
        'fine_amount': 500000,
        'fine_amount_formatted': '500.000 VNĐ',
        'deadline_date': '2026-11-20',
        'status': 'pending',
        'kiosk_code': 'MB-0017',
        'kiosk_name': 'Kiosk MB-0017',
        'catalog_name': 'An toàn bến bãi',
        'evidence_urls': ['https://huebus.com/storage/evidence.jpg'],
        'feedback_image_urls': [],
      };

      final v = MerchantViolation.fromJson(json);

      expect(v.id, 3);
      expect(v.referenceCode, 'VP-2026-0001');
      expect(v.canSubmitFeedback, true);
      expect(v.evidenceUrls.length, 1);
    });
  });

  group('Merchant UI Widget Rendering', () {
    testWidgets('MerchantBillsScreen renders tabs for All, Unpaid, and Paid', (tester) async {
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            merchantRepositoryProvider.overrideWithValue(_FakeMerchantRepository()),
          ],
          child: const MaterialApp(
            home: MerchantBillsScreen(),
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Hóa Đơn & Thuê Mặt Bằng'), findsOneWidget);
      expect(find.text('Chưa đóng'), findsOneWidget);
      expect(find.text('Đã đóng'), findsOneWidget);
      expect(find.text('Tiền thuê mặt bằng'), findsOneWidget);
    });

    testWidgets('MerchantHubScreen renders master overview and action tiles', (tester) async {
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            merchantRepositoryProvider.overrideWithValue(_FakeMerchantRepository()),
          ],
          child: const MaterialApp(
            home: MerchantHubScreen(),
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Phân Hệ Tiểu Thương Kiosk'), findsOneWidget);
      expect(find.text('Nguyễn Văn An'), findsOneWidget);
      expect(find.text('Mặt Bằng & Hợp Đồng Kiosk'), findsOneWidget);
      expect(find.text('Hóa Đơn Điện Nước & VietQR'), findsOneWidget);
      expect(find.text('Biên Bản Vi Phạm & Giải Trình'), findsOneWidget);
    });
  });
}
