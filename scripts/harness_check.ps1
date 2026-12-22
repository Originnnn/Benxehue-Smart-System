<#
.SYNOPSIS
    Unified Agent Harness Verification Script for Kiosk Rental System.
    Validates Backend (Laravel), Mobile App (Flutter), AI Vision (Python), Edge IoT, and Archify.
    Exit 0 CHỈ khi mọi nhánh được chọn đều PASS — SKIPPED/WARN/FAIL/ERROR đều trả exit 1.

.DESCRIPTION
    Phase 6 (P6-0.1 / P6-0.3): in số case mỗi suite, exit code từng suite, tally PASS/FAIL/SKIP
    và ghi log đầy đủ để CI upload artifact.
    - Mặc định log vào logs/harness/<yyyyMMdd-HHmmss>/ (hoặc -LogPath <dir>).
    - Mỗi suite ghi 1 file log thô + summary.txt + summary.json.
    - Archify: dùng CLI toàn cục nếu có; runner không có CLI vẫn PASS bằng
      scripts/verify_archify_evidence.py (15 sơ đồ, 4 sidecar/sơ đồ, hash + receipt khớp).
    - -SelfTest: kiểm thử hồi quy nội bộ cho gate exit code + parser counts (không cần test suite).

.PARAMETER Service
    Target service to verify: All (default), Backend, Mobile, AI, Edge, Archify.

.PARAMETER LogPath
    Thư mục log (mặc định logs/harness/<timestamp>). CI truyền logs/harness để upload artifact.

.PARAMETER SelfTest
    Chạy self-test gate/parser rồi thoát (0 = mọi assertion đúng).

.EXAMPLE
    powershell ./scripts/harness_check.ps1
    powershell ./scripts/harness_check.ps1 -Service Backend
    powershell ./scripts/harness_check.ps1 -LogPath logs/harness/ci-backend
    powershell ./scripts/harness_check.ps1 -SelfTest
#>

[CmdletBinding()]
param(
    [ValidateSet("All", "Backend", "Mobile", "AI", "Edge", "Archify")]
    [string]$Service = "All",
    [string]$LogPath = "",
    [switch]$SelfTest,
    # CI clean clone không có datasets/GPU: AI unittest có tối đa 3 test skip có ghi chú
    # (GPU parity + holdout data.yaml + dataset manifest disk). Cờ này chỉ cho phép
    # đúng skip đã biết của AI (<=3, exit 0, OK); không nới suite-level SKIPPED.
    [switch]$AllowCleanCloneSkips
)

$ErrorActionPreference = "Continue"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$script:Transcript = New-Object System.Collections.Generic.List[string]

function Write-Harness {
    param(
        [Parameter(Position = 0)][string]$Message = "",
        [Parameter(Position = 1)][ConsoleColor]$Color = [ConsoleColor]::Gray
    )
    Write-Host $Message -ForegroundColor $Color
    [void]$script:Transcript.Add($Message)
}

# ----------------------------------------------------
# Pure helpers (also covered by -SelfTest)
# ----------------------------------------------------
function Remove-Ansi {
    param([string]$Text)
    if ($null -eq $Text) { return "" }
    $esc = [char]27
    return ($Text -replace "$esc\[[0-9;?]*[ -/]*[@-~]", "")
}

function Convert-OutputToText {
    param($Output)
    if ($null -eq $Output) { return "" }
    if ($Output -is [string]) { return $Output }
    return (($Output | Out-String -Width 500).TrimEnd())
}

function Get-PhpTestCounts {
    param([string]$Text)
    $clean = Remove-Ansi $Text
    $r = @{ Tests = $null; Assertions = $null; Passed = $null; Failed = $null; Skipped = $null }
    $blocks = [regex]::Matches($clean, 'Tests:\s*([^\r\n]+)')
    if ($blocks.Count -gt 0) {
        $line = $blocks[$blocks.Count - 1].Groups[1].Value
        $sum = 0
        foreach ($m in [regex]::Matches($line, '(\d+)\s+(passed|failed|skipped|risky|incomplete|deprecated|warning|pending)')) {
            $n = [int]$m.Groups[1].Value
            $sum += $n
            switch ($m.Groups[2].Value) {
                "passed" { $r.Passed = $n }
                "failed" { $r.Failed = $n }
                "skipped" { $r.Skipped = $n }
            }
        }
        $r.Tests = $sum
        $am = [regex]::Match($line, '\((\d+)\s+assertions?\)')
        if ($am.Success) { $r.Assertions = [int]$am.Groups[1].Value }
    }
    if ($null -eq $r.Tests) {
        $ok = [regex]::Matches($clean, 'OK\s*\((\d+)\s+tests?,\s*(\d+)\s+assertions?\)')
        if ($ok.Count -gt 0) {
            $last = $ok[$ok.Count - 1]
            $r.Tests = [int]$last.Groups[1].Value
            $r.Assertions = [int]$last.Groups[2].Value
            $r.Passed = $r.Tests
        }
    }
    return $r
}

