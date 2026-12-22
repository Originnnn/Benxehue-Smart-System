import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/security/offline_draft_cipher.dart';
import '../../auth/application/auth_controller.dart';
import '../domain/offline_violation_draft.dart';
import 'offline_file_helper.dart';
import 'offline_utility_storage.dart';
import 'staff_repository.dart';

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

class OfflineViolationStorage {
  OfflineViolationStorage(this._prefs, {this._ownerUserId});

  final SharedPreferences? _prefs;
  final int? _ownerUserId;
  static const String _baseStorageKey = 'benxehue_offline_violation_drafts';
  String get _storageKey => _ownerUserId == null
      ? _baseStorageKey
      : '${_baseStorageKey}_u$_ownerUserId';
  static final Map<String, String> _inMemoryFallback = {};
  Future<OfflineViolationSyncResult>? _inFlightSync;

  List<OfflineViolationDraft> getDrafts() {
    final raw =
        _prefs?.getString(_storageKey) ?? _inMemoryFallback[_storageKey];
    if (raw == null || raw.isEmpty) return const [];
    try {
      final list = jsonDecode(OfflineDraftCipher.decryptString(raw)) as List;
      return list
          .whereType<Map<String, dynamic>>()
          .map(OfflineViolationDraft.fromJson)
          .toList();
    } catch (_) {
      return const [];
    }
  }

  Future<void> saveDraft(OfflineViolationDraft draft) async {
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

    final current = getDrafts();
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
    for (final p in pathsToDelete) {
      await OfflineFileHelper.deletePersistedFile(p);
    }
    final updated = current.where((d) => d.id != id).toList();
    await _writeDrafts(updated);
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

  Future<OfflineViolationSyncResult> syncAllPending(StaffRepository staffRepo) {
    final inFlight = _inFlightSync;
    if (inFlight != null) return inFlight;
    final tracked = _syncAllPendingInternal(staffRepo).whenComplete(() {
      _inFlightSync = null;
    });
    _inFlightSync = tracked;
    return tracked;
  }

  Future<OfflineViolationSyncResult> _syncAllPendingInternal(
    StaffRepository staffRepo,
  ) async {
    final pending = getDrafts().where((d) => d.syncStatus != 'synced').toList();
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
        await saveDraft(
          draft.copyWith(
            idempotencyKey: idempotencyKey,
            syncStatus: 'failed',
            errorMessage: lastError,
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

class OfflineViolationNotifier extends Notifier<List<OfflineViolationDraft>> {
  @override
  List<OfflineViolationDraft> build() {
    try {
      return ref.watch(offlineViolationStorageProvider).getDrafts();
    } catch (_) {
      return const [];
    }
  }

  int get pendingCount => state.where((d) => d.syncStatus != 'synced').length;

  Future<void> saveDraft(OfflineViolationDraft draft) async {
    final storage = ref.read(offlineViolationStorageProvider);
    await storage.saveDraft(draft);
    state = storage.getDrafts();
  }

  Future<void> deleteDraft(String id) async {
    final storage = ref.read(offlineViolationStorageProvider);
    await storage.deleteDraft(id);
    state = storage.getDrafts();
  }

  Future<OfflineViolationSyncResult> syncAll() async {
    final storage = ref.read(offlineViolationStorageProvider);
    final staffRepo = ref.read(staffRepositoryProvider);
    final result = await storage.syncAllPending(staffRepo);
    state = storage.getDrafts();
    return result;
  }
}

final offlineViolationProvider =
    NotifierProvider<OfflineViolationNotifier, List<OfflineViolationDraft>>(
      OfflineViolationNotifier.new,
    );
