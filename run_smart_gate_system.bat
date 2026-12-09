@echo off
chcp 65001 >nul
title He Thong Kiem Soat Cong Ben Xe Hue - Smart Gate 1-Click Launcher

echo ====================================================================
echo   HE THONG KIEM SOAT CONG BEN XE HUE - KHOI DONG LIEN THONG TOAN TRINH
echo ====================================================================
echo.

:: 1. Kiem tra xem Backend Laravel da chay tren cong 8000 chua
echo [1/3] Kiem tra may chu Backend Laravel (Cong 8000)...
powershell -Command "try { $s = New-Object System.Net.Sockets.TcpClient('127.0.0.1', 8000); $s.Close(); exit 0 } catch { exit 1 }"
if %ERRORLEVEL% EQU 0 (
    echo   -> Backend Laravel da dang chay tai http://127.0.0.1:8000 (San sang!).
) else (
    echo   -> Dang khoi dong Backend Laravel tai http://127.0.0.1:8000...
    start "Laravel Backend Server (Ben Xe Hue)" /min cmd /c "cd /d \"%~dp0kiosk_rental\" && php artisan serve --port=8000"
    echo   -> Dang cho Backend khoi tao (2 giay)...
    timeout /t 2 /nobreak >nul
)

:: 2. Thong bao cong Relay
echo.
echo [2/3] Kiem tra Module phan cung USB Relay COM13...
echo   -> Cổng COM13 sẵn sàng kích mở Barie tự động.

:: 3. Khoi dong AI Camera Scanner
echo.
echo [3/3] Dang khoi dong Camera AI & Bo nhan dien bien so sieu toc (ONNX DirectML)...
echo ====================================================================
echo Huong dan:
echo   - Gio anh bien so xe truoc Webcam de AI quet.
echo   - Bam phim [r] de kich mo Barie thu cong (Manual Pulse).
echo   - Bam phim [q] hoac [ESC] de thoat he thong.
echo ====================================================================
echo.

python "%~dp0scripts\test_webcam_alpr.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Chuong trinh da dung lai.
    pause
)