function Get-FlutterTestCounts {
    param([string]$Text)
    $clean = Remove-Ansi $Text
    $r = @{ Tests = $null; Passed = $null; Failed = $null; Skipped = $null }
    $final = @($clean -split "`r?`n" | Where-Object { $_ -match 'All tests passed!|Some tests failed\.' })
    if ($final.Count -gt 0) {
        $line = $final[$final.Count - 1]
        $pm = [regex]::Match($line, '\+(\d+)')
        if ($pm.Success) { $r.Passed = [int]$pm.Groups[1].Value; $r.Tests = $r.Passed }
        $sm = [regex]::Match($line, '~(\d+)')
        if ($sm.Success) { $r.Skipped = [int]$sm.Groups[1].Value }
        $fm = [regex]::Match($line, '\s-(\d+)')
        if ($fm.Success) {
            $r.Failed = [int]$fm.Groups[1].Value
            if ($null -ne $r.Tests) { $r.Tests = $r.Tests + $r.Failed }
        }
    }
    # GitHub Actions/CI reporter in dạng expanded (emoji): "🎉 216 tests passed."
    if ($null -eq $r.Tests) {
        $expanded = [regex]::Match($clean, '(?m)(\d+)\s+tests?\s+passed\.?')
        if ($expanded.Success) {
            $r.Passed = [int]$expanded.Groups[1].Value
            $r.Tests = $r.Passed
            $failedMatch = [regex]::Match($clean, '(?m)(\d+)\s+tests?\s+failed')
            if ($failedMatch.Success) { $r.Failed = [int]$failedMatch.Groups[1].Value; $r.Tests = $r.Tests + $r.Failed }
        }
    }
    return $r
}

function Get-PythonTestCounts {
    param([string]$Text)
    $clean = Remove-Ansi $Text
    $r = @{ Tests = $null; Passed = $null; Failed = $null; Skipped = $null; Status = "" }
    $ran = [regex]::Matches($clean, 'Ran\s+(\d+)\s+tests?\s+in')
    if ($ran.Count -gt 0) { $r.Tests = [int]$ran[$ran.Count - 1].Groups[1].Value }
    if ($clean -match '(?m)^OK(\s|$)') { $r.Status = "OK" }
    elseif ($clean -match '(?m)^FAILED(\s|$)') { $r.Status = "FAILED" }
    $sk = [regex]::Match($clean, 'skipped=(\d+)')
    if ($sk.Success) { $r.Skipped = [int]$sk.Groups[1].Value }
    if ($r.Status -eq "OK") { $r.Passed = $r.Tests }
    return $r
}

function Get-HarnessGateExitCode {
    param(
        [System.Collections.IDictionary]$ResultMap,
        [bool]$HasFailure = $false
    )
    if ($null -eq $ResultMap -or $ResultMap.Count -eq 0) { return 1 }
    $nonPass = @($ResultMap.Values | Where-Object { $_ -ne "PASS" })
    if ($HasFailure -or $nonPass.Count -gt 0) { return 1 }
    return 0
}

