<#
.SYNOPSIS
    Governance gate cho Kiosk Rental System: kiểm tra các file quy định bắt buộc
    đã được git theo dõi, các bất biến tối thiểu của AGENTS/harness và việc
    không tái xuất hiện số liệu stale trong tài liệu quy định.

.DESCRIPTION
    Chạy nhanh (không gọi test suite). Dùng trong CI (.github/workflows/governance.yml)
    và trong mục 6.6 AGENTS.md trước khi bàn giao thay đổi về quy định.
    Exit 0 = toàn bộ check PASS; exit 1 = có ít nhất một check FAIL.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$script:failures = New-Object System.Collections.ArrayList

function Check([bool]$Condition, [string]$Message) {
    if ($Condition) {
        Write-Host "  [PASS] $Message" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] $Message" -ForegroundColor Red
        [void]$script:failures.Add($Message)
    }
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " [GOVERNANCE] Kiosk Rental System" -ForegroundColor Cyan
Write-Host " Root: $root" -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Cyan

# ---------------------------------------------------------------------------
# 1. Các file quy định / công cụ bắt buộc phải được git theo dõi (tracked).
# ---------------------------------------------------------------------------
Write-Host "`n[1] Quy định & công cụ bắt buộc đã tracked..." -ForegroundColor Yellow

$requiredTracked = @(
    'AGENTS.md', 'GEMINI.md', 'README.md',
    '.github/copilot-instructions.md', '.github/workflows/governance.yml',
    '.mcp.json', '.vscode/mcp.json', '.agents/README.md',
    'ai_service/AGENTS.md', 'scripts/AGENTS.md', 'mobile_app/AGENTS.md',
    'scripts/harness_check.ps1', 'scripts/generate_report.ps1', 'scripts/verify_governance.ps1',
    'docs/reports/PROJECT_FACTS.md',
    'scripts/rfid_acceptance_check.py', 'scripts/edge_preflight_check.py',
    'scripts/test_rfid_driver_transport.py', 'scripts/test_rfid_bridge_characterization.py',
    'scripts/test_rfid_acceptance.py', 'scripts/test_http_relay_server.py',
    'scripts/test_review_alpr_dead_letters.py'
)

$missingTracked = @()
foreach ($p in $requiredTracked) {
    & git ls-files --error-unmatch -- $p 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { $missingTracked += $p }
}
Check ($missingTracked.Count -eq 0) "đủ $($requiredTracked.Count) file quy định/công cụ bắt buộc được git theo dõi"
if ($missingTracked.Count -gt 0) {
    foreach ($m in $missingTracked) { Write-Host "    [UNTRACKED] $m" -ForegroundColor Red }
}

# kiosk_rental/ là git submodule: AGENTS.md của nó phải tracked trong index submodule.
& git -C kiosk_rental ls-files --error-unmatch -- AGENTS.md 2>$null | Out-Null
Check ($LASTEXITCODE -eq 0) 'kiosk_rental/AGENTS.md tracked trong submodule kiosk_rental'

# Mọi chuyên gia bxh-* (và dsh-tech-lead) phải tracked + có SKILL.md.
$expertDirs = @(Get-ChildItem '.agents/skills' -Directory -Filter 'bxh-*' -ErrorAction SilentlyContinue)
$expertMissing = @()
foreach ($d in $expertDirs) {
    $relSkill = ".agents/skills/$($d.Name)/SKILL.md"
    if (-not (Test-Path -LiteralPath $relSkill)) { $expertMissing += $relSkill; continue }
    & git ls-files --error-unmatch -- $relSkill 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { $expertMissing += $relSkill }
    foreach ($rf in @('references/codebase-map.md', 'references/known-pitfalls.md')) {
        $relRef = ".agents/skills/$($d.Name)/$rf"
        if (Test-Path -LiteralPath $relRef) {
            & git ls-files --error-unmatch -- $relRef 2>$null | Out-Null
            if ($LASTEXITCODE -ne 0) { $expertMissing += $relRef }
        }
    }
}
Check ($expertDirs.Count -ge 7) "có đủ 7+ chuyên gia bxh-* (hiện có $($expertDirs.Count))"
Check ($expertMissing.Count -eq 0) "SKILL.md + references của mọi chuyên gia đều tracked"
if ($expertMissing.Count -gt 0) { foreach ($m in $expertMissing) { Write-Host "    [UNTRACKED] $m" -ForegroundColor Red } }

