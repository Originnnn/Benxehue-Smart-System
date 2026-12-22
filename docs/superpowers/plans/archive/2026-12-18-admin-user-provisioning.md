# Admin User Provisioning → Mobile Login — Implementation Plan

> **LƯU TRỮ (2026-12-22):** Kế hoạch đã hoàn tất/không còn là kế hoạch hoạt động. Chỉ tham khảo lịch sử; trạng thái hiện hành xem [remediation master plan](../2026-12-22-remediation-master-plan.md) và [audit checkpoint](../../reports/2026-12-22-full-project-audit-checkpoint.md). Danh mục: [plans/README.md](../README.md).


> For agentic execution: execute inline because the working tree already has unrelated uncommitted changes; do not commit unrelated files.

**Goal:** Make admin-created users usable end-to-end on web and Flutter mobile for all supported roles, with unambiguous phone login, correct capability gating, and auditable provisioning.

**Architecture:** Keep the existing Laravel web `UserController` as the primary provisioning surface. Add unique-phone validation + DB unique index, align create-role UI and role capabilities, fix audit/transaction, and keep mobile dependent only on the capability payload. Align the legacy internal `/api/users` controller with the same account invariants instead of leaving a bypass.

**Tech stack:** Laravel 13/PHP 8.3, MySQL production + SQLite `:memory:` PHPUnit, Flutter 3.44/Dart 3.12, Riverpod 3.

## Tasks

- [ ] Task 1 — phone identity + validation: add admin-store/update tests for duplicate phone, malformed pipe character (regex `[3|5...]` bug), and self-retained phone. Add a unique index migration on `users.phone`; fix validation in web `UserController` (store/update) and matching user-write paths; fix malformed regex in the app.
- [ ] Task 2 — role + audit + transaction consistency: add all four roles (`admin`, `staff`, `fleet`, `customer`) to the create modal; add test slicing the create modal; replace creation audit action `user_role_changed` with `user_created`; wrap create + PasswordResetLog + AuditLog in `DB::transaction`; keep existing validation response contracts.
- [ ] Task 3 — mobile capability correctness: backend `buildCapabilities` must give admin `can_access_merchant=true` (merchant routes already allow admin and MerchantMobileController has an admin fallback). Add a `MobileAuthApiTest` for admin without customerProfile. Keep staff/fleet/customer scoping unchanged; verify Flutter 5 tabs for admin based on capability. Update docs/wiki capability table.
- [ ] Task 4 — legacy `/api/users` consistency: add feature tests for admin creation via API returning a usable account with forced password change, duplicate phone rejection, role coexistence, self/last-admin protection on update, no hard delete (deactivate or 403), token revocation on password/lock. Implement using the same invariants as web; update `ApiEndpointsTest` accordingly.
- [ ] Task 5 — verification + docs: run targeted then full backend tests and relevant Flutter tests; run harness. Add/refresh Archify architecture/ERD for user provisioning flow and phone uniqueness, update architecture docs where stale. Report exact results and residual issues. No production mutations; tests use sqlite `:memory:`.

## Key acceptance checks
- Admin create (web JSON) → response includes temp_password → user row status=1 + must_change_password=1 + created_by.
- Mobile login with that email OR phone → 200; only auth/me, logout, change-password allowed until change; after change staff endpoints 200.
- Duplicate phone must yield 422 validation error. 10-digit phone starting 0[35789] accepted; `0|12345678` rejected.
- New admin (no customerProfile) reports can_access_merchant=true → Flutter shows 5 tabs; staff remains 4 tabs; fleet/customer unchanged.
- Audit action for create is `user_created`; logs written atomically with user creation.
- `/api/users` must not bypass forced password change, self/last-admin guards, unique phone, or allow hard delete.

## Review focus
- Duplicate phones after migration: check migration against existing rows and full test suite (same-phone pairs in tests).
- Email-format + phone-format ambiguity in login; phone normalisation.
- Admin privileges: capability widening must not leak customer-scoped data; verify MerchantMobileController admin path.
- Regression for existing `/admin/users` reset/toggle/update and mobile RBAC tests.
