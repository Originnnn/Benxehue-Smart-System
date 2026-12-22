import 'package:benxehue_mobile/features/vetc_portal/data/vetc_repository.dart';
import 'package:benxehue_mobile/features/vetc_portal/domain/vetc_models.dart';
import 'package:benxehue_mobile/features/vetc_portal/presentation/vietqr_topup_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:qr_flutter/qr_flutter.dart';

class _OrderRepository extends Fake implements VetcRepository {
  String status = 'pending';
  String? issuedTopupCode;
  int pollCalls = 0;

  @override
  Future<VietQrPayload> generateTopupQr({
    required bool isAuthenticated,
    int? walletId,
    required String walletCode,
    required int amount,
  }) async {
    issuedTopupCode = 'TOPUP_UI_TEST';
    return VietQrPayload(
      bankId: 'VCB',
      bankName: 'Vietcombank',
      accountNo: '9911167799',
      accountName: 'CONG TY CO PHAN BEN XE HUE',
      amount: amount,
      transferSyntax: 'NAP TOPUP_UI_TEST',
      qrImageUrl: 'https://img.vietqr.io/image/VCB-9911167799-compact2.png',
      emvCoPayload: '000201TEST',
      topupCode: issuedTopupCode,
      expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 5)),
      status: 'pending',
    );
  }

  @override
  Future<VetcTopupOrder> pollTopupOrder(String topupCode) async {
    pollCalls++;
    return VetcTopupOrder(
      topupCode: topupCode,
      status: status,
      amount: 500000,
      walletCode: 'VETC_UI',
      walletBalance: status == 'paid' ? 1500000 : 1000000,
      expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 5)),
    );
  }
}

const _wallet = VetcWallet(
  id: 1,
  walletCode: 'VETC_UI',
  operatorName: 'Nhà xe UI Test',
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
  transferSyntax: 'NAP VETC_UI',
  vehicleCount: 1,
);

Future<void> _openSheet(
  WidgetTester tester,
  _OrderRepository repo, {
  required VoidCallback onCompleted,
}) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [vetcRepositoryProvider.overrideWithValue(repo)],
      child: MaterialApp(
        home: Scaffold(
          body: Builder(
            builder: (context) => ElevatedButton(
              onPressed: () => showVietQrTopupSheet(
                context: context,
                wallet: _wallet,
                isAuthenticated: true,
                onTopupCompleted: onCompleted,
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

void main() {
  testWidgets('paid order from server is the only path that marks success', (
    tester,
  ) async {
    final repo = _OrderRepository();
    var completed = 0;
    addTearDown(tester.view.reset);

    await _openSheet(tester, repo, onCompleted: () => completed++);
    expect(repo.issuedTopupCode, 'TOPUP_UI_TEST');
    expect(find.byType(QrImageView), findsOneWidget);
    expect(completed, 0);

    repo.status = 'paid';
    await tester.pump(const Duration(milliseconds: 2600));
    await tester.pump();

    expect(find.text('Nạp quỹ VietQR thành công!'), findsOneWidget);
    expect(find.textContaining('Mã đơn: TOPUP_UI_TEST'), findsOneWidget);
    expect(
      find.textContaining('Số dư hiện tại: 1.500.000 VNĐ'),
      findsOneWidget,
    );
    expect(completed, 1);

    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pump();
  });

  testWidgets('expired order hides the old QR and offers a new QR', (
    tester,
  ) async {
    final repo = _OrderRepository();
    await _openSheet(tester, repo, onCompleted: () {});
    expect(find.byType(QrImageView), findsOneWidget);

    repo.status = 'expired';
    await tester.pump(const Duration(milliseconds: 2600));
    await tester.pump();

    expect(find.text('Mã VietQR đã hết hạn'), findsOneWidget);
    expect(find.byType(QrImageView), findsNothing);
    expect(find.text('Tạo mã mới'), findsOneWidget);

    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pump();
  });

  testWidgets('review order is not reported as paid and hides the QR', (
    tester,
  ) async {
    final repo = _OrderRepository();
    var completed = 0;
    await _openSheet(tester, repo, onCompleted: () => completed++);

    repo.status = 'review';
    await tester.pump(const Duration(milliseconds: 2600));
    await tester.pump();

    expect(find.text('Giao dịch cần đối soát'), findsOneWidget);
    expect(find.text('Nạp quỹ VietQR thành công!'), findsNothing);
    expect(find.byType(QrImageView), findsNothing);
    expect(completed, 0);

    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pump();
  });
}
