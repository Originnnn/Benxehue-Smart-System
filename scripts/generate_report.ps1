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

function Get-LocFromFiles([object[]]$files) {
    $n = 0
    foreach ($f in @($files)) {
        if ($f -and (Test-Path -LiteralPath $f.FullName)) {
            $n += @(Get-Content -LiteralPath $f.FullName -ErrorAction SilentlyContinue).Count
        }
    }
    return $n
}

function Get-DirtyStats([string[]]$lines) {
    $items = @($lines | Where-Object { $_ -and $_.Trim().Length -gt 0 })
    $tracked = @($items | Where-Object { -not $_.StartsWith('??') }).Count
    $untracked = @($items | Where-Object { $_.StartsWith('??') }).Count
    return [pscustomobject]@{ Total = $items.Count; Tracked = $tracked; Untracked = $untracked; Items = $items }
}

$startTime = Get-Date
$now = $startTime
$headHash = (& git rev-parse --short HEAD 2>$null)
$branch = (& git rev-parse --abbrev-ref HEAD 2>$null)
$commitCount = (& git rev-list --count HEAD 2>$null)
$firstCommit = (& git log --reverse --format='%ad' --date=short 2>$null | Select-Object -First 1)
$lastCommit = (& git log -1 --format='%ad' --date=short 2>$null)

# Tệp tracked: đếm riêng root (bỏ gitlink kiosk_rental) và submodule kiosk_rental.
$rootTrackedItems = @(& git ls-files 2>$null)
$trackedRoot = @($rootTrackedItems | Where-Object { $_ -and $_ -ne 'kiosk_rental' }).Count
$trackedSub = @(& git -C kiosk_rental ls-files 2>$null | Where-Object { $_ }).Count
$trackedTotal = $trackedRoot + $trackedSub

# Working tree: đếm CẢ root + submodule (audit 12-22: trước đây chỉ đếm root nên bỏ sót 408 mục submodule).
$rootDirty = Get-DirtyStats @(& git status --porcelain 2>$null)
$subDirty = Get-DirtyStats @(& git -C kiosk_rental status --porcelain 2>$null)
$dirtyTotal = $rootDirty.Total + $subDirty.Total
$dirtyTracked = $rootDirty.Tracked + $subDirty.Tracked
$dirtyUntracked = $rootDirty.Untracked + $subDirty.Untracked
$dirtyLabel = if ($dirtyTotal -eq 0) { 'sạch (clean)' } else { "DIRTY — $dirtyTotal mục (root $($rootDirty.Total), submodule $($subDirty.Total))" }

# Cảnh báo thu thập trong lúc chạy (ghi ở mục Cảnh báo tự động phát hiện).
$skipWarnings = @()
$testWarnings = @()
$datasetWarnings = @()

