<#
.SYNOPSIS
    Sinh báo cáo số liệu đo được của dự án Kiosk Rental System.

.DESCRIPTION
    Thu thập các số liệu MÁY ĐO ĐƯỢC (git, CodeGraph, LOC, số lượng thành phần,
    metrics AI từ JSON gốc, kiểm kê dataset, phiên bản toolchain, độ tươi tài liệu)
    và ghi ra một tệp Markdown duy nhất.

    Mọi con số trong đầu ra đều được đo tại thời điểm chạy — không có số viết tay.
    Đây là công cụ phục vụ báo cáo/luận văn, KHÔNG phải wiki: nó không giải thích
    "vì sao", chỉ trả lời "bao nhiêu / khi nào / ở đâu".

.PARAMETER OutputPath
    Tệp Markdown đầu ra. Mặc định: docs/reports/PROJECT_FACTS.md

.PARAMETER RunTests
    Chạy thêm toàn bộ test suite (chậm ~2-3 phút). Mặc định tắt.

.PARAMETER StaleDays
    Ngưỡng cảnh báo tài liệu cũ (ngày). Mặc định 30.

.EXAMPLE
    powershell ./scripts/generate_report.ps1
    powershell ./scripts/generate_report.ps1 -RunTests
    powershell ./scripts/generate_report.ps1 -OutputPath docs/reports/BAO_CAO_TUAN_8.md
#>

[CmdletBinding()]
param(
    [string]$OutputPath = "docs/reports/PROJECT_FACTS.md",
    [switch]$RunTests,
    [int]$StaleDays = 30
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$sb = New-Object System.Text.StringBuilder
$script:sectionNo = 0
function W([string]$s = "") { [void]$sb.AppendLine($s) }
function Section([string]$t) { $script:sectionNo++; W ""; W "## $($script:sectionNo). $t"; W "" }

function Get-Loc([string]$path, [string]$ext) {
    if (-not (Test-Path $path)) { return 0 }
    $files = Get-ChildItem -Path $path -Recurse -File -Filter $ext -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch '\\vendor\\|\\node_modules\\|\\build\\|\\.dart_tool\\|\\.git\\' }
    $n = 0
    foreach ($f in $files) { $n += @(Get-Content -LiteralPath $f.FullName -ErrorAction SilentlyContinue).Count }
    return $n
}

function Get-Count([string]$path, [string]$filter) {
    if (-not (Test-Path $path)) { return 0 }
    return @(Get-ChildItem -Path $path -Recurse -File -Filter $filter -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch '\\vendor\\|\\node_modules\\|\\build\\|\\.dart_tool\\' }).Count
}

$now = Get-Date
$headHash = (& git rev-parse --short HEAD 2>$null)
$branch = (& git rev-parse --abbrev-ref HEAD 2>$null)
$commitCount = (& git rev-list --count HEAD 2>$null)
$firstCommit = (& git log --reverse --format='%ad' --date=short 2>$null | Select-Object -First 1)
$lastCommit = (& git log -1 --format='%ad' --date=short 2>$null)
$trackedFiles = @(& git ls-files 2>$null).Count
$porcelain = @(& git status --porcelain 2>$null)
$dirtyTotal = @($porcelain | Where-Object { $_ }).Count
$dirtyTracked = @($porcelain | Where-Object { $_ -and $_ -notmatch '^\?\?' }).Count
$dirtyUntracked = @($porcelain | Where-Object { $_ -match '^\?\?' }).Count
$dirtyLabel = if ($dirtyTotal -eq 0) { 'sạch (clean)' } else { "DIRTY — $dirtyTotal mục ($dirtyTracked tracked, $dirtyUntracked untracked)" }

W "# BÁO CÁO SỐ LIỆU ĐO ĐƯỢC — Kiosk Rental System"
W ""
W "> ⚠️ **TỆP NÀY ĐƯỢC SINH TỰ ĐỘNG — KHÔNG SỬA TAY.**"
W "> Mọi con số đều đo tại thời điểm chạy. Sinh lại bằng:"
W "> ``powershell ./scripts/generate_report.ps1``"
W ""
W "| Thuộc tính | Giá trị |"
W "| :--- | :--- |"
W "| Thời điểm sinh | $($now.ToString('yyyy-MM-dd HH:mm:ss')) |"
W "| HEAD lúc đo | ``$headHash`` |"
W "| Nhánh | ``$branch`` |"
W "| Tổng commit | $commitCount |"
W "| Tệp được git theo dõi | $trackedFiles |"
W "| Working tree | $dirtyLabel |"

