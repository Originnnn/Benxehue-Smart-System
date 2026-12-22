import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/security/offline_draft_cipher.dart';
import '../../auth/application/auth_controller.dart';
import '../domain/offline_violation_draft.dart';
import 'offline_file_helper.dart';
import 'offline_queue_state.dart';
import 'offline_retry_policy.dart';
import 'offline_utility_storage.dart';
import 'staff_repository.dart';

export 'offline_draft_errors.dart';

class OfflineViolationSyncResult {
  const OfflineViolationSyncResult({
    required this.totalAttempted,
    required this.successCount,
    required this.failureCount,
    this.errorSummary,
  });

  final int totalAttempted;
  final int successCount;
  final int failureCount;
  final String? errorSummary;
}

/// Hàng đợi biên bản vi phạm ngoại tuyến. Fail-closed khi decrypt/khoá lỗi:
/// không trả `[]` giả và không ghi đè blob cũ.
class OfflineViolationStorage {
  OfflineViolationStorage(this._prefs, {this._ownerUserId, DateTime Function()? now})
    : _now = now ?? DateTime.now;

  final SharedPreferences? _prefs;
  final int? _ownerUserId;
  final DateTime Function() _now;
  static const String _baseStorageKey = 'benxehue_offline_violation_drafts';
  String get _storageKey => _ownerUserId == null
      ? _baseStorageKey
      : '${_baseStorageKey}_u$_ownerUserId';
  static final Map<String, String> _inMemoryFallback = {};
  Future<OfflineViolationSyncResult>? _inFlightSync;

  /// Đồng hồ hiện tại (tiêm được trong test để kiểm chứng backoff).
  DateTime get now => _now();

  List<OfflineViolationDraft> getDrafts() {
    final raw =
        _prefs?.getString(_storageKey) ?? _inMemoryFallback[_storageKey];
    if (raw == null || raw.isEmpty) return const [];
    try {
      final list = jsonDecode(OfflineDraftCipher.decryptString(raw)) as List;
      return list
          .map(
            (e) => OfflineViolationDraft.fromJson(e as Map<String, dynamic>),
          )
          .toList();
    } on OfflineDraftKeyUnavailable catch (e) {
      throw OfflineDraftReadException(
        'Không đọc được hàng đợi biên bản vi phạm: thiếu khoá mã hoá an toàn.',
        cause: e,
      );
    } catch (e) {
      throw OfflineDraftReadException(
        'Không đọc được hàng đợi biên bản vi phạm: dữ liệu có thể bị hỏng hoặc không giải mã được.',
        cause: e,
      );
    }
  }

  Future<void> saveDraft(OfflineViolationDraft draft) async {
    // Fail-closed: đọc trước khi ghi để không ghi đè blob hỏng.
    final current = getDrafts();

    final persistedPaths = <String>[];
    for (final p in draft.evidencePaths) {
      final saved = await OfflineFileHelper.persistToDocuments(
        p,
        subfolder: 'offline_violations',
      );
      if (saved != null && saved.isNotEmpty) {
        persistedPaths.add(saved);
      }
    }
    final persistedViolatorSignature =
        await OfflineFileHelper.persistToDocuments(
          draft.violatorSignaturePath,
          subfolder: 'offline_violations',
        );
    final persistedStaffSignature = await OfflineFileHelper.persistToDocuments(
      draft.staffSignaturePath,
      subfolder: 'offline_violations',
    );
    final persistedDraft = draft.copyWith(
      evidencePaths: persistedPaths,
      violatorSignaturePath: persistedViolatorSignature,
      staffSignaturePath: persistedStaffSignature,
    );

    final idx = current.indexWhere((d) => d.id == persistedDraft.id);
    final updated = List<OfflineViolationDraft>.from(current);
    if (idx >= 0) {
      updated[idx] = persistedDraft;
    } else {
      updated.insert(0, persistedDraft);
    }

    await _writeDrafts(updated);
  }

