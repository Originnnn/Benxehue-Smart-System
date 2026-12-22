import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/auth/presentation/authenticated_home_screen.dart';
import 'package:benxehue_mobile/features/vetc_portal/data/vetc_repository.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

const _wallet = VetcWallet(
  id: 7,
  walletCode: 'VETC_FUTA_01',
  operatorName: 'Công ty CP Xe khách Phương Trang',
  walletType: 'enterprise',
  billingType: 'postpaid',
  billingCycle: 'monthly',
  isPostpaid: true,
  status: 'active',
  balance: 300000,
  creditLimit: 50000000,
  usedCredit: 0,
  availableBalance: 50300000,
  minThreshold: 500000,
  creditPercentage: 0,
  transferSyntax: 'NAP 75B01234',
  vehicleCount: 1,
  contactPerson: 'Đại diện nhà xe',
  contactPhone: '0905123456',
  ownerName: 'Chủ ví Phương Trang',
  accessScope: 'managed',
  isOwnedByCurrentUser: false,
  canTopup: false,
);

const _adminSession = AuthSession(
  user: AuthUser(
    id: 10,
    name: 'Admin',
    email: 'admin@example.com',
    role: 'admin',
  ),
  capabilities: AuthCapabilities(
    role: 'admin',
    canAccessVetcFleet: true,
    canAccessStaffOps: true,
    canAccessMerchant: false,
    linkedWalletCount: 0,
    hasCustomerProfile: false,
    canManageFleetWallets: true,
    canTopupFleetWallets: false,
  ),
  linkedWallets: [],
);

class _AdminVetcRepository extends Fake implements VetcRepository {
  int fetchWalletsCalls = 0;
  int detailCalls = 0;

  @override
  Future<List<VetcWallet>> fetchFleetWallets() async {
    fetchWalletsCalls++;
    return const [_wallet];
  }

  @override
  Future<VetcCardBundle> fetchFleetWalletDetail(
    int walletId, {
    int topupAmount = 500000,
  }) async {
    detailCalls++;
    return const VetcCardBundle(
      wallet: _wallet,
      vehicles: [],
      recentTransactions: [],
      recentPassages: [],
    );
  }
}

void main() {
  test('capability separates view-all admin from fleet topup ownership', () {
    final admin = AuthCapabilities.fromJson({
      'role': 'admin',
      'can_access_vetc_fleet': true,
      'can_manage_fleet_wallets': true,
      'can_topup_fleet_wallets': false,
    });
    final fleet = AuthCapabilities.fromJson({
      'role': 'fleet',
      'can_access_vetc_fleet': true,
      'can_manage_fleet_wallets': true,
      'can_topup_fleet_wallets': true,
    });
    expect(admin.canManageFleetWallets, isTrue);
    expect(admin.canTopupFleetWallets, isFalse);
    expect(fleet.canTopupFleetWallets, isTrue);
  });

  test('wallet JSON parses owner scope and read-only topup marker', () {
    final wallet = VetcWallet.fromJson({
      'id': 7,
      'wallet_code': 'VETC_FUTA_01',
      'operator_name': 'Công ty CP Xe khách Phương Trang',
      'owner_name': 'Chủ ví Phương Trang',
      'access_scope': 'managed',
      'is_owned_by_current_user': false,
      'can_topup': false,
      'balance': 300000,
    });
    expect(wallet.ownerName, 'Chủ ví Phương Trang');
    expect(wallet.accessScope, 'managed');
    expect(wallet.isOwnedByCurrentUser, isFalse);
    expect(wallet.canTopup, isFalse);
  });

  testWidgets(
    'admin Home does not auto-select a managed wallet and opens explicit wallet chooser',
    (tester) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 2.5;
      addTearDown(tester.view.reset);
      final repo = _AdminVetcRepository();
      await tester.pumpWidget(
        ProviderScope(
          overrides: [vetcRepositoryProvider.overrideWithValue(repo)],
          child: const MaterialApp(
            home: AuthenticatedHomeScreen(session: _adminSession),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 400));

      expect(repo.fetchWalletsCalls, 0);
      expect(find.text('Quản trị Ví VETC theo nhà xe'), findsOneWidget);
      expect(find.textContaining('VETC_FUTA_01'), findsNothing);

      final chooseButton = find.text('Chọn nhà xe / ví để xem');
      await tester.scrollUntilVisible(
        chooseButton,
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(chooseButton);
      await tester.pumpAndSettle();

      expect(repo.fetchWalletsCalls, 1);
      expect(find.text('Quản trị Ví VETC'), findsOneWidget);
      expect(find.text('Công ty CP Xe khách Phương Trang'), findsOneWidget);
      expect(find.textContaining('Chủ ví Phương Trang'), findsOneWidget);
      expect(find.textContaining('chỉ xem'), findsWidgets);

      await tester.tap(find.text('Công ty CP Xe khách Phương Trang'));
      await tester.pumpAndSettle();
      expect(repo.detailCalls, 1);
      expect(find.textContaining('Đang quản trị ví của'), findsOneWidget);
      expect(find.byTooltip('Nạp VietQR'), findsNothing);
    },
  );
}