if ($dirtyTotal -gt 0) {
W ""
W "> ⚠️ **Working tree DIRTY ($dirtyTotal mục)** — số liệu dưới đây đo trên trạng thái working tree tại thời điểm sinh, **KHÔNG** phải riêng commit ``$headHash``. Sinh lại sau khi commit/stash nếu cần số liệu tương ứng một commit sạch."
}

Section "Quy mô mã nguồn (đo bằng LOC thực tế)"

$locApp = Get-Loc 'kiosk_rental\app' '*.php'
$locTests = Get-Loc 'kiosk_rental\tests' '*.php'
$locMig = Get-Loc 'kiosk_rental\database\migrations' '*.php'
$locAi = Get-Loc 'ai_service' '*.py'
$locScripts = Get-Loc 'scripts' '*.py'
$locMobile = Get-Loc 'mobile_app\lib' '*.dart'
$locTotal = $locApp + $locTests + $locMig + $locAi + $locScripts + $locMobile

W "| Phân hệ | Ngôn ngữ | LOC |"
W "| :--- | :--- | ---: |"
W "| Backend — ứng dụng | PHP | $locApp |"
W "| Backend — test | PHP | $locTests |"
W "| Backend — migrations | PHP | $locMig |"
W "| AI Vision Service | Python | $locAi |"
W "| Edge / Scripts | Python | $locScripts |"
W "| Mobile App | Dart | $locMobile |"
W "| **Tổng** | | **$locTotal** |"

Section "Số lượng thành phần (đếm tệp thật)"

W "| Thành phần | Số lượng |"
W "| :--- | ---: |"
W "| Controllers (Laravel) | $(Get-Count 'kiosk_rental\app\Http\Controllers' '*.php') |"
W "| Models (Eloquent) | $(Get-Count 'kiosk_rental\app\Models' '*.php') |"
W "| Services | $(Get-Count 'kiosk_rental\app\Services' '*.php') |"
W "| Migrations | $(Get-Count 'kiosk_rental\database\migrations' '*.php') |"
W "| Test files (Backend) | $(Get-Count 'kiosk_rental\tests' '*Test.php') |"
W "| Module Python (AI Service) | $(Get-Count 'ai_service' '*.py') |"
W "| Tệp Dart (Mobile) | $(Get-Count 'mobile_app\lib' '*.dart') |"

Section "Chỉ mục CodeGraph"

$cgRaw = (& codegraph status 2>&1 | Out-String)
if ($cgRaw -match 'Index Statistics') {
    $cgFiles = [regex]::Match($cgRaw, '(?m)^\s*Files:\s+([\d,]+)').Groups[1].Value
    $cgNodes = [regex]::Match($cgRaw, '(?m)^\s*Nodes:\s+([\d,]+)').Groups[1].Value
    $cgEdges = [regex]::Match($cgRaw, '(?m)^\s*Edges:\s+([\d,]+)').Groups[1].Value
    $cgSize = [regex]::Match($cgRaw, 'DB Size:\s+([\d.]+\s*MB)').Groups[1].Value
    $cgFresh = if ($cgRaw -match '\[OK\] Index is up to date') { 'Cập nhật' } else { 'Cần sync' }

    W "| Chỉ số | Giá trị |"
    W "| :--- | ---: |"
    W "| Tệp được index | $cgFiles |"
    W "| Nodes (symbol) | $cgNodes |"
    W "| Edges (quan hệ) | $cgEdges |"
    W "| Kích thước DB | $cgSize |"
    W "| Trạng thái | $cgFresh |"
    W ""
    W "Phân bổ theo ngôn ngữ:"
    W ""
    W "| Ngôn ngữ | Tệp |"
    W "| :--- | ---: |"
    $langBlock = [regex]::Match($cgRaw, '(?s)Files by Language:(.*?)(\[OK\]|$)')
    if ($langBlock.Success) {
        foreach ($line in ($langBlock.Groups[1].Value -split "`r?`n")) {
            $m = [regex]::Match($line, '^\s+([a-z]+)\s+([\d,]+)\s*$')
            if ($m.Success) { W "| $($m.Groups[1].Value) | $($m.Groups[2].Value) |" }
        }
    }
} else {
    W "_Không đọc được ``codegraph status`` — bỏ qua mục này._"
}

Section "Metrics mô hình AI (đọc từ JSON gốc)"