function Invoke-HarnessSelfTest {
    $failures = New-Object System.Collections.Generic.List[string]
    $checks = 0

    $gateCases = @(
        @{ Name = 'all PASS -> 0'; Expect = 0; Results = [ordered]@{ Backend = 'PASS'; Mobile = 'PASS' }; HasFailure = $false },
        @{ Name = 'SKIPPED -> 1'; Expect = 1; Results = [ordered]@{ Backend = 'SKIPPED' }; HasFailure = $false },
        @{ Name = 'WARN -> 1'; Expect = 1; Results = [ordered]@{ Backend = 'WARN' }; HasFailure = $false },
        @{ Name = 'ERROR -> 1'; Expect = 1; Results = [ordered]@{ Backend = 'ERROR' }; HasFailure = $false },
        @{ Name = 'FAIL -> 1'; Expect = 1; Results = [ordered]@{ Backend = 'FAIL' }; HasFailure = $false },
        @{ Name = 'PASS + SKIPPED -> 1'; Expect = 1; Results = [ordered]@{ Backend = 'PASS'; Archify = 'SKIPPED' }; HasFailure = $false },
        @{ Name = 'hasFailure flag -> 1'; Expect = 1; Results = [ordered]@{ Backend = 'PASS' }; HasFailure = $true },
        @{ Name = 'empty results -> 1'; Expect = 1; Results = [ordered]@{}; HasFailure = $false }
    )
    foreach ($c in $gateCases) {
        $checks++
        $got = Get-HarnessGateExitCode -ResultMap $c.Results -HasFailure $c.HasFailure
        if ($got -ne $c.Expect) { [void]$failures.Add("gate: $($c.Name) expected $($c.Expect) got $got") }
    }

    # --- PHP / Laravel parser cases
    $checks++
    $r = Get-PhpTestCounts '  Tests:    813 passed (7051 assertions)'
    if ($r.Tests -ne 813 -or $r.Assertions -ne 7051 -or $null -ne $r.Failed -or $null -ne $r.Skipped) { [void]$failures.Add('php pass counts') }
    $checks++
    $r = Get-PhpTestCounts '  Tests:    3 failed, 2 passed (18 assertions)'
    if ($r.Tests -ne 5 -or $r.Assertions -ne 18 -or $r.Failed -ne 3 -or $r.Passed -ne 2) { [void]$failures.Add('php fail counts') }
    $checks++
    $r = Get-PhpTestCounts '  Tests:    1 skipped, 812 passed (7050 assertions)'
    if ($r.Tests -ne 813 -or $r.Skipped -ne 1 -or $r.Passed -ne 812) { [void]$failures.Add('php skipped counts') }
    $checks++
    $e = [char]27
    $ansi = "  $e[90mTests:$e[39m    $e[32;1m813 passed$e[39;22m $e[90m(7051 assertions)$e[39m"
    $r = Get-PhpTestCounts $ansi
    if ($r.Tests -ne 813 -or $r.Assertions -ne 7051) { [void]$failures.Add('php ANSI strip counts') }

    # --- Flutter parser cases
    $checks++
    $r = Get-FlutterTestCounts '00:23 +216: All tests passed!'
    if ($r.Tests -ne 216 -or $r.Passed -ne 216 -or $null -ne $r.Failed) { [void]$failures.Add('flutter pass counts') }
    $checks++
    $r = Get-FlutterTestCounts "$([char]0x1F389) 216 tests passed.`n"
    if ($r.Tests -ne 216 -or $r.Passed -ne 216) { [void]$failures.Add('flutter expanded/CI reporter counts') }
    $checks++
    $r = Get-FlutterTestCounts '00:23 +215 -1: Some tests failed.'
    if ($r.Tests -ne 216 -or $r.Passed -ne 215 -or $r.Failed -ne 1) { [void]$failures.Add('flutter fail counts') }
    $checks++
    $r = Get-FlutterTestCounts '00:05 +214 ~2: All tests passed!'
    if ($r.Skipped -ne 2 -or $r.Tests -ne 214) { [void]$failures.Add('flutter skipped counts') }

    # --- Python unittest parser cases
    $checks++
    $r = Get-PythonTestCounts "Ran 148 tests in 18.752s`n`nOK"
    if ($r.Tests -ne 148 -or $r.Status -ne 'OK' -or $r.Passed -ne 148) { [void]$failures.Add('python OK counts') }
    $checks++
    $r = Get-PythonTestCounts "Ran 31 tests in 0.373s`n`nFAILED (failures=8, errors=33)"
    if ($r.Tests -ne 31 -or $r.Status -ne 'FAILED') { [void]$failures.Add('python FAILED counts') }
    $checks++
    $r = Get-PythonTestCounts "Ran 3 tests in 0.01s`n`nOK (skipped=2)"
    if ($r.Skipped -ne 2 -or $r.Tests -ne 3) { [void]$failures.Add('python skipped counts') }

    Write-Host '==========================================================' -ForegroundColor Cyan
    Write-Host ' [SELFTEST] Harness gate + count parser regression' -ForegroundColor Cyan
    Write-Host '==========================================================' -ForegroundColor Cyan
    Write-Host ("  checks=$checks failures=$($failures.Count)")
    foreach ($f in $failures) { Write-Host "  [FAIL] $f" -ForegroundColor Red }
    if ($failures.Count -eq 0) {
        Write-Host '  [PASS] gate: PASS only -> exit 0; SKIPPED/WARN/ERROR/FAIL/empty -> exit 1; counts parsed.' -ForegroundColor Green
        return 0
    }
    return $failures.Count
}

if ($SelfTest) {
    $selfFailures = Invoke-HarnessSelfTest
    if ($selfFailures -ne 0) { exit 1 }
    exit 0
}

