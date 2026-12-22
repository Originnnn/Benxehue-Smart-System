<#
.SYNOPSIS
    Unified Agent Harness Verification Script for Kiosk Rental System.
    Validates Backend (Laravel), Mobile App (Flutter), AI Vision (Python), Edge IoT, and Archify.
    Exit 0 CHỈ khi mọi nhánh được chọn đều PASS — SKIPPED/WARN/FAIL đều trả exit 1.

.PARAMETER Service
    Target service to verify: All (default), Backend, Mobile, AI, Edge, Archify.

.EXAMPLE
    powershell ./scripts/harness_check.ps1
    powershell ./scripts/harness_check.ps1 -Service Backend
    powershell ./scripts/harness_check.ps1 -Service Mobile
    powershell ./scripts/harness_check.ps1 -Service AI
    powershell ./scripts/harness_check.ps1 -Service Edge
    powershell ./scripts/harness_check.ps1 -Service Archify
#>

[CmdletBinding()]
param(
    [ValidateSet("All", "Backend", "Mobile", "AI", "Edge", "Archify")]
    [string]$Service = "All"
)

$ErrorActionPreference = "Continue"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " [HARNESS] Kiosk Rental System - Autonomous Verification" -ForegroundColor Cyan
Write-Host " Root: $projectRoot" -ForegroundColor Gray
Write-Host " Target Service: $Service" -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Cyan

$results = [ordered]@{}
$hasFailure = $false

# ----------------------------------------------------
# 1. Backend Verification (Laravel)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Backend") {
    Write-Host "`n[1/5] Checking Backend (Laravel / PHP)..." -ForegroundColor Yellow
    $backendDir = Join-Path $projectRoot "kiosk_rental"
    
    if (Test-Path (Join-Path $backendDir "artisan")) {
        Push-Location $backendDir
        try {
            # Check DB / artisan status
            $artisanCheck = php artisan --version 2>&1
            Write-Host "  -> $artisanCheck" -ForegroundColor Gray

            Write-Host "  -> Running php artisan test..." -ForegroundColor Gray
            $testOutput = php artisan test 2>&1
            $exitCode = $LASTEXITCODE

            if ($exitCode -eq 0) {
                Write-Host "  [PASS] Backend tests passed successfully." -ForegroundColor Green
                $results["Backend"] = "PASS"
            } else {
                Write-Host "  [FAIL] Backend tests encountered failures." -ForegroundColor Red
                Write-Host $testOutput -ForegroundColor DarkRed
                $results["Backend"] = "FAIL"
                $hasFailure = $true
            }
        } catch {
            Write-Host "  [ERROR] Failed to run backend checks: $_" -ForegroundColor Red
            $results["Backend"] = "ERROR"
            $hasFailure = $true
        } finally {
            Pop-Location
        }
    } else {
        Write-Host "  [FAIL] kiosk_rental/artisan not found (không được tính là PASS)." -ForegroundColor Red
        $results["Backend"] = "SKIPPED"
        $hasFailure = $true
    }
}

# ----------------------------------------------------
# 2. Mobile App Verification (Flutter)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Mobile") {
    Write-Host "`n[2/5] Checking Mobile App (Flutter / Dart)..." -ForegroundColor Yellow
    $mobileDir = Join-Path $projectRoot "mobile_app"

    if (Test-Path (Join-Path $mobileDir "pubspec.yaml")) {
        Push-Location $mobileDir
        try {
            Write-Host "  -> Running dart analyze..." -ForegroundColor Gray
            $analyzeOutput = dart analyze 2>&1
            $analyzeExit = $LASTEXITCODE

            if ($analyzeExit -ne 0) {
                Write-Host "  [FAIL] dart analyze found issues." -ForegroundColor Red
                Write-Host $analyzeOutput -ForegroundColor DarkRed
                $results["Mobile Analyze"] = "FAIL"
                $hasFailure = $true
            } else {
                Write-Host "  [PASS] dart analyze passed (No issues found)." -ForegroundColor Green
                $results["Mobile Analyze"] = "PASS"
            }

            Write-Host "  -> Running flutter test..." -ForegroundColor Gray
            $testOutput = flutter test 2>&1
            $testExit = $LASTEXITCODE

            if ($testExit -ne 0) {
                Write-Host "  [FAIL] flutter test failed." -ForegroundColor Red
                Write-Host $testOutput -ForegroundColor DarkRed
                $results["Mobile Tests"] = "FAIL"
                $hasFailure = $true
            } else {
                Write-Host "  [PASS] flutter test passed." -ForegroundColor Green
                $results["Mobile Tests"] = "PASS"
            }
        } catch {
            Write-Host "  [ERROR] Failed to run mobile checks: $_" -ForegroundColor Red
            $results["Mobile"] = "ERROR"
            $hasFailure = $true
        } finally {
            Pop-Location
        }
    } else {
        Write-Host "  [FAIL] mobile_app/pubspec.yaml not found (không được tính là PASS)." -ForegroundColor Red
        $results["Mobile"] = "SKIPPED"
        $hasFailure = $true
    }
}