$dshTracked = @('.agents/skills/dsh-tech-lead/SKILL.md', '.agents/skills/dsh-tech-lead/scripts/invoke-dsh.ps1')
$dshMissing = @()
foreach ($p in $dshTracked) {
    & git ls-files --error-unmatch -- $p 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { $dshMissing += $p }
}
Check ($dshMissing.Count -eq 0) "dsh-tech-lead skill + helper đã tracked"

# ---------------------------------------------------------------------------
# 2. Bất biến của AGENTS.md / harness (chống hồi quy các lỗi audit 2026-12-22).
# ---------------------------------------------------------------------------
Write-Host "`n[2] Bất biến quy trình..." -ForegroundColor Yellow

$agents = [System.IO.File]::ReadAllText((Resolve-Path 'AGENTS.md'))
Check ($agents -match 'Thứ tự ưu tiên khi có xung đột') 'AGENTS.md có quy tắc thứ tự ưu tiên'
Check ($agents -match 'ask_user_question') 'AGENTS.md dùng đúng tên công cụ hỏi của DSH'
Check ($agents -match 'Phiên không có công cụ hỏi') 'AGENTS.md có fallback headless/CI'
Check ($agents -match 'Service Edge') 'AGENTS.md có lệnh -Service Edge'
Check ($agents -match 'verify_governance\.ps1') 'AGENTS.md tham chiếu governance gate'
Check ($agents -match 'Chuyên gia theo miền') 'AGENTS.md có bảng chuyên gia theo miền'

$harness = [System.IO.File]::ReadAllText((Resolve-Path 'scripts/harness_check.ps1'))
Check ($harness -match '\$Service -eq "All" -or \$Service -eq "Archify"') 'harness: Archify nằm trong -Service All'
Check ($harness -match '\$nonPass') 'harness: gate cuối kiểm mọi kết quả khác PASS'
Check ($harness -notmatch '\[SKIP\]') 'harness: không còn nhánh SKIP không tính failure'

$reportScript = [System.IO.File]::ReadAllText((Resolve-Path 'scripts/generate_report.ps1'))
Check ($reportScript -match 'Working tree') 'generate_report: ghi trạng thái Working tree'
Check ($reportScript -match "Filter 'bxh-\*'") 'generate_report: quét động chuyên gia bxh-*'
Check ($reportScript -match 'git -C kiosk_rental status --porcelain') 'generate_report: đếm dirty cả submodule (root + kiosk_rental)'
Check ($reportScript -match 'test_edge_preflight_check') 'generate_report: Edge đủ module edge_preflight_check'
Check ($reportScript -match 'test_ops_runtime') 'generate_report: Edge đủ 7 module (gồm test_edge_preflight_check, test_ops_runtime)'
Check ($reportScript -match 'skipped') 'generate_report: đọc + cảnh báo test bị skipped'
Check ($reportScript -match 'holdout') 'generate_report: kiểm kê holdout 47 ảnh/17 xe từ manifest'
Check ($reportScript -match 'Controller\.php') 'generate_report: loại base Controller khỏi đếm Controllers'
Check ($reportScript -match 'Tổng hợp theo loại') 'generate_report: LOC tách production/test/benchmark'
Check ($reportScript -match '__GENERATED_AT__') 'generate_report: timestamp thay ở cuối script (end time)'

