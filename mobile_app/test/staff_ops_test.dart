import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/features/staff_ops/staff_ops.dart';

class MockStaffRepository extends Fake implements StaffRepository {
  @override
  Future<GateMonitorSummary> fetchGateMonitorLive() async {
    return const GateMonitorSummary(
      serverTime: '2026-11-28 12:00:00',
      laneIn: GateLaneInfo(
        gateType: 'in',
        barrierState: 'closed',
        detectedPlate: '',
        operatorName: '',
        vehicleType: '',
        fee: 0,
        paymentStatus: '',
        isRecent: false,
      ),
      laneOut: GateLaneInfo(
        gateType: 'out',
        barrierState: 'closed',
        detectedPlate: '',
        operatorName: '',
        vehicleType: '',
        fee: 0,
        paymentStatus: '',
        isRecent: false,
      ),
      recentCount: 0,
    );
  }
}

void main() {
  testWidgets('StaffOpsHubScreen renders 3 operational action cards', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          staffRepositoryProvider.overrideWithValue(MockStaffRepository()),
        ],
        child: const MaterialApp(home: StaffOpsHubScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Tác Nghiệp Hiện Trường'), findsOneWidget);
    expect(find.text('Ghi Chỉ Số Điện & Nước'), findsOneWidget);
    expect(find.text('Lập Biên Bản Vi Phạm Trật Tự'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Giám Sát Cổng & Mở Barie Khẩn'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Giám Sát Cổng & Mở Barie Khẩn'), findsOneWidget);
    expect(find.text('ĐIỆN NƯỚC'), findsOneWidget);
    expect(find.text('VI PHẠM'), findsOneWidget);
    expect(find.text('BARIE KHẨN'), findsOneWidget);
  });

  testWidgets('UtilityRecordingScreen renders initial search field', (
    tester,
  ) async {
    await tester.pumpWidget(
      const ProviderScope(child: MaterialApp(home: UtilityRecordingScreen())),
    );

    expect(find.text('Ghi Chỉ Số Điện Nước'), findsOneWidget);
    expect(find.text('1. Tra cứu Kiosk / Đồng hồ'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
  });
}
