import 'dart:io';
import 'dart:typed_data';

import 'package:benxehue_mobile/core/security/offline_draft_cipher.dart';
import 'package:benxehue_mobile/features/auth/application/auth_controller.dart';
import 'package:benxehue_mobile/features/auth/domain/auth_models.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_file_helper.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_utility_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/data/offline_violation_storage.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_utility_draft.dart';
import 'package:benxehue_mobile/features/staff_ops/domain/offline_violation_draft.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

OfflineUtilityDraft _utilityDraft({
  required String id,
  String kioskCode = 'KS-SECURE',
  String notes = 'ghi chú bí mật',
  String? photoPath,
}) {
  return OfflineUtilityDraft(
    id: id,
    contractId: 1,
    kioskCode: kioskCode,
    kioskName: 'Kiosk bí mật',
    customerName: 'Khách hàng',
    electricityOldIndex: 1,
    waterOldIndex: 1,
    electricityNewIndex: 2,
    waterNewIndex: 2,
    notes: notes,
    photoPath: photoPath,
    recordedAt: DateTime(2026, 12, 17),
  );
}

OfflineViolationDraft _violationDraft({
  required String id,
  required String desc,
}) {
  return OfflineViolationDraft(
    id: id,
    targetType: 'kiosk',
    violationCatalogId: 1,
    catalogTitle: 'Vi phạm thử nghiệm',
    description: desc,
    fineAmount: 500000,
    createdAt: DateTime(2026, 12, 17),
  );
}

AuthSession _staffSession(int id) {
  return AuthSession(
    user: AuthUser(
      id: id,
      name: 'Staff $id',
      email: 'staff$id@example.com',
      role: 'staff',
    ),
    capabilities: const AuthCapabilities(
      role: 'staff',
      canAccessVetcFleet: false,
      canAccessStaffOps: true,
      canAccessMerchant: false,
      linkedWalletCount: 0,
      hasCustomerProfile: false,
    ),
    linkedWallets: const [],
  );
}

class _MutableAuthController extends AuthController {
  _MutableAuthController(this.initialState);
  final AuthState initialState;
  @override
  AuthState build() => initialState;
  void setSession(AuthSession? session) {
    state = AuthState(isRestoring: false, isLoading: false, session: session);
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('P0 - offline draft encryption, user scope, logout', () {
    late SharedPreferences prefs;
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      prefs = await SharedPreferences.getInstance();
    });

    test(
      'utility and violation JSON are encrypted at rest with no plaintext leakage',
      () async {
        final utility = OfflineUtilityStorage(prefs, ownerUserId: 7);
        await utility.saveDraft(
          _utilityDraft(id: 'secure-u', notes: 'SECRET_UTILITY_NOTE'),
        );
        final rawUtility = prefs.getString(
          'benxehue_offline_utility_drafts_u7',
        );
        expect(rawUtility, isNotNull);
        expect(rawUtility!.startsWith('enc1:'), isTrue);
        expect(rawUtility.contains('SECRET_UTILITY_NOTE'), isFalse);
        expect(utility.getDrafts().single.notes, 'SECRET_UTILITY_NOTE');

        final violation = OfflineViolationStorage(prefs, ownerUserId: 7);
        await violation.saveDraft(
          _violationDraft(id: 'secure-v', desc: 'SECRET_VIOLATION_TEXT'),
        );
        final rawViolation = prefs.getString(
          'benxehue_offline_violation_drafts_u7',
        );
        expect(rawViolation, isNotNull);
        expect(rawViolation!.startsWith('enc1:'), isTrue);
        expect(rawViolation.contains('SECRET_VIOLATION_TEXT'), isFalse);
        expect(
          violation.getDrafts().single.description,
          'SECRET_VIOLATION_TEXT',
        );
      },
    );

    test(
      'drafts from two staff accounts are stored under separate scoped keys',
      () async {
        final staff1 = OfflineUtilityStorage(prefs, ownerUserId: 7);
        final staff2 = OfflineUtilityStorage(prefs, ownerUserId: 8);
        await staff1.saveDraft(
          _utilityDraft(id: 'u7', kioskCode: 'KS-STAFF-7'),
        );
        await staff2.saveDraft(
          _utilityDraft(id: 'u8', kioskCode: 'KS-STAFF-8'),
        );

        expect(staff1.getDrafts().map((d) => d.id), ['u7']);
        expect(staff2.getDrafts().map((d) => d.id), ['u8']);
        expect(prefs.containsKey('benxehue_offline_utility_drafts_u7'), isTrue);
        expect(prefs.containsKey('benxehue_offline_utility_drafts_u8'), isTrue);
      },
    );

    test(
      'offline notifier switches with auth user and hides drafts after logout',
      () async {
        final staff7 = OfflineUtilityStorage(prefs, ownerUserId: 7);
        final staff8 = OfflineUtilityStorage(prefs, ownerUserId: 8);
        await staff7.saveDraft(_utilityDraft(id: 'only-7'));
        await staff8.saveDraft(_utilityDraft(id: 'only-8'));
        final controller = _MutableAuthController(
          AuthState(
            isRestoring: false,
            isLoading: false,
            session: _staffSession(7),
          ),
        );
        final container = ProviderContainer(
          overrides: [
            sharedPreferencesProvider.overrideWithValue(prefs),
            authControllerProvider.overrideWith(() => controller),
          ],
        );
        addTearDown(container.dispose);

        expect(container.read(offlineUtilityProvider).map((d) => d.id), [
          'only-7',
        ]);
        controller.setSession(_staffSession(8));
        await container.pump();
        expect(container.read(offlineUtilityProvider).map((d) => d.id), [
          'only-8',
        ]);
        controller.setSession(null);
        await container.pump();
        expect(container.read(offlineUtilityProvider), isEmpty);
      },
    );

    test(
      'evidence bytes persisted offline are encrypted and can be read back',
      () async {
        final plain = Uint8List.fromList(
          List<int>.generate(256, (i) => i % 256),
        );
        final path = await OfflineFileHelper.persistBytesToDocuments(
          plain,
          filename: 'signature-secure.png',
          subfolder: 'offline_security_test',
        );
        expect(path, isNotNull);
        addTearDown(() async {
          await OfflineFileHelper.deletePersistedFile(path);
        });

        final stored = File(path!).readAsBytesSync();
        expect(OfflineDraftCipher.isEncryptedBytes(stored), isTrue);
        expect(stored.length, isNot(plain.length));
        expect(OfflineFileHelper.readDecryptedBytes(path), plain);
        final xFile = OfflineFileHelper.xfileFromStoredPath(path);
        expect(await xFile!.readAsBytes(), plain);
      },
    );
  });
}