  Future<void> deleteDraft(String id) async {
    final current = getDrafts();
    final pathsToDelete = <String>{};
    for (final d in current.where((e) => e.id == id)) {
      pathsToDelete.addAll(d.evidencePaths);
      if (d.violatorSignaturePath != null &&
          d.violatorSignaturePath!.isNotEmpty) {
        pathsToDelete.add(d.violatorSignaturePath!);
      }
      if (d.staffSignaturePath != null && d.staffSignaturePath!.isNotEmpty) {
        pathsToDelete.add(d.staffSignaturePath!);
      }
    }
    final updated = current.where((d) => d.id != id).toList();
    // Ghi danh sách mới trước, chỉ xoá tệp sau khi đã ghi thành công.
    await _writeDrafts(updated);
    for (final p in pathsToDelete) {
      await OfflineFileHelper.deletePersistedFile(p);
    }
  }

  Future<void> _writeDrafts(List<OfflineViolationDraft> drafts) async {
    final jsonStr = jsonEncode(drafts.map((e) => e.toJson()).toList());
    final encoded = OfflineDraftCipher.encryptString(jsonStr);
    if (_prefs != null) {
      await _prefs.setString(_storageKey, encoded);
    } else {
      _inMemoryFallback[_storageKey] = encoded;
    }
  }

  Future<OfflineViolationSyncResult> syncAllPending(
    StaffRepository staffRepo, {
    bool force = false,
  }) {
    final inFlight = _inFlightSync;
    if (inFlight != null) return inFlight;
    final tracked = _syncAllPendingInternal(staffRepo, force).whenComplete(() {
      _inFlightSync = null;
    });
    _inFlightSync = tracked;
    return tracked;
  }

  Future<OfflineViolationSyncResult> _syncAllPendingInternal(
    StaffRepository staffRepo,
    bool force,
  ) async {
    final drafts = getDrafts(); // ném OfflineDraftReadException nếu hỏng
    final now = _now();
    final pending = force
        ? drafts.where((d) => d.syncStatus != 'synced').toList()
        : drafts.where((d) => d.isAutoSyncEligibleAt(now)).toList();
    if (pending.isEmpty) {
      return const OfflineViolationSyncResult(
        totalAttempted: 0,
        successCount: 0,
        failureCount: 0,
      );
    }

    int success = 0;
    int failed = 0;
    String? lastError;

    for (final draft in pending) {
      final idempotencyKey = draft.idempotencyKey.isNotEmpty
          ? draft.idempotencyKey
          : 'violation-${draft.id}';
      try {
        final images = <XFile>[];
        final imagePaths = <String>{
          ...draft.evidencePaths,
          if (draft.violatorSignaturePath != null &&
              draft.violatorSignaturePath!.isNotEmpty)
            draft.violatorSignaturePath!,
          if (draft.staffSignaturePath != null &&
              draft.staffSignaturePath!.isNotEmpty)
            draft.staffSignaturePath!,
        };
        for (final p in imagePaths) {
          final xFile = OfflineFileHelper.xfileFromStoredPath(p);
          if (xFile != null) images.add(xFile);
        }

        await staffRepo.reportViolation(
          targetType: draft.targetType,
          kioskId: draft.kioskId,
          vehiclePlate: draft.vehiclePlate,
          violatorName: draft.violatorName,
          violationCatalogId: draft.violationCatalogId,
          description: draft.description,
          fineAmount: draft.fineAmount,
          evidenceImages: images,
          idempotencyKey: idempotencyKey,
        );

        await deleteDraft(draft.id);
        success++;
      } catch (e) {
        failed++;
        lastError = e.toString();
        final retryable = OfflineRetryPolicy.isRetryable(e);
        final attempts = draft.attempts + 1;
        final nextRetryAt = retryable
            ? OfflineRetryPolicy.nextRetryAt(_now(), attempts)
            : null;
        await saveDraft(
          draft.copyWith(
            idempotencyKey: idempotencyKey,
            syncStatus: 'failed',
            errorMessage: lastError,
            attempts: attempts,
            retryable: retryable,
            nextRetryAt: nextRetryAt,
            clearNextRetryAt: !retryable,
            lastStatusCode: OfflineRetryPolicy.statusCodeOf(e),
            clearLastStatusCode: OfflineRetryPolicy.statusCodeOf(e) == null,
          ),
        );
      }
    }

    return OfflineViolationSyncResult(
      totalAttempted: pending.length,
      successCount: success,
      failureCount: failed,
      errorSummary: lastError,
    );
  }
}

