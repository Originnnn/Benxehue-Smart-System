---
name: dsh-tech-lead
description: >-
  Tech Lead orchestration workflow for Kiosk_Rental_System where Antigravity plans,
  delegates implementation/debugging/verification tasks to DeepSeek Harness CLI
  (`dsh --profile headless`), and independently reviews diffs and test evidence.
  Use when working in Kiosk_Rental_System and the user wants tasks delegated to
  DeepSeek Harness (dsh) or asks Antigravity to act as Tech Lead overseeing dsh.
  Do NOT activate if you are already running inside DeepSeek Harness.
---

# DeepSeek Harness Tech Lead Orchestrator (`dsh-tech-lead`)

> **Recursion Guard (Mandatory):** This skill is ONLY for the outer orchestrator (Antigravity). If you are already executing inside DeepSeek Harness (`dsh`), **DO NOT** follow this skill or invoke `dsh` recursively.

## Prerequisites (Already Configured on Host)

- `dsh` CLI is on `PATH` (`dsh.cmd` bundled with DeepSeek Harness Desktop).
- Profile `headless` (`~/.dsh/profiles/headless/cordis.patch.yml`) is configured to use provider `deploy` (`DEPLOY_API_KEY`) with `deepseek-ai/deepseek-v4.1-flash-1214` (keeping `deepseek-ai/deepseek-v4.1-flash-1017` as fallback).
- Execution permissions: `--permission-mode danger-full-access` chỉ dùng sau khi Tech Lead đã được người dùng xác nhận phạm vi; `--approval-policy never` chỉ sau xác nhận đó (mặc định an toàn của helper: `ask`). Pure audit/exploration: `read-only`.

## Tech Lead Workflow

### 1. Clarify & Plan (Antigravity — Tech Lead)

1. Gather context first using `codegraph_explore` (for code) and direct reads for `PROJECT_STATUS.md`, `AGENTS.md`, or relevant `docs/`.
2. Clarify any ambiguity with the user and confirm scope/plan before modifying files.
3. Break large work into focused, verifiable work packages (1 package = 1 cohesive change set).

### 2. Draft a Self-Contained Brief for `dsh`

Each delegation brief sent to `dsh` MUST specify:
- **Goal & exact file/service scope** (`ai_service/`, `kiosk_rental/`, `mobile_app/`, `scripts/`, `docs/`).
- **Non-negotiable constraints from `AGENTS.md`**:
  - Root-cause fixes only (no band-aid `try/catch` swallowing or mock fallbacks).
  - Do NOT commit unless explicitly instructed (leave working tree ready for Tech Lead review).
  - Respect submodule boundaries (`kiosk_rental/` is a git submodule) and do not touch unrelated untracked files.
- **Required verification commands** `dsh` must run before finishing (e.g., `python -m unittest`, `php artisan test`, `flutter analyze`, or `powershell -ExecutionPolicy Bypass -File ./scripts/harness_check.ps1`).
- **Expected output format**: concise summary of edited files, commands run, and raw pass/fail results.

### 3. Execute via `dsh --profile headless`

Prefer the helper script [invoke-dsh.ps1](./scripts/invoke-dsh.ps1) (handles UTF-8 Vietnamese prompts, JSONL parsing, and `sessionId` extraction). Because unsigned `.ps1` scripts are blocked on this machine, always invoke with `-ExecutionPolicy Bypass`:

```powershell
# Start a new task from a UTF-8 prompt file (recommended for multi-line briefs)
powershell -ExecutionPolicy Bypass -File .\.agents\skills\dsh-tech-lead\scripts\invoke-dsh.ps1 `
  -PromptFile "$env:TEMP\dsh_brief.md" `
  -PermissionMode danger-full-access

# Start a short inline task
powershell -ExecutionPolicy Bypass -File .\.agents\skills\dsh-tech-lead\scripts\invoke-dsh.ps1 `
  -Prompt "Review ai_service/test_alpr.py and run python -m unittest" `
  -PermissionMode read-only

# Resume the same session for follow-up fixes after Tech Lead review
powershell -ExecutionPolicy Bypass -File .\.agents\skills\dsh-tech-lead\scripts\invoke-dsh.ps1 `
  -SessionId "<session-id>" `
  -Prompt "Fix the 2 review findings: ..." `
  -PermissionMode danger-full-access
```

If writing a temporary brief file (e.g., under `<ArtifactDirectory>/scratch/dsh_brief.md`), never leave temporary brief files inside the git repository.

**Direct inline fallback (without helper script):**

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Get-Content -Raw -Encoding UTF8 "<brief-path>" | dsh --profile headless --permission-mode danger-full-access --approval-policy ask --json -
```

### 4. Independent Tech Lead Review & Verification

**Never trust `dsh`'s self-report blindly.** After `dsh` exits:

1. Inspect changes independently:
   - Root repo: `git status --short` and `git diff --stat` / targeted `git diff`.
   - Submodule (if touched): `git -C kiosk_rental status --short` and `git -C kiosk_rental diff`.
2. Check code quality against `AGENTS.md`:
   - Root-cause addressed cleanly (no symptom patches or fake fallbacks).
   - No unintended edits outside agreed scope.
3. Verify test/check evidence:
   - Review `dsh`'s tool output or re-run the decisive verification gate directly (`powershell -ExecutionPolicy Bypass -File ./scripts/harness_check.ps1`, `php artisan test`, `python -m unittest`, `flutter analyze` / `flutter test`).
4. **Review Loop**: If defects or missing tests remain, send concrete, line-referenced feedback back to `dsh` using `-SessionId <session-id>`. Limit to 2–3 revision loops; if still blocked, escalate to the user with diagnosis.

### 5. Report to User

Deliver a concise Tech Lead sign-off containing:
- What changed (clickable file links + scope).
- Verified evidence (exact test/harness commands & results).
- `dsh` `sessionId` (so the user can inspect the full trajectory in DeepSeek Harness Desktop if desired).
- Remaining risks, pre-existing dirty files left untouched, or suggested next steps.