# ----------------------------------------------------
# Log directory + service log helpers
# ----------------------------------------------------
if ([string]::IsNullOrWhiteSpace($LogPath)) {
    $logDir = Join-Path $projectRoot ("logs\harness\" + (Get-Date -Format "yyyyMMdd-HHmmss"))
} elseif ([System.IO.Path]::IsPathRooted($LogPath)) {
    $logDir = $LogPath
} else {
    $logDir = Join-Path $projectRoot $LogPath
}
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$script:LogDir = (Resolve-Path $logDir).Path

function Save-ServiceLog {
    param(
        [string]$FileName,
        [string]$CommandLine,
        $ExitCode,
        [string]$Text
    )
    $path = Join-Path $script:LogDir $FileName
    $exitText = if ($null -eq $ExitCode) { 'n/a' } else { [string]$ExitCode }
    $header = "SERVICE: $Service`nCOMMAND: $CommandLine`nEXIT_CODE: $exitText`nTIMESTAMP: $((Get-Date).ToString('o'))`n"
    $body = $header + ("=" * 70) + "`n" + $Text + "`n"
    [System.IO.File]::WriteAllText($path, $body, (New-Object System.Text.UTF8Encoding($false)))
    return $FileName
}

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
Write-Harness '==========================================================' Cyan
Write-Harness ' [HARNESS] Kiosk Rental System - Autonomous Verification' Cyan
Write-Harness " Root: $projectRoot" DarkGray
Write-Harness " Target Service: $Service" DarkGray
Write-Harness " Log dir: $($script:LogDir)" DarkGray
Write-Harness '==========================================================' Cyan

$results = [ordered]@{}
$metrics = [ordered]@{}
$hasFailure = $false

# ----------------------------------------------------
# 1. Backend Verification (Laravel)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Backend") {
    Write-Harness "`n[1/5] Checking Backend (Laravel / PHP)..." Yellow
    $backendDir = Join-Path $projectRoot 'kiosk_rental'
    if (Test-Path (Join-Path $backendDir 'artisan')) {
        Push-Location $backendDir
        try {
            $artisanCheck = (php artisan --version 2>&1 | Out-String).Trim()
            Write-Harness "  -> $artisanCheck" DarkGray
            Write-Harness '  -> Running php artisan test...' DarkGray
            $backendRaw = php artisan test 2>&1
            $backendExit = $LASTEXITCODE
            $backendText = Convert-OutputToText $backendRaw
            $bc = Get-PhpTestCounts $backendText
            $logFile = Save-ServiceLog -FileName 'backend.log' -CommandLine 'php artisan test (cwd: kiosk_rental)' -ExitCode $backendExit -Text ($artisanCheck + "`n" + $backendText)
            $countsOk = ($null -ne $bc.Tests -and $bc.Tests -gt 0 -and $null -ne $bc.Assertions)
            $skipBad = ($null -ne $bc.Skipped -and $bc.Skipped -gt 0)
            if ($backendExit -eq 0 -and $countsOk -and -not $skipBad) {
                Write-Harness "  [PASS] Backend tests passed ($($bc.Tests) tests / $($bc.Assertions) assertions, exit=0)." Green
                $results['Backend'] = 'PASS'
            } else {
                Write-Harness "  [FAIL] Backend tests failed (exit=$backendExit, tests=$($bc.Tests), skipped=$($bc.Skipped))." Red
                if (-not $countsOk) { Write-Harness '  [FAIL] Không parse được dòng Tests:/assertions từ output php artisan test.' Red }
                if ($skipBad) { Write-Harness "  [FAIL] Có test bị skipped ($($bc.Skipped)) — không được tính PASS." Red }
                Write-Harness $backendText DarkRed
                $results['Backend'] = 'FAIL'
                $hasFailure = $true
            }
            $metrics['Backend'] = @{ ExitCode = $backendExit; Tests = $bc.Tests; Assertions = $bc.Assertions; Skipped = $bc.Skipped; Log = $logFile; Detail = 'php artisan test' }
        } catch {
            Write-Harness "  [ERROR] Failed to run backend checks: $_" Red
            $results['Backend'] = 'ERROR'
            $hasFailure = $true
            $metrics['Backend'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'exception' }
        } finally {
            Pop-Location
        }
    } else {
        Write-Harness '  [FAIL] kiosk_rental/artisan not found (không được tính là PASS).' Red
        $results['Backend'] = 'SKIPPED'
        $hasFailure = $true
        $metrics['Backend'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'artisan missing' }
    }
}

