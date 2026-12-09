# ==============================================================================
# POWERSHELL SCRIPT BIEN DICH TAI LIEU TOAN DIEN (PANDOC -> DOCX & PDF)
# KIOSK RENTAL SYSTEM - BEN XE HUE
# ==============================================================================

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host " BAT DAU BIEN DICH TAI LIEU HE THONG QUAN LY THUE KIOSK BEN XE HUE" -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Cyan

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $scriptDir) { $scriptDir = (Get-Location).Path }

$mdFile   = Join-Path $scriptDir "Tai_Lieu_Toan_Dien_Kiosk_Rental_System.md"
$docxFile = Join-Path $scriptDir "Tai_Lieu_He_Thong_Kiosk_Ben_Xe_Hue.docx"
$pdfFile  = Join-Path $scriptDir "Tai_Lieu_He_Thong_Kiosk_Ben_Xe_Hue.pdf"

if (-not (Test-Path $mdFile)) {
    Write-Error "Khong tim thay file nguon: $mdFile"
    exit 1
}

# Kiem tra file docx co bi khoa khong
if (Test-Path $docxFile) {
    try {
        $stream = [System.IO.File]::Open($docxFile, 'Open', 'Write')
        $stream.Close()
        $stream.Dispose()
    } catch {
        Write-Warning "File '$docxFile' dang duoc mo boi Microsoft Word hoac WPS Office."
        Write-Warning "Vui long dong file Word/WPS truoc khi chay lai script."
        exit 1
    }
}

Write-Host "[1/2] Dang chuyen doi Markdown sang Word (.docx) bang Pandoc..." -ForegroundColor Yellow
& pandoc -s "$mdFile" -o "$docxFile" --toc --toc-depth=3 --number-sections

if ($LASTEXITCODE -eq 0 -and (Test-Path $docxFile)) {
    $docxSize = (Get-Item $docxFile).Length / 1KB
    Write-Host " -> Xuat Word thanh cong: $docxFile ($([math]::Round($docxSize, 1)) KB)" -ForegroundColor Green
} else {
    Write-Error "Loi khi chay Pandoc tao DOCX!"
    exit 1
}

Write-Host "[2/2] Dang chuyen doi sang PDF chat luong cao thong qua Word Automation..." -ForegroundColor Yellow
$word = $null
$doc = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $doc = $word.Documents.Open($docxFile)
    # 17 = wdExportFormatPDF
    $doc.ExportAsFixedFormat($pdfFile, 17)
    
    if (Test-Path $pdfFile) {
        $pdfSize = (Get-Item $pdfFile).Length / 1MB
        Write-Host " -> Xuat PDF thanh cong: $pdfFile ($([math]::Round($pdfSize, 2)) MB)" -ForegroundColor Green
    }
} catch {
    Write-Warning "Khong the tu dong hoa Word COM: $($_.Exception.Message)"
    Write-Host "Ban co the mo truc tiep file .docx va chon 'Save As' -> PDF trong Microsoft Word." -ForegroundColor Gray
} finally {
    try { if ($doc -ne $null) { $doc.Close([ref]0); [System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc) | Out-Null } } catch {}
    try { if ($word -ne $null) { $word.Quit(); [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null } } catch {}
    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()
}

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host " HOAN TAT BIEN DICH TAI LIEU! CAC FILE DA SAN SANG DE SU DUNG." -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Cyan