$facts = [System.IO.File]::ReadAllText((Resolve-Path 'docs/reports/PROJECT_FACTS.md'))
Check ($facts -match 'HEAD lúc đo') 'PROJECT_FACTS: có HEAD lúc đo'
Check ($facts -match 'Working tree') 'PROJECT_FACTS: có Working tree'
Check ($facts -match 'Thời điểm sinh \(cuối script\)') 'PROJECT_FACTS: timestamp lấy cuối script'
Check ($facts -match 'Production \(app') 'PROJECT_FACTS: có LOC tách production/test'
Check ($facts -match 'yolo_plate_crop_night_holdout') 'PROJECT_FACTS: kiểm kê holdout 47 ảnh/47 label'
Check ($facts -notmatch 'hue_gate_night_eval[^\n]{0,20}\b0\b') 'PROJECT_FACTS: không còn hiểu nhầm hue_gate_night_eval 0'
Check ($facts -match 'Dirty theo kho') 'PROJECT_FACTS: dirty tách root + submodule'
Check ($facts -match 'Controllers \(Laravel, không gồm base Controller\)') 'PROJECT_FACTS: Controllers không gồm base'

# ---------------------------------------------------------------------------
# 3. Số liệu stale không được quay lại trong tài liệu quy định.
# ---------------------------------------------------------------------------
Write-Host "`n[3] Số liệu stale trong tài liệu quy định..." -ForegroundColor Yellow

$stalePatterns = @(
    '382 PHP', '57 Flutter', '64 view Blade', '147 ngày', 'root-cause-tracing',
    '\*\*6 chuyên gia\*\*', 'khớp commit HEAD hiện tại'
)
$governanceDocs = @(
    'AGENTS.md', '.agents/README.md', 'README.md',
    '.agents/skills/bxh-qa-auditor/SKILL.md',
    '.agents/skills/bxh-qa-auditor/references/codebase-map.md',
    '.agents/skills/bxh-expert-council/SKILL.md',
    '.agents/skills/bxh-ui-ux/SKILL.md',
    '.agents/skills/bxh-alpr-vision/SKILL.md'
)
$staleHits = @()
foreach ($doc in $governanceDocs) {
    if (-not (Test-Path -LiteralPath $doc)) { continue }
    foreach ($pat in $stalePatterns) {
        $hits = Select-String -LiteralPath $doc -Pattern $pat -AllMatches -ErrorAction SilentlyContinue
        foreach ($h in $hits) { $staleHits += "${doc}:$($h.LineNumber) ~ $pat" }
    }
}
Check ($staleHits.Count -eq 0) 'không còn số liệu stale đã biết trong tài liệu quy định'
if ($staleHits.Count -gt 0) { foreach ($s in $staleHits) { Write-Host "    [STALE] $s" -ForegroundColor Red } }

# ---------------------------------------------------------------------------
# 3b. Số liệu baseline CŨ không được quay lại trong tài liệu HIỆN HÀNH.
#     (audit checkpoint / delivery lịch sử / archive / scratch KHÔNG bị check —
#      giữ nguyên bằng chứng lịch sử.)
#     LƯU Ý: Edge = 165 tests (7 module, Phase 6) là số HỢP LỆ hiện hành → KHÔNG cấm bare
#     '\b165\b' / '\b148\b' (148 là baseline lịch sử); chỉ bắt cặp 'Mobile ... 148' / '148 ... Mobile'.
# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "[3b] Số liệu cũ (609 / 119.692 / 668 / 5.239 / 1.035) trong tài liệu hiện hành..." -ForegroundColor Yellow

