import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/security/offline_draft_cipher.dart';
import '../../auth/application/auth_controller.dart';
import '../domain/offline_utility_draft.dart';
import 'offline_file_helper.dart';
import 'staff_repository.dart';

/// Kết quả của quá trình đồng bộ các bản ghi ngoại tuyến lên máy chủ.
class OfflineUtilitySyncResult {
  const OfflineUtilitySyncResult({
    required this.totalAttempted,
    required this.successCount,
    required this.failureCount,
    this.errorSummary,
  });

  final int totalAttempted;
  final int successCount;
  final int failureCount;
  final String? errorSummary;

  bool get isAllSuccess => failureCount == 0;
  bool get hasFailures => failureCount > 0;
}

/// Dịch vụ lưu trữ cục bộ các bản ghi chỉ số công tơ ngoại tuyến trên SharedPreferences.
class OfflineUtilityStorage {
  OfflineUtilityStorage(this._prefs, {this._ownerUserId});

  final SharedPreferences? _prefs;
  final int? _ownerUserId;
  static const String _baseStorageKey = 'benxehue_offline_utility_drafts';
  String get _storageKey => _ownerUserId == null
      ? _baseStorageKey
      : '${_baseStorageKey}_u$_ownerUserId';
  static final Map<String, String> _inMemoryFallback = {};
  Future<OfflineUtilitySyncResult>? _inFlightSync;

  /// Lấy toàn bộ danh sách bản nháp đã lưu
  List<OfflineUtilityDraft> getDrafts() {
    final raw =
        _prefs?.getString(_storageKey) ?? _inMemoryFallback[_storageKey];
    if (raw == null || raw.isEmpty) return const [];

    try {
      final list = jsonDecode(OfflineDraftCipher.decryptString(raw)) as List;
      return list
          .map((e) => OfflineUtilityDraft.fromJson(e as Map<String, dynamic>))
          .toList();
    } catch (_) {
      return const [];
    }
  }

  /// Lưu hoặc cập nhật một bản nháp (tự động copy ảnh sang ApplicationDocumentsDirectory)
  Future<void> saveDraft(OfflineUtilityDraft draft) async {
    final persistedPhoto = await OfflineFileHelper.persistToDocuments(
      draft.photoPath,
      subfolder: 'offline_utility',
    );
    final safeDraft = draft.copyWith(photoPath: persistedPhoto);

    final current = getDrafts();
    final index = current.indexWhere((d) => d.id == safeDraft.id);

    final updated = List<OfflineUtilityDraft>.from(current);
    if (index >= 0) {
      updated[index] = safeDraft;
    } else {
      updated.insert(0, safeDraft);
    }

    await _writeDrafts(updated);
  }

  /// Xóa một bản nháp theo id (và dọn ảnh đã copy trong Documents)
  Future<void> deleteDraft(String id) async {
    final current = getDrafts();
    for (final d in current.where((e) => e.id == id)) {
      await OfflineFileHelper.deletePersistedFile(d.photoPath);
    }
    final updated = current.where((d) => d.id != id).toList();
    await _writeDrafts(updated);
  }

  Future<void> _writeDrafts(List<OfflineUtilityDraft> drafts) async {
    final jsonStr = jsonEncode(drafts.map((e) => e.toJson()).toList());
    final encoded = OfflineDraftCipher.encryptString(jsonStr);
    if (_prefs != null) {
      await _prefs.setString(_storageKey, encoded);
    } else {
      _inMemoryFallback[_storageKey] = encoded;
    }
  }

  /// Xóa toàn bộ bản nháp đã lưu
  Future<void> clearAll() async {
    for (final draft in getDrafts()) {
      await OfflineFileHelper.deletePersistedFile(draft.photoPath);
    }
    if (_prefs != null) {
      await _prefs.remove(_storageKey);
    } else {
      _inMemoryFallback.remove(_storageKey);
    }
  }

  /// Đồng bộ tuần tự các bản nháp có trạng thái pending hoặc failed lên server
  Future<OfflineUtilitySyncResult> syncAllPending(StaffRepository staffRepo) {
    final inFlight = _inFlightSync;
    if (inFlight != null) return inFlight;
    final tracked = _syncAllPendingInternal(staffRepo).whenComplete(() {
      _inFlightSync = null;
    });
    _inFlightSync = tracked;
    return tracked;
  }

