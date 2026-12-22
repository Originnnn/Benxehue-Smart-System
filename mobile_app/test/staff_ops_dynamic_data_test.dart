import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/staff_ops/data/staff_repository.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/staff_models.dart';
import 'package:benxehue_mobile/features/staff_ops/presentation/staff_ops_hub_screen.dart';

class FakeAuthController extends AuthController {
  FakeAuthController(this.fakeState);
  final AuthState fakeState;

  @override
  AuthState build() {
    return fakeState;
  }
}

class FakeStaffRepository extends Fake implements StaffRepository {
  FakeStaffRepository(this.summary);

  final GateMonitorSummary summary;

  @override
  Future<GateMonitorSummary> fetchGateMonitorLive() async {
    return summary;
  }
}

class _FailingStaffRepository extends Fake implements StaffRepository {
  @override
  Future<GateMonitorSummary> fetchGateMonitorLive() async {
    throw Exception('offline');
  }
}

void main() {
  group('StaffOpsHubScreen Dynamic Data Binding Tests', () {
    testWidgets(
      'Renders dynamic staff name, employee code, and live gate stats from repository',
      (tester) async {
        tester.view.physicalSize = const Size(1080, 2400);
        tester.view.devicePixelRatio = 2.5;
        addTearDown(tester.view.reset);

        const dynamicUser = AuthUser(
          id: 7711,
          name: 'Đặng Quốc Huy',
          email: 'huy.dq@benxehue.vn',
          role: 'staff',
          employeeCode: 'NV-7711',
          department: 'Đội trưởng Kiểm soát Bến',
        );

        const dynamicSession = AuthSession(
          user: dynamicUser,
          capabilities: AuthCapabilities(
            role: 'staff',
            canAccessVetcFleet: true,
            canAccessStaffOps: true,
            canAccessMerchant: false,
            linkedWalletCount: 0,
            hasCustomerProfile: false,
          ),
          linkedWallets: [],
        );

        final mockSummary = GateMonitorSummary(
          serverTime: '2026-11-28 12:00:00',
          laneIn: const GateLaneInfo(
            gateType: 'in',
            barrierState: 'open_manual',
            detectedPlate: '75B-019.22',
            operatorName: 'Phương Trang',
            vehicleType: 'bus_45',
            fee: 30000,
            paymentStatus: 'paid',
            isRecent: true,
          ),
          laneOut: const GateLaneInfo(
            gateType: 'out',
            barrierState: 'closed',
            detectedPlate: '75A-112.33',
            operatorName: 'Camel Travel',
            vehicleType: 'bus_30',
            fee: 25000,
            paymentStatus: 'paid',
            isRecent: true,
          ),
          recentCount: 15,
          vehiclesInYard: 58,
          todayEntries: 92,
          todayExits: 34,
          rfidInOnline: true,
          rfidOutOnline: true,
          camInOnline: true,
          camOutOnline: true,
        );

        final container = ProviderContainer(
          overrides: [
            authControllerProvider.overrideWith(
              () => FakeAuthController(
                const AuthState(
                  isRestoring: false,
                  isLoading: false,
                  session: dynamicSession,
                ),
              ),
            ),
            staffRepositoryProvider.overrideWithValue(
              FakeStaffRepository(mockSummary),
            ),
          ],
        );
        addTearDown(container.dispose);

        await tester.pumpWidget(
          UncontrolledProviderScope(
            container: container,
            child: const MaterialApp(home: StaffOpsHubScreen()),
          ),
        );
        await tester.pumpAndSettle();

        // 1. Verify dynamic user name and department rendered
        expect(find.text('Đặng Quốc Huy (NV-7711)'), findsOneWidget);
        expect(find.text('Đội trưởng Kiểm soát Bến'), findsOneWidget);
        expect(find.text('ĐH'), findsOneWidget); // Initials of Đặng Huy

        // 2. Verify static hardcoded name is eliminated
        expect(find.text('Trần Văn Hùng (NV-8821)'), findsNothing);

        // 3. Verify live stats rendered dynamically from mockSummary
        expect(
          find.textContaining('58 xe'),
          findsOneWidget,
        ); // Vehicles in yard
        expect(find.textContaining('/200'), findsNothing);
        expect(find.text('29% công suất bãi đỗ'), findsNothing);
        expect(
          find.textContaining('Số liệu thực từ lần đồng bộ gần nhất'),
          findsOneWidget,
        );
        expect(find.text('Lượt vào hôm nay: 92'), findsOneWidget);
        expect(find.textContaining('34 lượt'), findsOneWidget); // Today exits

        // 4. Verify gate barrier & camera state reflects live data honestly
        expect(find.text('Barrier Vào'), findsOneWidget);
        expect(find.text('Barrier Ra'), findsOneWidget);
        expect(find.text('Camera Làn Vào'), findsOneWidget);
        expect(find.text('Camera Làn Ra'), findsOneWidget);
        expect(find.text('Mở'), findsWidgets); // Barrier Vào is open_manual
        expect(find.text('Đóng'), findsWidgets); // Barrier Ra is closed
      },
    );
  });
  testWidgets(
    'shows an honest offline state instead of fake stats when gate API fails',
    (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);
      const user = AuthUser(
        id: 900,
        name: 'Nhân viên thử nghiệm',
        email: 'offline@example.com',
        role: 'staff',
      );
      const session = AuthSession(
        user: user,
        capabilities: AuthCapabilities(
          role: 'staff',
          canAccessVetcFleet: true,
          canAccessStaffOps: true,
          canAccessMerchant: false,
          linkedWalletCount: 0,
          hasCustomerProfile: false,
        ),
        linkedWallets: [],
      );
      final container = ProviderContainer(
        overrides: [
          authControllerProvider.overrideWith(
            () => FakeAuthController(
              const AuthState(
                isRestoring: false,
                isLoading: false,
                session: session,
              ),
            ),
          ),
          staffRepositoryProvider.overrideWithValue(_FailingStaffRepository()),
        ],
      );
      addTearDown(container.dispose);
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const MaterialApp(home: StaffOpsHubScreen()),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.textContaining('Không tải được dữ liệu cổng:'),
        findsOneWidget,
      );
      expect(find.text('MẤT KẾT NỐI'), findsOneWidget);
      expect(find.text('TRỰC TUYẾN'), findsNothing);
      expect(find.text('--'), findsWidgets);
      expect(find.textContaining('100% qua SmartGate'), findsNothing);
      expect(find.textContaining('/200'), findsNothing);
    },
  );
}