W "# BÁO CÁO SỐ LIỆU ĐO ĐƯỢC — Kiosk Rental System"
W ""
W "> ⚠️ **TỆP NÀY ĐƯỢC SINH TỰ ĐỘNG — KHÔNG SỬA TAY.**"
W "> Mọi con số đều đo tại thời điểm chạy. Sinh lại bằng:"
W "> ``powershell ./scripts/generate_report.ps1``"
W ""
W "| Thuộc tính | Giá trị |"
W "| :--- | :--- |"
W "| Thời điểm sinh (cuối script) | __GENERATED_AT__ |"
W "| Thời điểm bắt đầu chạy | $($startTime.ToString('yyyy-MM-dd HH:mm:ss')) |"
W "| HEAD lúc đo | ``$headHash`` |"
W "| Nhánh | ``$branch`` |"
W "| Tổng commit | $commitCount |"
W "| Tệp được git theo dõi (root, không kể gitlink) | $trackedRoot |"
W "| Tệp được git theo dõi (submodule ``kiosk_rental``) | $trackedSub |"
W "| Tổng tệp được git theo dõi | $trackedTotal |"
W "| Working tree | $dirtyLabel |"
W ""
W "**Dirty theo kho (root + submodule):**"
W ""
W "| Kho | Mục dirty | Tracked | Untracked |"
W "| :--- | ---: | ---: | ---: |"
W "| Root repo (``.``) | $($rootDirty.Total) | $($rootDirty.Tracked) | $($rootDirty.Untracked) |"
W "| Submodule ``kiosk_rental`` | $($subDirty.Total) | $($subDirty.Tracked) | $($subDirty.Untracked) |"
W "| **Tổng** | **$dirtyTotal** | **$dirtyTracked** | **$dirtyUntracked** |"
W ""
if ($dirtyTotal -gt 0) {
W "> ⚠️ **Working tree DIRTY ($dirtyTotal mục: root $($rootDirty.Total), submodule $($subDirty.Total))** — số liệu dưới đây đo trên trạng thái working tree tại thời điểm sinh, **KHÔNG** phải riêng commit ``$headHash``. Sinh lại sau khi commit/stash nếu cần số liệu tương ứng một commit sạch."
W ""
W "Chi tiết mục dirty (tối đa 25 mỗi kho — chạy ``git status --porcelain`` để xem đủ):"
W ""
$rootShown = @($rootDirty.Items | Select-Object -First 25)
foreach ($it in $rootShown) { W "- root: ``$($it.Trim())``" }
if ($rootDirty.Total -gt $rootShown.Count) { W "- root: … và $($rootDirty.Total - $rootShown.Count) mục khác" }
$subShown = @($subDirty.Items | Select-Object -First 25)
foreach ($it in $subShown) { W "- submodule: ``$($it.Trim())``" }
if ($subDirty.Total -gt $subShown.Count) { W "- submodule: … và $($subDirty.Total - $subShown.Count) mục khác" }
} else {
W ""
W "> ✅ Working tree sạch ở cả root và submodule — số liệu đo tương ứng commit ``$headHash``."
}
W ""
Section "Quy mô mã nguồn (LOC thô — tách production / test / benchmark)"
W ""
# Phân loại file để tách LOC production vs test/benchmark (không gộp test vào LOC ứng dụng).
$aiPy = @(Get-ChildItem 'ai_service' -File -Filter '*.py' -ErrorAction SilentlyContinue)
$aiBenchNames = @('benchmark_detector.py', 'evaluate.py', 'prepare_benchmark_dataset.py')
$aiTestFiles = @($aiPy | Where-Object { $_.Name -match '^test_.*\.py$' })
$aiBenchFiles = @($aiPy | Where-Object { $aiBenchNames -contains $_.Name })
$aiProdFiles = @($aiPy | Where-Object { $_.Name -notmatch '^test_.*\.py$' -and $aiBenchNames -notcontains $_.Name })
$scriptsPyAll = @(Get-ChildItem 'scripts' -Recurse -File -Filter '*.py' -ErrorAction SilentlyContinue)
$scriptsRoot = (Resolve-Path 'scripts').Path
$edgeTestFiles = @($scriptsPyAll | Where-Object { $_.Name -match '^test_.*\.py$' -and $_.DirectoryName -eq $scriptsRoot })
$edgeBenchFiles = @($scriptsPyAll | Where-Object { $_.Name -eq 'benchmark_edge_load.py' -or $_.FullName -match '\\ai_experiments\\' })
$edgeProdFiles = @($scriptsPyAll | Where-Object { $_.Name -notmatch '^test_.*\.py$' -and $_.Name -ne 'benchmark_edge_load.py' -and $_.FullName -notmatch '\\ai_experiments\\' })
$mobileLibFiles = @(Get-ChildItem 'mobile_app\lib' -Recurse -File -Filter '*.dart' -ErrorAction SilentlyContinue)
$mobileTestFiles = @(Get-ChildItem 'mobile_app\test' -Recurse -File -Filter '*.dart' -ErrorAction SilentlyContinue)
$backendAppFiles = @(Get-ChildItem 'kiosk_rental\app' -Recurse -File -Filter '*.php' -ErrorAction SilentlyContinue)
$backendTestFiles = @(Get-ChildItem 'kiosk_rental\tests' -Recurse -File -Filter '*.php' -ErrorAction SilentlyContinue)
$backendMigFiles = @(Get-ChildItem 'kiosk_rental\database\migrations' -Recurse -File -Filter '*.php' -ErrorAction SilentlyContinue)
$locBackendApp = Get-LocFromFiles $backendAppFiles
$locBackendTests = Get-LocFromFiles $backendTestFiles
$locBackendMig = Get-LocFromFiles $backendMigFiles
$locAiProd = Get-LocFromFiles $aiProdFiles
$locAiTests = Get-LocFromFiles $aiTestFiles
$locAiBench = Get-LocFromFiles $aiBenchFiles
$locEdgeProd = Get-LocFromFiles $edgeProdFiles
$locEdgeTests = Get-LocFromFiles $edgeTestFiles
$locEdgeBench = Get-LocFromFiles $edgeBenchFiles
$locMobileLib = Get-LocFromFiles $mobileLibFiles
$locMobileTests = Get-LocFromFiles $mobileTestFiles
$locProduction = $locBackendApp + $locBackendMig + $locAiProd + $locEdgeProd + $locMobileLib
$locTest = $locBackendTests + $locAiTests + $locEdgeTests + $locMobileTests
$locBench = $locAiBench + $locEdgeBench
$locTotal = $locProduction + $locTest + $locBench
W "**Tổng hợp theo loại:**"
W ""
W "| Loại | LOC |"
W "| :--- | ---: |"
W "| Production (app + migrations + service/lib) | $locProduction |"
W "| Test | $locTest |"
W "| Benchmark/eval | $locBench |"
W "| **Tổng** | **$locTotal** |"
W ""
W "**Chi tiết:**"
W ""
W "| Phân hệ | Hạng mục | Loại | Ngôn ngữ | LOC |"
W "| :--- | :--- | :--- | :--- | ---: |"
W "| Backend — ứng dụng | ``kiosk_rental/app`` | production | PHP | $locBackendApp |"
W "| Backend — migrations | ``kiosk_rental/database/migrations`` | production | PHP | $locBackendMig |"
W "| Backend — test | ``kiosk_rental/tests`` | test | PHP | $locBackendTests |"
W "| AI Vision — service | ``ai_service/*.py`` (trừ test/bench) | production | Python | $locAiProd |"
W "| AI Vision — test | ``ai_service/test_*.py`` | test | Python | $locAiTests |"
W "| AI Vision — benchmark/eval | ``benchmark_detector.py``, ``evaluate.py``, ``prepare_benchmark_dataset.py`` | benchmark | Python | $locAiBench |"
W "| Edge / Scripts — service | ``scripts/*.py`` (trừ test/bench) | production | Python | $locEdgeProd |"
W "| Edge / Scripts — test | ``scripts/test_*.py`` | test | Python | $locEdgeTests |"
W "| Edge / Scripts — benchmark | ``scripts/benchmark_edge_load.py``, ``scripts/ai_experiments/**`` | benchmark | Python | $locEdgeBench |"
W "| Mobile — ứng dụng | ``mobile_app/lib`` | production | Dart | $locMobileLib |"
W "| Mobile — test | ``mobile_app/test`` | test | Dart | $locMobileTests |"
W ""
W "> Đếm **dòng thô** (gồm dòng trống/chú thích — không phải SLOC); không gồm ``vendor``/``node_modules``/``build``/``.dart_tool``. Test/benchmark tách riêng, không cộng vào LOC production."
Section "Số lượng thành phần (đếm tệp thật)"

