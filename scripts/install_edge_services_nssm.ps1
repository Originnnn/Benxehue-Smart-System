<#
.SYNOPSIS
    Cài đặt / Gỡ bỏ các Windows Service chạy 24/7 cho Bến xe Huế bằng NSSM.
    Tự động khởi động cùng Windows & tự restart khi gặp sự cố hoặc mất điện.
#>
param(
    [string]$NssmPath = "nssm",
    [string]$PhpPath = "php",
    [string]$PythonPath = "python",
    [string]$RfidInHost = "192.168.1.116",
    [string]$RfidOutHost = "192.168.1.191",
    [int]$RfidTcpPort = 9090,
    # Hopeland S130L firmware 2.7.0.1 (đã nghiệm thu 6/6 ĐẠT): Answer Mode (0),
    # mã vùng 3 (FCC) khoá kênh 36 = 920.75 MHz + 20 dBm conducted (ERP <= 500 mW).
    [int]$RfidActiveMode = 0,
    [int]$RfidConfigureRf = 1,
    [int]$RfidRfRegion = 3,
    [int]$RfidWorkFreqChannel = 36,
    [int]$RfidPowerDbm = 20,
    [double]$RfidAntennaGainDbi = 9.0,
    # Mạch LCUS-2 (2 relay 5V USB Type-C) CHỈ cho làn RA: CH1=Mở, CH2=Đóng trên 1 cổng COM.
    # Làn VÀO bị chặn bởi RELAY_ALLOWED_GATE_TYPES=out (không dùng relay nữa).
    [string]$RelayComPort = "COM13",
    [int]$RelayInChannel = 1,
    [int]$RelayOutChannel = 1,
    [int]$RelayOutCloseChannel = 2,
    [string]$RelayAllowedGateTypes = "out",
    [double]$RelayPulseSec = 0.5,
    [double]$RelayAutoCloseClearSec = 3.0,
    # Mặc định TẮT tự đóng. Bật bằng -EnableRelayAutoClose sau khi đã có đủ điều kiện an toàn.
    [switch]$EnableRelayAutoClose,
    [switch]$Uninstall,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$LogDir = Join-Path $RepoRoot "logs\services"
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

$RfProfileEnv = @(
    "RFID_S130L_ACTIVE_MODE=$RfidActiveMode",
    "RFID_S130L_CONFIGURE_RF=$RfidConfigureRf",
    "RFID_S130L_RF_REGION=$RfidRfRegion",
    "RFID_S130L_WORK_FREQ_CHANNEL=$RfidWorkFreqChannel",
    "RFID_S130L_POWER_DBM=$RfidPowerDbm",
    "RFID_S130L_ANTENNA_GAIN_DBI=$RfidAntennaGainDbi"
)

$RelayAutoCloseEnabled = if ($EnableRelayAutoClose) { 1 } else { 0 }

$RelayEnv = @(
    "RELAY_IN_PORT=$RelayComPort",
    "RELAY_OUT_PORT=$RelayComPort",
    "RELAY_IN_CHANNEL=$RelayInChannel",
    "RELAY_OUT_CHANNEL=$RelayOutChannel",
    "RELAY_OUT_CLOSE_CHANNEL=$RelayOutCloseChannel",
    "RELAY_ALLOWED_GATE_TYPES=$RelayAllowedGateTypes",
    "RELAY_AUTO_CLOSE_ENABLED=$RelayAutoCloseEnabled",
    "RELAY_AUTO_CLOSE_CLEAR_SEC=$RelayAutoCloseClearSec",
    "RELAY_PULSE_SEC=$RelayPulseSec"
)

$Services = @(
    # BXH_Web ĐỨNG ĐẦU: API Laravel :8000 phải lên trước khi bridge/ALPR gọi
    # 127.0.0.1:8000 (thiếu service này → reboot xong backend không lên → offline hold).
    # --no-reload: chạy ổn định như service, không theo dõi thay đổi .env.
    # LƯU Ý: php artisan serve trên Windows là built-in server ĐƠN TIẾN TRÌNH;
    # SSE Gate Monitor giữ worker tới ~50s → trước go-live cần Nginx + PHP-FPM
    # cho tải đồng thời (xem docs/DEPLOYMENT_PLAN.md §9.2).
    @{ Name = "BXH_Web";         Exe = $PhpPath;    Args = "artisan serve --host=127.0.0.1 --port=8000 --no-reload"; WorkDir = (Join-Path $RepoRoot "kiosk_rental") },
    @{ Name = "BXH_QueueWorker";  Exe = $PhpPath;    Args = "artisan queue:work --sleep=2 --tries=3 --max-time=3600"; WorkDir = (Join-Path $RepoRoot "kiosk_rental") },
    @{ Name = "BXH_Scheduler";    Exe = $PhpPath;    Args = "artisan schedule:work";                                WorkDir = (Join-Path $RepoRoot "kiosk_rental") },
    @{ Name = "BXH_StreamServer"; Exe = $PythonPath; Args = "stream_server.py";                                     WorkDir = (Join-Path $RepoRoot "ai_service") },
    @{ Name = "BXH_AlprIn";       Exe = $PythonPath; Args = "alpr_pipeline.py --camera CAM_IN_01 --gate in --stream-url http://127.0.0.1:8554/snapshot/CAM_IN_01 --snapshots-dir ../kiosk_rental/public/snapshots";   WorkDir = (Join-Path $RepoRoot "ai_service") },
    @{ Name = "BXH_AlprOut";      Exe = $PythonPath; Args = "alpr_pipeline.py --camera CAM_OUT_01 --gate out --stream-url http://127.0.0.1:8554/snapshot/CAM_OUT_01 --snapshots-dir ../kiosk_rental/public/snapshots"; WorkDir = (Join-Path $RepoRoot "ai_service") },
    @{ Name = "BXH_RfidBridgeIn";  Exe = $PythonPath; Args = "rfid_hardware_bridge.py"; WorkDir = (Join-Path $RepoRoot "scripts"); Env = @("RFID_GATE_TYPE=in", "RFID_READER_CODE=RFID_IN_01", "RFID_DRIVER=s130l", "RFID_TRANSPORT=tcp", "RFID_TCP_HOST=$RfidInHost", "RFID_TCP_PORT=$RfidTcpPort") + $RfProfileEnv },
    @{ Name = "BXH_RfidBridgeOut"; Exe = $PythonPath; Args = "rfid_hardware_bridge.py"; WorkDir = (Join-Path $RepoRoot "scripts"); Env = @("RFID_GATE_TYPE=out", "RFID_READER_CODE=RFID_OUT_01", "RFID_DRIVER=s130l", "RFID_TRANSPORT=tcp", "RFID_TCP_HOST=$RfidOutHost", "RFID_TCP_PORT=$RfidTcpPort") + $RfProfileEnv },
    @{ Name = "BXH_HttpRelay";    Exe = $PythonPath; Args = "http_relay_server.py";                                 WorkDir = (Join-Path $RepoRoot "scripts"); Env = $RelayEnv }
)

if (-not $DryRun) {
    $nssmCmd = Get-Command $NssmPath -ErrorAction SilentlyContinue
    if (-not $nssmCmd) {
        Write-Error "Không tìm thấy NSSM ('$NssmPath'). Vui lòng cài NSSM (winget install NSSM.NSSM) hoặc truyền -NssmPath."
        exit 1
    }
}

foreach ($svc in $Services) {
    $name = $svc.Name
    if ($Uninstall) {
        Write-Host "[REMOVE] $name"
        if (-not $DryRun) {
            & $NssmPath stop $name 2>$null
            & $NssmPath remove $name confirm
        }
        continue
    }

    $stdoutLog = Join-Path $LogDir "$name.out.log"
    $stderrLog = Join-Path $LogDir "$name.err.log"
    Write-Host "[INSTALL] $name -> $($svc.Exe) $($svc.Args) (cwd=$($svc.WorkDir))"
    if ($svc.ContainsKey("Env") -and $svc.Env.Count -gt 0) {
        Write-Host "[ENV]     $name -> $($svc.Env -join '; ')"
    }
    if (-not $DryRun) {
        & $NssmPath install $name $svc.Exe $svc.Args
        & $NssmPath set $name AppDirectory $svc.WorkDir
        & $NssmPath set $name Start SERVICE_AUTO_START
        & $NssmPath set $name AppStdout $stdoutLog
        & $NssmPath set $name AppStderr $stderrLog
        & $NssmPath set $name AppRotateFiles 1
        & $NssmPath set $name AppRotateBytes 10485760
        & $NssmPath set $name AppRestartDelay 5000
        if ($svc.ContainsKey("Env") -and $svc.Env.Count -gt 0) {
            & $NssmPath set $name AppEnvironmentExtra @($svc.Env)
        }
        & $NssmPath start $name
    }
}

if ($Uninstall) {
    foreach ($legacyName in @("BXH_RfidBridge", "BXH_ReverbWS")) {
        Write-Host "[REMOVE] $legacyName (legacy)"
        if (-not $DryRun) {
            & $NssmPath stop $legacyName 2>$null
            & $NssmPath remove $legacyName confirm 2>$null
        }
    }
}

if ($DryRun) {
    Write-Host "[DRYRUN] Tổng số service: $($Services.Count) — không thay đổi dịch vụ hệ thống."
}
Write-Host "[DONE] Hoàn tất cấu hình dịch vụ 24/7."