$metricFiles = @(
    @{ Path = 'ai_service\weights\training_metrics.json'; Label = 'YOLOv8n — biển số (base)' },
    @{ Path = 'ai_service\weights\hue_gate_training_metrics.json'; Label = 'YOLOv8n — cổng Huế (fine-tune)' }
)
foreach ($mf in $metricFiles) {
    if (Test-Path $mf.Path) {
        $j = Get-Content -LiteralPath $mf.Path -Raw | ConvertFrom-Json
        W "**$($mf.Label)** — ``$($mf.Path)``"
        W ""
        W "| Chỉ số | Giá trị |"
        W "| :--- | ---: |"
        foreach ($p in $j.PSObject.Properties) {
            if ($p.Name -in @('model','base_model','output_pt','output_onnx')) { continue }
            W "| $($p.Name) | $($p.Value) |"
        }
        W ""
    }
}

Section "Kiểm kê dataset"

W "| Dataset | Số ảnh |"
W "| :--- | ---: |"
foreach ($d in @('datasets\vietnam_plates\images', 'datasets\hue_gate_weather', 'datasets\hue_bus_station_field', 'datasets\hue_gate_night_eval')) {
    if (Test-Path $d) {
        $n = @(Get-ChildItem -Path $d -Recurse -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Extension -match '^\.(jpg|jpeg|png|bmp)$' }).Count
        W "| ``$d`` | $n |"
    }
}

Section "Phiên bản toolchain (đo tại máy chạy)"

$phpVer = (& php --version 2>$null | Select-Object -First 1)
$laravelVer = ''
if (Test-Path 'kiosk_rental\artisan') {
    Push-Location 'kiosk_rental'
    $laravelVer = (& php artisan --version 2>$null | Select-Object -First 1)
    Pop-Location
}
$dartVer = (& dart --version 2>&1 | Select-Object -First 1)
$pyVer = (& python --version 2>&1 | Select-Object -First 1)
$nodeVer = (& node --version 2>&1 | Select-Object -First 1)
$cgVer = (& codegraph --version 2>&1 | Select-Object -First 1)

W "| Thành phần | Phiên bản |"
W "| :--- | :--- |"
W "| PHP | $phpVer |"
W "| Laravel | $laravelVer |"
W "| Dart | $dartVer |"
W "| Python | $pyVer |"
W "| Node.js | $nodeVer |"
W "| CodeGraph | $cgVer |"

if ($RunTests) {
    Section "Kết quả kiểm thử (chạy thật tại thời điểm sinh báo cáo)"
    W "| Bộ test | Lệnh | Kết quả |"
    W "| :--- | :--- | :--- |"

    Push-Location 'kiosk_rental'
    $beOut = (& php artisan test 2>&1 | Out-String)
    $beCode = $LASTEXITCODE
    Pop-Location
    # `php artisan test` có thể xuất JSON một dòng (tùy phiên bản) hoặc bảng có ANSI như hiện tại.
    # Bóc ANSI rồi đọc dòng "Tests: ... (N assertions)" để không biến PASS thành "không đọc được".
    $bePlain = [regex]::Replace($beOut, '\x1b\[[0-9;]*[A-Za-z]', '')
    $beJson = [regex]::Match($bePlain, '\{"tool":"phpunit".*?\}')
    if ($beJson.Success) {
        $bj = $beJson.Value | ConvertFrom-Json
        $beSummary = "$($bj.passed)/$($bj.tests) passed, $($bj.assertions) assertions, $([math]::Round($bj.duration_ms/1000,1))s"
    } elseif ($bePlain -match '(?m)^\s*Tests:\s+(.+?)\s+\(([\d,]+) assertions?\)') {
        $beSummary = "$($Matches[1].Trim()), $($Matches[2]) assertions"
    } else {
        $beSummary = 'không đọc được tóm tắt'
    }
    $beState = if ($beCode -eq 0) { 'PASS' } else { 'FAIL' }
    W "| Backend (PHPUnit) | ``php artisan test`` | **$beState** — $beSummary |"

    Push-Location 'mobile_app'
    $mbOut = (& flutter test 2>&1 | Out-String)
    $mbCode = $LASTEXITCODE
    Pop-Location
    # Dòng cuối dạng: 00:14 +57: All tests passed!  (flutter dùng \r cho progress)
    $mbPass = [regex]::Match($mbOut, '(\d+:\d+)\s+\+(\d+):\s*All tests passed!')
    if ($mbPass.Success) {
        $mbSummary = "$($mbPass.Groups[2].Value) tests passed ($($mbPass.Groups[1].Value))"
    } else {
        $mbFail = [regex]::Match($mbOut, '(\d+:\d+)\s+\+(\d+)\s+-(\d+):')
        $mbSummary = if ($mbFail.Success) { "$($mbFail.Groups[3].Value) failed ($($mbFail.Groups[1].Value))" } else { 'không đọc được tóm tắt' }
    }
    $mbState = if ($mbCode -eq 0) { 'PASS' } else { 'FAIL' }
    W "| Mobile (Flutter) | ``flutter test`` | **$mbState** — $mbSummary |"

    Push-Location 'ai_service'
    $aiOut = (& python -m unittest test_alpr 2>&1 | Out-String)
    $aiCode = $LASTEXITCODE
    Pop-Location
    $aiRan = [regex]::Match($aiOut, '(?m)^Ran (\d+) tests? in ([\d.]+s)').Value
    $aiOk = if ($aiOut -match '(?m)^OK') { 'OK' } else { 'FAILED' }
    $aiSummary = if ($aiRan) { "$aiRan — $aiOk" } else { $aiOk }
    $aiState = if ($aiCode -eq 0) { 'PASS' } else { 'FAIL' }
    W "| AI Service (unittest) | ``python -m unittest test_alpr`` | **$aiState** — $aiSummary |"

    $edgeOut = (& python -m unittest scripts.test_rfid_driver_transport scripts.test_rfid_bridge_characterization scripts.test_rfid_acceptance scripts.test_http_relay_server scripts.test_review_alpr_dead_letters 2>&1 | Out-String)
    $edgeCode = $LASTEXITCODE
    $edgeRan = [regex]::Match($edgeOut, '(?m)^Ran (\d+) tests? in ([\d.]+s)').Value
    $edgeOk = if ($edgeOut -match '(?m)^OK') { 'OK' } else { 'FAILED' }
    $edgeSummary = if ($edgeRan) { "$edgeRan — $edgeOk" } else { $edgeOk }
    $edgeState = if ($edgeCode -eq 0) { 'PASS' } else { 'FAIL' }
    W "| Edge IoT (unittest) | ``python -m unittest scripts.test_rfid_* scripts.test_http_relay_server scripts.test_review_alpr_dead_letters`` | **$edgeState** — $edgeSummary |"
}