W "| Thành phần | Số lượng |"
W "| :--- | ---: |"
$controllerFiles = @(Get-ChildItem 'kiosk_rental\app\Http\Controllers' -Recurse -File -Filter '*.php' -ErrorAction SilentlyContinue)
$controllerCount = @($controllerFiles | Where-Object { $_.Name -ne 'Controller.php' }).Count
$controllerBaseCount = @($controllerFiles | Where-Object { $_.Name -eq 'Controller.php' }).Count
W "| Controllers (Laravel, không gồm base Controller) | $controllerCount |"
W "| Models (Eloquent) | $(Get-Count 'kiosk_rental\app\Models' '*.php') |"
W "| Services | $(Get-Count 'kiosk_rental\app\Services' '*.php') |"
W "| Migrations | $(Get-Count 'kiosk_rental\database\migrations' '*.php') |"
W "| Test files (Backend) | $(Get-Count 'kiosk_rental\tests' '*Test.php') |"
W "| Test files (Mobile) | $(Get-Count 'mobile_app\test' '*.dart') |"
W "| Module Python (AI Service) | $(Get-Count 'ai_service' '*.py') |"
W "| Tệp Dart (Mobile, lib) | $(Get-Count 'mobile_app\lib' '*.dart') |"
W ""
W "> Ghi chú: đã loại $controllerBaseCount tệp base ``Controller.php`` khỏi số Controllers; Test files (Backend) đếm ``*Test.php`` (gồm tests/Feature, tests/Unit)."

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