# ----------------------------------------------------
# 2. Mobile App Verification (Flutter)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Mobile") {
    Write-Harness "`n[2/5] Checking Mobile App (Flutter / Dart)..." Yellow
    $mobileDir = Join-Path $projectRoot 'mobile_app'
    if (Test-Path (Join-Path $mobileDir 'pubspec.yaml')) {
        Push-Location $mobileDir
        try {
            Write-Harness '  -> Running dart analyze...' DarkGray
            $analyzeRaw = dart analyze 2>&1
            $analyzeExit = $LASTEXITCODE
            $analyzeText = Convert-OutputToText $analyzeRaw
            $analyzeLog = Save-ServiceLog -FileName 'mobile-analyze.log' -CommandLine 'dart analyze (cwd: mobile_app)' -ExitCode $analyzeExit -Text $analyzeText
            if ($analyzeExit -ne 0) {
                Write-Harness "  [FAIL] dart analyze found issues (exit=$analyzeExit)." Red
                Write-Harness $analyzeText DarkRed
                $results['Mobile Analyze'] = 'FAIL'
                $hasFailure = $true
            } else {
                Write-Harness '  [PASS] dart analyze passed (No issues found, exit=0).' Green
                $results['Mobile Analyze'] = 'PASS'
            }
            $metrics['Mobile Analyze'] = @{ ExitCode = $analyzeExit; Tests = $null; Assertions = $null; Skipped = $null; Log = $analyzeLog; Detail = 'dart analyze' }

            Write-Harness '  -> Running flutter test...' DarkGray
            $mobileRaw = flutter test 2>&1
            $mobileExit = $LASTEXITCODE
            $mobileText = Convert-OutputToText $mobileRaw
            $mc = Get-FlutterTestCounts $mobileText
            $mobileLog = Save-ServiceLog -FileName 'mobile-test.log' -CommandLine 'flutter test (cwd: mobile_app)' -ExitCode $mobileExit -Text $mobileText
            $countsOk = ($null -ne $mc.Tests -and $mc.Tests -gt 0)
            $skipBad = ($null -ne $mc.Skipped -and $mc.Skipped -gt 0)
            $failBad = ($null -ne $mc.Failed -and $mc.Failed -gt 0)
            if ($mobileExit -eq 0 -and $countsOk -and -not $skipBad -and -not $failBad) {
                Write-Harness "  [PASS] flutter test passed ($($mc.Tests) tests, exit=0)." Green
                $results['Mobile Tests'] = 'PASS'
            } else {
                Write-Harness "  [FAIL] flutter test failed (exit=$mobileExit, tests=$($mc.Tests), failed=$($mc.Failed), skipped=$($mc.Skipped))." Red
                if (-not $countsOk) { Write-Harness '  [FAIL] Không parse được số test từ output flutter test.' Red }
                if ($skipBad) { Write-Harness "  [FAIL] Có test bị skipped ($($mc.Skipped)) — không được tính PASS." Red }
                Write-Harness $mobileText DarkRed
                $results['Mobile Tests'] = 'FAIL'
                $hasFailure = $true
            }
            $metrics['Mobile Tests'] = @{ ExitCode = $mobileExit; Tests = $mc.Tests; Assertions = $null; Skipped = $mc.Skipped; Log = $mobileLog; Detail = 'flutter test' }
        } catch {
            Write-Harness "  [ERROR] Failed to run mobile checks: $_" Red
            if (-not $results.Contains('Mobile Analyze')) { $results['Mobile Analyze'] = 'ERROR' }
            $results['Mobile Tests'] = 'ERROR'
            $hasFailure = $true
        } finally {
            Pop-Location
        }
    } else {
        Write-Harness '  [FAIL] mobile_app/pubspec.yaml not found (không được tính là PASS).' Red
        $results['Mobile Analyze'] = 'SKIPPED'
        $results['Mobile Tests'] = 'SKIPPED'
        $hasFailure = $true
        $metrics['Mobile Analyze'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'pubspec missing' }
        $metrics['Mobile Tests'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'pubspec missing' }
    }
}

