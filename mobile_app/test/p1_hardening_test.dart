import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/utility_meter_math.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/gate_emergency_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

GateMonitorSummary _summary() {
  return GateMonitorSummary(
    serverTime: '2026-12-17 21:00:00',
    laneIn: const GateLaneInfo(
      gateType: 'in',
      barrierState: 'closed',
      detectedPlate: '75B-019.22',
      operatorName: 'Phương Trang',
      vehicleType: 'bus_45',
      fee: 30000,
      paymentStatus: 'paid',
      isRecent: true,
    ),
    laneOut: const GateLaneInfo(
      gateType: 'out',
      barrierState: 'open',
      detectedPlate: '75A-112.33',
      operatorName: 'Camel Travel',
      vehicleType: 'bus_30',
      fee: 25000,
      paymentStatus: 'paid',
      isRecent: true,
    ),
    recentCount: 2,
    vehiclesInYard: 5,
    todayEntries: 8,
    todayExits: 3,
  );
}

class _GateTestRepository extends Fake implements StaffRepository {
  bool failGate = false;
  int gateCalls = 0;

  @override
  Future<GateMonitorSummary> fetchGateMonitorLive() async {
    gateCalls++;
    if (failGate) throw Exception('offline');
    return _summary();
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test(
    'meter rollover calculates usage like backend when the counter wraps',
    () {
      expect(
        UtilityMeterMath.usage(oldIndex: 9999, newIndex: 5, isMeterReset: true),
        6,
      );
      expect(
        UtilityMeterMath.usage(
          oldIndex: 12000,
          newIndex: 5,
          isMeterReset: true,
        ),
        88005,
      );
      expect(
        UtilityMeterMath.usage(
          oldIndex: 9999,
          newIndex: 5,
          isMeterReset: false,
        ),
        0,
      );
      expect(
        UtilityMeterMath.usage(
          oldIndex: 100,
          newIndex: 150,
          isMeterReset: true,
        ),
        50,
      );

      final draft = OfflineUtilityDraft(
        id: 'rollover-draft',
        contractId: 1,
        kioskCode: 'KS-1',
        kioskName: 'Kiosk',
        customerName: 'Khách',
        electricityOldIndex: 9999,
        waterOldIndex: 9999,
        electricityNewIndex: 5,
        waterNewIndex: 4,
        isMeterReset: true,
        recordedAt: DateTime(2026, 12, 17),
      );
      expect(draft.electricityUsage, 6);
      expect(draft.waterUsage, 5);
    },
  );

  test(
    'utility preview parses backend meter cycle max and defaults old payloads',
    () {
      final withDefault = UtilityPreviewBundle.fromJson({
        'previous_reading': {
          'electricity_old_index': 9999,
          'water_old_index': 9999,
        },
      });
      expect(withDefault.electricityMaxIndex, 10000);
      expect(withDefault.waterMaxIndex, 10000);

      final explicit = UtilityPreviewBundle.fromJson({
        'previous_reading': {
          'electricity_old_index': 9999,
          'water_old_index': 9999,
          'electricity_max_index': 20000,
          'water_max_index': 15000,
        },
      });
      expect(explicit.electricityMaxIndex, 20000);
      expect(explicit.waterMaxIndex, 15000);
    },
  );

  test('fleet session parses both entry and exit snapshot URLs', () {
    final session = FleetSession.fromJson({
      'id': 10,
      'session_uuid': 'S-10',
      'plate_number': '75B54321',
      'vehicle_type': 'bus_45',
      'is_active': false,
      'parking_fee': 30000,
      'payment_status': 'pending',
      'fusion_status': 'verified',
      'snapshot_url': 'https://cdn.example/entry.jpg',
      'exit_snapshot_url': 'https://cdn.example/exit.jpg',
    });
    expect(session.snapshotUrl, 'https://cdn.example/entry.jpg');
    expect(session.exitSnapshotUrl, 'https://cdn.example/exit.jpg');
  });

  test('fleet session parses assigned parking slot code and zone', () {
    final session = FleetSession.fromJson({
      'id': 11,
      'session_uuid': 'S-11',
      'plate_number': '75B54322',
      'vehicle_type': 'minibus_16',
      'is_active': true,
      'parking_fee': 0,
      'payment_status': 'unpaid',
      'fusion_status': 'verified',
      'parking_slot_code': 'P-45',
      'parking_zone_name': 'Khu C - Xe 16 chỗ & Minibus',
    });
    expect(session.parkingSlotCode, 'P-45');
    expect(session.parkingZoneName, 'Khu C - Xe 16 chỗ & Minibus');
  });

  test('fleet session tolerates missing parking slot fields', () {
    final session = FleetSession.fromJson({
      'id': 12,
      'session_uuid': 'S-12',
      'plate_number': '75B54323',
      'is_active': true,
    });
    expect(session.parkingSlotCode, isNull);
    expect(session.parkingZoneName, isNull);
  });

  test(
    'capability canManageFleetWallets comes from backend and separates staff lookup',
    () {
      final staff = AuthCapabilities.fromJson({
        'role': 'staff',
        'can_access_vetc_fleet': true,
        'can_manage_fleet_wallets': false,
      });
      final fleet = AuthCapabilities.fromJson({
        'role': 'fleet',
        'can_access_vetc_fleet': true,
        'can_manage_fleet_wallets': true,
      });
      expect(staff.canManageFleetWallets, isFalse);
      expect(fleet.canManageFleetWallets, isTrue);
    },
  );

  test('topup order parses server-decided paid, review and expired states', () {
    final paid = VetcTopupOrder.fromJson({
      'order': {
        'topup_code': 'TOPUP_01ABC',
        'status': 'paid',
        'amount': 500000,
        'wallet_code': 'VETC_P1',
        'expires_at': '2026-12-18T12:00:00Z',
        'paid_at': '2026-12-18T11:59:10Z',
      },
      'wallet': {'balance': 300000, 'available_balance': 49800000},
    });
    expect(paid.isPaid, isTrue);
    expect(paid.topupCode, 'TOPUP_01ABC');
    expect(paid.amount, 500000);
    expect(paid.walletBalance, 300000);
    expect(paid.walletAvailableBalance, 49800000);
    expect(paid.expiresAt?.isUtc, isTrue);

    final review = VetcTopupOrder.fromJson({
      'order': {
        'topup_code': 'TOPUP_REVIEW',
        'status': 'review',
        'amount': 100000,
      },
      'wallet': null,
    });
    expect(review.needsReview, isTrue);
    expect(review.isPaid, isFalse);
    expect(review.walletBalance, isNull);

    final expired = VetcTopupOrder.fromJson({
      'order': {
        'topup_code': 'TOPUP_EXPIRED',
        'status': 'expired',
        'amount': 100000,
      },
    });
    expect(expired.isExpired, isTrue);
  });
  testWidgets(
    'Gate Monitor marks cached data stale after a silent polling failure',
    (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);
      final repo = _GateTestRepository();
      await tester.pumpWidget(
        ProviderScope(
          overrides: [staffRepositoryProvider.overrideWithValue(repo)],
          child: const MaterialApp(home: GateEmergencyScreen()),
        ),
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.text('Trực tuyến · Barie mở'), findsOneWidget);

      repo.failGate = true;
      await tester.pump(const Duration(seconds: 3));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.text('Dữ liệu cũ · mất kết nối'), findsNWidgets(2));
      expect(
        find.textContaining('Không thể cập nhật dữ liệu cổng:'),
        findsOneWidget,
      );

      repo.failGate = false;
      await tester.pump(const Duration(seconds: 3));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.text('Trực tuyến · Barie mở'), findsOneWidget);
      expect(find.text('Dữ liệu cũ · mất kết nối'), findsNothing);
      expect(
        find.textContaining('Không thể cập nhật dữ liệu cổng:'),
        findsNothing,
      );

      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
    },
  );
}