Section "Kiểm kê dataset (đọc dataset_manifest.json + đếm thực tế trên đĩa)"
W ""
$manifestPath = 'dataset_manifest.json'
if (-not (Test-Path -LiteralPath $manifestPath)) {
    W "_Không tìm thấy ``$manifestPath`` — bỏ qua kiểm kê dataset._"
} else {
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    W "Nguồn: ``$manifestPath`` (generated_at: $($manifest.generated_at)). Số ảnh/label đếm thực tế trên đĩa; đối chiếu ``datasets[*].splits`` của manifest."
    W ""
    W "| Dataset | Split | Ảnh thực tế | Label thực tế | Ảnh chưa label | Manifest (ảnh/label) | Trạng thái |"
    W "| :--- | :--- | ---: | ---: | ---: | :--- | :--- |"
    $holdoutRows = @()
    $nonYoloRows = @()
    foreach ($dp in $manifest.datasets.PSObject.Properties) {
        $dn = $dp.Name
        $dv = $dp.Value
        $dpath = [string]$dv.path
        if ([string]::IsNullOrWhiteSpace($dpath)) { $dpath = "datasets/$dn" }
        $splitProps = @()
        if ($dv.PSObject.Properties.Name -contains 'splits' -and $dv.splits) {
            $splitProps = @($dv.splits.PSObject.Properties)
        }
        if ($splitProps.Count -eq 0) {
            $filesN = 0
            if (Test-Path -LiteralPath $dpath) { $filesN = @(Get-ChildItem -LiteralPath $dpath -Recurse -File -ErrorAction SilentlyContinue).Count }
            $nonYoloRows += "- ``$dn`` — $filesN tệp (video/JSON benchmark); **không phải YOLO dataset** (không có ảnh/label để chấm mAP), không tính vào kiểm kê ảnh/label."
            continue
        }
        foreach ($sp in $splitProps) {
            $sn = $sp.Name
            $sv = $sp.Value
            $imgDir = Join-Path $dpath "images/$sn"
            $lblDir = Join-Path $dpath "labels/$sn"
            $imgFiles = @()
            if (Test-Path -LiteralPath $imgDir) {
                $imgFiles = @(Get-ChildItem -LiteralPath $imgDir -File -Recurse -ErrorAction SilentlyContinue |
                    Where-Object { $_.Extension -match '^\.(jpg|jpeg|png|bmp)$' })
            }
            $lblFiles = @()
            if (Test-Path -LiteralPath $lblDir) {
                $lblFiles = @(Get-ChildItem -LiteralPath $lblDir -File -Filter '*.txt' -Recurse -ErrorAction SilentlyContinue)
            }
            $imgCount = $imgFiles.Count
            $lblCount = $lblFiles.Count
            $lblBase = @{}
            foreach ($lf in $lblFiles) { $lblBase[$lf.BaseName] = $true }
            $unlabeled = @($imgFiles | Where-Object { -not $lblBase.ContainsKey($_.BaseName) }).Count
            $mImg = [string]$sv.images
            $mLbl = [string]$sv.labels
            $ok = ($imgCount -eq [int]$sv.images) -and ($lblCount -eq [int]$sv.labels)
            $state = if ($ok) { 'OK' } else { '⚠️ lệch' }
            if (-not $ok) { $datasetWarnings += "$dn/${sn}: đĩa $imgCount ảnh / $lblCount label ≠ manifest $mImg / $mLbl" }
            W "| ``$dn`` | $sn | $imgCount | $lblCount | $unlabeled | $mImg / $mLbl | $state |"
            if ($dn -match 'holdout' -or $dv.eval_only) {
                $holdoutRows += [pscustomobject]@{ Dataset = $dn; Split = $sn; Images = $imgCount; Labels = $lblCount; Path = $dpath }
            }
        }
    }
    W ""
    if ($nonYoloRows.Count -gt 0) {
        W "**Dataset không phải YOLO:**"
        W ""
        foreach ($r in $nonYoloRows) { W $r }
        W ""
    }
    if ($holdoutRows.Count -gt 0) {
        W "**Holdout (eval-only, tách riêng — ảnh/label đếm thực tế):**"
        W ""
        foreach ($h in $holdoutRows) {
            $hdp = ($manifest.datasets.PSObject.Properties | Where-Object { $_.Name -eq $h.Dataset }).Value
            $veh = ''
            if ($hdp.PSObject.Properties.Name -contains 'holdout_vehicles' -and $hdp.holdout_vehicles) {
                $veh = " / $($hdp.holdout_vehicles) xe"
            } else {
                $csvPath = Join-Path $h.Path 'holdout_plates.csv'
                if (Test-Path -LiteralPath $csvPath) {
                    $nVeh = @(Get-Content -LiteralPath $csvPath | Select-Object -Skip 1 | Where-Object { $_.Trim() }).Count
                    $veh = " / $nVeh xe (đếm từ holdout_plates.csv)"
                }
            }
            W "- ``$($h.Dataset)`` ($($h.Split)): **$($h.Images) ảnh / $($h.Labels) label$veh** — EVAL ONLY, không dùng huấn luyện."
        }
        W ""
    }
    if ($manifest.PSObject.Properties.Name -contains 'leakage_audit' -and $manifest.leakage_audit) {
        $la = $manifest.leakage_audit
        $lr = $la.result
        W "**Leakage audit (từ manifest):** passed=$($lr.passed); cặp chéo split — SHA=$($lr.cross_split_pairs_sha), dHash≤6=$($lr.cross_split_pairs_dhash), group=$($lr.cross_split_pairs_group)."
        W ""
        W "- script: ``$($la.script)``; generated_at: $($la.generated_at); report: ``$($la.report_json)``"
        W ""
        if ($lr.passed -ne $true) { $datasetWarnings += 'leakage_audit.passed != true trong dataset_manifest.json' }
    } else {
        W "_Chưa có ``leakage_audit`` trong dataset_manifest.json — cần chạy audit leakage và cập nhật manifest._"
        $datasetWarnings += 'dataset_manifest.json chưa có leakage_audit'
    }
    if ($manifest.PSObject.Properties.Name -contains 'inventory' -and $manifest.inventory) {
        $invPairs = @()
        foreach ($ip in $manifest.inventory.PSObject.Properties) { $invPairs += "$($ip.Name)=$($ip.Value)" }
        W "**Manifest inventory:** $($invPairs -join '; ')."
        W ""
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
    $beSkipped = 0
    $beJson = [regex]::Match($bePlain, '\{"tool":"phpunit".*?\}')
    if ($beJson.Success) {
        $bj = $beJson.Value | ConvertFrom-Json
        $beSummary = "$($bj.passed)/$($bj.tests) passed, $($bj.assertions) assertions, $([math]::Round($bj.duration_ms/1000,1))s"
        if ($bj.PSObject.Properties.Name -contains 'skipped') { $beSkipped = [int]$bj.skipped }
    } elseif ($bePlain -match '(?m)^\s*Tests:\s+(.+?)\s+\(([\d,]+) assertions?\)') {
        $beStats = $Matches[1].Trim()
        $beSummary = "$beStats, $($Matches[2]) assertions"
        $beSkipMatch = [regex]::Match($beStats, '(\d[\d,]*)\s+skipped')
        if ($beSkipMatch.Success) { $beSkipped = [int]($beSkipMatch.Groups[1].Value -replace ',', '') }
    } else {
        $beSummary = 'không đọc được tóm tắt'
    }
    $beState = if ($beCode -eq 0) { 'PASS' } else { 'FAIL' }
    $beSkipNote = if ($beSkipped -gt 0) { " ⚠️ **$beSkipped skipped**" } else { '' }
    W "| Backend (PHPUnit) | ``php artisan test`` | **$beState** — $beSummary$beSkipNote |"
    if ($beSkipped -gt 0) { $skipWarnings += "Backend (PHPUnit): $beSkipped test bị skipped" }
    if ($beSummary -eq 'không đọc được tóm tắt') { $testWarnings += 'Backend (PHPUnit): không đọc được tóm tắt kết quả' }
    if ($beCode -ne 0) { $testWarnings += "Backend (PHPUnit): FAIL (exit $beCode)" }

    Push-Location 'mobile_app'
    $mbOut = (& flutter test 2>&1 | Out-String)
    $mbCode = $LASTEXITCODE
    Pop-Location
    # Dòng cuối dạng: 00:14 +57: All tests passed! / 00:14 +57 ~2: All tests passed! (flutter dùng \r cho progress)
    $mbPass = [regex]::Match($mbOut, '(\d+:\d+)\s+\+(\d+)(?:\s+~(\d+))?:\s*All tests passed!')
    $mbSkipped = 0
    if ($mbPass.Success) {
        $mbSummary = "$($mbPass.Groups[2].Value) tests passed ($($mbPass.Groups[1].Value))"
        if ($mbPass.Groups[3].Success) { $mbSkipped = [int]$mbPass.Groups[3].Value }
    } else {
        $mbFail = [regex]::Match($mbOut, '(\d+:\d+)\s+\+(\d+)(?:\s+~(\d+))?\s+-(\d+):')
        if ($mbFail.Success) {
            $mbSummary = "$($mbFail.Groups[4].Value) failed ($($mbFail.Groups[1].Value))"
            if ($mbFail.Groups[3].Success) { $mbSkipped = [int]$mbFail.Groups[3].Value }
        } else {
            $mbSummary = 'không đọc được tóm tắt'
        }
    }
    $mbState = if ($mbCode -eq 0) { 'PASS' } else { 'FAIL' }
    $mbSkipNote = if ($mbSkipped -gt 0) { " ⚠️ **$mbSkipped skipped**" } else { '' }
    W "| Mobile (Flutter) | ``flutter test`` | **$mbState** — $mbSummary$mbSkipNote |"
    if ($mbSkipped -gt 0) { $skipWarnings += "Mobile (Flutter): $mbSkipped test bị skipped" }
    if ($mbSummary -eq 'không đọc được tóm tắt') { $testWarnings += 'Mobile (Flutter): không đọc được tóm tắt kết quả' }
    if ($mbCode -ne 0) { $testWarnings += "Mobile (Flutter): FAIL (exit $mbCode)" }

    Push-Location 'ai_service'
    $aiOut = (& python -m unittest test_alpr 2>&1 | Out-String)
    $aiCode = $LASTEXITCODE
    Pop-Location
    $aiRan = [regex]::Match($aiOut, '(?m)^Ran (\d+) tests? in ([\d.]+s)').Value
    $aiSkipped = 0
    $aiSkipMatch = [regex]::Match($aiOut, '(?i)skipped=(\d+)')
    if ($aiSkipMatch.Success) { $aiSkipped = [int]$aiSkipMatch.Groups[1].Value }
    $aiOk = if ($aiOut -match '(?m)^OK') { 'OK' } else { 'FAILED' }
    $aiSummary = if ($aiRan) { "$aiRan — $aiOk" } else { $aiOk }
    $aiState = if ($aiCode -eq 0) { 'PASS' } else { 'FAIL' }
    $aiSkipNote = if ($aiSkipped -gt 0) { " ⚠️ **$aiSkipped skipped**" } else { '' }
    W "| AI Service (unittest) | ``python -m unittest test_alpr`` | **$aiState** — $aiSummary$aiSkipNote |"
    if ($aiSkipped -gt 0) { $skipWarnings += "AI Service (unittest): $aiSkipped test bị skipped" }
    if (-not $aiRan) { $testWarnings += 'AI Service (unittest): không đọc được dòng Ran ... tests' }
    if ($aiCode -ne 0) { $testWarnings += "AI Service (unittest): FAIL (exit $aiCode)" }

    # Edge đủ 7 module hiện hành (gồm test_edge_preflight_check — audit 12-22; test_ops_runtime — Phase 6 ops).
    $edgeModules = @(
        'scripts.test_rfid_driver_transport',
        'scripts.test_rfid_bridge_characterization',
        'scripts.test_rfid_acceptance',
        'scripts.test_http_relay_server',
        'scripts.test_review_alpr_dead_letters',
        'scripts.test_edge_preflight_check',
        'scripts.test_ops_runtime'
    )
    $edgeOut = (& python -m unittest @edgeModules 2>&1 | Out-String)
    $edgeCode = $LASTEXITCODE
    $edgeRan = [regex]::Match($edgeOut, '(?m)^Ran (\d+) tests? in ([\d.]+s)').Value
    $edgeSkipped = 0
    $edgeSkipMatch = [regex]::Match($edgeOut, '(?i)skipped=(\d+)')
    if ($edgeSkipMatch.Success) { $edgeSkipped = [int]$edgeSkipMatch.Groups[1].Value }
    $edgeOk = if ($edgeOut -match '(?m)^OK') { 'OK' } else { 'FAILED' }
    $edgeSummary = if ($edgeRan) { "$edgeRan — $edgeOk" } else { $edgeOk }
    $edgeState = if ($edgeCode -eq 0) { 'PASS' } else { 'FAIL' }
    $edgeCmd = 'python -m unittest ' + ($edgeModules -join ' ')
    $edgeSkipNote = if ($edgeSkipped -gt 0) { " ⚠️ **$edgeSkipped skipped**" } else { '' }
    W "| Edge IoT (unittest, 7 module) | ``$edgeCmd`` | **$edgeState** — $edgeSummary (7 module)$edgeSkipNote |"
    if ($edgeSkipped -gt 0) { $skipWarnings += "Edge IoT (unittest): $edgeSkipped test bị skipped" }
    if (-not $edgeRan) { $testWarnings += 'Edge IoT (unittest): không đọc được dòng Ran ... tests' }
    if ($edgeCode -ne 0) { $testWarnings += "Edge IoT (unittest): FAIL (exit $edgeCode)" }
}

Section "Kiểm kê tài liệu & độ tươi"

# docs/01–03 đã archive sang docs/archive/ (chỉ còn stub redirect) — không còn là tài liệu hiện hành.
$docTargets = @(
    'AGENTS.md', 'ARCHITECTURE.md', 'PROJECT_STATUS.md', 'PROJECT_CHARTER.md', 'GLOSSARY.md', 'README.md',
    'docs\AI_SERVICE_EVAL.md', 'docs\04_API_Contract.md',
    'docs\05_UI_Design_Guidelines.md', 'docs\06_Coding_Conventions.md',
    'docs\superpowers\reports\2026-12-22-phase3-delivery.md'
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
if ($RunTests) {
    if ($skipWarnings.Count -gt 0) {
        W "**⚠️ Test bị skipped:**"
        W ""
        foreach ($s in $skipWarnings) { W "- $s" }
        W ""
        W "> ⚠️ Có test bị skipped — kết quả PASS không bao gồm các test này; không được tuyên bố phủ đầy đủ."
    } else {
        W "Test bị skipped: **0** (không có test nào bị skipped trong 4 bộ đã chạy)."
    }
    if ($testWarnings.Count -gt 0) {
        W ""
        W "**⚠️ Cảnh báo đọc kết quả test:**"
        W ""
        foreach ($s in $testWarnings) { W "- $s" }
    }
}
if ($datasetWarnings.Count -gt 0) {
    W ""
    W "**⚠️ Cảnh báo dataset/manifest:**"
    W ""
    foreach ($s in $datasetWarnings) { W "- $s" }
}

$endTime = Get-Date
$genAt = $endTime.ToString('yyyy-MM-dd HH:mm:ss')
$elapsedSec = [int]($endTime - $startTime).TotalSeconds
W ""
W "---"
W ""
W "_Sinh bởi ``scripts/generate_report.ps1`` — thời điểm ghi (cuối script): __GENERATED_AT__; thời lượng: __ELAPSED__ giây._"
$finalText = $sb.ToString().Replace('__GENERATED_AT__', $genAt).Replace('__ELAPSED__', [string]$elapsedSec)

$outFull = Join-Path $root $OutputPath
$outDir = Split-Path -Parent $outFull
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
[System.IO.File]::WriteAllText($outFull, $finalText, (New-Object System.Text.UTF8Encoding($false)))

Write-Host ""
Write-Host "[OK] Đã sinh báo cáo: $outFull" -ForegroundColor Green
Write-Host "     $($finalText.Length) ký tự | $((Get-Item $outFull).Length) bytes | thời điểm ghi $genAt" -ForegroundColor Gray