# ----------------------------------------------------
# 3. AI Service Verification (Python)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "AI") {
    Write-Harness "`n[3/5] Checking AI Vision Service (Python ALPR / YOLOv8)..." Yellow
    $aiDir = Join-Path $projectRoot 'ai_service'
    $aiTestScript = Join-Path $aiDir 'test_alpr.py'
    if (Test-Path $aiTestScript) {
        Push-Location $aiDir
        try {
            Write-Harness '  -> Running python unittest on test_alpr.py...' DarkGray
            $prevErrPref = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            $aiOutput = cmd /c 'python -m unittest test_alpr.py 2>&1'
            $aiExit = $LASTEXITCODE
            $ErrorActionPreference = $prevErrPref
            $aiText = Convert-OutputToText $aiOutput
            $ac = Get-PythonTestCounts $aiText
            $aiLog = Save-ServiceLog -FileName 'ai.log' -CommandLine 'python -m unittest test_alpr.py (cwd: ai_service)' -ExitCode $aiExit -Text $aiText
            $countsOk = ($null -ne $ac.Tests -and $ac.Tests -gt 0 -and $ac.Status -eq 'OK')
            $skipBad = ($null -ne $ac.Skipped -and $ac.Skipped -gt 0)
            if ($skipBad -and $AllowCleanCloneSkips -and $aiExit -eq 0 -and $countsOk -and $ac.Skipped -le 3) {
                Write-Harness "  [WARN] AI có $($ac.Skipped) test skipped do clean clone (GPU parity + datasets vắng) — chấp nhận bởi -AllowCleanCloneSkips." Yellow
                $skipBad = $false
            }
            if ($aiExit -eq 0 -and $countsOk -and -not $skipBad) {
                Write-Harness "  [PASS] AI Service unit tests passed ($($ac.Tests) tests, exit=0)." Green
                $results['AI Service'] = 'PASS'
            } else {
                Write-Harness "  [FAIL] AI Service unit tests failed (exit=$aiExit, tests=$($ac.Tests), status=$($ac.Status), skipped=$($ac.Skipped))." Red
                if (-not $countsOk) { Write-Harness '  [FAIL] Không parse được Ran N tests/OK từ output unittest.' Red }
                if ($skipBad) { Write-Harness "  [FAIL] Có test bị skipped ($($ac.Skipped)) — không được tính PASS." Red }
                Write-Harness $aiText DarkRed
                $results['AI Service'] = 'FAIL'
                $hasFailure = $true
            }
            $metrics['AI Service'] = @{ ExitCode = $aiExit; Tests = $ac.Tests; Assertions = $null; Skipped = $ac.Skipped; Log = $aiLog; Detail = 'unittest test_alpr.py' }
        } catch {
            Write-Harness "  [ERROR] Failed to run AI tests: $_" Red
            $results['AI Service'] = 'ERROR'
            $hasFailure = $true
            $metrics['AI Service'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'exception' }
        } finally {
            Pop-Location
        }
    } else {
        Write-Harness '  [FAIL] ai_service/test_alpr.py not found (không được tính là PASS).' Red
        $results['AI Service'] = 'SKIPPED'
        $hasFailure = $true
        $metrics['AI Service'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'test_alpr.py missing' }
    }
}

# ----------------------------------------------------
# 4. Edge IoT Verification (Python, 6 suites)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Edge") {
    Write-Harness "`n[4/5] Checking Edge IoT (Hopeland S130L RFID, HTTP Relay, ALPR Dead-Letter)..." Yellow
    $bridgeTest = Join-Path $projectRoot 'scripts\test_rfid_driver_transport.py'
    if (Test-Path $bridgeTest) {
        Push-Location $projectRoot
        try {
            Write-Harness '  -> Running python unittest on 7 Edge IoT test suites...' DarkGray
            $prevErrPref = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            $edgeOutput = cmd /c 'python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance scripts.test_http_relay_server scripts.test_review_alpr_dead_letters scripts.test_edge_preflight_check scripts.test_ops_runtime 2>&1'
            $edgeExit = $LASTEXITCODE
            $ErrorActionPreference = $prevErrPref
            $edgeText = Convert-OutputToText $edgeOutput
            $ec = Get-PythonTestCounts $edgeText
            $edgeLog = Save-ServiceLog -FileName 'edge.log' -CommandLine 'python -m unittest <7 Edge suites>' -ExitCode $edgeExit -Text $edgeText
            $countsOk = ($null -ne $ec.Tests -and $ec.Tests -gt 0 -and $ec.Status -eq 'OK')
            $skipBad = ($null -ne $ec.Skipped -and $ec.Skipped -gt 0)
            if ($edgeExit -eq 0 -and $countsOk -and -not $skipBad) {
                Write-Harness "  [PASS] Edge IoT tests passed ($($ec.Tests) tests, exit=0)." Green
                $results['Edge IoT'] = 'PASS'
            } else {
                Write-Harness "  [FAIL] Edge IoT tests failed (exit=$edgeExit, tests=$($ec.Tests), status=$($ec.Status), skipped=$($ec.Skipped))." Red
                if (-not $countsOk) { Write-Harness '  [FAIL] Không parse được Ran N tests/OK từ output unittest.' Red }
                if ($skipBad) { Write-Harness "  [FAIL] Có test bị skipped ($($ec.Skipped)) — không được tính PASS." Red }
                Write-Harness $edgeText DarkRed
                $results['Edge IoT'] = 'FAIL'
                $hasFailure = $true
            }
            $metrics['Edge IoT'] = @{ ExitCode = $edgeExit; Tests = $ec.Tests; Assertions = $null; Skipped = $ec.Skipped; Log = $edgeLog; Detail = 'unittest 7 Edge suites' }
        } catch {
            Write-Harness "  [ERROR] Failed to run edge tests: $_" Red
            $results['Edge IoT'] = 'ERROR'
            $hasFailure = $true
            $metrics['Edge IoT'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'exception' }
        } finally {
            Pop-Location
        }
    } else {
        Write-Harness '  [FAIL] scripts/test_rfid_driver_transport.py not found (không được tính là PASS).' Red
        $results['Edge IoT'] = 'SKIPPED'
        $hasFailure = $true
        $metrics['Edge IoT'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'edge test missing' }
    }
}