final offlineViolationStorageProvider = Provider<OfflineViolationStorage>((
  ref,
) {
  final prefs = ref.watch(sharedPreferencesProvider);
  final ownerUserId = ref.watch(
    authControllerProvider.select((state) => state.session?.user.id),
  );
  return OfflineViolationStorage(prefs, ownerUserId: ownerUserId);
});

class OfflineViolationNotifier
    extends Notifier<OfflineQueueState<OfflineViolationDraft>> {
  @override
  OfflineQueueState<OfflineViolationDraft> build() {
    final storage = ref.watch(offlineViolationStorageProvider);
    return _read(storage);
  }

  OfflineQueueState<OfflineViolationDraft> _read(
    OfflineViolationStorage storage,
  ) {
    try {
      return OfflineQueueState(drafts: storage.getDrafts());
    } on OfflineDraftReadException catch (e) {
      return OfflineQueueState(readError: e);
    }
  }

  List<OfflineViolationDraft> get drafts => state.drafts;
  int get pendingCount =>
      state.drafts.where((d) => d.syncStatus != 'synced').length;
  bool get hasReadError => state.hasReadError;

  bool get hasAutoSyncEligible {
    final storage = ref.read(offlineViolationStorageProvider);
    return state.drafts.any((d) => d.isAutoSyncEligibleAt(storage.now));
  }

  /// Đọc lại hàng đợi (nút Thử lại khi UI đang báo lỗi đọc).
  /// Nếu lỗi do thiếu khoá, thử khởi tạo lại khoá từ secure storage trước.
  Future<void> reload() async {
    try {
      await OfflineDraftCipher.ensureInitialized();
    } catch (_) {
      // Đọc bên dưới sẽ trả lỗi chi tiết (OfflineDraftReadException).
    }
    state = _read(ref.read(offlineViolationStorageProvider));
  }

  Future<void> saveDraft(OfflineViolationDraft draft) async {
    final storage = ref.read(offlineViolationStorageProvider);
    try {
      await storage.saveDraft(draft);
      state = _read(storage);
    } on OfflineDraftReadException catch (e) {
      state = OfflineQueueState(drafts: state.drafts, readError: e);
      rethrow;
    }
  }

  Future<void> deleteDraft(String id) async {
    final storage = ref.read(offlineViolationStorageProvider);
    try {
      await storage.deleteDraft(id);
      state = _read(storage);
    } on OfflineDraftReadException catch (e) {
      state = OfflineQueueState(drafts: state.drafts, readError: e);
      rethrow;
    }
  }

  Future<OfflineViolationSyncResult> syncAll({bool force = false}) async {
    final storage = ref.read(offlineViolationStorageProvider);
    final staffRepo = ref.read(staffRepositoryProvider);
    try {
      final result = await storage.syncAllPending(staffRepo, force: force);
      state = _read(storage);
      return result;
    } on OfflineDraftReadException catch (e) {
      state = OfflineQueueState(drafts: state.drafts, readError: e);
      rethrow;
    }
  }
}

final offlineViolationQueueProvider =
    NotifierProvider<
      OfflineViolationNotifier,
      OfflineQueueState<OfflineViolationDraft>
    >(OfflineViolationNotifier.new);

/// Tương thích cũ: chỉ danh sách nháp. Khi lỗi đọc, dùng
/// [offlineViolationQueueProvider] để biết `readError`.
final offlineViolationProvider = Provider<List<OfflineViolationDraft>>(
  (ref) => ref.watch(offlineViolationQueueProvider).drafts,
);