  Future<OfflineUtilitySyncResult> _syncAllPendingInternal(
    StaffRepository staffRepo,
  ) async {
    final drafts = getDrafts();
    final pendingDrafts = drafts
        .where((d) => d.syncStatus != 'synced')
        .toList();

    if (pendingDrafts.isEmpty) {
      return const OfflineUtilitySyncResult(
        totalAttempted: 0,
        successCount: 0,
        failureCount: 0,
      );
    }

    int success = 0;
    int failed = 0;
    String? lastError;

    for (final draft in pendingDrafts) {
      final idempotencyKey = draft.idempotencyKey.isNotEmpty
          ? draft.idempotencyKey
          : 'utility-${draft.id}';
      try {
        var contractId = draft.contractId;
        if (contractId <= 0 && draft.kioskCode.trim().isNotEmpty) {
          final preview = await staffRepo.fetchUtilityPreview(
            draft.kioskCode.trim(),
          );
          contractId = preview.contractId;
        }

        final photoFile = OfflineFileHelper.xfileFromStoredPath(
          draft.photoPath,
        );

        await staffRepo.recordUtilityBill(
          contractId: contractId,
          electricityNewIndex: draft.electricityNewIndex,
          waterNewIndex: draft.waterNewIndex,
          billingMonth: draft.billingMonth,
          isMeterReset: draft.isMeterReset,
          notes: draft.notes,
          meterPhoto: photoFile,
          idempotencyKey: idempotencyKey,
        );

        // Đồng bộ thành công -> Xóa khỏi hàng đợi để không bị gửi trùng
        await deleteDraft(draft.id);
        success++;
      } catch (e) {
        failed++;
        lastError = e.toString();
        // Cập nhật trạng thái failed và lưu thông điệp lỗi
        await saveDraft(
          draft.copyWith(
            idempotencyKey: idempotencyKey,
            syncStatus: 'failed',
            errorMessage: lastError,
          ),
        );
      }
    }

    return OfflineUtilitySyncResult(
      totalAttempted: pendingDrafts.length,
      successCount: success,
      failureCount: failed,
      errorSummary: lastError,
    );
  }
}

/// Provider cho SharedPreferences instance (có thể cung cấp null để dùng bộ nhớ in-memory fallback)
final sharedPreferencesProvider = Provider<SharedPreferences?>((ref) => null);

/// Provider cho OfflineUtilityStorage
final offlineUtilityStorageProvider = Provider<OfflineUtilityStorage>((ref) {
  final prefs = ref.watch(sharedPreferencesProvider);
  final ownerUserId = ref.watch(
    authControllerProvider.select((state) => state.session?.user.id),
  );
  return OfflineUtilityStorage(prefs, ownerUserId: ownerUserId);
});

/// Notifier quản lý danh sách bản nháp và tương tác UI
class OfflineUtilityNotifier extends Notifier<List<OfflineUtilityDraft>> {
  @override
  List<OfflineUtilityDraft> build() {
    try {
      final storage = ref.watch(offlineUtilityStorageProvider);
      return storage.getDrafts();
    } catch (_) {
      return const [];
    }
  }

  int get pendingCount => state.where((d) => d.syncStatus != 'synced').length;

  Future<void> saveDraft(OfflineUtilityDraft draft) async {
    final storage = ref.read(offlineUtilityStorageProvider);
    await storage.saveDraft(draft);
    state = storage.getDrafts();
  }

  Future<void> deleteDraft(String id) async {
    final storage = ref.read(offlineUtilityStorageProvider);
    await storage.deleteDraft(id);
    state = storage.getDrafts();
  }

  Future<void> clearAll() async {
    final storage = ref.read(offlineUtilityStorageProvider);
    await storage.clearAll();
    state = const [];
  }

  Future<OfflineUtilitySyncResult> syncAll() async {
    final storage = ref.read(offlineUtilityStorageProvider);
    final staffRepo = ref.read(staffRepositoryProvider);
    final result = await storage.syncAllPending(staffRepo);
    state = storage.getDrafts();
    return result;
  }
}

final offlineUtilityProvider =
    NotifierProvider<OfflineUtilityNotifier, List<OfflineUtilityDraft>>(
      OfflineUtilityNotifier.new,
    );