# ----------------------------------------------------
# 5. Archify Evidence Verification (fallback when CLI is absent)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Archify") {
    Write-Harness "`n[5/5] Checking Archify Evidence (repo fallback + CLI nếu có)..." Yellow
    $verifier = Join-Path $projectRoot 'scripts\verify_archify_evidence.py'
    $archifyBin = 'C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs'
    $cliCandidate = ''
    $archifyEnv = [Environment]::GetEnvironmentVariable('ARCHIFY_BIN')
    if ($null -ne $archifyEnv) {
        # Override tường minh: ARCHIFY_BIN trỏ tới CLI; đặt đường dẫn không tồn tại để test fallback.
        if ($archifyEnv -ne '' -and (Test-Path $archifyEnv)) { $cliCandidate = $archifyEnv }
    } elseif (Test-Path $archifyBin) {
        $cliCandidate = $archifyBin
    }
    if (-not (Test-Path $verifier)) {
        Write-Harness '  [FAIL] scripts/verify_archify_evidence.py not found (không được tính là PASS).' Red
        $results['Archify'] = 'SKIPPED'
        $hasFailure = $true
        $metrics['Archify'] = @{ ExitCode = $null; Tests = $null; Assertions = $null; Skipped = $null; Log = $null; Detail = 'verifier missing' }
    } else {
        $verifyOut = (python $verifier 2>&1 | Out-String)
        $verifyExit = $LASTEXITCODE
        $archifyText = "== verify_archify_evidence.py ==`n$verifyOut`n"
        $diagramCount = $null
        $dm = [regex]::Match($verifyOut, 'TOTAL:\s*(\d+)\s+PASS\s*/\s*(\d+)\s+FAIL\s*/\s*(\d+)\s+diagrams')
        if ($dm.Success) { $diagramCount = [int]$dm.Groups[3].Value }
        $doctorExit = $null
        $cliUsed = $false
        if ($cliCandidate) {
            $cliUsed = $true
            Write-Harness "  -> Global Archify CLI found: running doctor..." DarkGray
            $doctorOut = (node $cliCandidate doctor 2>&1 | Out-String)
            $doctorExit = $LASTEXITCODE
            $archifyText += "`n== archify doctor ==`n$doctorOut`n"
        }
        $archifyLog = Save-ServiceLog -FileName 'archify.log' -CommandLine 'python scripts/verify_archify_evidence.py [+ node archify.mjs doctor]' -ExitCode $verifyExit -Text $archifyText
        $doctorOk = (-not $cliUsed) -or ($doctorExit -eq 0)
        if ($verifyExit -eq 0 -and $doctorOk -and $null -ne $diagramCount -and $diagramCount -ge 15) {
            if ($cliUsed) {
                Write-Harness "  [PASS] Archify evidence verified: $diagramCount diagrams, 4 sidecars each, hashes + receipts match; global CLI doctor PASS (exit=0)." Green
            } else {
                Write-Harness "  [PASS] Archify evidence verified: $diagramCount diagrams, 4 sidecars each, hashes + receipts match (fallback; global CLI not installed)." Green
            }
            $results['Archify'] = 'PASS'
        } else {
            Write-Harness "  [FAIL] Archify evidence verification failed (verifier exit=$verifyExit, diagrams=$diagramCount, cliUsed=$cliUsed, doctorExit=$doctorExit)." Red
            Write-Harness $archifyText DarkRed
            $results['Archify'] = 'FAIL'
            $hasFailure = $true
        }
        $exitForMetric = if ($verifyExit -ne 0) { $verifyExit } elseif ($cliUsed -and $doctorExit -ne 0) { $doctorExit } else { 0 }
        $metrics['Archify'] = @{ ExitCode = $exitForMetric; Tests = $diagramCount; Assertions = $null; Skipped = $null; Log = $archifyLog; Detail = if ($cliUsed) { 'evidence + CLI doctor' } else { 'evidence fallback (no global CLI)' } }
    }
}

