import 'dart:convert';
import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/core/network/api_client.dart';
import 'package:benxehue_mobile/core/notifications/notification_deep_link_router.dart';
import 'package:benxehue_mobile/features/merchant/presentation/invoice_vat_detail_screen.dart';
import 'package:benxehue_mobile/features/merchant/presentation/merchant_violations_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/gate_emergency_screen.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_violation_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_violation_draft.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/notifications_center_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/parking_session_detail_screen.dart';

void main() {
  group('Mobile Hardening (Offline Violation, FCM Deep-Link, TLS Pinning)', () {
    test('OfflineViolationStorage saves, reads, and deletes drafts cleanly', () async {
      final storage = OfflineViolationStorage(null);
      final draft = OfflineViolationDraft(
        id: 'vio_test_1',
        targetType: 'vehicle',
        vehiclePlate: '75B01234',
        violatorName: 'Tài xế Nguyễn A',
        violationCatalogId: 3,
        catalogTitle: 'Đỗ xe sai quy định',
        description: 'Đỗ chắn lối ra cổng A',
        fineAmount: 500000,
        createdAt: DateTime(2026, 12, 7, 10, 30),
      );

      await storage.saveDraft(draft);
      final loaded = storage.getDrafts();
      expect(loaded.length, 1);
      expect(loaded.first.vehiclePlate, '75B01234');
      expect(loaded.first.fineAmount, 500000);

      await storage.deleteDraft('vio_test_1');
      expect(storage.getDrafts(), isEmpty);
    });

    test('NotificationDeepLinkRouter resolves target screens by FCM payload type', () {
      final util = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'utility_paid',
        'bill_id': '42',
      });
      expect(util, isA<InvoiceVatDetailScreen>());
      expect((util as InvoiceVatDetailScreen).invoiceType, 'utility');
      expect(util.invoiceId, 42);

      final rent = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'rent_paid',
        'schedule_id': 9,
      });
      expect(rent, isA<InvoiceVatDetailScreen>());
      expect((rent as InvoiceVatDetailScreen).invoiceType, 'rent');
      expect(rent.invoiceId, 9);

      final vio = NotificationDeepLinkRouter.resolveTargetScreen({'type': 'violation'});
      expect(vio, isA<MerchantViolationsScreen>());

      final gate = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'fleet_gate_issue',
        'session_id': '101',
        'plate_number': '75B12345',
      });
      expect(gate, isA<ParkingSessionDetailScreen>());
      expect((gate as ParkingSessionDetailScreen).sessionId, 101);

      final issuedBill = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'utility_bill_issued',
        'bill_id': '77',
      });
      expect(issuedBill, isA<InvoiceVatDetailScreen>());
      expect((issuedBill as InvoiceVatDetailScreen).invoiceType, 'utility');
      expect(issuedBill.invoiceId, 77);

      final deduction = NotificationDeepLinkRouter.resolveTargetScreen({
        'type': 'vetc_deduction',
        'session_id': 303,
        'plate_number': '75B-303.03',
      });
      expect(deduction, isA<ParkingSessionDetailScreen>());
      expect((deduction as ParkingSessionDetailScreen).sessionId, 303);

      final mismatch =
          NotificationDeepLinkRouter.resolveTargetScreen({'type': 'rfid_mismatch'});
      expect(mismatch, isA<GateEmergencyScreen>());

      final fallback = NotificationDeepLinkRouter.resolveTargetScreen({'type': 'general'});
      expect(fallback, isA<NotificationsCenterScreen>());
    });

    test('ApiClient.matchesSha256Pin verifies hex, base64, backup pins and rejects invalid certs', () {
      final fakeCertDer = utf8.encode('benxehue-production-cert-der');
      final digest = sha256.convert(fakeCertDer);
      final hexPin = digest.toString();
      final b64Pin = base64.encode(digest.bytes);

      expect(ApiClient.matchesSha256Pin(fakeCertDer, hexPin), isTrue);
      expect(ApiClient.matchesSha256Pin(fakeCertDer, b64Pin), isTrue);
      expect(ApiClient.matchesSha256Pin(fakeCertDer, 'deadbeef,$b64Pin'), isTrue);
      expect(ApiClient.matchesSha256Pin(fakeCertDer, 'wrongpin123'), isFalse);
    });
  });
}
