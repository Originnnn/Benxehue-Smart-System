import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/security/offline_draft_cipher.dart';
import '../../auth/application/auth_controller.dart';
import '../domain/offline_utility_draft.dart';
import 'offline_draft_errors.dart';
import 'offline_file_helper.dart';
import 'offline_queue_state.dart';
import 'offline_retry_policy.dart';
import 'staff_repository.dart';

export 'offline_draft_errors.dart';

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
///
/// Fail-closed: nếu blob không giải mã được (hoặc thiếu khoá ổn định) thì
/// `getDrafts` ném [OfflineDraftReadException] và mọi thao tác ghi đều ném lỗi
/// trước khi chạm tới blob cũ — không lấy list rỗng rồi ghi đè dữ liệu hỏng.
class OfflineUtilityStorage {
  OfflineUtilityStorage(this._prefs, {this._ownerUserId, DateTime Function()? now})
    : _now = now ?? DateTime.now;

  final SharedPreferences? _prefs;
  final int? _ownerUserId;
  final DateTime Function() _now;
  static const String _baseStorageKey = 'benxehue_offline_utility_drafts';
  String get _storageKey => _ownerUserId == null
      ? _baseStorageKey
      : '${_baseStorageKey}_u$_ownerUserId';
  static final Map<String, String> _inMemoryFallback = {};
  Future<OfflineUtilitySyncResult>? _inFlightSync;

  /// Đồng hồ hiện tại (tiêm được trong test để kiểm chứng backoff).
  DateTime get now => _now();

  /// Lấy toàn bộ danh sách bản nháp đã lưu.
  /// Hàng đợi rỗng hợp lệ → `[]`; blob hỏng/khoá lỗi → ném [OfflineDraftReadException].
  List<OfflineUtilityDraft> getDrafts() {
    final raw =
        _prefs?.getString(_storageKey) ?? _inMemoryFallback[_storageKey];
    if (raw == null || raw.isEmpty) return const [];

    try {
      final list = jsonDecode(OfflineDraftCipher.decryptString(raw)) as List;
      return list
          .map((e) => OfflineUtilityDraft.fromJson(e as Map<String, dynamic>))
          .toList();
    } on OfflineDraftKeyUnavailable catch (e) {
      throw OfflineDraftReadException(
        'Không đọc được hàng đợi ngoại tuyến: thiếu khoá mã hoá an toàn.',
        cause: e,
      );
    } catch (e) {
      throw OfflineDraftReadException(
        'Không đọc được hàng đợi ngoại tuyến: dữ liệu có thể bị hỏng hoặc không giải mã được.',
        cause: e,
      );
    }
  }

  /// Lưu hoặc cập nhật một bản nháp (tự động copy ảnh sang ApplicationDocumentsDirectory).
  /// Ném [OfflineDraftReadException] nếu hàng đợi hiện tại không đọc được (fail-closed).
  Future<void> saveDraft(OfflineUtilityDraft draft) async {
    // Đọc trước khi ghi: blob hỏng → ném lỗi, không ghi đè.
    final current = getDrafts();

    final persistedPhoto = await OfflineFileHelper.persistToDocuments(
      draft.photoPath,
      subfolder: 'offline_utility',
    );
    final safeDraft = draft.copyWith(photoPath: persistedPhoto);

    final index = current.indexWhere((d) => d.id == safeDraft.id);

    final updated = List<OfflineUtilityDraft>.from(current);
    if (index >= 0) {
      updated[index] = safeDraft;
    } else {
      updated.insert(0, safeDraft);
    }

    await _writeDrafts(updated);
  }