$currentDocs = @(
    'PROJECT_STATUS.md', 'README.md', 'ARCHITECTURE.md', 'PROJECT_CHARTER.md',
    'docs/TOAN_VAN_LUAN_VAN_TOT_NGHIEP_VKU_VO_VAN_HUNG.md',
    'docs/LUAN_VAN_CHUONG_1_CO_SO_LY_THUYET_VA_TONG_QUAN.md',
    'docs/LUAN_VAN_CHUONG_2_THIET_KE_HE_THONG.md',
    'docs/LUAN_VAN_CHUONG_3_THUC_NGHIEM_VA_DANH_GIA_KET_QUA.md',
    'docs/KICH_BAN_DEMO_BAO_VE_DATN_VKU.md',
    'docs/QA_HOI_DONG_VA_DEMO_2026-12-19.md',
    'docs/Bao_Cao_Tien_Do_DATN_Tuan_4.md',
    'docs/Bao_Cao_Tien_Do_DATN_Tuan_6_va_7.md',
    'docs/KHUNG_SUON_TOAN_DIEN_LUAN_VAN_VKU.md',
    'docs/PLAN_PHAN_HE_IV_DATASET_AND_AI_FINETUNE.md',
    'docs/HUONG_DAN_MO_CAC_CUOC_HOI_THOAI.md',
    'docs/AI_SERVICE_EVAL.md',
    'docs/04_API_Contract.md',
    'docs/02_Architecture_and_Stack.md',
    'docs/superpowers/reports/2026-12-22-phase3-delivery.md'
)
$currentStalePatterns = @(
    '119[.,]692',
    'Backend\s*668',
    '668\s*/',
    '5[.,]239',
    '\b609\b',
    '1[.,]035',
    'Mobile(?:(?!\b151\b|\bEdge\b|\bAI\b)[^\n]){0,40}\b148\b',
    'hue_gate_night_eval[^\n]{0,20}\b0\b',
    'khớp commit HEAD hiện tại'
)
$currentStaleHits = @()
foreach ($doc in $currentDocs) {
    if (-not (Test-Path -LiteralPath $doc)) { continue }
    foreach ($pat in $currentStalePatterns) {
        $hits = Select-String -LiteralPath $doc -Pattern $pat -AllMatches -ErrorAction SilentlyContinue
        foreach ($h in $hits) {
            $snip = $h.Line.Trim()
            if ($snip.Length -gt 140) { $snip = $snip.Substring(0, 140) + '…' }
            $currentStaleHits += "${doc}:$($h.LineNumber) ~ $pat — $snip"
        }
    }
}
Check ($currentStaleHits.Count -eq 0) 'không còn số liệu cũ (609/119.692/668/5.239/1.035) trong tài liệu hiện hành (không cấm bare 148/165 — Edge hiện hành 165; 148 là baseline lịch sử)'
if ($currentStaleHits.Count -gt 0) { foreach ($s in $currentStaleHits) { Write-Host "    [STALE] $s" -ForegroundColor Red } }

# ---------------------------------------------------------------------------
# 4. Liên kết tương đối trong các file quy định phải trỏ tới file tồn tại.
# ---------------------------------------------------------------------------
Write-Host "`n[4] Liên kết nội bộ..." -ForegroundColor Yellow

$linkDocs = @('AGENTS.md', '.agents/README.md', 'kiosk_rental/AGENTS.md', 'ai_service/AGENTS.md', 'scripts/AGENTS.md', 'mobile_app/AGENTS.md')
$broken = @()
foreach ($doc in $linkDocs) {
    if (-not (Test-Path -LiteralPath $doc)) { continue }
    $text = [System.IO.File]::ReadAllText((Resolve-Path $doc))
    $baseDir = Split-Path -Parent $doc
    foreach ($m in [regex]::Matches($text, '\]\(([^)]+)\)')) {
        $target = $m.Groups[1].Value.Trim()
        if ($target -match '^(https?:|mailto:|#)') { continue }
        $pathPart = ($target -split '#')[0]
        if ([string]::IsNullOrWhiteSpace($pathPart)) { continue }
        $fullPath = if ($baseDir) { Join-Path (Join-Path $root $baseDir) $pathPart } else { Join-Path $root $pathPart }
        $resolved = [System.IO.Path]::GetFullPath($fullPath)
        if (-not (Test-Path -LiteralPath $resolved)) { $broken += "$doc -> $target" }
    }
}
Check ($broken.Count -eq 0) 'mọi liên kết tương đối trong file quy định đều tồn tại'
if ($broken.Count -gt 0) { foreach ($b in $broken) { Write-Host "    [BROKEN] $b" -ForegroundColor Red } }

Write-Host "`n==========================================================" -ForegroundColor Cyan
if ($script:failures.Count -gt 0) {
    Write-Host " [GOVERNANCE] FAIL — $($script:failures.Count) check thất bại" -ForegroundColor Red
    exit 1
}
Write-Host " [GOVERNANCE] PASS — mọi check đều đạt" -ForegroundColor Green
exit 0
