import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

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
  OfflineViolationStorage(this._prefs);

  final SharedPreferences? _prefs;
  static const String _storageKey = 'benxehue_offline_violation_drafts';
  static final Map<String, String> _inMemoryFallback = {};

  List<OfflineViolationDraft> getDrafts() {
    final raw = _prefs?.getString(_storageKey) ?? _inMemoryFallback[_storageKey];
    if (raw == null || raw.isEmpty) return const [];
    try {
      final list = jsonDecode(raw) as List;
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
      final saved = await OfflineFileHelper.persistToDocuments(p, subfolder: 'offline_violations');
      if (saved != null && saved.isNotEmpty) {
        persistedPaths.add(saved);
      }
    }
    final persistedDraft = draft.copyWith(evidencePaths: persistedPaths);

    final current = getDrafts();
    final idx = current.indexWhere((d) => d.id == persistedDraft.id);
    final updated = List<OfflineViolationDraft>.from(current);
    if (idx >= 0) {
      updated[idx] = persistedDraft;
    } else {
      updated.insert(0, persistedDraft);
    }

    final jsonStr = jsonEncode(updated.map((e) => e.toJson()).toList());
    if (_prefs != null) {
      await _prefs.setString(_storageKey, jsonStr);
    } else {
      _inMemoryFallback[_storageKey] = jsonStr;
    }
  }

  Future<void> deleteDraft(String id) async {
    final current = getDrafts();
    for (final d in current.where((e) => e.id == id)) {
      for (final p in d.evidencePaths) {
        await OfflineFileHelper.deletePersistedFile(p);
      }
    }
    final updated = current.where((d) => d.id != id).toList();
    final jsonStr = jsonEncode(updated.map((e) => e.toJson()).toList());
    if (_prefs != null) {
      await _prefs.setString(_storageKey, jsonStr);
    } else {
      _inMemoryFallback[_storageKey] = jsonStr;
    }
  }

  Future<OfflineViolationSyncResult> syncAllPending(StaffRepository staffRepo) async {
    final pending = getDrafts().where((d) => d.syncStatus != 'synced').toList();
    if (pending.isEmpty) {
      return const OfflineViolationSyncResult(totalAttempted: 0, successCount: 0, failureCount: 0);
    }

    int success = 0;
    int failed = 0;
    String? lastError;

    for (final draft in pending) {
      try {
        final images = <XFile>[];
        for (final p in draft.evidencePaths) {
          if (kIsWeb || File(p).existsSync()) {
            images.add(XFile(p));
          }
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
        );

        await deleteDraft(draft.id);
        success++;
      } catch (e) {
        failed++;
        lastError = e.toString();
        await saveDraft(draft.copyWith(syncStatus: 'failed', errorMessage: lastError));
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

final offlineViolationStorageProvider = Provider<OfflineViolationStorage>((ref) {
  final prefs = ref.watch(sharedPreferencesProvider);
  return OfflineViolationStorage(prefs);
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