  /// Xóa một bản nháp theo id (và dọn ảnh đã copy trong Documents).
  /// Fail-closed nếu hàng đợi không đọc được.
  Future<void> deleteDraft(String id) async {
    final current = getDrafts();
    final removed = current.where((e) => e.id == id).toList();
    final updated = current.where((d) => d.id != id).toList();
    // Ghi danh sách mới trước, chỉ xoá tệp sau khi đã ghi thành công.
    await _writeDrafts(updated);
    for (final d in removed) {
      await OfflineFileHelper.deletePersistedFile(d.photoPath);
    }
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

  /// Xóa toàn bộ bản nháp đã lưu. Fail-closed nếu hàng đợi không đọc được.
  Future<void> clearAll() async {
    final drafts = getDrafts();
    if (_prefs != null) {
      await _prefs.remove(_storageKey);
    } else {
      _inMemoryFallback.remove(_storageKey);
    }
    for (final draft in drafts) {
      await OfflineFileHelper.deletePersistedFile(draft.photoPath);
    }
  }

  /// Đồng bộ tuần tự các bản nháp đến hạn lên server.
  /// [force] = true (người dùng bấm đồng bộ thủ công) sẽ thử cả draft đang
  /// backoff hoặc đã bị đánh dấu non-retryable; mặc định chỉ auto-sync đến hạn.
  Future<OfflineUtilitySyncResult> syncAllPending(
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

  Future<OfflineUtilitySyncResult> _syncAllPendingInternal(
    StaffRepository staffRepo,
    bool force,
  ) async {
    final drafts = getDrafts(); // ném OfflineDraftReadException nếu hỏng
    final now = _now();
    final pendingDrafts = force
        ? drafts.where((d) => d.syncStatus != 'synced').toList()
        : drafts.where((d) => d.isAutoSyncEligibleAt(now)).toList();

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
        final retryable = OfflineRetryPolicy.isRetryable(e);
        final attempts = draft.attempts + 1;
        final nextRetryAt = retryable
            ? OfflineRetryPolicy.nextRetryAt(_now(), attempts)
            : null;
        // Cập nhật trạng thái failed + backoff; draft vẫn nằm trong hàng đợi.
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

/// Notifier quản lý danh sách bản nháp + lỗi đọc (không giả "rỗng" khi decrypt lỗi).
class OfflineUtilityNotifier
    extends Notifier<OfflineQueueState<OfflineUtilityDraft>> {
  @override
  OfflineQueueState<OfflineUtilityDraft> build() {
    final storage = ref.watch(offlineUtilityStorageProvider);
    return _read(storage);
  }

  OfflineQueueState<OfflineUtilityDraft> _read(OfflineUtilityStorage storage) {
    try {
      return OfflineQueueState(drafts: storage.getDrafts());
    } on OfflineDraftReadException catch (e) {
      return OfflineQueueState(readError: e);
    }
  }

  List<OfflineUtilityDraft> get drafts => state.drafts;
  int get pendingCount =>
      state.drafts.where((d) => d.syncStatus != 'synced').length;
  bool get hasReadError => state.hasReadError;

  /// Có draft nào đến hạn auto-sync ở thời điểm hiện tại không.
  bool get hasAutoSyncEligible {
    final storage = ref.read(offlineUtilityStorageProvider);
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
    state = _read(ref.read(offlineUtilityStorageProvider));
  }

  Future<void> saveDraft(OfflineUtilityDraft draft) async {
    final storage = ref.read(offlineUtilityStorageProvider);
    try {
      await storage.saveDraft(draft);
      state = _read(storage);
    } on OfflineDraftReadException catch (e) {
      state = OfflineQueueState(drafts: state.drafts, readError: e);
      rethrow;
    }
  }

  Future<void> deleteDraft(String id) async {
    final storage = ref.read(offlineUtilityStorageProvider);
    try {
      await storage.deleteDraft(id);
      state = _read(storage);
    } on OfflineDraftReadException catch (e) {
      state = OfflineQueueState(drafts: state.drafts, readError: e);
      rethrow;
    }
  }

  Future<void> clearAll() async {
    final storage = ref.read(offlineUtilityStorageProvider);
    try {
      await storage.clearAll();
      state = const OfflineQueueState();
    } on OfflineDraftReadException catch (e) {
      state = OfflineQueueState(drafts: state.drafts, readError: e);
      rethrow;
    }
  }

  Future<OfflineUtilitySyncResult> syncAll({bool force = false}) async {
    final storage = ref.read(offlineUtilityStorageProvider);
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

final offlineUtilityQueueProvider =
    NotifierProvider<
      OfflineUtilityNotifier,
      OfflineQueueState<OfflineUtilityDraft>
    >(OfflineUtilityNotifier.new);

/// Tương thích cũ: chỉ danh sách nháp. Khi lỗi đọc, dùng
/// [offlineUtilityQueueProvider] để biết `readError` (không kết luận rỗng).
final offlineUtilityProvider = Provider<List<OfflineUtilityDraft>>(
  (ref) => ref.watch(offlineUtilityQueueProvider).drafts,
);