Section "Kiểm kê tài liệu & độ tươi"

$docTargets = @(
    'AGENTS.md', 'ARCHITECTURE.md', 'PROJECT_STATUS.md', 'PROJECT_CHARTER.md', 'GLOSSARY.md', 'README.md',
    'docs\01_PRD_Kiosk_Rental_System.md', 'docs\02_Architecture_and_Stack.md',
    'docs\03_Database_Schema.md', 'docs\04_API_Contract.md',
    'docs\05_UI_Design_Guidelines.md', 'docs\06_Coding_Conventions.md'
)
# Quét động mọi chuyên gia bxh-* để không bỏ sót chuyên gia mới.
foreach ($sd in @(Get-ChildItem '.agents\skills' -Directory -Filter 'bxh-*' -ErrorAction SilentlyContinue)) {
    $docTargets += ".agents\skills\$($sd.Name)\SKILL.md"
    foreach ($rf in @('references\codebase-map.md', 'references\known-pitfalls.md')) {
        $cand = ".agents\skills\$($sd.Name)\$rf"
        if (Test-Path $cand) { $docTargets += $cand }
    }
}

W "| Tài liệu | KB | Cập nhật | Tuổi (ngày) | Trạng thái |"
W "| :--- | ---: | :--- | ---: | :--- |"
$staleList = @()
foreach ($t in $docTargets) {
    if (Test-Path $t) {
        $i = Get-Item $t
        $age = [int]($now - $i.LastWriteTime).TotalDays
        $state = if ($age -gt $StaleDays) { '⚠️ CŨ' } else { 'OK' }
        if ($age -gt $StaleDays) { $staleList += "$t ($age ngày)" }
        W "| ``$t`` | $([math]::Round($i.Length/1KB,1)) | $($i.LastWriteTime.ToString('yyyy-MM-dd')) | $age | $state |"
    }
}

Section "Cảnh báo tự động phát hiện"

if ($staleList.Count -gt 0) {
    W "Tài liệu vượt ngưỡng $StaleDays ngày (có thể đã lệch so với code):"
    W ""
    foreach ($s in $staleList) { W "- $s" }
} else {
    W "Không có tài liệu nào vượt ngưỡng $StaleDays ngày."
}

W ""
W "---"
W ""
W "_Sinh bởi ``scripts/generate_report.ps1`` lúc $($now.ToString('yyyy-MM-dd HH:mm:ss'))._"

$outFull = Join-Path $root $OutputPath
$outDir = Split-Path -Parent $outFull
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
[System.IO.File]::WriteAllText($outFull, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))

Write-Host ""
Write-Host "[OK] Đã sinh báo cáo: $outFull" -ForegroundColor Green
Write-Host "     $($sb.ToString().Length) ký tự | $((Get-Item $outFull).Length) bytes" -ForegroundColor Gray