# ----------------------------------------------------
# Final Summary Dashboard + evidence files
# ----------------------------------------------------
Write-Harness "`n==========================================================" Cyan
Write-Harness ' [SUMMARY] Unified Harness Test Results' Cyan
Write-Harness '==========================================================' Cyan
Write-Harness ("  {0,-16} {1,-8} {2,5} {3,7} {4,10}  {5}" -f 'Suite', 'Status', 'Exit', 'Tests', 'Assertions', 'Log')
Write-Harness '  ---------------- -------- ----- ------- ----------  --------------------------'
$summaryRows = @()
foreach ($key in $results.Keys) {
    $status = $results[$key]
    $color = switch ($status) {
        'PASS' { [ConsoleColor]::Green }
        'FAIL' { [ConsoleColor]::Red }
        'ERROR' { [ConsoleColor]::Red }
        'WARN' { [ConsoleColor]::Yellow }
        default { [ConsoleColor]::DarkGray }
    }
    $m = $metrics[$key]
    $exitCell = '-'; $testsCell = '-'; $assertCell = '-'; $logCell = '-'
    if ($null -ne $m) {
        if ($null -ne $m.ExitCode) { $exitCell = [string]$m.ExitCode }
        if ($null -ne $m.Tests) { $testsCell = [string]$m.Tests }
        if ($null -ne $m.Assertions) { $assertCell = [string]$m.Assertions }
        if ($m.Log) { $logCell = [string]$m.Log }
    }
    Write-Harness ("  {0,-16} {1,-8} {2,5} {3,7} {4,10}  {5}" -f $key, $status, $exitCell, $testsCell, $assertCell, $logCell) $color
    $summaryRows += [ordered]@{ suite = $key; status = $status; exit_code = $m.ExitCode; tests = $m.Tests; assertions = $m.Assertions; skipped = $m.Skipped; log = $m.Log; detail = $m.Detail }
}

$countParts = @()
if ($metrics.Contains('Backend')) { $countParts += "Backend: $($metrics['Backend'].Tests) tests / $($metrics['Backend'].Assertions) assertions" }
if ($metrics.Contains('Mobile Tests')) { $countParts += "Mobile: $($metrics['Mobile Tests'].Tests) tests" }
if ($metrics.Contains('AI Service')) { $countParts += "AI: $($metrics['AI Service'].Tests) tests" }
if ($metrics.Contains('Edge IoT')) { $countParts += "Edge: $($metrics['Edge IoT'].Tests) tests" }
if ($metrics.Contains('Archify')) { $countParts += "Archify: $($metrics['Archify'].Tests) diagrams" }
Write-Harness (" [COUNTS] " + ($countParts -join ' | ')) Cyan
$tally = @($results.Values | Group-Object | Sort-Object Name | ForEach-Object { "$($_.Name)=$($_.Count)" })
Write-Harness (" [TALLY] " + ($tally -join ' ')) Cyan
Write-Harness " [LOG] $($script:LogDir)" Cyan

$nonPass = @($results.Keys | Where-Object { $results[$_] -ne 'PASS' })
$gateExit = Get-HarnessGateExitCode -ResultMap $results -HasFailure $hasFailure
if ($gateExit -eq 0) {
    Write-Harness ' [RESULT] HARNESS PASSED - All checked components are healthy!' Green
} else {
    Write-Harness ' [RESULT] HARNESS FAILED - Please resolve all reported errors.' Red
    if ($nonPass.Count -gt 0) { Write-Harness (' [NON-PASS] ' + ($nonPass -join ', ')) Red }
}

# Persist transcript + machine-readable summary for CI artifact
try {
    [System.IO.File]::WriteAllText((Join-Path $script:LogDir 'summary.txt'), (($script:Transcript -join "`n") + "`n"), $utf8NoBom)
    $summaryObj = [ordered]@{
        timestamp = (Get-Date).ToString('o')
        service = $Service
        exit_code = $gateExit
        results = $summaryRows
        counts = $countParts
    }
    [System.IO.File]::WriteAllText((Join-Path $script:LogDir 'summary.json'), ($summaryObj | ConvertTo-Json -Depth 6), $utf8NoBom)
} catch {
    Write-Host " [WARN] Could not write summary files: $_" -ForegroundColor Yellow
}

exit $gateExit
