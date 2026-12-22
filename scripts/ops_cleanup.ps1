<#
.SYNOPSIS
    Dọn dẹp định kỳ runtime vận hành 24/7 (P6-0.6): snapshot cũ + gate offline cache + log xoay vòng.

.DESCRIPTION
    Gọi tuần tự 3 bước (bước sau vẫn chạy nếu bước trước lỗi):
      1) php artisan kiosk:cleanup-snapshots --days=<SnapshotDays> [--dry-run]
      2) python scripts/cleanup_edge_runtime.py cache  (backup SQLite TRƯỚC khi prune)
      3) python scripts/cleanup_edge_runtime.py logs   (chỉ xoá log đã xoay vòng, cũ hơn retention)

    KHÔNG xoá file log đang ghi: laravel.log, laravel-<hôm nay>.log, *.out.log, *.err.log.
    Backup mặc định: logs/backups/edge-runtime/gate_offline_cache_<UTC>.db
    Exit 0 nếu mọi bước thành công; 1 nếu có bước lỗi.

.PARAMETER DryRun
    Chỉ đếm, không xoá/không backup.

.PARAMETER SnapshotDays
    Xoá ảnh snapshot cũ hơn số ngày (mặc định 45, khớp lịch Laravel).

.PARAMETER LogRetentionDays
    Giữ log đã xoay vòng trong bao nhiêu ngày (mặc định 30).

.PARAMETER WhitelistMaxAgeHours
    Ngưỡng stale của cached_whitelist (mặc định 24h, khớp OFFLINE_WHITELIST_MAX_AGE_SEC).

.PARAMETER BackupDir
    Thư mục backup gate_offline_cache.db (mặc định logs/backups/edge-runtime).

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ops_cleanup.ps1 -DryRun
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ops_cleanup.ps1
    # Windows Task Scheduler (chạy 03:30 hằng ngày, sau snapshot 03:00 của Laravel):
    #   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\...\scripts\ops_cleanup.ps1"
#>
param(
    [switch]$DryRun,
    [int]$SnapshotDays = 45,
    [int]$LogRetentionDays = 30,
    [int]$WhitelistMaxAgeHours = 24,
    [string]$BackupDir = "",
    [string]$PhpPath = "php",
    [string]$PythonPath = "python",
    [switch]$SkipSnapshots,
    [switch]$SkipEdge
)

$ErrorActionPreference = "Stop"

try {
    [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
} catch {
    # Non-interactive host không có console handle — bỏ qua.
}

$RepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
if ([string]::IsNullOrWhiteSpace($BackupDir)) {
    $BackupDir = Join-Path $RepoRoot "logs\backups\edge-runtime"
} elseif (-not [System.IO.Path]::IsPathRooted($BackupDir)) {
    $BackupDir = Join-Path $RepoRoot $BackupDir
}
$CleanupScript = Join-Path $RepoRoot "scripts\cleanup_edge_runtime.py"
$KioskDir = Join-Path $RepoRoot "kiosk_rental"

function Invoke-NativeStep {
    param(
        [string]$Label,
        [string]$Exe,
        [string[]]$Arguments,
        [string]$WorkDir
    )
    Write-Host ""
    Write-Host "-- $Label" -ForegroundColor Cyan
    Push-Location -LiteralPath $WorkDir
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $code = 1
    try {
        & $Exe @Arguments | Out-Host
        $code = $LASTEXITCODE
    } catch {
        Write-Host ("[FAIL] " + $Label + " : " + $_.Exception.Message) -ForegroundColor Red
        $code = 1
    } finally {
        $ErrorActionPreference = $prevEap
        Pop-Location
    }
    if ($code -eq 0) {
        Write-Host ("[OK] " + $Label) -ForegroundColor Green
        return 0
    }
    Write-Host ("[FAIL] " + $Label + " (exit=" + $code + ")") -ForegroundColor Red
    return 1
}

$mode = "THỰC"
if ($DryRun) { $mode = "DRY-RUN" }
Write-Host ("=== OPS CLEANUP [" + $mode + "] " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " ===")
Write-Host ("RepoRoot: " + $RepoRoot)
Write-Host ("BackupDir: " + $BackupDir)

$failures = 0

if (-not $SkipSnapshots) {
    $snapArgs = @("artisan", "kiosk:cleanup-snapshots", "--days=$SnapshotDays")
    if ($DryRun) { $snapArgs += "--dry-run" }
    $rc = Invoke-NativeStep -Label "snapshot cleanup (kiosk:cleanup-snapshots --days=$SnapshotDays)" -Exe $PhpPath -Arguments $snapArgs -WorkDir $KioskDir
    if ($rc -ne 0) { $failures++ }
} else {
    Write-Host "[SKIP] snapshot cleanup (-SkipSnapshots)"
}

if (-not $SkipEdge) {
    $cacheArgs = @($CleanupScript, "cache", "--backup-dir", $BackupDir, "--whitelist-max-age-hours", "$WhitelistMaxAgeHours")
    if ($DryRun) { $cacheArgs += "--dry-run" }
    $rc = Invoke-NativeStep -Label "gate offline cache prune (backup -> $BackupDir)" -Exe $PythonPath -Arguments $cacheArgs -WorkDir $RepoRoot
    if ($rc -ne 0) { $failures++ }

    $logArgs = @($CleanupScript, "logs", "--log-retention-days", "$LogRetentionDays")
    if ($DryRun) { $logArgs += "--dry-run" }
    $rc = Invoke-NativeStep -Label "log cleanup (giữ $LogRetentionDays ngày, không xoá log đang ghi)" -Exe $PythonPath -Arguments $logArgs -WorkDir $RepoRoot
    if ($rc -ne 0) { $failures++ }
} else {
    Write-Host "[SKIP] edge cache/log cleanup (-SkipEdge)"
}

Write-Host ""
if ($failures -eq 0) {
    Write-Host "KẾT LUẬN: ĐẠT (exit 0)" -ForegroundColor Green
    exit 0
}
Write-Host ("KẾT LUẬN: KHÔNG ĐẠT (" + $failures + " bước lỗi, exit 1)") -ForegroundColor Red
exit 1