# ----------------------------------------------------
# 3. AI Service Verification (Python)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "AI") {
    Write-Host "`n[3/5] Checking AI Vision Service (Python ALPR / YOLOv8)..." -ForegroundColor Yellow
    $aiDir = Join-Path $projectRoot "ai_service"
    $aiTestScript = Join-Path $aiDir "test_alpr.py"

    if (Test-Path $aiTestScript) {
        Push-Location $aiDir
        try {
            Write-Host "  -> Running python unittest on test_alpr.py..." -ForegroundColor Gray
            $prevErrPref = $ErrorActionPreference
            $ErrorActionPreference = "Continue"
            $aiOutput = cmd /c "python -m unittest test_alpr.py 2>&1"
            $aiExit = $LASTEXITCODE
            $ErrorActionPreference = $prevErrPref

            if ($aiExit -eq 0) {
                Write-Host "  [PASS] AI Service unit tests passed." -ForegroundColor Green
                $results["AI Service"] = "PASS"
            } else {
                Write-Host "  [FAIL] AI Service unit tests failed." -ForegroundColor Red
                Write-Host $aiOutput -ForegroundColor DarkRed
                $results["AI Service"] = "FAIL"
                $hasFailure = $true
            }
        } catch {
            Write-Host "  [ERROR] Failed to run AI tests: $_" -ForegroundColor Red
            $results["AI Service"] = "ERROR"
            $hasFailure = $true
        } finally {
            Pop-Location
        }
    } else {
        Write-Host "  [FAIL] ai_service/test_alpr.py not found (không được tính là PASS)." -ForegroundColor Red
        $results["AI Service"] = "SKIPPED"
        $hasFailure = $true
    }
}

# ----------------------------------------------------
# 4. Edge RFID Bridge Verification (Python)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Edge") {
    Write-Host "`n[4/5] Checking Edge IoT (Hopeland S130L RFID, HTTP Relay, ALPR Dead-Letter)..." -ForegroundColor Yellow
    $bridgeTest = Join-Path $projectRoot "scripts\test_rfid_driver_transport.py"

    if (Test-Path $bridgeTest) {
        Push-Location $projectRoot
        try {
            Write-Host "  -> Running python unittest on 6 Edge IoT test suites..." -ForegroundColor Gray
            $prevErrPref = $ErrorActionPreference
            $ErrorActionPreference = "Continue"
            $bridgeOutput = cmd /c "python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance scripts.test_http_relay_server scripts.test_review_alpr_dead_letters scripts.test_edge_preflight_check 2>&1"
            $bridgeExit = $LASTEXITCODE
            $ErrorActionPreference = $prevErrPref

            if ($bridgeExit -eq 0) {
                Write-Host "  [PASS] Edge IoT tests passed." -ForegroundColor Green
                $results["Edge IoT"] = "PASS"
            } else {
                Write-Host "  [FAIL] Edge IoT tests failed." -ForegroundColor Red
                Write-Host $bridgeOutput -ForegroundColor DarkRed
                $results["Edge IoT"] = "FAIL"
                $hasFailure = $true
            }
        } catch {
            Write-Host "  [ERROR] Failed to run edge RFID tests: $_" -ForegroundColor Red
            $results["Edge RFID"] = "ERROR"
            $hasFailure = $true
        } finally {
            Pop-Location
        }
    } else {
        Write-Host "  [FAIL] scripts/test_rfid_driver_transport.py not found (không được tính là PASS)." -ForegroundColor Red
        $results["Edge RFID"] = "SKIPPED"
        $hasFailure = $true
    }
}

# ----------------------------------------------------
# 5. Archify Verification (chạy cả trong -Service All)
# ----------------------------------------------------
if ($Service -eq "All" -or $Service -eq "Archify") {
    Write-Host "`n[5/5] Checking Archify Global Integration..." -ForegroundColor Yellow
    $archifyBin = "C:\Users\vohun\.gemini\config\skills\archify\bin\archify.mjs"
    if (Test-Path $archifyBin) {
        $doctorOut = node $archifyBin doctor 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [PASS] Archify is ready." -ForegroundColor Green
            $results["Archify"] = "PASS"
        } else {
            Write-Host "  [FAIL] Archify doctor reported issues." -ForegroundColor Red
            $results["Archify"] = "FAIL"
            $hasFailure = $true
        }
    } else {
        Write-Host "  [FAIL] Archify global binary not found at $archifyBin (không được tính là PASS)." -ForegroundColor Red
        $results["Archify"] = "FAIL"
        $hasFailure = $true
    }
}

# ----------------------------------------------------
# Final Summary Dashboard
# ----------------------------------------------------
Write-Host "`n==========================================================" -ForegroundColor Cyan
Write-Host " [SUMMARY] Unified Harness Test Results" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

foreach ($key in $results.Keys) {
    $status = $results[$key]
    $color = switch ($status) {
        "PASS" { [ConsoleColor]::Green }
        "FAIL" { [ConsoleColor]::Red }
        "ERROR" { [ConsoleColor]::Red }
        "WARN" { [ConsoleColor]::Yellow }
        default { [ConsoleColor]::DarkGray }
    }
    Write-Host ("  {0,-20} : [{1}]" -f $key, $status) -ForegroundColor $color
}

Write-Host "==========================================================" -ForegroundColor Cyan

$nonPass = @($results.Values | Where-Object { $_ -ne "PASS" })
if ($hasFailure -or $nonPass.Count -gt 0) {
    Write-Host " [RESULT] HARNESS FAILED - Please resolve all reported errors." -ForegroundColor Red
    exit 1
} else {
    Write-Host " [RESULT] HARNESS PASSED - All checked components are healthy!" -ForegroundColor Green
    exit 0
}
